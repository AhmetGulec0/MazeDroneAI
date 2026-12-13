"""One fixed loopback socket over stdio; no commands, routes or external targets."""
import socket,sys,threading

def main():
    connection=socket.create_connection(('127.0.0.1',8765),timeout=5)
    connection.settimeout(None)
    def incoming():
        try:
            while chunk:=sys.stdin.buffer.read1(65536):connection.sendall(chunk)
        except (OSError,ValueError):pass
        finally:
            try:connection.shutdown(socket.SHUT_RDWR)
            except OSError:pass
    threading.Thread(target=incoming,daemon=True).start()
    try:
        while chunk:=connection.recv(65536):
            sys.stdout.buffer.write(chunk);sys.stdout.buffer.flush()
    except (OSError,BrokenPipeError):pass
    finally:connection.close()

if __name__=='__main__':main()
