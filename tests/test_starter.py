import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import catalog, paths
from workbench_core.layout import detect_layout, discover_repo_root, OSS_LAYOUT
from workbench_core.router import route
from workbench_core.loader import load
from workbench_core.doctor import run_doctor
from workbench_core.linter import lint
from workbench_core.skills_sync import list_curated_sources


class AgentWorkbenchStarterTests(unittest.TestCase):
    def test_oss_layout_doctor_and_linter_pass(self):
        self.assertEqual(detect_layout(ROOT).mode, OSS_LAYOUT.mode)
        self.assertEqual(discover_repo_root(SRC / "workbench_core/cli.py"), ROOT)
        portable = os.environ.get("WORKBENCH_PORTABLE_CI") == "1"
        report = lint(ROOT, portable=portable)
        self.assertEqual(report["status"], "PASS", report["errors"])
        doc = run_doctor(ROOT, portable=portable)
        self.assertEqual(doc["status"], "PASS", doc["lint"]["errors"])
        self.assertEqual(doc["layout"], "oss")
        self.assertIn(doc["catalog_mode"], {"OSS_STARTER_SKILLS", "OSS_WITH_LOCAL_CATALOG"})

    def test_oss_skill_catalog_counts_and_permissive_licenses(self):
        counts = catalog.validate_oss(ROOT)
        self.assertEqual(counts["core"], 3)
        self.assertEqual(counts["third_party"], 86)
        self.assertEqual(counts["canonical"], 89)
        self.assertEqual(counts["active"], counts["canonical"])

        root_lic = (ROOT / "LICENSE").read_text(encoding="utf-8-sig")
        self.assertIn("MIT License", root_lic)
        self.assertIn("Copyright (c) 2026 Minsea", root_lic)

        compact = ROOT / catalog.OSS_COMPACT_REGISTRY
        self.assertTrue(compact.is_file())
        self.assertLess(compact.stat().st_size, 48 * 1024)

        expected_packs = {
            "obra-superpowers": ("MIT", 15),
            "mattpocock-skills": ("MIT", 15),
            "everything-claude-code": ("MIT", 20),
            "context-engineering-skills": ("MIT", 11),
            "gstack": ("MIT", 2),
            "tronghieu-agent-skills": ("MIT", 4),
            "addyosmani-agent-skills": ("MIT", 4),
            "awesome-copilot": ("MIT", 1),
            "osipchuk-agent-skills": ("MIT", 2),
            "poka-yoke": ("MIT", 1),
            "inanna-malick-agent-skills": ("MIT", 3),
            "jurgendn-agent-skills": ("MIT", 1),
            "magnus919-agent-skills": ("MIT", 1),
            "radarist-analytic-skills": ("MIT", 2),
            "anthropic-skills": ("Apache-2.0", 3),
            "openai-skills": ("Apache-2.0", 1),
        }
        tp_dir = ROOT / "skills/third-party"
        packs = [p for p in sorted(tp_dir.iterdir()) if p.is_dir()]
        self.assertEqual({p.name for p in packs}, set(expected_packs))
        for upstream in packs:
            spdx, _ = catalog.verify_upstream_license(upstream)
            self.assertEqual(spdx, expected_packs[upstream.name][0])
            skill_count = len(list(upstream.glob("*/SKILL.md")))
            self.assertEqual(skill_count, expected_packs[upstream.name][1], upstream.name)

        with tempfile.TemporaryDirectory(prefix=".aw-lic-") as td:
            tmp = Path(td).resolve(strict=True)
            bsd_dir = tmp / "bsd-pack"
            bsd_dir.mkdir()
            (bsd_dir / "LICENSE").write_text(
                "Redistribution and use in source and binary forms, with or without modification.\n"
                "THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS.",
                encoding="utf-8",
            )
            self.assertEqual(catalog.verify_upstream_license(bsd_dir)[0], "BSD")

            gpl_dir = tmp / "gpl-pack"
            gpl_dir.mkdir()
            (gpl_dir / "LICENSE").write_text(
                "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\nTERMS AND CONDITIONS", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "disallowed copyleft"):
                catalog.verify_upstream_license(gpl_dir)

            agpl_dir = tmp / "agpl-pack"
            agpl_dir.mkdir()
            (agpl_dir / "LICENSE").write_text(
                "GNU AFFERO GENERAL PUBLIC LICENSE\nVersion 3, 19 November 2007\nTERMS AND CONDITIONS", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "disallowed copyleft"):
                catalog.verify_upstream_license(agpl_dir)

            stub_mit = tmp / "stub-mit"
            stub_mit.mkdir()
            (stub_mit / "LICENSE").write_text("MIT License", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing approved OSS permissive license"):
                catalog.verify_upstream_license(stub_mit)

            nested_conflict = tmp / "nested-conflict"
            (nested_conflict / "sub").mkdir(parents=True)
            (nested_conflict / "LICENSE").write_text(
                "MIT License\nPermission is hereby granted, free of charge.\nTHE SOFTWARE IS PROVIDED \"AS IS\".",
                encoding="utf-8",
            )
            (nested_conflict / "sub/LICENSE").write_text(
                "Redistribution and use in source and binary forms, with or without modification.\n"
                "THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS.",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "conflicting nested license"):
                catalog.verify_upstream_license(nested_conflict)

            bad_notice = tmp / "bad-notice"
            (bad_notice / "sub").mkdir(parents=True)
            (bad_notice / "LICENSE").write_text(
                "MIT License\nPermission is hereby granted, free of charge.\nTHE SOFTWARE IS PROVIDED \"AS IS\".",
                encoding="utf-8",
            )
            (bad_notice / "sub/NOTICE").write_text("Includes LGPL component", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disallowed license notice"):
                catalog.verify_upstream_license(bad_notice)

            ccnc_dir = tmp / "ccnc-pack"
            ccnc_dir.mkdir()
            (ccnc_dir / "LICENSE").write_text("Creative Commons Attribution-NonCommercial 4.0 (CC-BY-NC)", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disallowed"):
                catalog.verify_upstream_license(ccnc_dir)

            empty_dir = tmp / "no-lic-pack"
            empty_dir.mkdir()
            with self.assertRaisesRegex(ValueError, "missing LICENSE"):
                catalog.verify_upstream_license(empty_dir)

        curated = list_curated_sources(ROOT)
        vendored_ids = {row["id"] for row in curated["sources"] if row["vendored"]}
        optin_ids = {row["id"] for row in curated["sources"] if not row["vendored"]}
        self.assertEqual(vendored_ids, set(expected_packs))
        self.assertEqual(optin_ids, {"anthropic-knowledge-work-plugins", "anthropic-claude-plugins", "k-dense-scientific-skills"})

    def test_route_and_hash_checked_load_core_and_third_party(self):
        index = json.loads((ROOT / catalog.OSS_REGISTRY).read_text(encoding="utf-8"))
        for sid, scope in (("workbench-router", "CORE"), ("systematic-debugging", "GENERAL")):
            decision = route(index, sid, host="codex", project_scope=scope)
            self.assertEqual(decision["status"], "SELECTED", sid)
            loaded = load(
                ROOT,
                decision["primary"],
                approved_roots=["skills/core", "skills/third-party", "skills/local_catalog"],
            )
            self.assertEqual(loaded["status"], "read")
            self.assertEqual(loaded["sha256"], decision["primary"]["sha256"])

    def test_zero_secrets_and_home_paths_across_repository(self):
        secret_pat = re.compile(
            r"gh[pousr]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
            "\x2d----BEGIN [A-Z ]*PRIVATE KEY\x2d----"
        )
        home_pat = re.compile(r"(?:[A-Za-z]:[/\\]Users[/\\][^/\\\s\"'`<>]+|/(?:Users|home)/[^/\s\"'`<>]+)")
        known_bins = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2", ".pdf"}
        prune_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules", "workspaces", "local_catalog"}

        def real_home_hits(content):
            hits = []
            for m in home_pat.findall(content):
                seg = re.split(r"[/\\]", m)[-1].rstrip(",;:)")
                if seg == "..." or seg.startswith(("<", "$", "%")):
                    continue
                hits.append(m)
            return hits

        hits = []
        for dirpath, dirnames, filenames in os.walk(ROOT, followlinks=False):
            current = Path(dirpath)
            dirnames[:] = [
                d for d in sorted(dirnames)
                if d not in prune_dirs and not (d == "local_catalog" and current.name == "skills")
            ]
            for fname in sorted(filenames):
                path = current / fname
                if path.is_symlink() or paths.is_junction(path):
                    continue
                rel = path.relative_to(ROOT).as_posix()
                if path.name.endswith(".local.json"):
                    continue
                try:
                    text = path.read_text(encoding="utf-8-sig")
                except UnicodeDecodeError:
                    if path.suffix.lower() not in known_bins:
                        hits.append(f"unexpected-encoding:{rel}")
                    continue
                if secret_pat.search(text) or real_home_hits(text):
                    hits.append(rel)
        self.assertEqual(hits, [], f"Leaks detected: {hits}")
