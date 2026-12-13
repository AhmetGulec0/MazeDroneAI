"""WSL loopback -> Windows interop stdio -> Windows loopback Ollama.

Explicit bridge for NAT mode; never opens Ollama to LAN or changes WSL settings.
"""
import json
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer

WINDOWS_PYTHON = '/mnt/c/ProjeX/MazeDroneAI/.venv/Scripts/python.exe'
WINDOWS_HELPER = 'C:/ProjeX/MazeDroneAI/scripts/ollama_windows_request.py'

class Handler(BaseHTTPRequestHandler):
    def handle_api(self):
        try:
            if self.path not in ('/api/version', '/api/tags', '/api/ps', '/api/generate'):
                self.send_error(404)
                return
            count = int(self.headers.get('Content-Length', '0'))
            if not 0 <= count <= 65536:
                self.send_error(413)
                return
            payload = json.loads(self.rfile.read(count)) if count else None
            request = json.dumps({'path': self.path, 'payload': payload})
            result = subprocess.run([WINDOWS_PYTHON, WINDOWS_HELPER], input=request,
                                    text=True, capture_output=True, timeout=130, check=True)
            body = json.dumps(json.loads(result.stdout)).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as exc:
            self.send_error(502, str(exc))
    do_GET = handle_api
    do_POST = handle_api

if __name__ == '__main__':
    print('WSL loopback stdio bridge listening on 127.0.0.1:11435', flush=True)
    HTTPServer(('127.0.0.1', 11435), Handler).serve_forever()
