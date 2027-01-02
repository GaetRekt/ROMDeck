import { Children, isValidElement, useState, type ReactElement, type ReactNode } from 'react';
import { DetailGroup } from './pageParts';

/** The sections left open, kept while the plugin is loaded: coming back to Settings finds them as they were. */
let opened: string[] = [];

/** Settings, one line per section (30/12/2026): the column on the left is the only list of places, and the ten jump pills
 *  that repeated it are gone. Each `<h3 id>` starts a section, folded until A; what comes before the first one stays. */
export function SettingsSections({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(opened);
  const toggle = (id: string) => setOpen((now) => (opened = now.includes(id) ? now.filter((item) => item !== id) : [...now, id]));
  const before: ReactNode[] = [], sections: { id: string; title: string; body: ReactNode[] }[] = [];
  Children.toArray(children).forEach((child) => {
    const heading = isValidElement(child) && child.type === 'h3' ? (child as ReactElement<{ id?: string; children: ReactNode }>).props : null;
    if (heading?.id) sections.push({ id: heading.id, title: Children.toArray(heading.children).join(''), body: [] });
    else if (sections.length) sections[sections.length - 1].body.push(child);
    else before.push(child);
  });
  return <>{before}{sections.map(({ id, title, body }) => <div id={id} key={id}>
    <DetailGroup id={id.replace(/[^\w-]+/g, '-')} title={title} open={open.includes(id)} onToggle={() => toggle(id)}>{body}</DetailGroup>
  </div>)}</>;
}
