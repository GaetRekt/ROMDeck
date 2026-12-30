import { ButtonItem } from '@decky/ui';
import { RefObject, useEffect } from 'react';
import { t } from './i18n';

/** Decky button used by every ROMDeck screen (moved out of page.tsx, audit R-17). */
/** `selected`: the choice in use (console charter, review of 19/12/2026): marked by `romdeck-active` (accent bar, tint, bold),
 *  never by a « ✓ » in the text.
 *  `okLabel` (design review, 20/12/2026): the words Steam's legend gives the A button on this element (« Jouer »,
 *  « Installer », « Ouvrir la fiche »…); `''` where A does nothing (a disabled button). Without it, « Valider ».
 *  Steam's legend reads the description from the focused element up through its parents, so it is set on the field. */
export function Action({ children, onClick, disabled=false, className='', id, ariaLabel, selected=false, okLabel }: { children: React.ReactNode; onClick:()=>void; disabled?:boolean; className?:string; id?:string; ariaLabel?:string; selected?:boolean; okLabel?:string }) {
  const DeckyButton=ButtonItem as any;
  const classes=`romdeck-action ${disabled?'romdeck-action-disabled ':''}${className}${selected&&!/\bromdeck-active\b/.test(className)?' romdeck-active':''}`;
  return <DeckyButton id={id} className={classes.trim()} layout="below" onOKActionDescription={okDescription(disabled,okLabel)}
    onClick={disabled?undefined:onClick} aria-label={ariaLabel} aria-disabled={disabled?'true':undefined} aria-pressed={selected?'true':undefined}>{children}</DeckyButton>;
}

/** What A says on a button: nothing when it does nothing, its own words, else « Valider ». */
export function okDescription(disabled:boolean,okLabel?:string):string {
  return disabled?'':okLabel??t('Valider');
}

/** The Quick Access panel's buttons (Decky's ButtonItem) with the same legend rule as Action. */
export function PanelButton({ okLabel, children, ...props }: { okLabel?:string; children?:React.ReactNode; disabled?:boolean; layout?:'below'|'inline'; description?:React.ReactNode; onClick?:(event:any)=>void; className?:string }) {
  const DeckyButton=ButtonItem as any;
  return <DeckyButton {...props} onOKActionDescription={okDescription(!!props.disabled,okLabel)}>{children}</DeckyButton>;
}

/** test console, 23/11/2026: the sticky red banner covered the top of the list and its « Fermer » never had the focus.
 *  It now goes away by itself once the player moves on (a focus change 4 s after it appeared, outside the banner), and
 *  after 20 s anyway; the focus is left where the player is. */
export function useErrorBannerDismiss(error:string,setError:(value:string)=>void,layoutRef:RefObject<HTMLElement|null>) {
  useEffect(()=>{
    if(!error)return;
    const doc=layoutRef.current?.ownerDocument||document;const shown=Date.now();
    const onFocus=(event:FocusEvent)=>{
      const target=event.target as HTMLElement|null;
      if(Date.now()-shown>=4000&&!target?.closest?.('.romdeck-error'))setError('');
    };
    doc.addEventListener('focusin',onFocus);
    const timer=window.setTimeout(()=>setError(''),20000);
    return ()=>{doc.removeEventListener('focusin',onFocus);window.clearTimeout(timer);};
  },[error]);
}

/** Design review (20/12/2026): in this panel too the focused line is a mint fill with ink text, in normal case, with an
 *  inner ring (a theme that clips the field cannot cut it); never Steam's white. Scoped to this panel. */
export const QAM_FOCUS_CSS = `.romdeck-qam .gpfocus,.romdeck-qam button:focus-visible{background:var(--cx-accent,#74efd1)!important;color:var(--cx-on-accent,#032019)!important;box-shadow:inset 0 0 0 2px var(--cx-on-accent,#032019)!important;text-transform:none!important;outline:none!important}
.romdeck-qam .gpfocus *{color:var(--cx-on-accent,#032019)!important}`;
