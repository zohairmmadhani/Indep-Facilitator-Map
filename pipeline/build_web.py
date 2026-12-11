"""
Turn pipeline output + the app template into shippable web files.

  web/app.html        -> source template (fetches data/*.json at runtime)
  web/index.html      -> same file, for GitHub Pages (data/ served alongside)
  web/standalone.html -> self-contained: all JSON embedded, double-clickable

Run after pipeline/build.py:  python pipeline/build_web.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
DATA = os.path.join(WEB, "data")
FILES = ["summary.json", "facilitators.json"]
MARKER = '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>'


def main():
    app = open(os.path.join(WEB, "app.html"), encoding="utf-8").read()
    open(os.path.join(WEB, "index.html"), "w", encoding="utf-8").write(app)
    embedded = {f: json.load(open(os.path.join(DATA, f), encoding="utf-8")) for f in FILES}
    blob = "<script>window.__DATA__=" + json.dumps(embedded, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>\n"
    assert MARKER in app
    out = os.path.join(WEB, "standalone.html")
    open(out, "w", encoding="utf-8").write(app.replace(MARKER, blob + MARKER, 1))
    print(f"Wrote index.html and standalone.html ({os.path.getsize(out)//1024} KB).")


if __name__ == "__main__":
    main()
