"""Connections that do not stall on an address that never answers.

``socket.create_connection`` tries each address of a host in turn and gives each one
the whole timeout. test machine, 16/11/2026: a download host publishes an IPv6 address that
never answers (SYN-SENT) while its IPv4 works, and every acquisition waited the full
30 s before the first byte. Here, when a host has several addresses, each attempt
except the last gets a short connect delay and the families alternate (RFC 8305
order), so the working family is reached in a few seconds. Once connected, the
socket gets the caller's timeout back for reads.
"""
from __future__ import annotations
import functools
import http.client
import os
import socket
import ssl
import threading
from urllib.request import HTTPHandler, HTTPSHandler, build_opener

ATTEMPT_DELAY = 3.0
# Audit B-08: getaddrinfo has no time limit of its own. A resolver that never answers held
# a network worker as long as the system insisted (resolv.conf: tries x servers x timeout).
RESOLVE_TIMEOUT = 10.0

# The OpenSSL bundled with Decky Loader looks for certificates in /usr/lib/ssl, which
# exists on Ubuntu but not on CachyOS, SteamOS or other Arch-based systems: there every
# HTTPS request failed with CERTIFICATE_VERIFY_FAILED (test console, 18/11/2026). When the
# default location is missing, the system's own bundle is used instead.
CA_BUNDLES = ('/etc/ssl/certs/ca-certificates.crt', '/etc/ssl/cert.pem',
              '/etc/pki/tls/certs/ca-bundle.crt', '/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem',
              '/etc/ssl/ca-bundle.pem')


def ca_bundle() -> str:
    """The certificate file to give TLS, or '' when OpenSSL's default already works."""
    if os.environ.get('SSL_CERT_FILE') or os.environ.get('SSL_CERT_DIR'): return ''
    try:
        found=ssl.get_default_verify_paths()
        # Both are None when the configured file or folder does not exist.
        if found.cafile or found.capath: return ''
    except Exception:
        pass
    for bundle in CA_BUNDLES:
        if os.path.isfile(bundle): return bundle
    return ''


@functools.lru_cache(maxsize=1)
def tls_context() -> ssl.SSLContext:
    """Certificate-verifying context shared by every HTTPS connection of ROMDeck."""
    return ssl.create_default_context(cafile=ca_bundle() or None)


def _interleaved(infos: list) -> list:
    """Alternate address families, starting with the resolver's first choice."""
    if not infos: return []
    first=infos[0][0]
    primary=[item for item in infos if item[0]==first]
    other=[item for item in infos if item[0]!=first]
    ordered=[]
    for index in range(max(len(primary),len(other))):
        if index<len(primary): ordered.append(primary[index])
        if index<len(other): ordered.append(other[index])
    return ordered


def resolve(host, port, timeout=None):
    """``getaddrinfo`` bounded by ``timeout`` (else RESOLVE_TIMEOUT), on a daemon thread.

    A lookup still running when the time is up is abandoned: the thread ends with the
    resolver, and nothing waits for it (a daemon thread never delays the backend's exit)."""
    limit=RESOLVE_TIMEOUT if timeout is None else max(0.1,min(float(timeout),RESOLVE_TIMEOUT))
    box={}
    done=threading.Event()
    def lookup():
        try: box['infos']=socket.getaddrinfo(host,port,0,socket.SOCK_STREAM)
        except BaseException as error: box['error']=error
        finally: done.set()
    threading.Thread(target=lookup,name='romdeck-resolve',daemon=True).start()
    if not done.wait(limit): raise TimeoutError(f'Name lookup timed out: {host}')
    if 'error' in box: raise box['error']
    return box['infos']


def create_connection(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None,
                      *, all_errors=False, attempt_delay=ATTEMPT_DELAY):
    host,port=address
    full=None if timeout is socket._GLOBAL_DEFAULT_TIMEOUT else timeout
    infos=_interleaved(resolve(host,port,full))
    if not infos: raise OSError(f'No address for {host}')
    errors=[]
    for index,(family,kind,proto,_,sockaddr) in enumerate(infos):
        last=index==len(infos)-1
        attempt=full if last else (min(full,attempt_delay) if full is not None else attempt_delay)
        sock=None
        try:
            sock=socket.socket(family,kind,proto)
            sock.settimeout(attempt)
            if source_address: sock.bind(source_address)
            sock.connect(sockaddr)
            if timeout is socket._GLOBAL_DEFAULT_TIMEOUT: sock.settimeout(socket.getdefaulttimeout())
            else: sock.settimeout(timeout)
            return sock
        except OSError as error:
            errors.append(error)
            if sock is not None: sock.close()
    if all_errors: raise ExceptionGroup('create_connection failed',errors)
    raise errors[-1]


class _FastHTTPConnection(http.client.HTTPConnection):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._create_connection=create_connection


class _FastHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._create_connection=create_connection


class FastHTTPHandler(HTTPHandler):
    def http_open(self,req):
        return self.do_open(_FastHTTPConnection,req)


class FastHTTPSHandler(HTTPSHandler):
    def https_open(self,req):
        return self.do_open(_FastHTTPSConnection,req,context=self._context)


def opener(*handlers):
    """``build_opener`` whose HTTP(S) connections use the fast fallback above."""
    return build_opener(FastHTTPHandler(),FastHTTPSHandler(context=tls_context()),*handlers)
