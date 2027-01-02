import { ButtonItem } from '@decky/ui';
import { RefObject, useEffect } from 'react';
import { FaCheckCircle } from 'react-icons/fa';
import { t } from './i18n';

/** Decky button used by every ROMDeck screen (moved out of page.tsx, audit R-17). */
/** `selected`: the choice in use (console charter, review of 19/12/2026): marked by `romdeck-active` (accent bar, tint, bold),
 *  never by a « ✓ » in the text.
 *  `okLabel` (design review, 20/12/2026): the words Steam's legend gives the A button on this element (« Jouer »,
 *  « Installer », « Ouvrir la fiche »…); `''` where A does nothing (a disabled button). Without it, « Valider ».
 *  Steam's legend reads the description from the focused element up through its parents, so it is set on the field. */
export function Action({ children, onClick, disabled=false, className='', id, ariaLabel, selected=false, okLabel }: { children: React.ReactNode; onClick:()=>void; disabled?:boolean; className?:string; id?:string; ariaLabel?:string; selected?:boolean; okLabel?:string }) {
  const DeckyButton=ButtonItem as any;
  // Without the console's theme nothing of ours colours the choice in use: a check says it (30/12/2026; plainCss.ts shows it).
  const check=(selected||/\bromdeck-(?:active|mode-selected|controller-type-selected)\b/.test(className));
  const classes=`romdeck-action ${disabled?'romdeck-action-disabled ':''}${className}${selected&&!/\bromdeck-active\b/.test(className)?' romdeck-active':''}`;
  return <DeckyButton id={id} className={classes.trim()} layout="below" onOKActionDescription={okDescription(disabled,okLabel)}
    onClick={disabled?undefined:onClick} aria-label={ariaLabel} aria-disabled={disabled?'true':undefined} aria-pressed={selected?'true':undefined}>{check?<><FaCheckCircle className="romdeck-check" aria-hidden="true"/> {children}</>:children}</DeckyButton>;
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
