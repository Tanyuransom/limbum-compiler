"""Zero-dependency Threaded HTTP Server for the CS4110 Limbum Visual Compiler Studio."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from limbum_compiler.pipeline import DEFAULT_CORPUS_PATH, LimbumCompilerPipeline
from limbum_compiler.slr import DEFAULT_SLR1
from limbum_compiler.symbol_table import DEFAULT_DATA_DIR

STATIC_DIR = Path(__file__).resolve().parent / "static"

MIME_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


def create_http_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    pipeline: LimbumCompilerPipeline | None = None,
) -> ThreadingHTTPServer:
    pipe = pipeline or LimbumCompilerPipeline()
    theory_cache = pipe.theory_bundle()
    profile_data = json.loads((DEFAULT_DATA_DIR / "language_profile.json").read_text(encoding="utf-8"))

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, data: Any, status: int = HTTPStatus.OK) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _send_static(self, rel_name: str) -> None:
            fpath = (STATIC_DIR / rel_name).resolve()
            if not str(fpath).startswith(str(STATIC_DIR.resolve())) or not fpath.is_file():
                self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
                return
            data = fpath.read_bytes()
            ctype = MIME_TYPES.get(fpath.suffix.lower(), "application/octet-stream")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            if path in ("/", "/index.html"):
                self._send_static("index.html")
                return
            if path in ("/styles.css", "/app.js", "/limbum_app.ico"):
                self._send_static(path.lstrip("/"))
                return
            if path == "/favicon.ico":
                self._send_static("limbum_app.ico")
                return
            if path == "/api/health":
                self._send_json(
                    {
                        "status": "ok",
                        "language": "Limbum (Wimbum)",
                        "iso_639_3": "lmp",
                        "lexicon_count": len(pipe.symbol_table.entries),
                        "ll1_conflict_free": len(pipe.grammar.conflicts) == 0,
                        "slr1_conflict_free": len(DEFAULT_SLR1.conflicts) == 0,
                    }
                )
                return
            if path == "/api/bootstrap":
                corpus_raw = json.loads(DEFAULT_CORPUS_PATH.read_text(encoding="utf-8"))
                self._send_json(
                    {
                        "profile": profile_data,
                        "lexicon": [e.to_dict() for e in pipe.symbol_table.entries],
                        "corpus_samples": corpus_raw["sentences"],
                        "theory": theory_cache,
                    }
                )
                return
            if path == "/api/corpus":
                self._send_json(pipe.evaluate_corpus())
                return

            self._send_json({"error": f"Unknown endpoint {path}"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            body_raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                payload = json.loads(body_raw)
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
                return

            if parsed.path == "/api/compile":
                text = str(payload.get("text", ""))
                direction = str(payload.get("direction", "lmp_to_en"))
                if direction == "en_to_lmp":
                    self._send_json(pipe.compile_english(text))
                else:
                    res = pipe.compile(text)
                    out = res.to_dict()
                    out["direction"] = "lmp_to_en"
                    self._send_json(out)
                return

            if parsed.path == "/api/compile-en":
                text = str(payload.get("text", ""))
                self._send_json(pipe.compile_english(text))
                return

            if parsed.path == "/api/slr-np":
                text = str(payload.get("text", ""))
                lex = pipe.lexer.tokenize(text)
                if lex.errors:
                    self._send_json(
                        {"accepted": False, "error": lex.errors[0].message, "steps": []}
                    )
                    return
                self._send_json(DEFAULT_SLR1.parse_np_tokens(lex.tokens))
                return

            self._send_json({"error": f"Unknown POST endpoint {parsed.path}"}, status=HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), StudioHandler)
