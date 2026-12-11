"""Startup entry point for CompressLab local web application."""

from __future__ import annotations

import argparse
import sys

from server import DEFAULT_HOST, DEFAULT_PORT, create_server


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CompressLab — Local Huffman Coding Compression & Analysis Server"
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Bind port (default: 8000)")
    args = parser.parse_args()

    httpd = create_server(host=args.host, port=args.port)
    url = f"http://{args.host}:{args.port}"
    print(f"CompressLab running at {url} (Press Ctrl+C to stop)")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down CompressLab server...")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
