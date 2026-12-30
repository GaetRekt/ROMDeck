import { getGamepadNavigationTrees } from '@decky/ui';
import { t, tx } from './i18n';
import { useEffect, type RefObject } from 'react';
import { mainRunningAppId, mainWindow } from './steamInternals';

const DIR_UP=9, DIR_DOWN=10, DIR_LEFT=11, DIR_RIGHT=12;
const CONTROL='button,[role="button"],a[href],input,select,[tabindex]:not([tabindex="-1"])';

function visible(element:HTMLElement) {
  try {
    if ((element as HTMLButtonElement).disabled || element.getAttribute('aria-disabled')==='true' || element.getAttribute('aria-hidden')==='true') return false;
    const box=element.getBoundingClientRect(),style=element.ownerDocument.defaultView?.getComputedStyle(element);
    return box.width>=6&&box.height>=6&&(!style||(style.display!=='none'&&style.visibility!=='hidden'&&Number(style.opacity||1)>0));
  } catch { return false; }
}

function controls(root:HTMLElement) {
  return Array.from(root.querySelectorAll<HTMLElement>(CONTROL)).filter((element)=>{
    if (!visible(element)) return false;
    let parent=element.parentElement;
    while(parent&&parent!==root){if(parent.matches?.(CONTROL)&&visible(parent))return false;parent=parent.parentElement;}
    return true;
  });
}

/** Whether doc is the Steam window the controller drives. document.hasFocus() alone is not:
 *  on a test console (18/11/2026, GameDeck rc592) no Steam window keeps the browser focus a few
 *  seconds after a mouse click, while the controller still drives Steam. Steam's navigation
 *  tree of that window is then the active one; a side menu open over it always wins. */
export function steamWindowInFront(doc:Document|null|undefined):boolean {
  if(!doc)return false;
  try{
    const main:any=mainWindow();
    const menus=main?.MenuStore??main?.m_MenuStore;
    if(!/^(MainMenu|QuickAccess)/i.test(String(doc.title||''))&&Number(menus?.GetOpenSideMenu?.()||0)!==0)return false;
  }catch{}
  if(typeof doc.hasFocus!=='function')return true;
  try{if(doc.hasFocus())return true;}catch{return false;}
  if(doc.hidden)return false;
  if(mainRunningAppId()!==0)return false;
  let trees:any[]=[];
  try{trees=getGamepadNavigationTrees()||[];}catch{return false;}
  const view=doc.defaultView;
  return !!view&&trees.some((tree:any)=>{try{return (tree?.m_window??tree?.Window)===view&&tree.BIsActiveWithinContext?.()===true;}catch{return false;}});
}

function related(a:Element|null,b:Element|null){return !!a&&!!b&&(a===b||a.contains(b)||b.contains(a));}

function focused(root:HTMLElement) {
  const gamepad=Array.from(root.querySelectorAll<HTMLElement>('.gpfocus')).filter((item)=>item.isConnected);
  if(gamepad.length)return gamepad[gamepad.length-1];
  const doc=root.ownerDocument,active=doc.activeElement as HTMLElement|null;
  // <body> is "nothing focused"; as an ancestor it would wrongly look like
  // focus already sits on any requested target.
  if(!active||active===doc.body||active===doc.documentElement)return null;
  return root.contains(active)?active:null;
}

function findNode(element:HTMLElement) {
  let trees:any[]=[];
  try { trees=getGamepadNavigationTrees()||[]; } catch { return null; }
  const roots=trees.map((tree:any)=>tree?.m_Root||tree?.Root).filter(Boolean),seen=new Set<any>(),stack=[...roots];
  while(stack.length&&seen.size<20000){
    const node=stack.pop();if(!node||seen.has(node))continue;seen.add(node);
    if((node.m_element||node.Element)===element)return node;
    for(const child of node.m_rgChildren||node.Children||[])stack.push(child);
  }
  return null;
}

function focus(element:HTMLElement|null) {
  if(!element)return false;
  for(let target:HTMLElement|null=element,depth=0;target&&depth<8;target=target.parentElement,depth++){
    const node=findNode(target);if(!node)continue;
    try { if(typeof node.BTakeFocus==='function')node.BTakeFocus(3); else if(typeof node.TakeFocus==='function')node.TakeFocus(3); } catch {}
    if(related(focused(element.ownerDocument.body),element))break;
  }
  if(!related(focused(element.ownerDocument.body),element)){try{element.focus({preventScroll:false});}catch{return false;}}
  const accepted=related(focused(element.ownerDocument.body),element)
    ||related(element.ownerDocument.activeElement,element);
  if(accepted)try{element.scrollIntoView({block:'nearest',inline:'nearest'});}catch{}
  return accepted;
}

// Every programmed focus restore belongs to the input that caused it. A
// later button press, a hidden window or an unmounted page cancels it, so a
// player who already moved on is never pulled back to an old card.
let inputGeneration=0;
export function cancelPendingControllerFocus(){inputGeneration+=1;}
export function focusTimeout(callback:()=>void,delay:number) {
  const scheduled=inputGeneration;
  return window.setTimeout(()=>{
    if(scheduled!==inputGeneration)return;
    if(typeof document!=='undefined'&&document.visibilityState==='hidden')return;
    callback();
  },delay);
}

export type ControllerFocusLocator={id:string;classes:string[];text:string};
const TRANSIENT_CLASSES=new Set(['romdeck-action','romdeck-action-disabled','romdeck-active']);

// An Action disabled during an RPC keeps its button (R-01), but a control can still be
// replaced (a list re-rendered, a dialog closed). Keep a stable description of it (never
// a DOM reference) to find its successor.
export function rememberControllerFocus(root:HTMLElement|null):ControllerFocusLocator|null {
  if(!root)return null;
  const target=focused(root);if(!target)return null;
  const control=target.closest<HTMLElement>('.romdeck-action')||target;
  if(!root.contains(control))return null;
  return {id:control.id||'',classes:Array.from(control.classList).filter(name=>name.startsWith('romdeck-')&&!TRANSIENT_CLASSES.has(name)),
    text:(control.textContent||'').trim().slice(0,160)};
}

function locate(root:HTMLElement,locator:ControllerFocusLocator) {
  const candidates=Array.from(root.querySelectorAll<HTMLElement>('.romdeck-action:not(.romdeck-action-disabled)')).filter(visible);
  if(locator.id){const byId=candidates.find(item=>item.id===locator.id);if(byId)return byId;}
  if(!locator.classes.length&&!locator.text)return null;
  const sameClasses=candidates.filter(item=>locator.classes.every(name=>item.classList.contains(name)));
  const exact=sameClasses.filter(item=>(item.textContent||'').trim().slice(0,160)===locator.text);
  if(exact.length===1)return exact[0];
  // A relabelled control ("Préparer" -> "Revérifier") is accepted only when
  // its own romdeck-* class identifies it unambiguously.
  return locator.classes.length&&sameClasses.length===1?sameClasses[0]:null;
}

export function restoreControllerFocus(root:HTMLElement|null,locator:ControllerFocusLocator|null,delays=[0,100,300]) {
  if(!root||!locator)return;
  for(const delay of delays)focusTimeout(()=>{
    if(!root.isConnected)return;
    const current=focused(root);
    if(current&&(visible(current)||(current.isConnected&&current.classList.contains('romdeck-action-disabled'))))return;
    const element=locate(root,locator);if(element)focus(element);
  },delay);
}

/** The element that should hold the focus: the first class of `classes` present under `root`,
 *  in priority order; null when it already has the focus or none is there yet.
 *  Lot 4 (test machine, 19/11/2026): « Préparer l'acquisition autorisée » listed [confirm, first BIOS,
 *  cancel]; at 0 ms only cancel existed and took the focus, and the later tries stopped because
 *  the focus was on *a* listed class. A second A press then cancelled the check. */
export function firstFocusTarget(root:{querySelector:(selector:string)=>any;ownerDocument?:{activeElement?:any}|null}|null,classes:string[]):any {
  if(!root)return null;
  const target=classes.map(name=>root.querySelector(`.${name}`)).find(Boolean)||null;
  if(!target||root.ownerDocument?.activeElement===target)return null;
  return target;
}

export function focusControllerElement(element:HTMLElement|null) {
  return focus(element);
}

/** Steam's own focus on the nearest navigation node of ``element``, once, without the DOM fallback. Inside a button event
 *  the drawn focus (.gpfocus) only follows a frame later: checking it at once, as focus() does, walked up to the parents
 *  and gave the focus back to the control left (test machine, 27/11/2026, Steam game page). */
export function takeNavFocus(element:HTMLElement|null) {
  for(let target:HTMLElement|null=element,depth=0;target&&depth<4;target=target.parentElement,depth++){
    const node=findNode(target);if(!node)continue;
    try { return typeof node.BTakeFocus==='function'?node.BTakeFocus(3)!==false:(node.TakeFocus?.(3),true); } catch { return false; }
  }
  return false;
}

function stop(event:any){try{event.preventDefault?.();event.stopPropagation?.();event.stopImmediatePropagation?.();}catch{}}

function neighbour(items:HTMLElement[],origin:HTMLElement,button:number,requireOverlap=true) {
  const a=origin.getBoundingClientRect(),ax=(a.left+a.right)/2,ay=(a.top+a.bottom)/2;
  const horizontal=button===DIR_LEFT||button===DIR_RIGHT,sign=(button===DIR_RIGHT||button===DIR_DOWN)?1:-1;
  let best:HTMLElement|null=null,bestScore=Infinity;
  for(const item of items){
    if(related(item,origin))continue;
    const r=item.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
    const primary=(horizontal?x-ax:y-ay)*sign;if(primary<=3)continue;
    // test console, 27/11/2026: « Conserver la configuration actuelle », beside « Profil ROMDeck isolé » but drawn 5 px lower,
    // counted as below it, and Down never reached the left column. Mostly level: same row, never above or below.
    if(!horizontal&&Math.min(r.bottom,a.bottom)-Math.max(r.top,a.top)>Math.min(r.height,a.height)/2)continue;
    const overlap=horizontal?Math.min(r.bottom,a.bottom)-Math.max(r.top,a.top):Math.min(r.right,a.right)-Math.max(r.left,a.left);
    if(requireOverlap&&overlap<=0)continue;
    const secondary=horizontal?Math.abs(y-ay):Math.abs(x-ax),score=primary*4+secondary;
    if(score<bestScore){bestScore=score;best=item;}
  }
  return best;
}

function rowDistance(a:HTMLElement,b:HTMLElement) {
  const r=a.getBoundingClientRect(),q=b.getBoundingClientRect();
  return Math.abs((q.top+q.bottom)/2-(r.top+r.bottom)/2);
}

function firstContentControl(root:HTMLElement) {
  return root.querySelector<HTMLElement>('.romdeck-main .romdeck-system-filter button:not(:disabled)')
    ||root.querySelector<HTMLElement>('.romdeck-main .romdeck-game button:not(:disabled)')
    ||root.querySelector<HTMLElement>('.romdeck-main button:not(:disabled),.romdeck-main input');
}

function contentDirection(nav:HTMLElement,root:HTMLElement) {
  const main=root.querySelector<HTMLElement>('.romdeck-main');
  if(!main)return DIR_RIGHT;
  const n=nav.getBoundingClientRect(),m=main.getBoundingClientRect();
  return m.top>=n.bottom-3&&!(m.left>=n.right-3)?DIR_DOWN:DIR_RIGHT;
}

export function useControllerNavigation(ref:RefObject<HTMLElement>) {
  useEffect(()=>{
    const root=ref.current,doc=root?.ownerDocument,win=doc?.defaultView;if(!root||!doc||!win)return;
    let pending=0;
    const cancel=()=>{if(pending)win.cancelAnimationFrame(pending);pending=0;};
    const handler=(event:any)=>{
      const button=Number(event?.detail?.button??-1);if(![DIR_UP,DIR_DOWN,DIR_LEFT,DIR_RIGHT].includes(button))return;
      const eventTarget=event.target as HTMLElement|null;
      // Steam menus, the QAM, dialogs and other plugins share this document.
      // A direction aimed at a real control outside ROMDeck belongs to them.
      const outside=!!eventTarget&&eventTarget.nodeType===1&&!root.contains(eventTarget)
        &&eventTarget!==doc.body&&eventTarget!==doc.documentElement;
      if(outside||doc.visibilityState==='hidden')return;
      const target=eventTarget&&root.contains(eventTarget)?eventTarget:focused(root);
      // Nothing of ROMDeck is focused and its window is inactive: a Steam
      // popup (Guide menu, shortcuts, QAM) owns this input.
      if((!target||!root.contains(target))&&!steamWindowInFront(doc))return;
      const openModal=root.querySelector<HTMLElement>('.romdeck-launch-dialog');
      if(openModal&&(!target||!openModal.contains(target))){
        if(focus(controls(openModal)[0]||null))stop(event);
        else stop(event);
        return;
      }
      if(!target||!root.contains(target)){
        // Audit C-02: recover the focus from « nothing » only when nothing else claims it.
        // Another plugin whose modal just closed, or one still showing a dialog or a
        // focused control, keeps its direction; ROMDeck hidden behind it does too.
        const claimed=Array.from(doc.querySelectorAll<HTMLElement>('.gpfocus')).some(item=>item.isConnected&&!root.contains(item));
        const dialog=Array.from(doc.querySelectorAll<HTMLElement>('[role="dialog"],[aria-modal="true"]')).some(item=>!root.contains(item)&&visible(item));
        if(claimed||dialog||!visible(root))return;
        const entry=root.querySelector<HTMLElement>('.romdeck-nav .romdeck-active')||controls(root)[0]||null;
        if(focus(entry))stop(event);
        return;
      }
      cancel();
      const nav=target.closest<HTMLElement>('.romdeck-nav');
      if(nav){
        // The menu is a column on wide screens and a (wrapping) row below
        // 850px: follow its real geometry, then leave towards the content
        // only in the direction where the content actually lies.
        const entries=controls(nav),origin=entries.find(item=>related(item,target))||target;
        const destination=neighbour(entries,origin,button);
        if(destination){focus(destination);stop(event);return;}
        if(button===contentDirection(nav,root)&&focus(firstContentControl(root))){stop(event);return;}
        stop(event);return;
      }
      // A pre-launch dialog is a controller focus trap. Steam must never send
      // directional focus to controls hidden behind its modal overlay.
      const modal=target.closest<HTMLElement>('.romdeck-launch-dialog');
      if(modal){
        // test console, 22/11/2026: from « Keep the current setup » (right-hand card) nothing below overlapped it, and
        // Down stayed there: « Launch without changes » could not be reached. Nearest control below, then.
        // test console, 27/11/2026: Up from « Retour au jeu » (right of its row) skipped the two buttons just above on the left
        // and went to « Profil ROMDeck isolé », the first one overlapping it. A nearer row wins over an overlapping one.
        const vertical=button===DIR_DOWN||button===DIR_UP;
        const overlapped=neighbour(controls(modal),target,button);
        const nearest=vertical?neighbour(controls(modal),target,button,false):null;
        const destination=overlapped&&nearest&&rowDistance(target,nearest)+8<rowDistance(target,overlapped)?nearest:(overlapped||nearest);
        if(destination)focus(destination);
        stop(event);return;
      }
      // Steam's default navigation may follow DOM order through CSS grids
      // (Down then means "next card" instead of "same column, next row").
      // Own all four directions inside ROMDeck grids so long controller-only
      // lists remain spatially predictable, including off-screen rows.
      // Pagination rows: Up/Down follow the geometry (back to the cards above) instead
      // of Steam's DOM order, which moved Up from "Suivant" to "Précédent".
      const pagination=target.closest<HTMLElement>('.romdeck-pagination');
      if(pagination&&(button===DIR_UP||button===DIR_DOWN)){
        const others=controls(root).filter(item=>!pagination.contains(item)&&!item.closest('.romdeck-nav'));
        const destination=neighbour(others,target,button)||neighbour(others,target,button,false);
        if(destination)focus(destination);
        stop(event);return;
      }
      const grid=target.closest<HTMLElement>('.romdeck-grid');
      if(grid){
        // test console, 22/11/2026: Down from a card with no card under it (short last row) left the grid for the
        // pagination; the nearest card of the next row comes first now.
        const destination=neighbour(controls(grid),target,button)
          ||(button===DIR_DOWN?neighbour(controls(grid),target,button,false):null);
        if(destination)focus(destination);
        else if(button===DIR_LEFT){
          // Left from the first column reaches the menu only when the menu is on the left; above the
          // content (narrow screens) Left stays on the card instead of jumping up (test console, 22/11/2026).
          const nav=root.querySelector<HTMLElement>('.romdeck-nav');
          if(nav&&contentDirection(nav,root)===DIR_RIGHT)focus(root.querySelector<HTMLElement>('.romdeck-nav .romdeck-active'));
        }
        else{
          // Leaving the grid (pagination below, filters above): aligned control first,
          // otherwise the nearest one in that direction. Before, Down on the last row
          // was swallowed and "Suivant" could not be reached with a controller.
          const outside=controls(root).filter(item=>!grid.contains(item)&&!item.closest('.romdeck-nav'));
          const exit=neighbour(outside,target,button)||neighbour(outside,target,button,false);
          if(exit)focus(exit);
        }
        stop(event);return;
      }
      const before=focused(root)||target;
      pending=win.requestAnimationFrame(()=>{pending=win.requestAnimationFrame(()=>{
        pending=0;if(!root.isConnected)return;
        const now=focused(root);if(now&&!related(now,before)&&visible(now))return;
        const destination=neighbour(controls(root),before,button);
        if(destination&&focus(destination))stop(event);
      });});
    };
    const onInput=()=>cancelPendingControllerFocus();
    const onKey=(event:KeyboardEvent)=>{if(!event.repeat||event.key.startsWith('Arrow'))cancelPendingControllerFocus();};
    // Registered before the navigation handler: the press that triggers an
    // action cancels older restores, then the action schedules its own.
    doc.addEventListener('vgp_onbuttondown',onInput,true);
    doc.addEventListener('keydown',onKey,true);
    doc.addEventListener('vgp_onbuttondown',handler,true);
    return()=>{cancel();cancelPendingControllerFocus();
      doc.removeEventListener('vgp_onbuttondown',onInput,true);doc.removeEventListener('keydown',onKey,true);
      doc.removeEventListener('vgp_onbuttondown',handler,true);};
  },[ref]);
}

export const BUTTON_Y=4, BUTTON_LB=5, BUTTON_RB=6, BUTTON_LT=7, BUTTON_RT=8;
// First focus inside a dialog or card: never a greyed-out button (21/11/2026, players
// dialog: focus on the disabled « − » of a one-player game).
export const ACTIONABLE='button:not(:disabled):not([aria-disabled="true"]),[role="button"]:not([aria-disabled="true"])';

/** Press a ROMDeck control from a shortcut: the Decky button, or the button inside it. */
export function pressControl(element:HTMLElement|null|undefined):boolean {
  if(!element||element.getAttribute('aria-disabled')==='true')return false;
  const button=(element.tagName==='BUTTON'?element:element.querySelector<HTMLElement>('button'))||element;
  if(button.getAttribute('aria-disabled')==='true'||(button as HTMLButtonElement).disabled)return false;
  button.click();return true;
}

/** Audit R-10/U-02/U-03 shortcuts: Y, LB/RB and LT/RT while ROMDeck holds the controller focus.
 *  The handler returns true when it used the press; other presses (and every press aimed at
 *  another plugin, a Steam menu or a ROMDeck dialog) keep their usual meaning. */
export function useControllerShortcuts(ref:RefObject<HTMLElement|null>,handler:{current:(button:number,target:HTMLElement)=>boolean}){
  useEffect(()=>{
    const root=ref.current,doc=root?.ownerDocument;if(!root||!doc)return;
    const listener=(event:any)=>{
      const button=Number(event?.detail?.button??-1);
      if(![BUTTON_Y,BUTTON_LB,BUTTON_RB,BUTTON_LT,BUTTON_RT].includes(button)||event.repeat)return;
      if(doc.visibilityState==='hidden')return;
      const eventTarget=event.target as HTMLElement|null;
      const target=eventTarget&&root.contains(eventTarget)?eventTarget:focused(root);
      if(!target||!root.contains(target))return;
      if(target.closest('.romdeck-launch-dialog')||root.querySelector('.romdeck-launch-dialog'))return;
      let used=false;
      try{used=handler.current(button,target);}catch{used=false;}
      if(used){event.preventDefault?.();event.stopPropagation?.();event.stopImmediatePropagation?.();}
    };
    doc.addEventListener('vgp_onbuttondown',listener,true);
    return()=>doc.removeEventListener('vgp_onbuttondown',listener,true);
  },[ref]);
}
