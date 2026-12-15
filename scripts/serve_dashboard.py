"""Serve the production build and API together on loopback; no Vite dependency.

This is a single-user deployment, not a multi-tenant subscription service.
"""
import gzip
import os
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote,urlsplit
from api_server import RrgApiHandler,ROOT

DIST=ROOT/'dist'


def public_file(path,root=DIST):
    """Only compiled public assets; never expose source, caches or dotfiles."""
    name=unquote(urlsplit(path).path)
    if '\\' in name or any(p.startswith('.') for p in Path(name).parts if p not in ('/','')):return None
    candidate=(root/name.lstrip('/')).resolve()
    if not candidate.is_relative_to(root.resolve()):return None
    if name=='/':candidate=root/'index.html'
    return candidate if candidate.is_file() else None


class DashboardHandler(RrgApiHandler):
    def do_GET(self):
        if not self._allowed_origin(self.headers.get('Origin','')):
            self._send_json(403,{'ok':False,'error':'This origin is not allowed'});return
        if urlsplit(self.path).path.startswith('/api/'):
            return super().do_GET()
        path=public_file(self.path)
        if path is None:
            self._send_json(404,{'ok':False,'error':'Not found'});return
        import mimetypes
        raw=path.read_bytes()
        compressed='gzip' in self.headers.get('Accept-Encoding','') and len(raw)>1024
        if compressed:raw=gzip.compress(raw,compresslevel=1)
        self.send_response(200)
        self.send_header('Content-Type',mimetypes.guess_type(path)[0] or 'application/octet-stream')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-cache' if path.name=='index.html' else 'public, max-age=31536000, immutable')
        self.send_header('Vary','Accept-Encoding')
        if compressed:self.send_header('Content-Encoding','gzip')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
        self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass


if __name__=='__main__':
    if not (DIST/'index.html').exists():raise SystemExit('Run npm run build first')
    port=int(os.environ.get('RRG_APP_PORT','8802'))
    server=ThreadingHTTPServer(('127.0.0.1',port),DashboardHandler)
    print(f'Production dashboard: http://127.0.0.1:{port}',flush=True)
    server.serve_forever()
