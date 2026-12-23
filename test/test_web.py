from __future__ import annotations

import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

from search import web


class _ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


class TestWebHelpers(unittest.TestCase):
    def test_format_snippet_escapes_html_and_highlights_marks(self) -> None:
        html_out = web.format_snippet("A **indexet** <script>alert(1)</script> nézzük.")
        self.assertIn("<mark>indexet</mark>", html_out)
        self.assertNotIn("<script>", html_out)
        self.assertIn("&lt;script&gt;", html_out)

    def test_render_page_references_style_folder_css(self) -> None:
        page = web.render_page(query="a & b", results_html="<p>ok</p>").decode("utf-8")
        self.assertIn('href="/style/style.css"', page)
        self.assertIn('value="a &amp; b"', page)
        self.assertIn("<p>ok</p>", page)


class TestWebEnginePersistence(unittest.TestCase):
    def test_create_engine_uses_sqlite_db_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "web_test.db"
            engine = web.create_engine(db_path=db_path)

            self.assertTrue(db_path.exists())
            hits = engine.search("fordított index")
            self.assertTrue(len(hits) > 0)


class TestWebServerEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp_dir = tempfile.TemporaryDirectory()
        temp_db = Path(cls._tmp_dir.name) / "server_test.db"
        cls._engine_patcher = patch.object(web, "ENGINE", web.create_engine(db_path=temp_db))
        cls._engine_patcher.start()

        cls.server = _ReusableThreadingHTTPServer(("127.0.0.1", 0), web.SearchRequestHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        cls._engine_patcher.stop()
        cls._tmp_dir.cleanup()

    def test_home_page_returns_200(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            body = resp.read().decode("utf-8")
        self.assertIn("Python Kereső", body)

    def test_index_page_and_inflected_query_highlight(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/?q=index", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            body = resp.read().decode("utf-8")
        self.assertIn("<mark>", body)
        self.assertIn("index", body.lower())

    def test_empty_query_returns_200_with_hints(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/?q=", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            body = resp.read().decode("utf-8")
        self.assertIn("Próbáld ki például", body)

    def test_style_css_served(self) -> None:
        if not web.STYLE_PATH.exists():
            self.skipTest("search/style/style.css még nem létezik.")
        with urlopen(f"http://127.0.0.1:{self.port}/style/style.css", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            content_type = resp.headers.get("Content-Type", "")
            self.assertIn("text/css", content_type)

    def test_unknown_path_returns_404(self) -> None:
        with self.assertRaises(HTTPError) as ctx:
            urlopen(f"http://127.0.0.1:{self.port}/nem-letezik", timeout=5)
        try:
            self.assertEqual(ctx.exception.code, 404)
        finally:
            ctx.exception.close()

    def test_favicon_returns_204(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/favicon.ico", timeout=5) as resp:
            self.assertEqual(resp.status, 204)
            self.assertEqual(resp.read(), b"")


if __name__ == "__main__":
    unittest.main()