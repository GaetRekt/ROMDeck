"""Type a text on the phone instead of the controller (23/11/2026: « QR code pour taper depuis le tel »).

ROMDeck shows a QR code; the phone opens a one-field page served by the console itself, on its local-network address
only, behind a random token, for a few minutes, once. Nothing leaves the local network, nothing is stored on disk: the
text is handed to the page once (`status`) and then forgotten. Same idea as GameDeck's phone pairing."""
from __future__ import annotations

import hmac
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

PURPOSES = {'nickname': ('Pseudo en réseau', 'Le nom que les autres joueurs voient dans les salons', 24),
            # Debrid keys (PC request of 19/12/2026): a password field, and the value never goes back through status():
            # the service takes it with take_secret() and keeps it on the console only.
            'debrid-realdebrid': ('Clé Real-Debrid', 'Copiez la clé d’API de votre compte (real-debrid.com/apitoken)', 256),
            'debrid-torbox': ('Clé TorBox', 'Copiez la clé d’API de votre compte (Paramètres de torbox.app)', 256)}
SECRET_PURPOSES = frozenset({'debrid-realdebrid', 'debrid-torbox'})
LIFETIME = 300


def _escape(text: str) -> str:
    # Decky's Python has no « html » module (test_gamelist_import)
    return (str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;').replace("'", '&#x27;'))
MAX_BODY = 4096

PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ROMDeck</title>
<style>body{{font-family:system-ui,sans-serif;background:#14161b;color:#eee;margin:0;padding:24px}}
h1{{font-size:20px}}p{{color:#aab}}input,button{{font-size:20px;width:100%;box-sizing:border-box;padding:14px;
border-radius:10px;border:0;margin-top:12px}}input{{background:#262a33;color:#fff}}button{{background:#1a9fff;color:#fff}}</style>
</head><body><h1>ROMDeck · {label}</h1><p>{hint}</p>{body}</body></html>"""


class PhoneEntry:
    def __init__(self, clock=time.time):
        self._lock = threading.Lock()
        self._session = None
        self._server = None
        self._clock = clock

    def start(self, purpose: str, host: str) -> dict:
        if purpose not in PURPOSES:
            raise ValueError('Saisie inconnue')
        if not host:
            raise ValueError('Pas d’adresse sur le réseau local : le téléphone ne peut pas joindre cette console')
        self.stop()
        label, hint, limit = PURPOSES[purpose]
        session = {'id': secrets.token_hex(8), 'token': secrets.token_urlsafe(18), 'purpose': purpose,
                   'label': label, 'hint': hint, 'limit': limit, 'status': 'waiting', 'value': None,
                   'expires': self._clock() + LIFETIME}
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # nothing about the phone is logged
                pass

            def _allowed(self):
                path = self.path.split('?', 1)[0].strip('/')
                with owner._lock:
                    current = owner._session
                    return (current is session and session['status'] == 'waiting' and owner._clock() < session['expires']
                            and hmac.compare_digest(path, session['token']))

            def _page(self, status: int, body: str):
                data = PAGE.format(label=_escape(session['label']), hint=_escape(session['hint']), body=body).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if not self._allowed():
                    return self._page(404, '<p>Lien expiré ou déjà utilisé : affiche un nouveau QR code sur la console.</p>')
                form = (f'<form method="post"><input name="value" maxlength="{session["limit"]}" autofocus '
                        'autocomplete="off"><button type="submit">Envoyer à la console</button></form>')
                if session['purpose'] in SECRET_PURPOSES:
                    form = form.replace(' autofocus', ' type="password" autofocus', 1)
                self._page(200, form)

            def do_POST(self):
                if not self._allowed():
                    return self._page(404, '<p>Lien expiré ou déjà utilisé.</p>')
                try:
                    length = int(self.headers.get('Content-Length') or 0)
                except ValueError:
                    length = 0
                if not 0 < length <= MAX_BODY:
                    return self._page(400, '<p>Texte trop long.</p>')
                fields = parse_qs(self.rfile.read(length).decode('utf-8', 'replace'))
                value = ' '.join(str((fields.get('value') or [''])[0]).split())[:session['limit']]
                if not value or any(ord(char) < 32 for char in value):
                    return self._page(400, '<p>Texte vide ou illisible : recommence.</p>')
                with owner._lock:
                    session['value'] = value
                    session['status'] = 'done'
                self._page(200, '<p>Envoyé. Cette page peut être fermée.</p>')

        server = ThreadingHTTPServer((host, 0), Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, name='romdeck-phone-entry', daemon=True).start()
        port = server.server_address[1]
        with self._lock:
            self._session, self._server = session, server
        threading.Thread(target=self._expire, args=(session,), name='romdeck-phone-expiry', daemon=True).start()
        return {'id': session['id'], 'url': f'http://{host}:{port}/{session["token"]}', 'label': label,
                'expiresIn': LIFETIME}

    def _expire(self, session):
        while True:
            with self._lock:
                if self._session is not session or session['status'] != 'waiting':
                    break
                left = session['expires'] - self._clock()
                if left <= 0:
                    session['status'] = 'expired'
                    break
            time.sleep(min(1.0, max(0.05, left)))
        # the page is closed once its text came (or never will): nothing stays open on the network
        time.sleep(2)
        with self._lock:
            if self._session is session: self._close_server()

    def _close_server(self):
        server, self._server = self._server, None
        if server is not None:
            threading.Thread(target=lambda: (server.shutdown(), server.server_close()), daemon=True).start()

    def status(self, sid: str) -> dict:
        with self._lock:
            session = self._session
            if not session or session['id'] != str(sid or ''):
                return {'status': 'none'}
            if session['status'] == 'waiting' and self._clock() >= session['expires']:
                session['status'] = 'expired'
            result = {'status': session['status']}
            if session['purpose'] in SECRET_PURPOSES:
                return result   # a key is never handed to the screens
            if session['status'] == 'done' and session['value'] is not None:
                result['value'] = session['value']
                session['value'] = None   # handed once
            return result

    def take_secret(self, sid: str):
        """(purpose, value) of a finished secret entry, once; None otherwise."""
        with self._lock:
            session = self._session
            if (not session or session['id'] != str(sid or '') or session['purpose'] not in SECRET_PURPOSES
                    or session['status'] != 'done' or session['value'] is None):
                return None
            value, session['value'] = session['value'], None
            return session['purpose'], value

    def stop(self, sid: str = '') -> dict:
        with self._lock:
            session = self._session
            if sid and (not session or session['id'] != sid):
                return {'stopped': False}
            if session and session['status'] == 'waiting':
                session['status'] = 'cancelled'
            self._session = None
            self._close_server()
        return {'stopped': True}

    def close(self) -> None:
        """Plugin unload (22/12/2026): the listening socket is closed at once, without waiting for serve_forever."""
        locked = self._lock.acquire(timeout=0.2)
        try:
            server, self._server, self._session = self._server, None, None
        finally:
            if locked:
                self._lock.release()
        if server is not None:
            # serve_forever leaves at its next poll; nothing waits for it (daemon thread)
            server._BaseServer__shutdown_request = True
            try:
                server.server_close()
            except OSError:
                pass
