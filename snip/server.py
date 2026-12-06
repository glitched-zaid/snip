"""HTTP layer: JSON API plus redirects, built on http.server."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .storage import Storage

MAX_URL_LENGTH = 2048
MAX_BODY_BYTES = 8 * 1024


def validate_url(url) -> str:
    """Return a cleaned URL or raise ValueError."""
    if not isinstance(url, str):
        raise ValueError("'url' must be a string")
    url = url.strip()
    if not url or len(url) > MAX_URL_LENGTH:
        raise ValueError(f"'url' must be 1-{MAX_URL_LENGTH} characters")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("'url' must be an absolute http(s) URL")
    return url


def make_handler(storage: Storage):
    class Handler(BaseHTTPRequestHandler):
        server_version = "Snip/0.1"

        # ---- helpers -------------------------------------------------
        def _json(self, status: int, payload, headers=None):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _base(self) -> str:
            return f"http://{self.headers.get('Host', 'localhost')}"

        def _with_short_url(self, record: dict) -> dict:
            return {**record, "short_url": f"{self._base()}/{record['code']}"}

        # ---- routes --------------------------------------------------
        def do_POST(self):
            if self.path != "/api/links":
                return self._json(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                return self._json(400, {"error": "bad Content-Length"})
            if length <= 0 or length > MAX_BODY_BYTES:
                return self._json(400, {"error": "body missing or too large"})
            try:
                data = json.loads(self.rfile.read(length))
                url = validate_url(data.get("url") if isinstance(data, dict) else None)
            except json.JSONDecodeError:
                return self._json(400, {"error": "invalid JSON"})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            self._json(201, self._with_short_url(storage.add(url)))

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/api/links":
                return self._json(200, [self._with_short_url(r) for r in storage.top()])
            if path.startswith("/api/links/"):
                record = storage.get(path.rsplit("/", 1)[1])
                if not record:
                    return self._json(404, {"error": "unknown code"})
                return self._json(200, self._with_short_url(record))
            code = path.lstrip("/")
            if code and "/" not in code:
                record = storage.record_click(code)
                if record:
                    return self._json(302, {"redirect": record["url"]},
                                      headers={"Location": record["url"]})
            self._json(404, {"error": "not found"})

        def log_message(self, fmt, *args):  # quieter logs
            print(f"[snip] {self.address_string()} {fmt % args}")

    return Handler


def create_server(host: str, port: int, db_path: str) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(Storage(db_path)))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the Snip URL shortener.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="snip.db")
    args = parser.parse_args(argv)
    server = create_server(args.host, args.port, args.db)
    print(f"Snip listening on http://{args.host}:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
