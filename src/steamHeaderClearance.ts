/**
 * Keep ROMDeck below Steam's native universal header.  Steam renders that
 * header above plugin routes, so ordinary page padding is not enough at 800p.
 * We observe the stable semantic class and only write ROMDeck's own CSS token.
 */
export function bindSteamHeaderClearance(root:HTMLElement|null) {
  const doc=root?.ownerDocument;
  const win=doc?.defaultView;
  if(!root||!doc||!win)return ()=>{};

  const property='--rd-steam-header-height';
  const previous=root.style.getPropertyValue(property);
  let header:Element|null=null;
  const update=()=>{
    const next=doc.querySelector('.FlexGrowUniversalSearch');
    if(next!==header){
      if(header)observer?.unobserve(header);
      header=next;
      if(header)observer?.observe(header);
    }
    const measured=header?.getBoundingClientRect().height||40;
    root.style.setProperty(property,`${Math.max(40,Math.ceil(measured))}px`);
  };
  const observer=typeof win.ResizeObserver==='function'?new win.ResizeObserver(update):null;

  update();
  win.addEventListener('resize',update);
  return()=>{
    observer?.disconnect();
    win.removeEventListener('resize',update);
    if(previous)root.style.setProperty(property,previous);
    else root.style.removeProperty(property);
  };
}
