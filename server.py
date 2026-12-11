"""Local Python HTTP server for CompressLab using only the standard library."""

from __future__ import annotations

import base64
import binascii
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from core import (
    DEFAULT_MAX_DECOMPRESSED_SIZE,
    FORMAT_VERSION,
    MAX_HEADER_BYTES,
    CompressLabError,
    ContainerFormatError,
    IntegrityError,
    SizeLimitError,
    compress_bytes,
    decompress_bytes,
)

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"
DATASETS_DIR = BASE_DIR / "benchmarks" / "datasets"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MiB raw original-file upload limit
DEFAULT_MAX_CONTAINER_BYTES = DEFAULT_MAX_UPLOAD_BYTES + MAX_HEADER_BYTES


def _b64_decode_strict(encoded: str) -> bytes:
    if not isinstance(encoded, str):
        raise ValueError("data_base64 must be a string")
    try:
        return base64.b64decode(encoded.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise ValueError("Invalid Base64 payload") from exc


def _build_synthetic_datasets() -> dict[str, dict[str, Any]]:
    """Provide built-in synthetic datasets for Performance Lab experiments."""
    return {
        "repetitive_10kb": {
            "id": "repetitive_10kb",
            "name": "Highly Repetitive Text (~10 KB)",
            "filename": "repetitive_10kb.txt",
            "description": "Repeated structured log-like pattern with low entropy.",
            "data": (b"AAAABBBBCCCDDE" * 730)[:10240],
        },
        "english_prose_10kb": {
            "id": "english_prose_10kb",
            "name": "English Technical Prose (~10 KB)",
            "filename": "english_prose_10kb.txt",
            "description": "Natural-language technical paragraphs explaining Huffman coding.",
            "data": (
                b"Huffman coding is a greedy algorithm that constructs an optimal prefix-free "
                b"binary code for a given discrete probability distribution. Symbols with higher "
                b"frequencies receive shorter bit sequences, while rare symbols receive longer codes. "
                b"Because no codeword is a prefix of another, the compressed bitstream can be decoded "
                b"unambiguously in a single left-to-right pass without delimiters. "
            )
            * 26,
        },
        "structured_csv_10kb": {
            "id": "structured_csv_10kb",
            "name": "Structured CSV Records (~10 KB)",
            "filename": "structured_csv_10kb.csv",
            "description": "Tabular telemetry records with repeated delimiters and keys.",
            "data": b"id,timestamp,sensor,value,status\n"
            + b"".join(
                f"{i},2026-01-{(i % 28) + 1:02d}T12:00:00Z,TEMP_0{(i % 4) + 1},{22.5 + (i % 10) * 0.3:.1f},OK\n".encode(
                    "utf-8"
                )
                for i in range(210)
            ),
        },
        "uniform_random_10kb": {
            "id": "uniform_random_10kb",
            "name": "High-Entropy Pseudorandom Bytes (10 KB)",
            "filename": "uniform_random_10kb.bin",
            "description": "Deterministic LCG pseudorandom bytes (~8 bits/byte entropy).",
            "data": _lcg_bytes(10240, seed=42),
        },
    }


def _lcg_bytes(length: int, seed: int = 42) -> bytes:
    state = seed & 0xFFFFFFFF
    out = bytearray(length)
    for i in range(length):
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        out[i] = (state >> 16) & 0xFF
    return bytes(out)


class CompressLabHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving static frontend assets and JSON APIs."""

    server_version = "CompressLabHTTP/1.0"
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES
    max_container_bytes: int = DEFAULT_MAX_CONTAINER_BYTES
    max_decompressed_bytes: int = DEFAULT_MAX_DECOMPRESSED_SIZE

    def log_message(self, format: str, *args: Any) -> None:
        # Keep server logs concise and readable
        super().log_message(format, *args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, message: str, code: str = "error") -> None:
        self._send_json(status, {"error": message, "code": code})

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            raise ValueError("Missing Content-Length header")
        try:
            content_length = int(raw_len)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header") from exc

        if content_length < 0:
            raise ValueError("Negative Content-Length")

        max_json = int(self.max_container_bytes * 1.4) + 65536
        if content_length > max_json:
            raise SizeLimitError(
                f"Request body ({content_length} bytes) exceeds maximum allowed limit."
            )

        raw_body = self.rfile.read(content_length)
        if len(raw_body) != content_length:
            raise ValueError("Incomplete request body")

        try:
            parsed = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Malformed JSON request body") from exc

        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "service": "CompressLab",
                    "format_version": FORMAT_VERSION,
                    "max_upload_bytes": self.max_upload_bytes,
                    "max_container_bytes": self.max_container_bytes,
                    "max_decompressed_bytes": self.max_decompressed_bytes,
                },
            )
            return

        if path == "/api/datasets":
            datasets = _build_synthetic_datasets()
            listing = [
                {
                    "id": ds["id"],
                    "name": ds["name"],
                    "filename": ds["filename"],
                    "description": ds["description"],
                    "size_bytes": len(ds["data"]),
                }
                for ds in datasets.values()
            ]
            self._send_json(HTTPStatus.OK, {"datasets": listing})
            return

        if path.startswith("/api/"):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown API endpoint", "not_found")
            return

        self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
            if path == "/api/compress":
                self._handle_compress(body)
            elif path == "/api/decompress":
                self._handle_decompress(body)
            elif path == "/api/analyze":
                self._handle_analyze(body)
            elif path == "/api/playground":
                self._handle_playground(body)
            else:
                self._send_error_json(HTTPStatus.NOT_FOUND, "Unknown API endpoint", "not_found")
        except SizeLimitError as exc:
            self._send_error_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc), "size_limit")
        except IntegrityError as exc:
            self._send_error_json(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc), "integrity_error")
        except ContainerFormatError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc), "invalid_container")
        except (ValueError, CompressLabError) as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc), "bad_request")
        except Exception:
            self._send_error_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "Unexpected internal server error",
                "internal_error",
            )

    def _extract_uploaded_bytes(
        self, body: dict[str, Any], max_bytes: int | None = None
    ) -> tuple[bytes, str]:
        filename = str(body.get("filename") or "input.bin")
        data_b64 = body.get("data_base64")
        if data_b64 is None:
            raise ValueError("Missing required field: data_base64")
        raw_bytes = _b64_decode_strict(data_b64)
        limit = self.max_upload_bytes if max_bytes is None else max_bytes
        if len(raw_bytes) > limit:
            raise SizeLimitError(
                f"Uploaded file size ({len(raw_bytes)} bytes) exceeds {limit} byte limit."
            )
        return raw_bytes, filename

    def _handle_compress(self, body: dict[str, Any]) -> None:
        raw_bytes, filename = self._extract_uploaded_bytes(body)
        include_trace = bool(body.get("include_trace", False))
        res = compress_bytes(raw_bytes, filename=filename, include_trace=include_trace)
        container_b64 = base64.b64encode(res.container_bytes).decode("ascii")

        payload: dict[str, Any] = {
            "original_filename": res.original_filename,
            "output_filename": res.output_filename,
            "original_size": res.original_size,
            "compressed_size": res.compressed_size,
            "header_size": res.header_size,
            "payload_size": res.payload_size,
            "encoded_bit_length": res.encoded_bit_length,
            "distinct_symbols": res.distinct_symbols,
            "compression_ratio": res.compression_ratio,
            "space_saved_pct": res.space_saved_pct,
            "payload_only_ratio": res.payload_only_ratio,
            "payload_only_saved_pct": res.payload_only_saved_pct,
            "average_code_length": res.average_code_length,
            "shannon_entropy": res.shannon_entropy,
            "sha256": res.sha256_hex,
            "elapsed_ms": res.elapsed_ms,
            "container_base64": container_b64,
            "transport_base64_size": len(container_b64),
        }
        if include_trace and res.trace is not None:
            payload["trace"] = res.trace
        self._send_json(HTTPStatus.OK, payload)

    def _handle_decompress(self, body: dict[str, Any]) -> None:
        container_bytes, _ = self._extract_uploaded_bytes(
            body, max_bytes=self.max_container_bytes
        )
        res = decompress_bytes(
            container_bytes, max_output_size=self.max_decompressed_bytes
        )
        restored_b64 = base64.b64encode(res.restored_bytes).decode("ascii")

        self._send_json(
            HTTPStatus.OK,
            {
                "restored_filename": res.restored_filename,
                "original_size": res.original_size,
                "compressed_size": res.compressed_size,
                "header_size": res.header_size,
                "payload_size": res.payload_size,
                "encoded_bit_length": res.encoded_bit_length,
                "distinct_symbols": res.distinct_symbols,
                "sha256": res.sha256_hex,
                "verified": res.verified,
                "elapsed_ms": res.elapsed_ms,
                "restored_base64": restored_b64,
                "transport_base64_size": len(restored_b64),
            },
        )

    def _handle_analyze(self, body: dict[str, Any]) -> None:
        dataset_id = body.get("dataset_id")
        if dataset_id:
            datasets = _build_synthetic_datasets()
            if dataset_id not in datasets:
                raise ValueError(f"Unknown dataset_id: {dataset_id}")
            ds = datasets[dataset_id]
            raw_bytes = ds["data"]
            filename = ds["filename"]
        else:
            raw_bytes, filename = self._extract_uploaded_bytes(body)

        include_trace = bool(body.get("include_trace", True))
        comp = compress_bytes(raw_bytes, filename=filename, include_trace=include_trace)
        decomp = decompress_bytes(
            comp.container_bytes, max_output_size=self.max_decompressed_bytes
        )
        byte_for_byte_match = decomp.restored_bytes == raw_bytes

        payload: dict[str, Any] = {
            "filename": comp.original_filename,
            "original_size": comp.original_size,
            "compressed_size": comp.compressed_size,
            "header_size": comp.header_size,
            "payload_size": comp.payload_size,
            "encoded_bit_length": comp.encoded_bit_length,
            "distinct_symbols": comp.distinct_symbols,
            "compression_ratio": comp.compression_ratio,
            "space_saved_pct": comp.space_saved_pct,
            "payload_only_ratio": comp.payload_only_ratio,
            "payload_only_saved_pct": comp.payload_only_saved_pct,
            "average_code_length": comp.average_code_length,
            "shannon_entropy": comp.shannon_entropy,
            "compress_time_ms": comp.elapsed_ms,
            "decompress_time_ms": decomp.elapsed_ms,
            "sha256": comp.sha256_hex,
            "verified": decomp.verified and byte_for_byte_match,
        }
        if include_trace and comp.trace is not None:
            payload["trace"] = comp.trace
        self._send_json(HTTPStatus.OK, payload)

    def _handle_playground(self, body: dict[str, Any]) -> None:
        text = body.get("text")
        if not isinstance(text, str):
            raise ValueError("Missing or invalid 'text' string field")
        utf8_bytes = text.encode("utf-8")
        if len(utf8_bytes) > self.max_upload_bytes:
            raise SizeLimitError(
                f"Text UTF-8 size ({len(utf8_bytes)} bytes) exceeds {self.max_upload_bytes} byte limit."
            )

        comp = compress_bytes(utf8_bytes, filename="playground.txt", include_trace=True)
        decomp = decompress_bytes(
            comp.container_bytes, max_output_size=self.max_decompressed_bytes
        )
        decoded_text = decomp.restored_bytes.decode("utf-8")

        # Build exact encoded bitstring for playground inspection (cap preview at 8192 bits)
        bit_parts: list[str] = []
        total_preview_bits = 0
        truncated_bits = False
        for b in utf8_bytes:
            c = comp.codes[b]
            if total_preview_bits + len(c) > 8192:
                truncated_bits = True
                break
            bit_parts.append(c)
            total_preview_bits += len(c)

        fixed_length_bits = len(utf8_bytes) * 8

        self._send_json(
            HTTPStatus.OK,
            {
                "text": text,
                "decoded_text": decoded_text,
                "roundtrip_verified": decomp.verified and decoded_text == text,
                "utf8_byte_count": len(utf8_bytes),
                "utf8_bytes_hex": [f"0x{b:02X}" for b in utf8_bytes[:256]],
                "utf8_bytes_truncated": len(utf8_bytes) > 256,
                "fixed_length_bits": fixed_length_bits,
                "huffman_payload_bits": comp.encoded_bit_length,
                "huffman_payload_bytes": comp.payload_size,
                "header_size": comp.header_size,
                "container_size": comp.compressed_size,
                "payload_only_saved_pct": (
                    (1.0 - (comp.encoded_bit_length / fixed_length_bits)) * 100.0
                    if fixed_length_bits > 0
                    else 0.0
                ),
                "container_saved_pct": comp.space_saved_pct,
                "average_code_length": comp.average_code_length,
                "shannon_entropy": comp.shannon_entropy,
                "encoded_bitstring": "".join(bit_parts),
                "encoded_bitstring_truncated": truncated_bits,
                "trace": comp.trace,
            },
        )

    def _serve_static(self, url_path: str) -> None:
        if url_path == "/" or url_path == "":
            rel_path = "index.html"
        else:
            rel_path = url_path.lstrip("/")

        frontend_root = FRONTEND_DIR.resolve()
        target = (frontend_root / rel_path).resolve()

        # Prevent directory traversal outside frontend/
        if frontend_root not in target.parents and target != frontend_root:
            self.send_error(HTTPStatus.FORBIDDEN, "Access denied")
            return

        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        content_type, _ = mimetypes.guess_type(str(target))
        if content_type is None:
            content_type = "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = f"{content_type}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)


def create_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
    max_decompressed_bytes: int = DEFAULT_MAX_DECOMPRESSED_SIZE,
    max_container_bytes: int | None = None,
) -> ThreadingHTTPServer:
    """Create and configure a ThreadingHTTPServer instance."""

    resolved_container_limit = (
        max_upload_bytes + MAX_HEADER_BYTES
        if max_container_bytes is None
        else max_container_bytes
    )

    class ConfiguredHandler(CompressLabHandler):
        pass

    ConfiguredHandler.max_upload_bytes = max_upload_bytes
    ConfiguredHandler.max_container_bytes = resolved_container_limit
    ConfiguredHandler.max_decompressed_bytes = max_decompressed_bytes
    return ThreadingHTTPServer((host, port), ConfiguredHandler)
