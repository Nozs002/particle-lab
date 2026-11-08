"""Local, same-origin static web + Otsu JSON API. Run: python server.py."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from src.otsu_service import analyze_otsu, analyze_image, MAX_FILE_BYTES, METHODS, preview_image

WEB_ROOT = Path(__file__).resolve().parent / 'web'
MAX_BODY_BYTES = 4 * ((MAX_FILE_BYTES + 2) // 3) + 4096


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def setup(self):
        super().setup()
        self.connection.settimeout(30)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/api/health':
            return self.send_json(200, {'status': 'ok', 'methods': list(METHODS)})
        if self.path.startswith('/api/'):
            return self.send_json(404, {'error': 'API không tồn tại.'})
        return super().do_GET()

    def do_POST(self):
        # Close after each POST so rejected/unread bodies cannot become requests.
        self.close_connection = True
        if self.path not in ('/api/otsu', '/api/analyze', '/api/preview'):
            return self.send_json(404, {'error': 'API không tồn tại.'})
        if self.headers.get('Transfer-Encoding'):
            return self.send_json(400, {'error': 'Không hỗ trợ Transfer-Encoding.'})
        if self.headers.get_content_type() != 'application/json':
            return self.send_json(415, {'error': 'Content-Type phải là application/json.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.send_json(400, {'error': 'Content-Length không hợp lệ.'})
        if length <= 0:
            return self.send_json(400, {'error': 'Nội dung yêu cầu rỗng.'})
        if length > MAX_BODY_BYTES:
            return self.send_json(413, {'error': 'Yêu cầu vượt giới hạn dung lượng.'})
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError('Nội dung yêu cầu không đầy đủ.')
            payload = json.loads(body)
            result = {'/api/otsu': analyze_otsu, '/api/analyze': analyze_image, '/api/preview': preview_image}[self.path](payload)
        except (ValueError, UnicodeDecodeError, RecursionError) as error:
            return self.send_json(400, {'error': str(error)})
        except TimeoutError:
            return self.send_json(408, {'error': 'Hết thời gian tải yêu cầu.'})
        return self.send_json(200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8080)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'Particle Lab: http://127.0.0.1:{args.port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
