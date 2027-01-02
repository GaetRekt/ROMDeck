import { FaBook, FaCog, FaCompass, FaDownload, FaGamepad, FaHome } from 'react-icons/fa';
import type { Tab } from './pageParts';
import { t } from './i18n';

const ICONS: Record<Tab, typeof FaHome> = { 'Accueil': FaHome, 'Bibliothèque': FaBook, 'Découvrir': FaCompass, 'Téléchargements': FaDownload, 'Systèmes': FaGamepad, 'Paramètres': FaCog };

/** A line of the column: its icon and its name, in the button's own colour; the bar of the open one (a real element: a theme may use the button's ::before). */
export function NavWords({ tab }: { tab: Tab }) {
  const Icon = ICONS[tab];
  return <><span className="romdeck-nav-bar" aria-hidden="true"/><span className="romdeck-nav-line"><Icon aria-hidden="true"/><span>{t(tab)}</span></span></>;
}
