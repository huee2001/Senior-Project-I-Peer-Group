"""Local browser demo for A08, using the submitted Design 6 search engine."""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from disaster_search import search_event

HTML = Path(__file__).resolve().with_name("index.html")


class DemoHandler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, obj):
        self.send_bytes(status, json.dumps(obj).encode("utf-8"),
                        "application/json; charset=utf-8")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_bytes(200, HTML.read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/search":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError("Request body size is invalid.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object.")
            query = body.get("query")
            mode = body.get("mode", "normal")
            if not isinstance(query, str) or len(query) > 500:
                raise ValueError("Enter a question of up to 500 characters.")
            if mode not in ("normal", "slow-fema"):
                raise ValueError("Unknown demo mode.")
        except (ValueError, UnicodeError) as exc:
            self.send_json(400, {"error": str(exc)})
            return
        try:
            started = time.perf_counter()
            response = search_event(query, slow_source="FEMA" if mode == "slow-fema" else None,
                                    delay_ms=700)
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            self.send_json(200, {"response": response, "elapsed_ms": elapsed_ms})
        except Exception:
            self.log_error("Unexpected search error")
            self.send_json(500, {"error": "Search failed. Check the server and try again."})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), DemoHandler) as server:
        print(f"Open http://127.0.0.1:{server.server_port} in your browser", flush=True)
        print("Synthetic sample records only. Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nDemo stopped.")


if __name__ == "__main__":
    main()
