from __future__ import annotations

import html
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from search.engine import SearchEngine
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.tokenizer import RegexTokenizer
from search.snippet import SnippetGenerator

STYLE_DIR = Path(__file__).resolve().parent / "style"
STYLE_PATH = STYLE_DIR / "style.css"


def create_engine() -> SearchEngine:
    sample_docs = [
        Document(
            doc_id="1",
            title="Fordított index és TF-IDF alapok",
            url="https://example.local/inverted-index",
            text="A keresőmotorok fordított indexet használnak, hogy gyorsan megtalálják a kulcsszavakat tartalmazó oldalakat.",
        ),
        Document(
            doc_id="2",
            title="Automataelmélet és reguláris nyelvek",
            url="https://example.local/automata",
            text="A determinisztikus véges automaták és a kontextusfüggetlen nyelvek a formális nyelvek elméletének alapjai.",
        ),
        Document(
            doc_id="3",
            title="Kereső rangsorolás és PageRank",
            url="https://example.local/pagerank",
            text="A hivatkozási gráf struktúrája és a koszinusz-hasonlóság segít eldönteni, melyik találat kerül előre.",
        ),
        Document(
            doc_id="4",
            title="Python szövegfeldolgozás",
            url="https://example.local/python-nlp",
            text="Tokenizálás, normalizálás és szótárak segítségével egyszerű keresőmotor is felépíthető Pythonban.",
        ),
    ]
    normalizer = HungarianNormalizer()
    tokenizer = RegexTokenizer(normalizer=normalizer)
    snippet_generator = SnippetGenerator(normalizer=normalizer)
    engine = SearchEngine(tokenizer=tokenizer, snippet_generator=snippet_generator)
    engine.index_documents(sample_docs)
    return engine


ENGINE = create_engine()


def format_snippet(snippet: str) -> str:
    """Escape-eli a HTML-t, majd a **szó** kiemeléseket <mark>-ra cseréli."""
    safe = html.escape(snippet)
    return re.sub(r"\*\*(.+?)\*\*", r"<mark>\1</mark>", safe)


def render_page(query: str = "", results_html: str = "") -> bytes:
    safe_query = html.escape(query, quote=True)
    page = f"""<!DOCTYPE html>
<html lang="hu">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Python Kereső</title>
  <link rel="stylesheet" href="/style/style.css">
</head>
<body>
  <div class="container">
    <h1>Python Kereső</h1>
    <form method="GET" action="/">
      <input type="text" name="q" value="{safe_query}" placeholder="Írd be a keresett kifejezést..." autofocus>
      <button type="submit">Keresés</button>
    </form>
    {results_html}
  </div>
</body>
</html>"""
    return page.encode("utf-8")


class SearchRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/style/style.css":
            if not STYLE_PATH.exists():
                self.send_error(404, "Style Not Found")
                return
            css_bytes = STYLE_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(css_bytes)))
            self.end_headers()
            self.wfile.write(css_bytes)
            return

        if parsed.path != "/":
            self.send_error(404, "Not Found")
            return

        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()

        if query:
            hits = ENGINE.search(query, top_k=10)
            if hits:
                items = []
                for hit in hits:
                    title = html.escape(hit.document.title)
                    url = html.escape(hit.document.url, quote=True)
                    snippet = format_snippet(hit.snippet)
                    items.append(
                        f"""
                        <div class="result">
                          <a class="result-title" href="{url}">{title}</a>
                          <div class="result-url">{url} &middot; pontszám: {hit.score:.4f}</div>
                          <p class="result-snippet">{snippet}</p>
                        </div>
                        """
                    )
                results_html = (
                    f'<div class="meta">{len(hits)} találat a(z) „{html.escape(query)}” lekérdezésre:</div>'
                    + "".join(items)
                )
            else:
                results_html = f'<p class="empty">Nincs találat a(z) „{html.escape(query)}” kifejezésre.</p>'
        else:
            results_html = (
                '<p class="meta">Próbáld ki például: <strong>fordított index</strong>, '
                '<strong>automaták nyelvek</strong> vagy <strong>rangsorolás</strong>.</p>'
            )

        body = render_page(query=query, results_html=results_html)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        print(f"[WEB] {self.address_string()} - {format % args}")


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = HTTPServer((host, port), SearchRequestHandler)
    print(f"A kereső elindult: http://{host}:{port}")
    print("Leállítás: Ctrl+C (vagy a Stop gomb az IDE-ben)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSzerver leállítva.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()