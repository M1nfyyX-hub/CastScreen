"""Optional local OBS video feed independent of the CastScreen window."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import secrets
import threading


PORT = 38742
PAGE = """<!doctype html><meta charset="utf-8">
<style>body{margin:0}img{width:100vw;height:100vh;object-fit:cover}</style>
<img hidden><script>
const image = document.querySelector("img");
let n = 0;
function refresh() {
  image.src = "/TOKEN?" + (++n);
}
image.onload = () => { image.hidden = false; setTimeout(refresh, 16); };
image.onerror = () => { image.hidden = true; setTimeout(refresh, 500); };
refresh();
</script>"""


def configure(folder):
    folder.mkdir(parents=True, exist_ok=True)
    key = folder / "obs.key"
    token = key.read_text(encoding="ascii").strip() if key.is_file() else secrets.token_hex(32)
    (folder / "obs.key").write_text(token, encoding="ascii")
    return f"http://127.0.0.1:{PORT}/"


class ObsFeed:
    def __init__(self, token):
        self.frame = None
        self.server = None
        self.token = token

    def start(self):
        feed = self

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(2)

            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path == "/":
                    page = PAGE.replace("TOKEN", feed.token).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(page)))
                    self.end_headers()
                    self.wfile.write(page)
                    return
                frame = feed.frame
                if self.path.partition("?")[0] != "/" + feed.token or frame is None:
                    self.send_error(404)
                    return
                output = BytesIO()
                frame.save(output, "JPEG", quality=90)
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(output.tell()))
                self.end_headers()
                self.wfile.write(output.getbuffer())

        self.server = HTTPServer(("127.0.0.1", PORT), Handler)
        self.server.timeout = 0.25
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.frame = None
        if self.server:
            self.server.shutdown()
            self.server.server_close()


def open_feed(folder):
    key = folder / "obs.key"
    if not key.is_file():
        return None
    token = key.read_text(encoding="ascii").strip()
    if len(token) != 64 or any(c not in "0123456789abcdef" for c in token):
        return None
    feed = ObsFeed(token)
    feed.start()
    return feed
