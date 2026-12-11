"""End-to-end Playwright browser verification for CompressLab."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent
SCREENSHOTS_DIR = PROJECT_ROOT / "docs" / "screenshots"
RESULTS_JSON = PROJECT_ROOT / "docs" / "BROWSER_E2E_RESULTS.json"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _start_server(port: int) -> subprocess.Popen[str]:
    proc = subprocess.Popen(
        [sys.executable, "run.py", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    url = f"http://127.0.0.1:{port}/api/health"
    for _ in range(50):
        try:
            with urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return proc
        except Exception:
            time.sleep(0.1)
    proc.terminate()
    raise RuntimeError("CompressLab server failed to become healthy")


def _stop_server(proc: subprocess.Popen[str]) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_verification() -> dict:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    utf8_bytes = (
        "CompressLab UTF-8 E2E Test — संपीड़न प्रयोगशाला परीक्षण 🚀\n" * 40
    ).encode("utf-8")
    binary_bytes = bytes(range(256)) * 12 + b"\x00\xFF\xAA\x55" * 50

    results: dict = {
        "base_url": base_url,
        "page_errors": [],
        "console_errors": [],
        "expected_negative_test_console": [],
        "failed_requests": [],
        "utf8_roundtrip": {},
        "binary_roundtrip": {},
        "corrupted_rejection": {},
        "stale_state_clearing": {},
        "responsive_overflow_checks": [],
        "screenshots": [],
        "verdict": "PENDING",
    }
    expecting_4xx = False

    server_proc = _start_server(port)
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            utf8_file = tmp / "utf8_sample.txt"
            utf8_file.write_bytes(utf8_bytes)
            bin_file = tmp / "binary_sample.bin"
            bin_file.write_bytes(binary_bytes)

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1280, "height": 800},
                    accept_downloads=True,
                )
                page = context.new_page()

                def _on_console(msg) -> None:
                    if msg.type == "error":
                        if expecting_4xx and ("422" in msg.text or "400" in msg.text):
                            results["expected_negative_test_console"].append(msg.text)
                        else:
                            results["console_errors"].append(msg.text)

                page.on("console", _on_console)
                page.on("pageerror", lambda err: results["page_errors"].append(str(err)))
                page.on(
                    "requestfailed",
                    lambda req: results["failed_requests"].append(
                        f"{req.method} {req.url}"
                    ),
                )

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_selector("#health-dot.ok")

                # 1. UTF-8 Text File Compression -> Download
                page.click('button.nav-item[data-page="compress"]')
                page.set_input_files("#compress-file-input", str(utf8_file))
                page.click("#compress-submit-btn")
                page.wait_for_selector("#compress-result-card:not(.hidden)")

                ui_sha = page.text_content("#compress-sha256").strip()
                orig_utf8_sha = _sha256_hex(utf8_bytes)
                assert ui_sha == orig_utf8_sha, f"SHA mismatch: {ui_sha} != {orig_utf8_sha}"

                shot1 = SCREENSHOTS_DIR / "e2e_01_utf8_compression_success.png"
                page.screenshot(path=str(shot1), full_page=True)
                results["screenshots"].append(shot1.name)

                with page.expect_download() as dl_info:
                    page.click("#compress-download-btn")
                clab_utf8_path = tmp / "utf8_sample.txt.clab"
                dl_info.value.save_as(str(clab_utf8_path))
                assert clab_utf8_path.is_file() and clab_utf8_path.stat().st_size > 58

                # 2. Stale state check on Compression page (CLAB-05)
                page.set_input_files("#compress-file-input", str(bin_file))
                is_hidden_after_select = page.locator("#compress-result-card").evaluate(
                    "el => el.classList.contains('hidden')"
                )
                assert is_hidden_after_select, "Stale compression card remained visible!"
                results["stale_state_clearing"]["compress_new_file_hides_card"] = True

                # 3. Binary File Compression -> Download
                page.click("#compress-submit-btn")
                page.wait_for_selector("#compress-result-card:not(.hidden)")
                ui_bin_sha = page.text_content("#compress-sha256").strip()
                orig_bin_sha = _sha256_hex(binary_bytes)
                assert ui_bin_sha == orig_bin_sha

                shot3 = SCREENSHOTS_DIR / "e2e_03_binary_compression_success.png"
                page.screenshot(path=str(shot3), full_page=True)
                results["screenshots"].append(shot3.name)

                with page.expect_download() as dl_bin:
                    page.click("#compress-download-btn")
                clab_bin_path = tmp / "binary_sample.bin.clab"
                dl_bin.value.save_as(str(clab_bin_path))

                # 4. Restart server to prove independent decompression
                _stop_server(server_proc)
                server_proc = _start_server(port)
                page.reload(wait_until="networkidle")
                page.wait_for_selector("#health-dot.ok")

                # 5. UTF-8 Decompression -> Download & Byte-for-Byte Comparison
                page.click('button.nav-item[data-page="decompress"]')
                page.set_input_files("#decompress-file-input", str(clab_utf8_path))
                page.click("#decompress-submit-btn")
                page.wait_for_selector("#decompress-result-card:not(.hidden)")

                badge_text = page.text_content("#decompress-verified-badge").strip()
                decomp_sha = page.text_content("#decompress-sha256").strip()
                assert badge_text == "SHA-256 Verified"
                assert decomp_sha == orig_utf8_sha

                shot2 = SCREENSHOTS_DIR / "e2e_02_utf8_decompression_verified.png"
                page.screenshot(path=str(shot2), full_page=True)
                results["screenshots"].append(shot2.name)

                with page.expect_download() as dl_rest_utf8:
                    page.click("#decompress-download-btn")
                restored_utf8_path = tmp / "restored_utf8.txt"
                dl_rest_utf8.value.save_as(str(restored_utf8_path))
                restored_utf8_bytes = restored_utf8_path.read_bytes()
                assert restored_utf8_bytes == utf8_bytes
                results["utf8_roundtrip"] = {
                    "original_bytes": len(utf8_bytes),
                    "clab_bytes": clab_utf8_path.stat().st_size,
                    "restored_bytes": len(restored_utf8_bytes),
                    "original_sha256": orig_utf8_sha,
                    "restored_sha256": _sha256_hex(restored_utf8_bytes),
                    "byte_for_byte_match": True,
                }

                # 6. Binary Decompression -> Download & Byte-for-Byte Comparison
                page.set_input_files("#decompress-file-input", str(clab_bin_path))
                is_decomp_hidden = page.locator("#decompress-result-card").evaluate(
                    "el => el.classList.contains('hidden')"
                )
                assert is_decomp_hidden, "Stale decompression card remained visible!"
                results["stale_state_clearing"]["decompress_new_file_hides_card"] = True

                page.click("#decompress-submit-btn")
                page.wait_for_selector("#decompress-result-card:not(.hidden)")
                assert page.text_content("#decompress-sha256").strip() == orig_bin_sha

                shot4 = SCREENSHOTS_DIR / "e2e_04_binary_decompression_verified.png"
                page.screenshot(path=str(shot4), full_page=True)
                results["screenshots"].append(shot4.name)

                with page.expect_download() as dl_rest_bin:
                    page.click("#decompress-download-btn")
                restored_bin_path = tmp / "restored_binary.bin"
                dl_rest_bin.value.save_as(str(restored_bin_path))
                restored_bin_bytes = restored_bin_path.read_bytes()
                assert restored_bin_bytes == binary_bytes
                results["binary_roundtrip"] = {
                    "original_bytes": len(binary_bytes),
                    "clab_bytes": clab_bin_path.stat().st_size,
                    "restored_bytes": len(restored_bin_bytes),
                    "original_sha256": orig_bin_sha,
                    "restored_sha256": _sha256_hex(restored_bin_bytes),
                    "byte_for_byte_match": True,
                }

                # 7. Corrupted Container Rejection + Stale Card Remains Hidden
                corrupted_bytes = bytearray(clab_utf8_path.read_bytes())
                corrupted_bytes[-1] ^= 0xFF
                corrupted_path = tmp / "corrupted.clab"
                corrupted_path.write_bytes(bytes(corrupted_bytes))

                page.set_input_files("#decompress-file-input", str(corrupted_path))
                expecting_4xx = True
                page.click("#decompress-submit-btn")
                page.wait_for_selector("#decompress-error:not(.hidden)")
                expecting_4xx = False
                err_text = page.text_content("#decompress-error").strip()
                card_still_hidden = page.locator("#decompress-result-card").evaluate(
                    "el => el.classList.contains('hidden')"
                )
                assert card_still_hidden, "Result card must stay hidden after error!"
                results["corrupted_rejection"] = {
                    "rejected": True,
                    "error_message": err_text,
                    "result_card_hidden": card_still_hidden,
                }

                shot5 = SCREENSHOTS_DIR / "e2e_05_corrupted_container_rejected.png"
                page.screenshot(path=str(shot5), full_page=True)
                results["screenshots"].append(shot5.name)

                # 8. Responsive Overflow Checks across all 7 pages & 3 viewports
                pages = [
                    "overview",
                    "compress",
                    "decompress",
                    "visualizer",
                    "playground",
                    "performance",
                    "docs",
                ]
                for vw, vh in [(1280, 800), (768, 1024), (375, 812)]:
                    page.set_viewport_size({"width": vw, "height": vh})
                    for pg in pages:
                        if vw <= 768:
                            page.click("#mobile-menu-btn")
                        page.click(f'button.nav-item[data-page="{pg}"]')
                        overflow = page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"
                        )
                        results["responsive_overflow_checks"].append(
                            {
                                "viewport": f"{vw}x{vh}",
                                "page": pg,
                                "horizontal_overflow": overflow,
                            }
                        )
                        assert not overflow, f"Horizontal overflow on {pg} at {vw}x{vh}"

                browser.close()

        assert not results["page_errors"], f"Uncaught JS errors: {results['page_errors']}"
        assert not results["console_errors"], f"Unexpected console errors: {results['console_errors']}"
        assert not results["failed_requests"], f"Failed requests: {results['failed_requests']}"
        results["verdict"] = "PASS"
    finally:
        _stop_server(server_proc)
        RESULTS_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    return results


if __name__ == "__main__":
    out = run_verification()
    print(json.dumps(out, indent=2))
