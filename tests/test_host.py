import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import cli, doctor, host, paths, sync_capabilities


class HostTests(unittest.TestCase):
    def test_transparent_host_resolution_and_doctor_detection(self):
        clean_env = {}
        self.assertEqual(host.resolve_host(None, env=clean_env), ("codex", "LEGACY_FALLBACK_UNSPECIFIED"))
        self.assertEqual(host.resolve_host("antigravity", env=clean_env), ("antigravity", "EXPLICIT_CLI"))
        self.assertEqual(host.resolve_host(None, env={"WORKBENCH_HOST": "opencode"}), ("opencode", "ENV_WORKBENCH_HOST"))
        self.assertEqual(host.resolve_host(None, env={"ANTIGRAVITY_AGENT": "1"}), ("antigravity", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"OPENCODE_SESSION": "s1"}), ("opencode", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"CODEX_CI": "1"}), ("codex", "DETECTED_ENV"))
        self.assertEqual(host.resolve_host(None, env={"CLAUDECODE": "1"}), ("claude-code", "DETECTED_ENV"))
        with self.assertRaisesRegex(ValueError, "invalid WORKBENCH_HOST"):
            host.resolve_host(None, env={"WORKBENCH_HOST": "unknown-ide"})

        clean_env = {
            k: v for k, v in os.environ.items()
            if k in {"HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "SYSTEMROOT", "PATH"}
        }
        with patch.dict(os.environ, {**clean_env, "ANTIGRAVITY_AGENT": "1"}, clear=True):
            doc = doctor.run_doctor(ROOT, portable=True, which_fn=lambda _e: None)
            self.assertEqual(doc["detected_host"], "antigravity")
            self.assertEqual(doc["detected_host_source"], "DETECTED_ENV")

        # CLI route surfaces host_source & advisory warning on unspecified fallback
        with patch.dict(os.environ, clean_env, clear=True):
            routed, code = cli.dispatch(cli.parser().parse_args(["route", "poka-yoke"]))
            self.assertEqual(code, 0)
            self.assertEqual(routed["status"], "SELECTED")
            self.assertEqual(routed["host"], "codex")
            self.assertEqual(routed["host_source"], "LEGACY_FALLBACK_UNSPECIFIED")
            self.assertTrue(any(w["reason"] == "HOST_FALLBACK_UNSPECIFIED" for w in routed["warnings"]))
            self.assertTrue(any(w["reason"] == "HOST_FALLBACK_UNSPECIFIED" for w in routed["plan"]["host_warnings"]))

        with patch.dict(os.environ, clean_env, clear=True):
            routed_exp, _ = cli.dispatch(cli.parser().parse_args(["route", "poka-yoke", "--host", "antigravity"]))
            self.assertEqual(routed_exp["host"], "antigravity")
            self.assertEqual(routed_exp["host_source"], "EXPLICIT_CLI")
            self.assertFalse(any(w["reason"] == "HOST_FALLBACK_UNSPECIFIED" for w in routed_exp["warnings"]))

    def test_cli_registry_role_and_optional_domain_utility_clis(self):
        with tempfile.TemporaryDirectory(prefix=".apwu-role-") as td:
            root = Path(td).resolve(strict=True)
            cfg = root / "03_CAPABILITY_ROUTING/config"
            cfg.mkdir(parents=True)
            (cfg / "plugin_registry.json").write_bytes(paths.json_bytes({
                "schema_version": 1, "totals": {}, "entries": [],
            }))
            (cfg / "mcp_registry.json").write_bytes(paths.json_bytes({
                "schema_version": 2, "totals": {}, "entries": [],
            }))
            (cfg / "cli_registry.json").write_bytes(paths.json_bytes({
                "schema_version": 1,
                "entries": [
                    {"host": "antigravity", "executable": "agy.exe", "version": "1.5.20", "version_status": "OBSERVED", "evidence": "ok", "role": "agent_runtime"},
                    {"host": "system", "executable": "python", "version": "3.13", "version_status": "OBSERVED", "evidence": "ok", "role": "system_base"},
                    {"host": "utility", "executable": "nlm.exe", "version": None, "version_status": "NOT_FOUND_OR_FAILED", "evidence": "optional", "role": "domain_utility"},
                    {"host": "system", "executable": "git", "version": "2.55", "version_status": "OBSERVED", "evidence": "legacy-no-role"},
                ],
            }))
            tables = host.inventory(root)
            roles = {e["executable"]: e.get("role") for e in tables["cli"]["entries"]}
            self.assertEqual(roles["nlm.exe"], "domain_utility")
            self.assertIsNone(roles["git"])

            # domain_utility entry sharing host name must NOT hijack agent_runtime adapter().version
            (cfg / "cli_registry.json").write_bytes(paths.json_bytes({
                "schema_version": 1,
                "entries": [
                    {"host": "antigravity", "executable": "nlm.exe", "version": "9.9.9-util", "version_status": "OBSERVED", "evidence": "util", "role": "domain_utility"},
                    {"host": "antigravity", "executable": "agy.exe", "version": "1.5.20", "version_status": "OBSERVED", "evidence": "rt", "role": "agent_runtime"},
                ],
            }))
            self.assertEqual(host.adapter("antigravity", root=root).version, "1.5.20")

            for bad_role in ("invalid_role", None):
                (cfg / "cli_registry.json").write_bytes(paths.json_bytes({
                    "schema_version": 1,
                    "entries": [
                        {"host": "utility", "executable": "nlm.exe", "version": None, "version_status": "NOT_FOUND_OR_FAILED", "evidence": "bad", "role": bad_role},
                    ],
                }))
                with self.assertRaisesRegex(ValueError, "invalid cli role"):
                    host.inventory(root)

            # sync_capabilities emits role on baseline (14) and includes optional domain_utility CLIs when requested
            (cfg / "cli_registry.json").write_bytes(paths.json_bytes({"schema_version": 1, "entries": []}))
            base_diff = sync_capabilities.sync_capabilities(
                root,
                dry_run=True,
                today="2026-12-04",
                os_name="posix",
                runner=lambda exe, args, timeout=15: (0, f"{exe} 1.0.0", "") if exe == "python3" else (1, "", "missing"),
            )
            self.assertEqual(base_diff["cli_count"], 14)

            diff = sync_capabilities.sync_capabilities(
                root,
                dry_run=False,
                today="2026-12-04",
                include_utilities=True,
                runner=lambda exe, args, timeout=15: (0, f"{exe} 1.0.0", "") if exe in {"python", "python3", "nlm", "nlm.exe"} else (1, "", "missing"),
            )
            self.assertGreaterEqual(diff["cli_count"], 17)
            local_cli = json.loads((cfg / "cli_registry.local.json").read_text(encoding="utf-8"))
            by_exe = {row["executable"]: row for row in local_cli["entries"]}
            nlm_key = "nlm.exe" if os.name == "nt" else "nlm"
            pandoc_key = "pandoc.exe" if os.name == "nt" else "pandoc"
            agy_key = "agy.exe" if os.name == "nt" else "agy"
            py_key = "python" if os.name == "nt" else "python3"
            self.assertEqual(by_exe[nlm_key]["role"], "domain_utility")
            self.assertEqual(by_exe[nlm_key]["version_status"], "OBSERVED")
            self.assertEqual(by_exe[pandoc_key]["role"], "domain_utility")
            self.assertEqual(by_exe[pandoc_key]["version_status"], "NOT_FOUND_OR_FAILED")
            self.assertEqual(by_exe[agy_key]["role"], "agent_runtime")
            self.assertEqual(by_exe[py_key]["role"], "system_base")

    def test_unknown_dependency_is_not_reported_as_unavailable(self):
        from workbench_core.host import Host
        runtime = Host("codex", "fixture", None, ("skill:local-read",), (), (), ())
        candidate = {"id": "dependent"}
        candidate["dependencies"] = ["mcp:unverified"]
        self.assertEqual(runtime.assess(candidate), "DEPENDENCY_UNKNOWN")

    def test_unavailable_dependency_is_reported_as_unavailable(self):
        from workbench_core.host import Host
        runtime = Host("codex", "fixture", None, ("skill:local-read",), (), (), (),
                       unavailable=("mcp:offline",))
        candidate = {"id": "dependent"}
        candidate["dependencies"] = ["mcp:offline"]
        self.assertEqual(runtime.assess(candidate), "DEPENDENCY_UNAVAILABLE")


class SyntheticInventoryAndSyncTests(unittest.TestCase):
    def _write_fixture(self, root, mcp_doc):
        cfg = root / "03_CAPABILITY_ROUTING/config"
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "plugin_registry.json").write_text(json.dumps({
            "schema_version": 1, "totals": {"antigravity": {"total": 1, "enabled": 1, "disabled": 0}},
            "inventory_evidence": "fixture", "entry_coverage": "COMPLETE_LIVE_SNAPSHOT",
            "entries": [{"host": "antigravity", "name": "p1", "version": "1.0", "enabled": True, "declarations": []}],
        }), encoding="utf-8")
        (cfg / "cli_registry.json").write_text(json.dumps({
            "schema_version": 1, "inventory_evidence": "fixture", "entry_coverage": "COMPLETE_PROBED_SET",
            "entries": [{"host": "antigravity", "executable": "agy.exe", "version": "1.5.20",
                         "version_status": "OBSERVED", "evidence": "fixture"}],
        }), encoding="utf-8")
        (cfg / "mcp_registry.json").write_text(json.dumps(mcp_doc), encoding="utf-8")

    def test_inventory_exact_counts_and_rejections_on_synthetic_fixture(self):
        from workbench_core.host import inventory
        with tempfile.TemporaryDirectory(prefix=".wpb-inv-") as td:
            root = Path(td).resolve(strict=True)
            valid_mcp = {
                "schema_version": 2,
                "inventory_evidence": "fixture",
                "entry_coverage": "COMPLETE_LIVE_SNAPSHOT",
                "totals": {
                    "antigravity": {"configured": 2, "enabled": 1, "disabled": 1},
                    "claude-code": {"configured": 1, "enabled": 1, "disabled": 0},
                },
                "entries": [
                    {"host": "antigravity", "name": "github", "type": "stdio", "source": "user_config",
                     "enabled": True, "auth_kind": "gh_cli_dynamic", "handshake": "VERIFIED",
                     "verified_at": "2026-12-02", "evidence": "live probe"},
                    {"host": "antigravity", "name": "off", "type": "stdio", "source": "user_config",
                     "enabled": False, "auth_kind": None, "handshake": "DISABLED",
                     "verified_at": None, "evidence": None},
                    {"host": "claude-code", "name": "ctx", "type": "stdio", "source": "user_config",
                     "enabled": True, "auth_kind": None, "handshake": "PROTOCOL_OK",
                     "verified_at": "2026-12-02", "evidence": "Connected"},
                ],
            }
            self._write_fixture(root, valid_mcp)
            tables = inventory(root)
            self.assertEqual(len(tables["mcp"]["entries"]), 3)
            self.assertEqual(tables["mcp"]["totals"]["antigravity"]["configured"], 2)
            by_mcp = {(r["host"], r["name"]): r for r in tables["mcp"]["entries"]}
            self.assertEqual(by_mcp[("antigravity", "github")]["handshake"], "VERIFIED")
            self.assertEqual(tables["cli"]["entries"][0]["version_status"], "OBSERVED")

            bad_cases = [
                # VERIFIED missing evidence
                dict(valid_mcp, entries=[dict(valid_mcp["entries"][0], evidence=None), *valid_mcp["entries"][1:]]),
                # Disabled claiming VERIFIED
                dict(valid_mcp, entries=[valid_mcp["entries"][0], dict(valid_mcp["entries"][1], handshake="VERIFIED", verified_at="2026-12-02", evidence="fake"), valid_mcp["entries"][2]]),
                # Invalid handshake enum
                dict(valid_mcp, entries=[dict(valid_mcp["entries"][0], handshake="MAYBE"), *valid_mcp["entries"][1:]]),
                # Invalid MCP transport type (T1-06)
                dict(valid_mcp, entries=[dict(valid_mcp["entries"][0], type="invalid-transport"), *valid_mcp["entries"][1:]]),
                # Mismatched totals
                dict(valid_mcp, totals={"antigravity": {"configured": 99, "enabled": 1, "disabled": 1}, "claude-code": {"configured": 1, "enabled": 1, "disabled": 0}}),
                # Sensitive token-like evidence
                dict(valid_mcp, entries=[dict(valid_mcp["entries"][0], evidence="api_key=12345"), *valid_mcp["entries"][1:]]),
            ]
            for idx, bad in enumerate(bad_cases):
                with self.subTest(case=idx):
                    (root / "03_CAPABILITY_ROUTING/config/mcp_registry.json").write_text(json.dumps(bad), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        inventory(root)

            # T1-06: Reject duplicate plugin & invalid CLI version_status
            (root / "03_CAPABILITY_ROUTING/config/mcp_registry.json").write_text(json.dumps(valid_mcp), encoding="utf-8")
            (root / "03_CAPABILITY_ROUTING/config/plugin_registry.json").write_text(json.dumps({
                "schema_version": 1, "totals": {"antigravity": {"total": 1, "enabled": 1, "disabled": 0}},
                "inventory_evidence": "fixture", "entry_coverage": "COMPLETE_LIVE_SNAPSHOT",
                "entries": [
                    {"host": "antigravity", "name": "p1", "version": "1.0", "enabled": True, "declarations": []},
                    {"host": "antigravity", "name": "p1", "version": "1.0", "enabled": True, "declarations": []},
                ],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                inventory(root)
            self._write_fixture(root, valid_mcp)
            (root / "03_CAPABILITY_ROUTING/config/cli_registry.json").write_text(json.dumps({
                "schema_version": 1, "inventory_evidence": "fixture", "entry_coverage": "COMPLETE_PROBED_SET",
                "entries": [{"host": "antigravity", "executable": "agy.exe", "version": "1.5.20",
                             "version_status": "BOGUS", "evidence": "fixture"}],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                inventory(root)

    def test_sync_capabilities_parsers_and_dry_run(self):
        from workbench_core.sync_capabilities import (
            parse_agy_mcp_list, parse_claude_mcp_list, parse_codex_mcp_list_json, sync_capabilities,
        )
        agy_out = "NAME TYPE STATUS COMMAND/URL\ngithub stdio enabled gh.cmd\nbad stdio disabled x.exe\n"
        agy_rows = parse_agy_mcp_list(agy_out)
        self.assertEqual([(r["name"], r["enabled"], r["handshake"]) for r in agy_rows],
                         [("github", True, "UNTESTED"), ("bad", False, "DISABLED")])

        claude_out = "v8-context7: node index.js - √ Connected\ngithub-readonly: https://example/mcp (HTTP) - √ Connected\n"
        claude_rows = parse_claude_mcp_list(claude_out, observed_date="2026-12-02")
        self.assertEqual([(r["name"], r["type"], r["handshake"]) for r in claude_rows],
                         [("v8-context7", "stdio", "PROTOCOL_OK"), ("github-readonly", "http", "PROTOCOL_OK")])

        codex_out = json.dumps([
            {"name": "basic-memory-local", "enabled": True, "transport": {"type": "stdio"}, "auth_status": "unsupported"},
            {"name": "muse", "enabled": False, "transport": {"type": "stdio"}, "auth_status": "unsupported"},
        ])
        codex_rows = parse_codex_mcp_list_json(codex_out)
        self.assertEqual([(r["name"], r["handshake"]) for r in codex_rows],
                         [("basic-memory-local", "UNTESTED"), ("muse", "DISABLED")])

        with tempfile.TemporaryDirectory(prefix=".wpb-sync-") as td:
            root = Path(td).resolve(strict=True)
            initial_mcp = {
                "schema_version": 2, "inventory_evidence": "fixture", "entry_coverage": "COMPLETE_LIVE_SNAPSHOT",
                "totals": {"antigravity": {"configured": 2, "enabled": 2, "disabled": 0}},
                "entries": [
                    {"host": "antigravity", "name": "github", "type": "stdio", "source": "user_config",
                     "enabled": True, "auth_kind": "gh_cli_dynamic", "handshake": "VERIFIED",
                     "verified_at": "2026-12-01", "evidence": "live handshake"},
                    {"host": "antigravity", "name": "ctx-plugin", "type": "plugin_mcp", "source": "plugin",
                     "enabled": True, "auth_kind": None, "handshake": "UNTESTED",
                     "verified_at": None, "evidence": None},
                ],
            }
            self._write_fixture(root, initial_mcp)
            before = (root / "03_CAPABILITY_ROUTING/config/mcp_registry.json").read_bytes()

            def fake_runner(exe, args, timeout=15):
                if exe == "agy.exe":
                    return 0, agy_out, ""
                if exe == "claude.cmd":
                    return 0, claude_out, ""
                if exe == "codex.cmd":
                    return 0, codex_out, ""
                return 1, "", "err"

            dry = sync_capabilities(root, dry_run=True, today="2026-12-02", runner=fake_runner, os_name="nt")
            self.assertTrue(dry["dry_run"])
            self.assertEqual(dry["target"], "local")
            self.assertEqual((root / "03_CAPABILITY_ROUTING/config/mcp_registry.json").read_bytes(), before)
            self.assertEqual(dry["mcp_totals"]["claude-code"]["configured"], 2)

            applied = sync_capabilities(root, dry_run=False, today="2026-12-02", runner=fake_runner, os_name="nt")
            self.assertFalse(applied["dry_run"])
            self.assertEqual(applied["target"], "local")
            # Tracked baseline remains untouched; live sync writes git-ignored *.local.json
            self.assertEqual((root / "03_CAPABILITY_ROUTING/config/mcp_registry.json").read_bytes(), before)
            after_mcp = json.loads((root / "03_CAPABILITY_ROUTING/config/mcp_registry.local.json").read_text(encoding="utf-8"))
            by_name = {(r["host"], r["name"]): r for r in after_mcp["entries"]}
            # M12: Unidentifiable user_config entries (None identity_hash) reset conservatively to UNTESTED,
            # while matching-identity entries preserve VERIFIED and plugin MCPs are retained.
            self.assertEqual(by_name[("antigravity", "github")]["handshake"], "UNTESTED")
            self.assertIn(("antigravity", "ctx-plugin"), by_name)
            self.assertEqual(by_name[("antigravity", "bad")]["handshake"], "DISABLED")

            # T1-03: Unrecognized probe output must preserve existing host entries & warn
            def bad_probe_runner(exe, args, timeout=15):
                if exe == "agy.exe":
                    return 0, "Warning: configuration migration required\n", ""
                if exe == "claude.cmd":
                    return 0, "Unexpected output\n", ""
                return 0, codex_out, ""

            guarded = sync_capabilities(root, dry_run=True, today="2026-12-02", runner=bad_probe_runner, os_name="nt")
            self.assertEqual(len(guarded["probe_warnings"]), 2)
            self.assertEqual(guarded["mcp_totals"]["claude-code"]["configured"], 2)
            self.assertEqual(guarded["mcp_totals"]["antigravity"]["configured"], 3)

            # T1-04: Changing server transport type invalidates stale VERIFIED evidence
            codex_verified = json.loads((root / "03_CAPABILITY_ROUTING/config/mcp_registry.local.json").read_text(encoding="utf-8"))
            codex_verified["entries"].append({
                "host": "codex", "name": "demo", "type": "stdio", "source": "user_config",
                "enabled": True, "auth_kind": "unsupported", "handshake": "VERIFIED",
                "verified_at": "2026-12-01", "evidence": "old stdio proof",
            })
            codex_verified["totals"]["codex"] = {"configured": 3, "enabled": 2, "disabled": 1}
            (root / "03_CAPABILITY_ROUTING/config/mcp_registry.local.json").write_text(json.dumps(codex_verified), encoding="utf-8")
            codex_changed = json.dumps([
                {"name": "basic-memory-local", "enabled": True, "transport": {"type": "stdio"}, "auth_status": "unsupported"},
                {"name": "muse", "enabled": False, "transport": {"type": "stdio"}, "auth_status": "unsupported"},
                {"name": "demo", "enabled": True, "transport": {"type": "streamable_http"}, "auth_status": "unsupported"},
            ])
            sync_capabilities(
                root, dry_run=False, today="2026-12-02", os_name="nt",
                runner=lambda exe, args, timeout=15: (0, codex_changed, "") if exe == "codex.cmd" else (1, "", "err"),
            )
            post = json.loads((root / "03_CAPABILITY_ROUTING/config/mcp_registry.local.json").read_text(encoding="utf-8"))
            demo_row = next(r for r in post["entries"] if r["host"] == "codex" and r["name"] == "demo")
            self.assertEqual(demo_row["handshake"], "UNTESTED")
            self.assertIsNone(demo_row["evidence"])

            # POSIX probes use non-.cmd/.exe names cleanly
            posix_dry = sync_capabilities(
                root, dry_run=True, today="2026-12-03", os_name="posix",
                runner=lambda exe, args, timeout=15: (0, "1.0.0", "") if exe in {"claude", "codex", "agy", "opencode", "code", "python3", "node", "npm", "git", "gh", "openspec"} else (1, "", "not found"),
            )
            self.assertEqual(posix_dry["cli_count"], 14)


    def test_six_ades_and_legacy_chatgpt_adapter(self):
        from workbench_core.host import ADAPTERS, adapter
        expected = {
            "antigravity": "NATIVE",
            "claude-code": "ADAPTER_BACKED",
            "codex": "ADAPTER_BACKED",
            "opencode": "ADAPTER_BACKED",
            "vscode": "INSTRUCTION_BACKED",
            "cursor": "REFERENCE_ONLY",
            "chatgpt": "LEGACY_BRIDGE",
        }
        self.assertEqual(set(ADAPTERS), set(expected))
        for name, level in expected.items():
            inst = adapter(name)
            self.assertEqual(inst.id, name)
            self.assertEqual(inst.compliance_level, level)
