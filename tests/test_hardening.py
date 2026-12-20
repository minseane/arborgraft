import json
import os
from pathlib import Path
import re
import shutil
import sys
import stat
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import catalog, doctor, frontmatter, host, layout, linter, loader, paths, retrieval, router, runtimes, sync_capabilities
LAYOUT = layout.detect_layout(ROOT)


MIT_LICENSE_TEXT = (
    "MIT License\n\nCopyright (c) 2026 Example\n\n"
    "Permission is hereby granted, free of charge, to any person obtaining a copy.\n"
    'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.\n'
)


def _make_oss_base(root: Path):
    for rel in (
        "src/workbench_core",
        "config",
        "docs/assets",
        "skills/core/demo",
        "presets",
        "skills/third-party",
        "skills/registry",
        "workspaces",
        "tests",
    ):
        (root / rel).mkdir(parents=True, exist_ok=True)
    (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
    (root / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
    (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (root / "README.md").write_text("# README\n" + ("line\n" * 150), encoding="utf-8")
    (root / "docs/architecture.md").write_text("# Arch\n", encoding="utf-8")
    (root / "config/harness_surfaces.json").write_bytes(paths.json_bytes({
        "schema_version": 1,
        "surfaces": {
            "LOCKED": ["LICENSE"],
            "EDITABLE": ["docs/**", "tests/**"],
            "APPEND_ONLY": ["notes/**"],
            "HUMAN_CONTROLLED": ["config/*.json"],
        },
    }))
    for cname in ("plugin_registry", "mcp_registry", "cli_registry"):
        (root / f"config/{cname}.json").write_bytes(paths.json_bytes({
            "schema_version": 2 if cname == "mcp_registry" else 1,
            "totals": {},
            "entries": [],
        }))
    (root / "config/runtime_profiles.json").write_bytes(paths.json_bytes({
        "schema_version": 1,
        "qa_fallback_order": ["codex"],
        "forbidden_opaque_aliases": [],
        "model_effort_caps": {},
        "runtimes": {"codex": {"executable_nt": "codex.cmd", "executable_posix": "codex", "timeout": 10}},
    }))
    (root / "skills/core/demo/SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo MIT skill\nlicense: MIT\n---\nBody\n",
        encoding="utf-8",
    )
    (root / "skills/curated_skill_sources.json").write_bytes(paths.json_bytes({
        "schema_version": 1,
        "sources": [{
            "id": "demo-pack",
            "repo": "example/demo-pack",
            "url": "https://github.com/example/demo-pack",
            "ref": "main",
            "license": "MIT",
            "vendored": False,
        }],
    }))

class HardeningTests(unittest.TestCase):
    def test_mit_permissive_only(self):
        with tempfile.TemporaryDirectory(prefix=".v142-mit-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)

            # Valid MIT baseline succeeds
            payload = catalog.build_oss(root)
            self.assertEqual(payload["counts"]["canonical"], 1)

            # Root AGPL-3.0 rejected
            (root / "LICENSE").write_text(
                "GNU AFFERO GENERAL PUBLIC LICENSE\nVersion 3, 19 November 2007\nTERMS AND CONDITIONS\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "disallowed copyleft"):
                catalog.build_oss(root)
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")

            # Core skill AGPL-3.0 rejected
            (root / "skills/core/demo/SKILL.md").write_text(
                "---\nname: demo\ndescription: Demo\nlicense: AGPL-3.0\n---\nBody\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "approved OSS license"):
                catalog.build_oss(root)
            (root / "skills/core/demo/SKILL.md").write_text(
                "---\nname: demo\ndescription: Demo\nlicense: MIT\n---\nBody\n",
                encoding="utf-8",
            )

    def test_licenses_and_retrieval(self):
        with tempfile.TemporaryDirectory(prefix=".v142-fl1-lic-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)
            (root / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")

            # S5-03: MIT pack with GPL-3.0-only or AGPL-3.0-only in NOTICE rejected
            for bad_spdx in ("GPL-3.0-only", "AGPL-3.0-only"):
                pack = root / f"skills/third-party/notice-{bad_spdx.lower()}"
                pack.mkdir(parents=True)
                (pack / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
                (pack / "NOTICE").write_text(f"Bundled dep: SPDX-License-Identifier: {bad_spdx}\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "disallowed license notice"):
                    catalog.verify_upstream_license(pack)
                shutil.rmtree(pack)

            # S5-02: third-party SKILL.md declaring AGPL-3.0 inside MIT pack rejected; LICENSE.txt pointer in Apache-2.0 passes
            bad_tp = root / "skills/third-party/tp-bad/bad-skill"
            bad_tp.mkdir(parents=True)
            (bad_tp.parent / "LICENSE").write_text(MIT_LICENSE_TEXT, encoding="utf-8")
            (bad_tp / "SKILL.md").write_text(
                "---\nname: bad-skill\ndescription: Bad\nlicense: AGPL-3.0\n---\nBody\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "disallowed skill frontmatter license"):
                catalog.build_oss(root)
            shutil.rmtree(bad_tp.parent)

            ok_ap = root / "skills/third-party/tp-apache/good-skill"
            ok_ap.mkdir(parents=True)
            (ok_ap.parent / "LICENSE.txt").write_text(
                "Apache License\nVersion 2.0, January 2004\n"
                "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\n",
                encoding="utf-8",
            )
            (ok_ap / "SKILL.md").write_text(
                "---\nname: good-skill\ndescription: Good\nlicense: Complete terms in LICENSE.txt\n---\nBody\n",
                encoding="utf-8",
            )
            built = catalog.build_oss(root)
            self.assertIn("good-skill", [r["id"] for r in built["canonical"]])

        # S5-05 & S5-06: acronym plural + news preservation + finite-verb comma clause break
        self.assertEqual(retrieval.words("APIs API news"), ["api", "api", "news"])
        pos_words = retrieval.words(retrieval.positive_query("without dependencies, Python builds and tests pass"))
        for expected in ("python", "build", "test", "pass"):
            self.assertIn(expected, pos_words)
        self.assertEqual(retrieval.words(retrieval.positive_query("skip code review, unit tests and release notes")), [])


    def test_rejects_duplicate_json_keys_across_authoritative_readers(self):
        with tempfile.TemporaryDirectory(prefix=".c01-q15-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)
            dup_top = '{"schema_version":1,"schema_version":1,"projects":[]}'
            (root / "dup.json").write_text(dup_top, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                paths.read_json(root, "dup.json")
            # Duplicate key in runtime_profiles.local.json
            (root / "config/runtime_profiles.local.json").write_text(
                '{"schema_version":1,"runtimes":{"codex":{"timeout":30,"timeout":60}}}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                runtimes.load_runtime_profiles(root, include_local=True)

    def test_unified_regular_file_and_hardlink_confinement(self):
        with tempfile.TemporaryDirectory(prefix=".c01-q14-") as td:
            base = Path(td).resolve(strict=True)
            ws = base / "ws"
            ws.mkdir()
            normal = ws / "ok.json"
            normal.write_text('{"ok": true}\n', encoding="utf-8")
            self.assertEqual(paths.read_json(ws, "ok.json"), {"ok": True})

            # External hardlink must be rejected by safe_path / stable_read / read_json
            outside = base / "secret.json"
            outside.write_text('{"secret": 1}\n', encoding="utf-8")
            hardlinked = ws / "linked.json"
            try:
                os.link(outside, hardlinked)
            except OSError as exc:
                self.skipTest(f"hardlinks unavailable: {exc}")
            with self.assertRaisesRegex(ValueError, "hard-link"):
                paths.safe_path(ws, "linked.json")
            with self.assertRaisesRegex(ValueError, "hard-link"):
                paths.stable_read(ws, "linked.json")
            with self.assertRaisesRegex(ValueError, "hard-link"):
                paths.read_json(ws, "linked.json")

            # Recognized atomic temporary alias (.tmp / .integrating) with st_nlink == 2 is allowed
            target = ws / "atomic.json"
            target.write_text('{"v": 1}\n', encoding="utf-8")
            tmp_alias = ws / "atomic.json.tmp"
            os.link(target, tmp_alias)
            try:
                self.assertEqual(paths.read_json(ws, "atomic.json"), {"v": 1})
                self.assertEqual(paths.safe_path(ws, "atomic.json.tmp"), tmp_alias.resolve())
            finally:
                tmp_alias.unlink(missing_ok=True)

            # Non-regular file (simulated FIFO) is rejected before open()
            fifo_cand = ws / "pipe.dat"
            fifo_cand.write_bytes(b"placeholder")
            orig_lstat = Path.lstat

            class _FakeFifoStat:
                st_mode = stat.S_IFIFO | 0o600
                st_nlink = 1
                st_file_attributes = 0

            def fake_lstat(self_path):
                if self_path.name == "pipe.dat":
                    return _FakeFifoStat()
                return orig_lstat(self_path)

            with patch.object(Path, "lstat", fake_lstat):
                with self.assertRaisesRegex(ValueError, "non-regular"):
                    paths.stable_read(ws, "pipe.dat")

    def test_malformed_local_configs_fail_closed_without_attribute_error_or_secret_leak(self):
        with tempfile.TemporaryDirectory(prefix=".c01-q07-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)
            secret_marker = "sk-" + "supersecretvalue1234567890"

            bad_runtime_payloads = (
                "[]",
                '"scalar"',
                json.dumps({"schema_version": True, "runtimes": {}}),
                json.dumps({"schema_version": 1, "runtimes": ["codex"]}),
                json.dumps({"schema_version": 1, "runtimes": {"codex": ["bad"]}}),
                '{"broken": "' + secret_marker,
            )
            rt_local = root / "config/runtime_profiles.local.json"
            for payload in bad_runtime_payloads:
                rt_local.write_text(payload, encoding="utf-8")
                with self.assertRaises(ValueError) as ctx:
                    runtimes.load_runtime_profiles(root, include_local=True)
                msg = str(ctx.exception)
                self.assertIn("config/runtime_profiles.local.json:", msg)
                self.assertNotIn(secret_marker, msg)
            # Portable mode still succeeds while malformed local override exists
            self.assertIn("codex", runtimes.load_runtime_profiles(root, include_local=False)["runtimes"])
            rt_local.unlink()

            for kind in ("plugin", "mcp", "cli"):
                local_file = root / f"config/{kind}_registry.local.json"
                for bad in (
                    "[]",
                    "{}",
                    json.dumps({"schema_version": 1, "entries": {"not": "list"}}),
                    json.dumps({"schema_version": 1, "entries": ["not-dict"]}),
                    json.dumps({"schema_version": True, "entries": [], "totals": {}}),
                    json.dumps({"schema_version": 2 if kind == "mcp" else 1, "entries": [{"host": "codex", "name": "s", "executable": "codex", "enabled": True, "type": ["stdio"], "handshake": ["VERIFIED"], "version_status": ["OBSERVED"]}], "totals": {}}),
                    '{"broken": "' + secret_marker,
                ):
                    local_file.write_text(bad, encoding="utf-8")
                    with self.assertRaises(ValueError) as ctx:
                        host.inventory(root, include_local=True)
                    msg = str(ctx.exception)
                    self.assertIn(f"config/{kind}_registry.local.json:", msg)
                    self.assertNotIn(secret_marker, msg)
                # Portable ignores malformed local file
                self.assertIn(kind, host.inventory(root, include_local=False))
                local_file.unlink()

    def test_pinned_linked_text_reference_hashes_and_mutation_refusal(self):
        with tempfile.TemporaryDirectory(prefix=".c01-q08-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)
            sdir = root / "skills/core/demo"
            (sdir / "SKILL.md").write_text(
                "---\nname: demo\ndescription: Sample skill with linked doc.\nlicense: MIT\n---\n"
                "See [guide](guide.md) and ignore `scripts/run.py`.\n",
                encoding="utf-8",
            )
            (sdir / "guide.md").write_text("# Linked Guide v1\n", encoding="utf-8")
            (sdir / "scripts").mkdir(parents=True, exist_ok=True)
            (sdir / "scripts/run.py").write_text("print('not hashed')\n", encoding="utf-8")

            catalog.write_oss_registry(root)
            idx = json.loads((root / catalog.OSS_REGISTRY).read_text(encoding="utf-8"))
            compact = json.loads((root / catalog.OSS_COMPACT_REGISTRY).read_text(encoding="utf-8"))

            entry = idx["canonical"][0]
            self.assertIn("guide.md", entry["reference_hashes"])
            self.assertNotIn("scripts/run.py", entry["reference_hashes"])
            self.assertNotIn("reference_hashes", compact["skills"][0])

            # Route carries reference_hashes -> load succeeds when unmodified
            dec = router.route(idx, "demo", host="codex")
            self.assertEqual(dec["status"], "SELECTED")
            loaded = loader.load(root, dec["primary"], approved_roots=["skills/core"], references=["guide.md"])
            self.assertEqual(len(loaded["references"]), 1)

            # Legacy OSS selection missing reference_hashes fails closed when loading a linked reference
            legacy_sel = {k: v for k, v in dec["primary"].items() if k != "reference_hashes"}
            with self.assertRaisesRegex(ValueError, "missing pinned reference_hashes"):
                loader.load(root, legacy_sel, approved_roots=["skills/core"], references=["guide.md"])

            # Mutating linked reference fails closed with hash mismatch!
            (sdir / "guide.md").write_text("# Tampered Guide!\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                loader.load(root, dec["primary"], approved_roots=["skills/core"], references=["guide.md"])

    def test_linter_regex_escaping_fail_closed_and_expanded_surfaces(self):
        with tempfile.TemporaryDirectory(prefix=".c03-lint-") as td:
            root = Path(td).resolve(strict=True)
            _make_oss_base(root)

            # Regex metacharacters in domain_terms compile safely and match accurately
            (root / "config/private_leak_rules.local.json").write_bytes(paths.json_bytes({
                "schema_version": 1,
                "domain_terms": ["c++", ".internal", "[unclosed"],
                "oss_private_terms": ["secret-org.corp"],
                "protected_branches": [],
            }))
            dom_re, priv_re, _ = linter._load_leak_rules(root, include_local=True)
            self.assertIsNotNone(dom_re.search("Built in c++ code"))
            self.assertIsNotNone(dom_re.search("host api.internal ready"))
            self.assertIsNotNone(dom_re.search("literal [unclosed token"))
            self.assertIsNotNone(priv_re.search("https://secret-org.corp/repo"))

            # Expanded OSS surfaces: presets/, .agents/, .opencode/, skills/**/*.py
            (root / "presets/leak.md").write_text("secret-org.corp\n", encoding="utf-8")
            (root / ".agents/skills/x").mkdir(parents=True)
            (root / ".agents/skills/x/SKILL.md").write_text("C:/Us" + "ers/bob/file\n", encoding="utf-8")
            (root / "skills/third-party/demo-pack/demo-tp").mkdir(parents=True)
            (root / "skills/third-party/demo-pack/demo-tp/run.py").write_text("token = 'ghp_" + ("B" * 24) + "'\n", encoding="utf-8")
            rep_leak = linter.lint(root, portable=False)
            self.assertEqual(rep_leak["status"], "FAIL")
            errs = "\n".join(rep_leak["errors"])
            self.assertIn("presets/leak.md", errs)
            self.assertIn(".agents/skills/x/SKILL.md", errs)
            self.assertIn("run.py", errs)

            # Corrupt private_leak_rules.local.json fails CLOSED in both L03 and L08
            (root / "config/private_leak_rules.local.json").write_text("{corrupt json", encoding="utf-8")
            rep_bad = linter.lint(root, portable=False)
            l03 = next(c for c in rep_bad["checks"] if c["id"] == "L03_REGISTRY_INVARIANTS")
            l08 = next(c for c in rep_bad["checks"] if c["id"] == "L08_SECRET_PII_AND_PORTABILITY_GUARD")
            self.assertEqual(l03["status"], "FAIL")
            self.assertEqual(l08["status"], "FAIL")

    def test_engine_hardening_regressions(self):
        # 1. discover_repo_root negative outside repo without WORKBENCH_ROOT
        with tempfile.TemporaryDirectory(prefix=".c03-noroot-") as td:
            fake_mod = Path(td).resolve(strict=True) / "site-packages/workbench_core/cli.py"
            fake_mod.parent.mkdir(parents=True)
            fake_mod.write_text("", encoding="utf-8")
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                with patch.dict(os.environ, {}, clear=False):
                    os.environ.pop("WORKBENCH_ROOT", None)
                    with self.assertRaisesRegex(ValueError, "unable to locate (?:ArborGraft/)?APWU repository root"):
                        layout.discover_repo_root(fake_mod)
            finally:
                os.chdir(old_cwd)

        # 2. loader._link_paths preserves nested 4-space list links & wrapped continuations, skips 4-space code blocks
        md_bytes = (
            "1. Parent item\n"
            "    wrapped continuation [Wrapped](refs/wrapped.md)\n"
            "    - Nested ref: [Nested](refs/nested.md)\n"
            "\n"
            "    plain indented code [Ignored](refs/ignored.md)\n"
            "    - [CodeBullet](refs/codebullet.md)\n"
        ).encode("utf-8")
        found_links = loader._link_paths(md_bytes)
        self.assertIn("refs/wrapped.md", found_links)
        self.assertIn("refs/nested.md", found_links)
        self.assertNotIn("refs/ignored.md", found_links)
        self.assertNotIn("refs/codebullet.md", found_links)

        # 3. retrieval silent-e stemmer & unified comma-negation
        self.assertEqual(retrieval._stem("routing"), retrieval._stem("route"))
        self.assertEqual(retrieval._stem("creating"), retrieval._stem("create"))
        self.assertEqual(retrieval._stem("saving"), retrieval._stem("save"))
        self.assertNotEqual(retrieval._stem("paste"), retrieval._stem("past"))
        self.assertIn("check", retrieval.words(retrieval.positive_query("audit security without slow mocks, check auth")))
        self.assertEqual(retrieval.words(retrieval.positive_query("skip code review, unit tests and release notes")), [])
        self.assertEqual(
            retrieval.words(retrieval.positive_query("without OCR, translation, or cleanup; audit files")),
            ["audit", "file"],
        )
        self.assertIn("summarize", retrieval.words(retrieval.positive_query("skip OCR, summarize the report")))
        self.assertIn("dịch", retrieval.words(retrieval.positive_query("không dùng OCR, dịch tài liệu")))

        # 4. router ambiguous_candidates only on actual tie
        reg_tie = {
            "schema_version": 2,
            "exclusions": [],
            "candidates": [],
            "variants": [],
            "canonical": [
                {
                    "id": "alpha-audit",
                    "name": "alpha-audit",
                    "description": "Audit API security endpoints",
                    "partition": "third-party",
                    "status": "canonical",
                    "route_enabled": True,
                    "lifecycle_tier": "ACTIVE",
                    "project_scopes": ["GENERAL"],
                },
                {
                    "id": "beta-audit",
                    "name": "beta-audit",
                    "description": "Audit API security endpoints",
                    "partition": "third-party",
                    "status": "canonical",
                    "route_enabled": True,
                    "lifecycle_tier": "ACTIVE",
                    "project_scopes": ["GENERAL"],
                },
            ],
        }
        tie_res = router.route(reg_tie, "audit API security endpoints")
        self.assertEqual(tie_res["status"], "NEEDS_REVIEW")
        self.assertEqual(tie_res["ambiguous_candidates"], ["alpha-audit", "beta-audit"])

        # 5. sync_capabilities ANSI strip + status-suffix split (including ' - ' inside status parens)
        out = (
            "\x1b[32mdemo\x1b[0m: npx -y my-server - extra-arg - \x1b[32m✓ Connected\x1b[0m\n"
            "http-srv: https://localhost:8080/mcp - Connected (HTTP - healthy)\n"
        )
        parsed = sync_capabilities.parse_claude_mcp_list(out, observed_date="2026-12-05")
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["name"], "demo")
        self.assertEqual(parsed[0]["handshake"], "PROTOCOL_OK")
        self.assertEqual(parsed[1]["name"], "http-srv")
        self.assertEqual(parsed[1]["handshake"], "PROTOCOL_OK")
        self.assertEqual(parsed[1]["type"], "http")

        # 6. host detection for Windsurf, Roo Code, Cline + falsy flag rejection + dot-prefix _match_surface
        self.assertEqual(host.resolve_host(None, env={"WINDSURF_PID": "123"}), ("vscode", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"TERM_PROGRAM": "Windsurf"}), ("vscode", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"ROO_CODE_IPC_SOCKET": "/tmp/roo"}), ("vscode", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"CLINE_ACTIVE": "1"}), ("vscode", "DETECTED_ENV"))
        self.assertEqual(
            host.resolve_host(None, env={"CLINE_ACTIVE": "false", "VSCODE_ROO_CODE": "0"}),
            ("codex", "LEGACY_FALLBACK_UNSPECIFIED"),
        )
        self.assertTrue(linter._match_surface(".agents/skills/arborgraft-new/SKILL.md", [".agents/**"]))

        # 7. atomic_replace_with_retry on transient Windows PermissionError
        calls = {"n": 0}
        def flaky_replace(src, dst):
            calls["n"] += 1
            if calls["n"] < 3:
                err = PermissionError(13, "locked")
                err.winerror = 32
                raise err
        with patch.object(paths.time, "sleep"):
            paths.atomic_replace_with_retry(
                "a", "b", replace_fn=flaky_replace, retries=4, delay_s=0.001, os_name="nt"
            )
        self.assertEqual(calls["n"], 3)

        # Retrieval NFKC + comma-noun break + 4-letter plural stem + list negation preserved
        self.assertEqual(retrieval.words(retrieval.positive_query("skip code review, unit tests and release notes")), [])
        pos_noun = retrieval.words(retrieval.positive_query("without external dependencies, python unittest suite should run fast"))
        self.assertIn("python", pos_noun)
        self.assertIn("unittest", pos_noun)
        self.assertEqual(retrieval._stem("bugs"), "bug")
        self.assertEqual(retrieval._stem("logs"), "log")
        self.assertEqual(retrieval._stem("cookies"), "cookie")
        self.assertEqual(retrieval._stem("series"), "series")

        # S4-09: frontmatter.parse handles multibyte UTF-8 split at byte 65536 in body
        fm_header = b"---\nname: utf8-split\ndescription: Valid frontmatter\n---\n"
        pad_len = frontmatter._MAX_FRONTMATTER_BYTES - len(fm_header) - 1
        body_payload = fm_header + (b"a" * pad_len) + "ệ".encode("utf-8") + b"\n"
        parsed_fm = frontmatter.parse(body_payload)
        self.assertEqual(parsed_fm["name"], "utf8-split")
        self.assertFalse(any(not iss.startswith("missing:") for iss in parsed_fm["issues"]))

        # S4-10: deeply nested JSON triggers RecursionError finding rather than crashing linter
        deep_json = ("[" * 5000) + ("]" * 5000)
        deep_hits = linter.scan_text_for_leaks(deep_json, is_json=True)
        self.assertTrue(any("JSON_RECURSION_LIMIT" in h for h in deep_hits), deep_hits)

    def test_doctor_opt_in_check_update_git_vs_zip_and_offline_safety(self):
        # 1. Default doctor performs zero upstream update network calls
        base_rep = doctor.run_doctor(ROOT, which_fn=lambda _e: None, portable=True)
        self.assertNotIn("update_check", base_rep)

        # 2. Safe redirect handler blocks non-GitHub redirect targets
        handler = doctor._SafeGitHubApiRedirectHandler()
        req = urllib.request.Request("https://api.github.com/repos/example/app/releases/latest")
        with self.assertRaisesRegex(ValueError, "disallowed GitHub update redirect target"):
            handler.redirect_request(req, None, 302, "Found", {}, "https://127.0.0.1/evil")
        with self.assertRaisesRegex(ValueError, "disallowed GitHub update redirect target"):
            handler.redirect_request(req, None, 302, "Found", {}, "http://github.com/downgrade")

        with tempfile.TemporaryDirectory(prefix=".c02-upd-") as td:
            oss = Path(td).resolve(strict=True)
            _make_oss_base(oss)
            (oss / "pyproject.toml").write_text(
                '[project]\nname = "example-app"\nversion = "1.4.0"\n\n'
                '[project.urls]\nRepository = "https://github.com/example/example-app"\n',
                encoding="utf-8",
            )

            # 3. zip_extract install mode detects update and guides safe sibling-folder migration
            rep_zip = doctor.run_doctor(
                oss,
                which_fn=lambda _e: None,
                portable=True,
                check_update=True,
                update_fetch_fn=lambda url, timeout=5: {
                    "tag_name": "v1.5.0",
                    "html_url": "https://github.com/example/example-app/releases/tag/v1.5.0",
                },
            )
            self.assertEqual(rep_zip["status"], "PASS", rep_zip["lint"]["errors"])
            up_zip = rep_zip["update_check"]
            self.assertEqual(up_zip["status"], "UPDATE_AVAILABLE")
            self.assertEqual(up_zip["install_mode"], "zip_extract")
            self.assertTrue(up_zip["update_available"])
            self.assertFalse(up_zip["auto_applied"])
            self.assertTrue(any("sibling directory" in s for s in up_zip["safe_upgrade_steps"]))

            rep_same = doctor.run_doctor(
                oss,
                which_fn=lambda _e: None,
                portable=True,
                check_update=True,
                update_fetch_fn=lambda url, timeout=5: {"tag_name": "v1.4.0"},
            )
            self.assertEqual(rep_same["update_check"]["status"], "UP_TO_DATE")
            self.assertFalse(rep_same["update_check"]["update_available"])

            def _offline(_url, timeout=5):
                raise urllib.error.URLError("offline")

            rep_off = doctor.run_doctor(
                oss, which_fn=lambda _e: None, portable=True, check_update=True, update_fetch_fn=_offline
            )
            self.assertEqual(rep_off["status"], "PASS")
            self.assertEqual(rep_off["update_check"]["status"], "OFFLINE_OR_UNREACHABLE")
            self.assertFalse(rep_off["update_check"]["update_available"])

            # Prerelease SemVer compares cleanly (1.4.0-rc.1 < 1.4.0) & RecursionError returns sanitized detail
            (oss / "pyproject.toml").write_text(
                '[project]\nname = "example"\nversion = "1.4.0-rc.1"\n'
                '[project.urls]\nRepository = "https://github.com/example/example-app"\n',
                encoding="utf-8",
            )
            rep_pre = doctor.run_doctor(
                oss, which_fn=lambda _e: None, portable=True, check_update=True,
                update_fetch_fn=lambda url, timeout=5: {"tag_name": "v1.4.0"},
            )
            self.assertEqual(rep_pre["update_check"]["status"], "UPDATE_AVAILABLE")
            self.assertTrue(rep_pre["update_check"]["update_available"])

            def _deep_recur(_url, timeout=5):
                raise RecursionError("secret_key_should_not_leak")

            rep_rec = doctor.run_doctor(
                oss, which_fn=lambda _e: None, portable=True, check_update=True, update_fetch_fn=_deep_recur
            )
            self.assertEqual(rep_rec["update_check"]["status"], "OFFLINE_OR_UNREACHABLE")
            self.assertEqual(rep_rec["update_check"]["detail"], "invalid release metadata json")
            self.assertNotIn("secret_key_should_not_leak", json.dumps(rep_rec))

            # 4. git_clone install mode guides git pull --ff-only
            (oss / ".git").mkdir()
            rep_git = doctor.run_doctor(
                oss,
                which_fn=lambda _e: None,
                portable=True,
                check_update=True,
                update_fetch_fn=lambda url, timeout=5: {
                    "tag_name": "v1.5.0",
                    "html_url": "https://github.com/example/example-app/releases/tag/v1.5.0",
                },
            )
            self.assertEqual(rep_git["update_check"]["install_mode"], "git_clone")
            self.assertTrue(any("git pull --ff-only" in s for s in rep_git["update_check"]["safe_upgrade_steps"]))

    def test_doctor_semver_prerelease_precedence_and_sanitized_errors(self):
        p_rc1 = doctor._parse_semver("v1.4.0-rc.1+build.9")
        p_huge = doctor._parse_semver("1.4.0-" + ("9" * 5000))
        p_rel = doctor._parse_semver("1.4.0")
        p_next = doctor._parse_semver("1.4.1-alpha.1")
        self.assertLess(doctor._compare_semver(p_rc1, p_rel), 0)
        self.assertLess(doctor._compare_semver(p_huge, p_rel), 0)
        self.assertLess(doctor._compare_semver(p_rel, p_next), 0)
        self.assertEqual(doctor._compare_semver(p_rel, doctor._parse_semver("1.4.0+meta")), 0)

        with tempfile.TemporaryDirectory(prefix=".c02-doc-err-") as td:
            oss = Path(td).resolve(strict=True)
            _make_oss_base(oss)
            (oss / "pyproject.toml").write_text(
                '[project]\nname = "example"\nversion = "1.4.0"\n'
                '[project.urls]\nRepository = "https://github.com/example/example-app"\n',
                encoding="utf-8",
            )
            rep_dup = doctor.check_upstream_update(
                oss,
                fetch_fn=lambda _u, timeout=5: '{"sensitive_key": 1, "sensitive_key": 2}',
            )
            self.assertEqual(rep_dup["status"], "OFFLINE_OR_UNREACHABLE")
            self.assertEqual(rep_dup["detail"], "invalid release metadata json")
            self.assertNotIn("sensitive_key", json.dumps(rep_dup))

    def test_negation_keeps_requests_and_list_boundaries(self):
        for prefix in ("đừng dùng", "tránh dùng", "bỏ qua", "không xài", "cấm dùng",
                       "ngoại trừ", "thay vì dùng", "instead of", "except", "not using", "no"):
            self.assertFalse(retrieval.words(retrieval.positive_query(prefix + " python-testing")), prefix)
        for prefix in ("đừng quên", "đừng bỏ qua", "don't forget", "don’t skip", "do not skip"):
            self.assertEqual(retrieval.words(retrieval.positive_query(prefix + " python testing")),
                             ["python", "test"], prefix)
        for query in ("don't forget to skip python testing", "đừng quên bỏ qua python testing",
                      "avoid python-testing and data-cleaning"):
            self.assertFalse(retrieval.words(retrieval.positive_query(query)), query)
        self.assertIn("validate", retrieval.positive_query("avoid data-cleaning and validate tabular data"))
        self.assertIn("python", retrieval.positive_query("thay vì dùng data-cleaning, hãy python testing"))

    def test_negation_frontmatter_semver_and_header_identity(self):
        # 1. Negation strips 'please' clauses & Vietnamese negation, frontmatter bounds huge bodies
        self.assertEqual(retrieval.words(retrieval.positive_query("do not please generate slides")), [])
        self.assertEqual(retrieval.words(retrieval.positive_query("không dùng slides nhưng python")), ["python"])
        huge_md = (
            b"---\nname: ok\ndescription: fast\nlicense: MIT\n"
            b"compatibility: cli\nallowed-tools: [read]\nmetadata:\n  version: \"1.0\"\n---\n"
            + (b"body line\n" * 20000)
        )
        parsed = frontmatter.parse(huge_md)
        self.assertEqual(parsed["name"], "ok")
        self.assertEqual(parsed["issues"], [])

        # 2. Doctor >64-digit SemVer major returns None cleanly (no uncaught ValueError)
        self.assertIsNone(doctor._parse_semver(("9" * 100) + ".0.0"))

        # 3. sync_capabilities hashes transport auth headers so header changes rotate identity_hash
        cfg_a = json.dumps([{"name": "s1", "enabled": True, "transport": {"type": "http", "url": "https://api.example.com/mcp", "headers": {"X-Auth": "a"}}}])
        cfg_b = json.dumps([{"name": "s1", "enabled": True, "transport": {"type": "http", "url": "https://api.example.com/mcp", "headers": {"X-Auth": "b"}}}])
        h_a = sync_capabilities.parse_codex_mcp_list_json(cfg_a)[0]["identity_hash"]
        h_b = sync_capabilities.parse_codex_mcp_list_json(cfg_b)[0]["identity_hash"]
        self.assertNotEqual(h_a, h_b)

    def test_markdown_link_integrity(self):
        # 2. Verify all relative Markdown links resolve to real files on disk
        link_re = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)")
        if LAYOUT.mode == "oss":
            md_files = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md")), *sorted((ROOT / "presets").rglob("*.md"))]
        else:
            md_files = [ROOT / "README.md", *sorted((ROOT / "01_ARCHITECTURE").glob("*.md"))]
        broken = []
        for md in md_files:
            if not md.is_file():
                continue
            visible = re.sub(r"```[\s\S]*?```", "", md.read_text(encoding="utf-8-sig"))
            for target in link_re.findall(visible):
                if target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                    continue
                rel_part = target.split("#", 1)[0]
                if not rel_part or "<" in rel_part or ">" in rel_part:
                    continue
                resolved = (md.parent / rel_part).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(ROOT).as_posix()} -> {target}")
        self.assertEqual(broken, [], f"broken relative Markdown links: {broken}")
