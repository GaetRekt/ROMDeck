import { Component, ReactNode } from 'react';
import { t } from './i18n';
import { missingDeckyExports } from './deckyExports';

// A rendering error in ROMDeck must not leave Steam with an empty page or break the Quick
// Access menu that every plugin shares (audit C-01, 17/11/2026).
export class RomdeckErrorBoundary extends Component<{ children: ReactNode; compact?: boolean }, { error: string }> {
  state = { error: '' };

  static getDerivedStateFromError(error: unknown) {
    return { error: String((error as Error)?.message || error || 'Erreur').slice(0, 300) };
  }

  componentDidCatch(error: unknown) {
    console.error('[ROMDeck] rendering error', error);
  }

  render() {
    if (!this.state.error) return this.props.children;
    // Audit: 13 px at least in the Quick Access menu, 15 px on the full-screen page.
    const fontSize = this.props.compact ? 13 : 15;
    return <div className="romdeck-error-boundary" style={{ padding: this.props.compact ? 10 : 24 }}>
      <div>{t('ROMDeck a rencontré une erreur d’affichage.')}</div>
      <div style={{ opacity: .7, fontSize, margin: '6px 0' }}>{this.state.error}</div>
      {missingDeckyExports().length > 0 && <div style={{ fontSize, margin: '6px 0' }}>
        {t('Composants Steam introuvables après une mise à jour de Steam : {names}. Une version de ROMDeck adaptée est nécessaire.', { names: missingDeckyExports().join(', ') })}
      </div>}
      <button className="DialogButton" onClick={() => this.setState({ error: '' })}>{t('Réessayer')}</button>
    </div>;
  }
}
