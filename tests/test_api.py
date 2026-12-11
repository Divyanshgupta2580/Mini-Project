"""Integration tests for CompressLab local HTTP API endpoints."""

import base64
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import create_server


class TestCompressLabAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(host="127.0.0.1", port=0, max_upload_bytes=1024)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _get(self, path: str) -> tuple[int, dict]:
        with urlopen(f"{self.base_url}{path}") as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, payload: dict) -> tuple[int, dict]:
        body = json.dumps(payload).encode("utf-8")
        req = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            try:
                return err.code, json.loads(err.read().decode("utf-8"))
            finally:
                err.close()

    def test_health_and_datasets(self) -> None:
        status, data = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["max_upload_bytes"], 1024)
        self.assertGreater(data["max_container_bytes"], 1024)

        ds_status, ds_data = self._get("/api/datasets")
        self.assertEqual(ds_status, 200)
        self.assertGreaterEqual(len(ds_data["datasets"]), 4)

    def test_compress_and_decompress_roundtrip_via_api(self) -> None:
        raw = b"API roundtrip verification payload! " * 10
        b64 = base64.b64encode(raw).decode("ascii")

        c_status, c_data = self._post(
            "/api/compress",
            {"filename": "api_test.txt", "data_base64": b64, "include_trace": True},
        )
        self.assertEqual(c_status, 200)
        self.assertEqual(c_data["original_size"], len(raw))
        self.assertIn("trace", c_data)

        d_status, d_data = self._post(
            "/api/decompress",
            {"filename": c_data["output_filename"], "data_base64": c_data["container_base64"]},
        )
        self.assertEqual(d_status, 200)
        self.assertTrue(d_data["verified"])
        self.assertEqual(d_data["restored_filename"], "api_test.txt")
        self.assertEqual(base64.b64decode(d_data["restored_base64"]), raw)

    def test_playground_endpoint(self) -> None:
        status, data = self._post("/api/playground", {"text": "MISSISSIPPI"})
        self.assertEqual(status, 200)
        self.assertTrue(data["roundtrip_verified"])
        self.assertEqual(data["decoded_text"], "MISSISSIPPI")
        self.assertEqual(data["fixed_length_bits"], 88)
        self.assertLess(data["huffman_payload_bits"], data["fixed_length_bits"])

    def test_analyze_endpoint(self) -> None:
        raw = b"AAABBC" * 30
        status, data = self._post(
            "/api/analyze",
            {"filename": "analyze.txt", "data_base64": base64.b64encode(raw).decode("ascii")},
        )
        self.assertEqual(status, 200)
        self.assertTrue(data["verified"])
        self.assertGreater(data["shannon_entropy"], 0.0)

    def test_rejects_oversized_upload(self) -> None:
        raw = b"X" * 2048  # Exceeds test server's 1024-byte limit
        status, data = self._post(
            "/api/compress",
            {"filename": "big.bin", "data_base64": base64.b64encode(raw).decode("ascii")},
        )
        self.assertEqual(status, 413)
        self.assertEqual(data["code"], "size_limit")

    def test_rejects_corrupted_clab_via_api(self) -> None:
        bad_b64 = base64.b64encode(b"NOT_A_CLAB_FILE").decode("ascii")
        status, data = self._post(
            "/api/decompress",
            {"filename": "bad.clab", "data_base64": bad_b64},
        )
        self.assertEqual(status, 400)
        self.assertEqual(data["code"], "invalid_container")

    def test_4096_uniform_container_decompresses_within_container_limit(self) -> None:
        # Reproduce CLAB-01: 4096 uniform bytes -> >4096 byte container -> must decompress
        srv = create_server(host="127.0.0.1", port=0, max_upload_bytes=4096)
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            raw = (bytes(range(256)) * 16)[:4096]
            c_req = Request(
                f"{base_url}/api/compress",
                data=json.dumps(
                    {"filename": "uniform_4096.bin", "data_base64": base64.b64encode(raw).decode("ascii")}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(c_req) as resp:
                self.assertEqual(resp.status, 200)
                c_data = json.loads(resp.read().decode("utf-8"))
            self.assertGreater(c_data["compressed_size"], 4096)

            d_req = Request(
                f"{base_url}/api/decompress",
                data=json.dumps(
                    {"filename": c_data["output_filename"], "data_base64": c_data["container_base64"]}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(d_req) as resp:
                self.assertEqual(resp.status, 200)
                d_data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(d_data["verified"])
            self.assertEqual(base64.b64decode(d_data["restored_base64"]), raw)

            # Original upload of 4097 bytes must still be rejected with 413
            over_req = Request(
                f"{base_url}/api/compress",
                data=json.dumps(
                    {"filename": "over.bin", "data_base64": base64.b64encode(b"A" * 4097).decode("ascii")}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(over_req)
            try:
                self.assertEqual(ctx.exception.code, 413)
            finally:
                ctx.exception.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)

    def test_default_10mib_boundary_roundtrip(self) -> None:
        srv = create_server(host="127.0.0.1", port=0)
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"{base_url}/api/health") as resp:
                health = json.loads(resp.read().decode("utf-8"))
            max_up = health["max_upload_bytes"]
            self.assertEqual(max_up, 10 * 1024 * 1024)
            self.assertGreater(health["max_container_bytes"], max_up)

            # Exact 10 MiB repetitive payload compresses & decompresses cleanly via API
            raw = b"A" * max_up
            c_req = Request(
                f"{base_url}/api/compress",
                data=json.dumps(
                    {"filename": "ten_mib.bin", "data_base64": base64.b64encode(raw).decode("ascii")}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(c_req) as resp:
                self.assertEqual(resp.status, 200)
                c_data = json.loads(resp.read().decode("utf-8"))

            d_req = Request(
                f"{base_url}/api/decompress",
                data=json.dumps(
                    {"filename": c_data["output_filename"], "data_base64": c_data["container_base64"]}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(d_req) as resp:
                self.assertEqual(resp.status, 200)
                d_data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(d_data["verified"])
            self.assertEqual(d_data["original_size"], max_up)
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
