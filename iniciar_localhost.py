import functools
import http.server
import socket
import threading
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
HOST = "127.0.0.1"
PORTA_INICIAL = 8000


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Mantém o terminal limpo durante a apresentação
        pass


def encontrar_porta_livre(inicio: int = PORTA_INICIAL) -> int:
    for porta in range(inicio, inicio + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex((HOST, porta)) != 0:
                return porta
    raise RuntimeError("Nenhuma porta livre encontrada entre 8000 e 8019.")


def main():
    if not (DOCS_DIR / "index.html").exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {DOCS_DIR / 'index.html'}")

    porta = encontrar_porta_livre()
    handler = functools.partial(QuietHandler, directory=str(DOCS_DIR))
    url = f"http://{HOST}:{porta}"

    with http.server.ThreadingHTTPServer((HOST, porta), handler) as httpd:
        print("=" * 56)
        print("  EcoVarejo Analytics — Servidor Local (Presentation)")
        print("=" * 56)
        print(f"  Dashboard disponível em: {url}")
        print(f"  Pasta servida:           {DOCS_DIR}")
        print("  Pressione Ctrl + C para encerrar.")
        print("=" * 56)

        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")


if __name__ == "__main__":
    main()
