"""Local read-only web server. Only explicitly listed resources are exposed."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv('BID_DATA_DIR') or ROOT.parent / 'data')
ROUTES = {
    '/': (ROOT / 'static/index.html', 'text/html'),
    '/app.js': (ROOT / 'static/app.js', 'text/javascript'),
    '/styles.css': (ROOT / 'static/styles.css', 'text/css'),
    '/api/v1/opportunities': (DATA / 'opportunities.json', 'application/json'),
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = ROUTES.get(urlsplit(self.path).path)
        if not route:
            return self.send_error(404)
        try:
            body = route[0].read_bytes()
        except OSError:
            return self.send_error(503, 'Resource unavailable')
        self.send_response(200)
        self.send_header('Content-Type', route[1] + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8080'))
    print(f'Open http://localhost:{port}', flush=True)
    ThreadingHTTPServer((os.getenv('BIND', '127.0.0.1'), port), Handler).serve_forever()
