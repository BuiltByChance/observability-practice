from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "01-metrics"))
from shelf import Shelf, ThreadingHTTPServer

class BrowserDemo(Shelf):
    def do_GET(self):
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8")}
        if self.path in assets:
            name, mime = assets[self.path]
            self.send(200, (here/name).read_text("utf-8"), mime)
        else:
            super().do_GET()

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8871), BrowserDemo).serve_forever()
