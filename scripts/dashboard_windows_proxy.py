"""Project-owned Windows localhost TCP bridge to the fixed WSL dashboard socket.

HTTP headers, SSE, downloads and request bodies pass byte-for-byte. No LAN bind,
OS forwarding configuration, dependencies or flight-process termination.
"""
import argparse,json,os,socket,socketserver,subprocess,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        process=None
        try:
            process=subprocess.Popen(['wsl.exe','-d','Ubuntu-24.04','-u','mazedrone','--','python3',
                '/mnt/c/ProjeX/MazeDroneAI/scripts/dashboard_wsl_socket.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,bufsize=0,creationflags=subprocess.CREATE_NO_WINDOW)
            def incoming():
                try:
                    while chunk:=self.request.recv(65536):
                        pending=memoryview(chunk)
                        while pending:
                            sent=process.stdin.write(pending)
                            if not sent:raise OSError('WSL input pipe closed')
                            pending=pending[sent:]
                except (OSError,ValueError):pass
                finally:
                    try:process.stdin.close()
                    except OSError:pass
            threading.Thread(target=incoming,daemon=True).start()
            while chunk:=os.read(process.stdout.fileno(),65536):self.request.sendall(chunk)
        except (OSError,ValueError):pass
        finally:
            try:self.request.shutdown(socket.SHUT_RDWR)
            except OSError:pass
            if process:
                try:process.stdin.close()
                except (OSError,ValueError):pass
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.terminate()

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--instance',required=True);args=parser.parse_args()
    with Server(('127.0.0.1',8765),Handler) as server:
        state=dict(pid=os.getpid(),instance=args.instance,script=str(Path(__file__).resolve()),port=8765,
            started_at=time.time(),source='PROJECT_WINDOWS_LOOPBACK_TO_FIXED_WSL_LOOPBACK_OVER_STDIO')
        (ROOT/'logs/dashboard-proxy.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
        print('MazeDrone AI Windows loopback bridge ready on 127.0.0.1:8765',flush=True)
        server.serve_forever()

if __name__=='__main__':main()
