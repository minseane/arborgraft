import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
import zipfile

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import host, runtimes, skills_sync, sync_capabilities
from workbench_core.paths import json_bytes
from workbench_core.doctor import run_doctor
from workbench_core.skills_sync import sync_curated_source, _MAX_PATH_DEPTH, _SafeGitHubRedirectHandler
from workbench_core.runtimes import resolve_qa_runtime, _safe_runtime_environment


class RuntimesAndSyncTests(unittest.TestCase):
    def test_qa_runtime_fallback(self):
        chain = resolve_qa_runtime(
            ROOT,
            which_fn=lambda exe: f"/usr/bin/{exe}" if "codex" in exe else None,
            os_name="posix",
            active_host="antigravity",
        )
        self.assertEqual(chain["selected"], "codex")
        self.assertEqual(chain["provenance"], "EXTERNAL_CLI_CANDIDATE")
        self.assertEqual(chain["evidence_status"], "PLANNED_FROM_EXECUTABLE_PRESENCE")

        same_host = resolve_qa_runtime(
            ROOT,
            which_fn=lambda exe: f"/usr/bin/{exe}" if "codex" in exe else None,
            os_name="posix",
            active_host="codex",
        )
        self.assertEqual(same_host["selected"], "codex")
        self.assertEqual(same_host["provenance"], "SAME_HOST_CLI_CANDIDATE")

        # Q06: when both CLIs are present and active_host is codex, prefer distinct external CLI (claude-code)
        prefer_other = resolve_qa_runtime(
            ROOT,
            which_fn=lambda exe: f"/usr/bin/{exe}" if exe in {"codex", "claude"} else None,
            os_name="posix",
            active_host="codex",
        )
        self.assertEqual(prefer_other["selected"], "claude-code")
        self.assertEqual(prefer_other["provenance"], "EXTERNAL_CLI_CANDIDATE")

        # Q06/Q12: write-only opencode is never selected for read-only QA
        reject_opencode = resolve_qa_runtime(
            ROOT,
            preferred_chain=("opencode",),
            which_fn=lambda exe: f"/usr/bin/{exe}",
            os_name="posix",
            active_host="antigravity",
        )
        self.assertEqual(reject_opencode["selected"], "antigravity-blind-subagent")
        self.assertEqual(reject_opencode["attempted"][0]["status"], "UNSUPPORTED_READ_ONLY")

        fallback = resolve_qa_runtime(
            ROOT, which_fn=lambda _exe: None, os_name="posix", active_host="antigravity"
        )
        self.assertEqual(fallback["selected"], "antigravity-blind-subagent")
        self.assertEqual(fallback["provenance"], "FRESH_CONTEXT_SAME_HOST")

        manual = resolve_qa_runtime(
            ROOT,
            which_fn=lambda _exe: None,
            os_name="posix",
            active_host="codex",
            active_host_source="LEGACY_FALLBACK_UNSPECIFIED",
        )
        self.assertEqual(manual["selected"], "manual-fresh-session-review")
        self.assertEqual(manual["provenance"], "MANUAL_FRESH_CONTEXT_REQUIRED")

        safe_env = _safe_runtime_environment()
        self.assertEqual(safe_env.get("GIT_TERMINAL_PROMPT"), "0")

    def test_doctor_emits_non_blocking_windows_max_path_warning(self):
        deep_fake = Path("C:/" + ("a/" * 65) + "agent-workbench")
        fake_lint = {"status": "PASS", "elapsed_ms": 1.0, "errors": [], "warnings": []}
        with patch("workbench_core.doctor.Path.resolve", return_value=deep_fake), \
                patch("workbench_core.doctor.detect_layout") as mock_layout, \
                patch("workbench_core.doctor.lint", return_value=fake_lint), \
                patch("workbench_core.doctor.load_runtime_profiles", return_value={"runtimes": {}}):
            mock_layout.return_value = mock_layout
            mock_layout.mode = "oss"
            mock_layout.local_catalog_dir = "skills/local_catalog"
            mock_layout.config_dir = "config"
            report = run_doctor(ROOT, which_fn=lambda _exe: None, os_name="nt")
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["path_warnings"])
        self.assertIn("MAX_PATH", report["path_warnings"][0])

    def test_skills_sync_rejects_non_github_redirect_and_excess_depth(self):
        handler = _SafeGitHubRedirectHandler()
        req = urllib.request.Request("https://github.com/example/repo/archive/main.zip")
        with self.assertRaisesRegex(ValueError, "disallowed archive host"):
            handler.redirect_request(req, None, 302, "Found", {}, "https://127.0.0.1/evil.zip")
        with self.assertRaisesRegex(ValueError, "disallowed archive host"):
            handler.redirect_request(req, None, 302, "Found", {}, "http://github.com/downgrade.zip")

        with tempfile.TemporaryDirectory(prefix=".aw-depth-") as td:
            tmp = Path(td).resolve(strict=True)
            (tmp / "src/workbench_core").mkdir(parents=True)
            (tmp / "config").mkdir(parents=True)
            (tmp / "skills").mkdir(parents=True)
            (tmp / "skills/curated_skill_sources.json").write_bytes(json_bytes({
                "schema_version": 1,
                "sources": [{
                    "id": "deep-ext",
                    "repo": "example/deep-ext",
                    "url": "https://github.com/example/deep-ext",
                    "ref": "main",
                    "license": "MIT",
                    "vendored": False,
                }],
            }))

            class _RedirectResp(io.BytesIO):
                def __init__(self, location):
                    super().__init__(b"")
                    self.status = 302
                    self.code = 302
                    self.reason = "Found"
                    self.msg = "Found"
                    from email.message import Message
                    hdr = Message()
                    hdr["Location"] = location
                    self.headers = hdr
                    self.info = lambda: hdr

            with patch.object(
                urllib.request.HTTPSHandler,
                "https_open",
                return_value=_RedirectResp("https://127.0.0.1/evil.zip"),
            ):
                with self.assertRaisesRegex(ValueError, "disallowed archive host"):
                    sync_curated_source(tmp, "deep-ext")

            class FakeResp:
                def __init__(self, payload):
                    self._payload = payload

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

                def read(self, n=-1):
                    return self._payload[:n] if n >= 0 else self._payload

            too_deep = "/".join(["d"] * (_MAX_PATH_DEPTH + 2)) + "/file.md"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr("deep-ext-main/" + too_deep, "x")
            with self.assertRaisesRegex(ValueError, "exceeds max path depth"):
                sync_curated_source(tmp, "deep-ext", urlopen_fn=lambda *_a, **_kw: FakeResp(buf.getvalue()))


    def test_curated_skills_sync_extracts_cleanly_and_blocks_traversal(self):
        with tempfile.TemporaryDirectory(prefix=".aw-sync-") as td:
            tmp = Path(td).resolve(strict=True)
            (tmp / "src/workbench_core").mkdir(parents=True)
            (tmp / "config").mkdir(parents=True)
            (tmp / "skills").mkdir(parents=True)
            (tmp / "skills/curated_skill_sources.json").write_bytes(json_bytes({
                "schema_version": 1,
                "sources": [{
                    "id": "demo-ext",
                    "repo": "example/demo-ext",
                    "url": "https://github.com/example/demo-ext",
                    "ref": "main",
                    "license": "MIT",
                    "vendored": False,
                }],
            }))

            class FakeResp:
                def __init__(self, payload):
                    self._payload = payload

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

                def read(self, n=-1):
                    return self._payload[:n] if n >= 0 else self._payload

            good_zip = io.BytesIO()
            with zipfile.ZipFile(good_zip, "w") as zf:
                zf.writestr(
                    "demo-ext-main/LICENSE",
                    'MIT License\nPermission is hereby granted, free of charge.\nTHE SOFTWARE IS PROVIDED "AS IS".\n',
                )
                zf.writestr("demo-ext-main/skills/hello/SKILL.md", "---\nname: hello\ndescription: Hi\n---\n")
            res = sync_curated_source(tmp, "demo-ext", urlopen_fn=lambda *_a, **_kw: FakeResp(good_zip.getvalue()))
            self.assertEqual(res["status"], "SYNCED")
            self.assertEqual(res["activation"], "STAGED_ONLY_NOT_AUTO_ROUTED")
            self.assertTrue((tmp / "skills/local_catalog/demo-ext/LOCAL_SYNC_MANIFEST.json").is_file())

            bad_zip = io.BytesIO()
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("demo-ext-main/../../etc/passwd", "x")
            with self.assertRaisesRegex(ValueError, "unsafe relative path"):
                sync_curated_source(tmp, "demo-ext", urlopen_fn=lambda *_a, **_kw: FakeResp(bad_zip.getvalue()))

    def test_runtimes_grandchild_timeout_proxy_filter_lazy_root_and_sync_parsers(self):
        # Early-exit parent leaving sleeping grandchild holding stdout pipe times out cleanly (< 2.5s)
        child_script = (
            "import subprocess, sys; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(15)']); "
            "print('parent-done', flush=True)"
        )
        t0 = time.monotonic()
        with self.assertRaises(TimeoutError):
            runtimes._run_bounded_subprocess(
                [sys.executable, "-B", "-c", child_script],
                cwd=ROOT,
                stdin="",
                env=runtimes._safe_runtime_environment(),
                timeout=0.4,
            )
        elapsed = time.monotonic() - t0
        self.assertLess(elapsed, 3.0, f"timeout cleanup hung for {elapsed:.2f}s")

        # Proxy credential filtering preserves clean proxy and drops user:pass@ proxy
        with patch.dict(os.environ, {
            "HTTP_PROXY": "http://user:secret@proxy.internal:8080",
            "HTTPS_PROXY": "http://proxy.internal:8080",
            "NO_PROXY": "localhost,127.0.0.1",
        }):
            env = runtimes._safe_runtime_environment()
            self.assertNotIn("HTTP_PROXY", env)
            self.assertEqual(env.get("HTTPS_PROXY"), "http://proxy.internal:8080")
            self.assertEqual(env.get("NO_PROXY"), "localhost,127.0.0.1")

        # Lazy _default_core_root resolves cleanly
        self.assertTrue(runtimes._default_core_root().is_dir())

        # sync_capabilities parser hardening
        with self.assertRaisesRegex(ValueError, "command|args|cwd"):
            sync_capabilities.parse_codex_mcp_list_json(json.dumps([
                {"name": "bad", "enabled": True, "transport": {"type": "stdio", "command": ["not", "str"], "args": "bad"}}
            ]))
        parsed_claude = sync_capabilities.parse_claude_mcp_list(
            "my-srv: https://example.com:8443/mcp - ✓ Connected\n"
            "space srv: node server.js - Failed to connect\n"
        )
        self.assertEqual(parsed_claude[0]["name"], "my-srv")
        self.assertEqual(parsed_claude[0]["handshake"], "PROTOCOL_OK")
        self.assertEqual(parsed_claude[1]["name"], "space srv")
        self.assertEqual(parsed_claude[1]["handshake"], "FAILED")
        self.assertNotIn("secret", sync_capabilities._sanitize_mcp_url("user:secret@example.com/api?k=1"))

        # A2-06: Credential-free proxy rejects query/fragment/non-root paths
        self.assertFalse(runtimes._is_credential_free_proxy("HTTPS_PROXY", "https://proxy.example/?token=secret"))
        self.assertFalse(runtimes._is_credential_free_proxy("HTTPS_PROXY", "https://proxy.example/path#frag"))
        self.assertTrue(runtimes._is_credential_free_proxy("HTTPS_PROXY", "https://proxy.example:8080/"))

        # A2-04 & A2-07: URL auth fingerprint rotates identity_hash; Claude disabled status mapped cleanly
        c1 = sync_capabilities.parse_codex_mcp_list_json(json.dumps([{
            "name": "srv", "enabled": True, "transport": {"type": "http", "url": "https://api.example/mcp?token=AAA"},
        }]))
        c2 = sync_capabilities.parse_codex_mcp_list_json(json.dumps([{
            "name": "srv", "enabled": True, "transport": {"type": "http", "url": "https://api.example/mcp?token=BBB"},
        }]))
        self.assertNotEqual(c1[0]["identity_hash"], c2[0]["identity_hash"])
        self.assertNotIn("AAA", json.dumps(c1))
        self.assertNotIn("BBB", json.dumps(c2))

        cl = sync_capabilities.parse_claude_mcp_list("demo: npx -y demo-mcp - disabled\n", observed_date="2026-12-06")
        self.assertEqual(len(cl), 1)
        self.assertFalse(cl[0]["enabled"])
        self.assertEqual(cl[0]["handshake"], "DISABLED")
        self.assertIsNone(cl[0]["verified_at"])

    def test_round4_hardening_regressions(self):
        # 1. Effort allowlist allows xhigh, rejects max/ultra/xhigh-plus, and config-driven model_effort_caps enforces astra+high
        self.assertEqual(runtimes._validate_effort_for_model("gpt-6.2-sol", "xhigh"), "xhigh")
        for bad_effort in ("max", "ultra", "xhigh-plus"):
            with self.assertRaises(ValueError):
                runtimes._validate_effort_for_model("gpt-6.2-sol", bad_effort)
        with self.assertRaises(ValueError):
            runtimes._validate_effort_for_model(
                "gpt-6.2-astra", "high", model_effort_caps={"astra": ["minimal", "low", "medium"]}
            )
        self.assertEqual(
            runtimes._validate_effort_for_model(
                "gpt-6.2-astra", "medium", model_effort_caps={"astra": ["minimal", "low", "medium"]}
            ),
            "medium",
        )

        # 2. resolve_host does not echo raw untrusted host strings
        with self.assertRaises(ValueError) as host_cm:
            host.resolve_host("secret-bad-host-token")
        self.assertNotIn("secret-bad-host-token", str(host_cm.exception))

    def test_skills_sync_eocd_cap_and_confined_lock(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.comment = b"clean zip archive comment"
            zf.writestr("pack-main/SKILL.md", "---\nname: p\ndescription: d\n---\nBody\n")
        files, _, _ = skills_sync.extract_safe_zip(buf.getvalue(), max_files=5, max_total_bytes=4096, strip_common_root=True)
        self.assertIn("SKILL.md", files)

        fake_eocd = struct.pack("<4sHHHHIIH", b"PK\x05\x06", 0, 0, 9999, 9999, 100, 0, 0)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            skills_sync._precheck_zip_central_directory(b"PK\x03\x04" + fake_eocd, raw_entry_cap=300)

        with tempfile.TemporaryDirectory(prefix=".c02-lock-") as td:
            root = Path(td).resolve(strict=True)
            (root / "skills/local_catalog").mkdir(parents=True)
            with skills_sync._confined_sync_lock(root, "skills/local_catalog/.sync-test.lock") as stream:
                self.assertTrue(stream.fileno() >= 0)

    def test_lie_about_zip_size_cannot_bypass_bounds(self):
        bomb = _spoofed_zip_bytes("payload.md", b"A" * (6 * 1024 * 1024), spoofed_size=12)
        with self.assertRaisesRegex(ValueError, "invalid zip archive|exceeds limit|size mismatch"):
            skills_sync.extract_safe_zip(
                bomb, max_files=10, max_total_bytes=1024, max_member_bytes=1024,
            )

        class _FakeStream:
            def __init__(self, chunks):
                self._chunks = list(chunks)
            def __enter__(self):
                return self
            def __exit__(self, *_a):
                return False
            def read(self, _n=-1):
                return self._chunks.pop(0) if self._chunks else b""

        class _FakeArchive:
            def open(self, *_a, **_kw):
                return _FakeStream([b"X" * 600, b"X" * 600])

        fake_info = zipfile.ZipInfo("RETURN_t1.md")
        fake_info.file_size = 12
        with self.assertRaisesRegex(ValueError, "extracted archive size exceeds limit"):
            skills_sync.read_zip_member_bounded(
                _FakeArchive(), fake_info, remaining_total_bytes=800, max_member_bytes=2000
            )
        with self.assertRaisesRegex(ValueError, "extracted archive size exceeds limit"):
            skills_sync.read_zip_member_bounded(
                _FakeArchive(), fake_info, remaining_total_bytes=2000, max_member_bytes=800
            )


def _spoofed_zip_bytes(member_name: str, payload: bytes, *, spoofed_size: int) -> bytes:
    """Create a compressed ZIP archive whose local/central headers claim a tiny spoofed file_size."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(member_name, payload)
    raw = bytearray(buf.getvalue())
    spoof_le = struct.pack("<I", spoofed_size)
    # Patch exact uncompressed-size field in local file header (PK\x03\x04 + 22) and central dir (PK\x01\x02 + 24).
    assert raw[:4] == b"PK\x03\x04"
    raw[22:26] = spoof_le
    cd_pos = raw.find(b"PK\x01\x02")
    assert cd_pos != -1
    raw[cd_pos + 24:cd_pos + 28] = spoof_le
    return bytes(raw)
