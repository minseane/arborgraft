import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import catalog, doctor, layout, linter, loader, paths, router, skills_sync
LAYOUT = layout.detect_layout(ROOT)


def _skill_script_root():
    return ROOT / ("skills/third-party" if LAYOUT.mode == "oss" else "02_SKILL_LIBRARY/third_party")


class BundledSkillsTests(unittest.TestCase):
    def test_arborgraft_root_env_fallback_and_doctor_same_owner_redirect(self):
        # 1. ARBORGRAFT_ROOT works as fallback when WORKBENCH_ROOT is unset (with cwd outside repo);
        # WORKBENCH_ROOT still wins first and invalid primary env vars fail closed.
        with tempfile.TemporaryDirectory(prefix=".ag-root-") as td:
            fake_mod = Path(td).resolve(strict=True) / "detached/cli.py"
            fake_mod.parent.mkdir(parents=True)
            fake_mod.write_text("# detached\n", encoding="utf-8")
            bad_root = Path(td).resolve(strict=True) / "not-a-repo"
            bad_root.mkdir()
            old_cwd = Path.cwd()
            try:
                os.chdir(td)
                env_fallback = dict(os.environ)
                env_fallback.pop("WORKBENCH_ROOT", None)
                env_fallback["ARBORGRAFT_ROOT"] = str(ROOT)
                with patch.dict(os.environ, env_fallback, clear=True):
                    self.assertEqual(layout.discover_repo_root(fake_mod), ROOT.resolve())

                env_precedence = dict(os.environ)
                env_precedence["WORKBENCH_ROOT"] = str(ROOT)
                env_precedence["ARBORGRAFT_ROOT"] = str(bad_root)
                with patch.dict(os.environ, env_precedence, clear=True):
                    self.assertEqual(layout.discover_repo_root(fake_mod), ROOT.resolve())

                env_bad_primary = dict(os.environ)
                env_bad_primary["WORKBENCH_ROOT"] = str(bad_root)
                env_bad_primary["ARBORGRAFT_ROOT"] = str(ROOT)
                with patch.dict(os.environ, env_bad_primary, clear=True):
                    with self.assertRaisesRegex(ValueError, "invalid WORKBENCH_ROOT"):
                        layout.discover_repo_root(fake_mod)
            finally:
                os.chdir(old_cwd)

        # 2. doctor --check-update accepts same-owner minseane/* redirect AND retries legacy slug on 404,
        # while rejecting cross-owner redirects cleanly.
        with tempfile.TemporaryDirectory(prefix=".ag-upd-") as td:
            tmp = Path(td).resolve(strict=True)
            (tmp / "pyproject.toml").write_text(
                '[project]\nname = "arborgraft"\nversion = "1.4.2"\n'
                '[project.urls]\nRepository = "https://github.com/minseane/arborgraft"\n',
                encoding="utf-8",
            )
            calls = []

            def _fetch_404_then_legacy(url, timeout=5):
                calls.append(url)
                if "minseane/arborgraft" in url:
                    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
                return {
                    "tag_name": "v1.5.0",
                    "html_url": "https://github.com/minseane/arborgraft/releases/tag/v1.5.0",
                }

            res = doctor.check_upstream_update(tmp, fetch_fn=_fetch_404_then_legacy)
            self.assertEqual(res["status"], "UPDATE_AVAILABLE")
            self.assertEqual(res["latest_version"], "1.5.0")
            self.assertEqual(res["release_url"], "https://github.com/minseane/arborgraft/releases/tag/v1.5.0")
            self.assertEqual(len(calls), 2)

            def _fetch_foreign_owner(url, timeout=5):
                return {
                    "tag_name": "v1.5.0",
                    "html_url": "https://github.com/evil-owner/arborgraft/releases/tag/v1.5.0",
                }

            res_foreign = doctor.check_upstream_update(tmp, fetch_fn=_fetch_foreign_owner)
            self.assertEqual(res_foreign["status"], "UNVERIFIED_RELEASE_OWNER")
            self.assertFalse(res_foreign["update_available"])
            self.assertIsNone(res_foreign["latest_version"])
            self.assertNotIn("evil-owner", res_foreign["release_url"])
            self.assertTrue(res_foreign["release_url"].startswith("https://github.com/minseane/"))

            # Owner-scoped redirect handler rejects cross-owner, non-default ports, ;params, and non-ASCII digits
            rh = doctor._SafeGitHubApiRedirectHandler(expected_owner="minseane")
            req = urllib.request.Request("https://api.github.com/repos/minseane/arborgraft/releases/latest")
            for bad_redir in (
                "https://api.github.com/repos/evil-owner/arborgraft/releases/latest",
                "https://api.github.com:8443/repos/minseane/arborgraft/releases/latest",
                "https://api.github.com/repos/minseane/arborgraft/releases/latest;evil=1",
                "https://api.github.com/repositories/²/releases/latest",
            ):
                with self.assertRaisesRegex(ValueError, "disallowed GitHub update redirect target"):
                    rh.redirect_request(req, None, 301, "Moved", {}, bad_redir)
            ok_req = rh.redirect_request(req, None, 301, "Moved", {}, "https://api.github.com/repositories/123456/releases/latest")
            self.assertTrue(rh.used_repo_id_redirect)
            self.assertIn("/repositories/123456/releases/latest", ok_req.full_url)

            # Failed legacy 404 fallback must preserve configured repo_slug in release_url (not legacy slug)
            def _fetch_all_404(url, timeout=5):
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

            res_404 = doctor.check_upstream_update(tmp, fetch_fn=_fetch_all_404)
            self.assertEqual(res_404["status"], "NO_RELEASE_PUBLISHED")
            self.assertEqual(res_404["release_url"], "https://github.com/minseane/arborgraft/releases")

            # html_url containing CR/LF control chars must fail owner verification
            res_ctrl = doctor.check_upstream_update(
                tmp,
                fetch_fn=lambda url, timeout=5: {
                    "tag_name": "v1.5.0",
                    "html_url": "https://github.com/minseane/arborgraft/releases/tag/v1.5.0\r\nX-Inject: 1",
                },
            )
            self.assertEqual(res_ctrl["status"], "UNVERIFIED_RELEASE_OWNER")

        # 3. Invalid ARBORGRAFT_LIBRARY_ROOT and invalid primary WORKBENCH_LIBRARY_ROOT fail closed
        with tempfile.TemporaryDirectory(prefix=".ag-lib-") as td:
            wt = Path(td).resolve(strict=True) / "wt"
            bad_lib = Path(td).resolve(strict=True) / "bad_lib"
            wt.mkdir()
            bad_lib.mkdir()
            env_lib = dict(os.environ)
            env_lib.pop("WORKBENCH_LIBRARY_ROOT", None)
            env_lib["ARBORGRAFT_LIBRARY_ROOT"] = str(bad_lib)
            with patch.dict(os.environ, env_lib, clear=True):
                with self.assertRaisesRegex(ValueError, "invalid ARBORGRAFT_LIBRARY_ROOT"):
                    paths.resolve_library_root(wt)
            env_lib_bad_primary = dict(os.environ)
            env_lib_bad_primary["WORKBENCH_LIBRARY_ROOT"] = str(bad_lib)
            env_lib_bad_primary["ARBORGRAFT_LIBRARY_ROOT"] = str(ROOT)
            with patch.dict(os.environ, env_lib_bad_primary, clear=True):
                with self.assertRaisesRegex(ValueError, "invalid WORKBENCH_LIBRARY_ROOT"):
                    paths.resolve_library_root(wt)

        # 4. P0 regression: doctor --check-workspaces must not crash with NameError in a Git repo
        doc_ws = doctor.run_doctor(ROOT, portable=True, check_workspaces=True)
        self.assertIn("workspace_hygiene", doc_ws)
        self.assertIn("secondary_worktrees", doc_ws["workspace_hygiene"])

    def test_project_profile_onboarding_projections_and_release_metadata(self):
        self.assertEqual(linter._check_onboarding_projections(ROOT, LAYOUT), [])
        for rel in (
            ".agents/skills/arborgraft-new/SKILL.md",
            ".opencode/commands/arborgraft-new.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"missing {rel}")

        # 2. Profile exists and links resolve
        prof_rel = "docs/project-profile.md" if LAYOUT.mode == "oss" else "01_ARCHITECTURE/PROJECT_PROFILE.md"
        prof_path = ROOT / prof_rel
        self.assertTrue(prof_path.is_file(), f"missing {prof_rel}")
        prof_text = prof_path.read_text(encoding="utf-8-sig")
        if LAYOUT.mode == "oss":
            for forbidden in ("01_ARCHITECTURE", "03_CAPABILITY_ROUTING", "04_PROJECT_FACTORY", "02_SKILL_LIBRARY"):
                self.assertNotIn(forbidden, prof_text)
        rel_links = [
            m.group(1)
            for m in re.finditer(r"\[[^\]]+\]\(([^)#\s]+)", prof_text)
            if not m.group(1).startswith(("http://", "https://", "mailto:"))
        ]
        for href in rel_links:
            self.assertTrue((prof_path.parent / href).resolve().exists(), f"broken link {href!r} in {prof_rel}")

        # 3. Public Starter pyproject.toml
        if LAYOUT.mode == "oss":
            pyproj = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8-sig"))
            self.assertEqual(pyproj["project"]["name"], "arborgraft")
            self.assertEqual(pyproj["project"]["dependencies"], [])
            scripts = pyproj["project"]["scripts"]
            self.assertEqual(scripts.get("arborgraft"), "workbench_core.cli:main")
            self.assertEqual(scripts.get("workbench-core"), "workbench_core.cli:main")
    def test_bundled_skill_scripts_real_execution_and_adversarial_rejection(self):
        tp = _skill_script_root()
        sanity_py = tp / "radarist-analytic-skills/quantitative-sanity-check/scripts/sanity.py"
        ach_py = tp / "radarist-analytic-skills/analysis-of-competing-hypotheses/scripts/ach.py"
        ach_example = tp / "radarist-analytic-skills/analysis-of-competing-hypotheses/examples/adoption-stall.json"
        profile_py = tp / "magnus919-agent-skills/data-cleaning/scripts/profile_dataset.py"
        reconcile_py = tp / "magnus919-agent-skills/data-cleaning/scripts/reconcile_dataset.py"

        for p in (sanity_py, ach_py, ach_example, profile_py, reconcile_py):
            self.assertTrue(p.is_file(), f"missing bundled skill artifact: {p}")

        # 1. sanity.py selftest + inconsistent CAGR + pp unit confusion + NaN/Inf rejection
        self.assertEqual(subprocess.run([sys.executable, "-B", str(sanity_py), "--selftest"], capture_output=True, text=True).returncode, 0)
        p_cagr = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "24.8"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_cagr.returncode, 1)
        self.assertIn("INCONSISTENT", p_cagr.stdout)

        p_pp = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "pp", "--before", "10", "--after", "15", "--claim-pct", "5"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_pp.returncode, 1)
        self.assertIn("UNIT CONFUSION", p_pp.stdout)

        # sanity.py pp without claim must exit 0 cleanly (Tier 2 Astra fix #9)
        p_pp_noclaim = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "pp", "--before", "10", "--after", "12"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_pp_noclaim.returncode, 0, p_pp_noclaim.stderr)
        self.assertIn("+2 percentage points", p_pp_noclaim.stdout)
        self.assertIn("20.0000%", p_pp_noclaim.stdout)

        for bad_num in ("nan", "inf", "-inf"):
            p_bad = subprocess.run(
                [sys.executable, "-B", str(sanity_py), "cagr", "--start", bad_num, "--end", "50", "--years", "8"],
                capture_output=True, text=True,
            )
            self.assertEqual(p_bad.returncode, 2, (bad_num, p_bad.stdout, p_bad.stderr))

        # sanity.py Final QA edge cases: explicit 30.0 vs 30 tolerance, sci notation 1e-5, complex claim, overflows, exclusive share
        p_cagr_30 = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "30"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_cagr_30.returncode, 0, p_cagr_30.stdout)
        p_cagr_30_0 = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "30.0"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_cagr_30_0.returncode, 1, p_cagr_30_0.stdout)
        p_cagr_sci = subprocess.run(
            [sys.executable, "-B", str(sanity_py), "cagr", "--start", "100", "--end", "100.3", "--years", "1", "--claim", "1e-5"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_cagr_sci.returncode, 1, p_cagr_sci.stdout)
        for bad_cmd in (
            ["cagr", "--start", "100", "--end", "200", "--years", "2.5", "--claim", "-150"],
            ["cagr", "--start", "100", "--end", "200", "--years", "2000", "--claim", "50"],
            ["cagr", "--start", "1e-300", "--end", "1e300", "--years", "1"],
            ["unit-econ", "--price=1e308", "--cost=-1e308", "--volume=10"],
            ["share", "--part", "1", "--whole-from-share", "5e-324"],
            ["share", "--part", "10", "--whole", "100", "--whole-from-share", "50"],
        ):
            p_edge = subprocess.run([sys.executable, "-B", str(sanity_py), *bad_cmd], capture_output=True, text=True)
            self.assertEqual(p_edge.returncode, 2, (bad_cmd, p_edge.stdout, p_edge.stderr))

        # 2. ach.py selftest + adoption-stall ranking + NaN/Inf & duplicate evidence ID rejection
        self.assertEqual(subprocess.run([sys.executable, "-B", str(ach_py), "--selftest"], capture_output=True, text=True).returncode, 0)
        p_ach = subprocess.run(
            [sys.executable, "-B", str(ach_py), "score", "--file", str(ach_example)],
            capture_output=True, text=True,
        )
        self.assertEqual(p_ach.returncode, 0, p_ach.stderr)
        self.assertIn("1. H2", p_ach.stdout)

        with tempfile.TemporaryDirectory(prefix=".ag-ach-") as td:
            bad_nan = Path(td).resolve(strict=True) / "nan.json"
            bad_nan.write_text(
                '{"hypotheses": ["H1: A", "H2: B"], "evidence": [{"id": "E1", "weight": NaN, "marks": {"H1": "C", "H2": "I"}}]}',
                encoding="utf-8",
            )
            self.assertNotEqual(
                subprocess.run([sys.executable, "-B", str(ach_py), "score", "--file", str(bad_nan)], capture_output=True, text=True).returncode,
                0,
            )
            bad_dup = Path(td).resolve(strict=True) / "dup.json"
            bad_dup.write_text(
                json.dumps({
                    "hypotheses": ["H1: A", "H2: B"],
                    "evidence": [
                        {"id": "E1", "marks": {"H1": "C", "H2": "I"}},
                        {"id": "E1", "marks": {"H1": "I", "H2": "C"}},
                    ],
                }),
                encoding="utf-8",
            )
            self.assertNotEqual(
                subprocess.run([sys.executable, "-B", str(ach_py), "score", "--file", str(bad_dup)], capture_output=True, text=True).returncode,
                0,
            )
            # Overflow weight 1e308 * II -> inf must fail closed (Tier 2 Astra fix #10)
            bad_ovf = Path(td).resolve(strict=True) / "ovf.json"
            bad_ovf.write_text(
                json.dumps({
                    "hypotheses": ["H1: A", "H2: B"],
                    "evidence": [{"id": "E1", "weight": 1e308, "marks": {"H1": "II", "H2": "C"}}],
                }),
                encoding="utf-8",
            )
            p_ovf = subprocess.run([sys.executable, "-B", str(ach_py), "score", "--file", str(bad_ovf)], capture_output=True, text=True)
            self.assertNotEqual(p_ovf.returncode, 0)
            self.assertIn("E1", p_ovf.stderr)
            self.assertIn("H1", p_ovf.stderr)

            # Huge integer weight 10**400 & null evidence id fail closed; BOM JSON & uniform diagnosticity pass cleanly
            bad_huge = Path(td).resolve(strict=True) / "huge.json"
            bad_huge.write_text(
                '{"hypotheses": ["H1: A", "H2: B"], "evidence": [{"id": "E1", "weight": ' + ("1" + "0" * 400) + ', "marks": {"H1": "I", "H2": "C"}}]}',
                encoding="utf-8",
            )
            self.assertNotEqual(
                subprocess.run([sys.executable, "-B", str(ach_py), "score", "--file", str(bad_huge)], capture_output=True, text=True).returncode,
                0,
            )
            bad_null_id = Path(td).resolve(strict=True) / "null_id.json"
            bad_null_id.write_text(
                json.dumps({"hypotheses": ["H1: A", "H2: B"], "evidence": [{"id": None, "marks": {"H1": "C", "H2": "I"}}]}),
                encoding="utf-8",
            )
            self.assertNotEqual(
                subprocess.run([sys.executable, "-B", str(ach_py), "score", "--file", str(bad_null_id)], capture_output=True, text=True).returncode,
                0,
            )
            bom_uniform = Path(td).resolve(strict=True) / "bom_uniform.json"
            bom_uniform.write_text(
                json.dumps({
                    "hypotheses": ["H1: A", "H2: B"],
                    "evidence": [
                        {"id": "E1", "marks": {"H1": "C", "H2": "C"}},
                        {"id": "E2", "marks": {"H1": "I", "H2": "NA"}},
                    ],
                }),
                encoding="utf-8-sig",
            )
            p_diag = subprocess.run([sys.executable, "-B", str(ach_py), "diagnosticity", "--file", str(bom_uniform)], capture_output=True, text=True)
            self.assertEqual(p_diag.returncode, 0, p_diag.stderr)
            self.assertNotIn("spread -1", p_diag.stdout)
            self.assertIn("none (no discriminating evidence rows)", p_diag.stdout)
            self.assertIn("only one applicable hypothesis", p_diag.stdout)

        # 3. data-cleaning profile_dataset.py & reconcile_dataset.py on messy CSV fixture (raw untouched!)
        with tempfile.TemporaryDirectory(prefix=".ag-clean-") as td:
            raw_csv = Path(td).resolve(strict=True) / "raw.csv"
            clean_csv = Path(td).resolve(strict=True) / "clean.csv"
            prof_json = Path(td).resolve(strict=True) / "profile.json"
            rec_json = Path(td).resolve(strict=True) / "reconcile.json"
            raw_bytes = b"id,amount,region\n1,100,north\n1,100,north\n2,,south\n3,50,west\n"
            raw_csv.write_bytes(raw_bytes)
            clean_csv.write_bytes(b"id,amount,region\n1,100,north\n2,0,south\n3,50,west\n")

            p_prof = subprocess.run(
                [sys.executable, "-B", str(profile_py), str(raw_csv), "--output", str(prof_json)],
                capture_output=True, text=True,
            )
            self.assertEqual(p_prof.returncode, 0, p_prof.stderr)
            self.assertEqual(raw_csv.read_bytes(), raw_bytes)
            prof_data = json.loads(prof_json.read_text(encoding="utf-8"))
            self.assertEqual(prof_data["rows_profiled"], 4)
            self.assertEqual(prof_data["duplicate_rows_in_profile"], 1)
            self.assertEqual(prof_data["fields"]["amount"]["missing"], 1)

            # Reject self-overwrite on --output
            p_self = subprocess.run(
                [sys.executable, "-B", str(profile_py), str(raw_csv), "--output", str(raw_csv)],
                capture_output=True, text=True,
            )
            self.assertEqual(p_self.returncode, 2)
            self.assertEqual(raw_csv.read_bytes(), raw_bytes)

            p_rec = subprocess.run(
                [sys.executable, "-B", str(reconcile_py), str(raw_csv), str(clean_csv), "--key", "id", "--sum", "amount", "--output", str(rec_json)],
                capture_output=True, text=True,
            )
            self.assertEqual(p_rec.returncode, 0, p_rec.stderr)
            rec_data = json.loads(rec_json.read_text(encoding="utf-8"))
            self.assertEqual(rec_data["before"]["rows"], 4)
            self.assertEqual(rec_data["before"]["duplicate_keys"], 1)
            self.assertEqual(rec_data["after"]["rows"], 3)
            self.assertEqual(rec_data["sums"]["amount"]["before"], 250.0)
            self.assertEqual(rec_data["sums"]["amount"]["after"], 150.0)

            # Reject NaN in --sum
            nan_csv = Path(td).resolve(strict=True) / "nan.csv"
            nan_csv.write_bytes(b"id,amount\n1,nan\n")
            p_rec_nan = subprocess.run(
                [sys.executable, "-B", str(reconcile_py), str(raw_csv), str(nan_csv), "--key", "id", "--sum", "amount"],
                capture_output=True, text=True,
            )
            self.assertEqual(p_rec_nan.returncode, 2)

            # Reject missing --key or --sum column instead of matching (None,) (Tier 2 Astra fix #6)
            p_rec_badcol = subprocess.run(
                [sys.executable, "-B", str(reconcile_py), str(raw_csv), str(clean_csv), "--key", "typo_col"],
                capture_output=True, text=True,
            )
            self.assertEqual(p_rec_badcol.returncode, 2)
            self.assertIn("typo_col", p_rec_badcol.stderr)

            # Profile nested JSONL with list/dict values without TypeError (Tier 2 Astra fix #8)
            nested_jsonl = Path(td).resolve(strict=True) / "nested.jsonl"
            nested_jsonl.write_text(
                '{"id": 1, "tags": ["a", "b"], "meta": {"k": 1}}\n'
                '{"id": 1, "tags": ["a", "b"], "meta": {"k": 1}}\n'
                '{"id": 2, "tags": ["c"], "meta": {"k": 2}}\n',
                encoding="utf-8",
            )
            p_nest = subprocess.run(
                [sys.executable, "-B", str(profile_py), str(nested_jsonl), "--include-values"],
                capture_output=True, text=True,
            )
            self.assertEqual(p_nest.returncode, 0, p_nest.stderr)
            nest_data = json.loads(p_nest.stdout)
            self.assertEqual(nest_data["rows_profiled"], 3)
            self.assertEqual(nest_data["duplicate_rows_in_profile"], 1)

            # Final QA script hardening: duplicate CSV headers, ragged overflow cols, multi-char delimiter, sum overflow, 1 vs "1"
            dup_hdr_csv = Path(td).resolve(strict=True) / "dup_hdr.csv"
            dup_hdr_csv.write_bytes(b"id,id\n1,2\n")
            self.assertEqual(
                subprocess.run([sys.executable, "-B", str(profile_py), str(dup_hdr_csv)], capture_output=True, text=True).returncode, 2
            )
            self.assertEqual(
                subprocess.run([sys.executable, "-B", str(reconcile_py), str(dup_hdr_csv), str(dup_hdr_csv), "--key", "id"], capture_output=True, text=True).returncode, 2
            )
            ragged_csv = Path(td).resolve(strict=True) / "ragged.csv"
            ragged_csv.write_bytes(b"a,b\n1,2,extra\n")
            self.assertEqual(
                subprocess.run([sys.executable, "-B", str(profile_py), str(ragged_csv)], capture_output=True, text=True).returncode, 2
            )
            self.assertEqual(
                subprocess.run([sys.executable, "-B", str(profile_py), str(raw_csv), "--delimiter", "ab"], capture_output=True, text=True).returncode, 2
            )
            self.assertEqual(
                subprocess.run([sys.executable, "-B", str(reconcile_py), str(raw_csv), str(clean_csv), "--key", "id", "--delimiter", "ab"], capture_output=True, text=True).returncode, 2
            )
            ovf_csv = Path(td).resolve(strict=True) / "ovf.csv"
            ovf_csv.write_bytes(b"id,amount\n1,1e308\n2,1e308\n")
            p_rec_ovf = subprocess.run(
                [sys.executable, "-B", str(reconcile_py), str(ovf_csv), str(ovf_csv), "--key", "id", "--sum", "amount"],
                capture_output=True, text=True,
            )
            self.assertEqual(p_rec_ovf.returncode, 2)
            self.assertIn("cannot sum amount", p_rec_ovf.stderr)
            typed_jsonl = Path(td).resolve(strict=True) / "typed.jsonl"
            typed_jsonl.write_text('{"k": 1}\n{"k": "1"}\n', encoding="utf-8")
            p_typed = subprocess.run([sys.executable, "-B", str(profile_py), str(typed_jsonl), "--include-values"], capture_output=True, text=True)
            self.assertEqual(p_typed.returncode, 0, p_typed.stderr)
            top_vals = json.loads(p_typed.stdout)["fields"]["k"]["top_values"]
            self.assertEqual(len(top_vals), 2)
            self.assertEqual({type(item[0]).__name__ for item in top_vals}, {"int", "str"})

    def test_skill_routing_and_curated_sources(self):
        curated = skills_sync.list_curated_sources(ROOT)["sources"]
        src_ids = {s["id"] for s in curated}
        self.assertEqual(len(curated), 19)
        for required_src in (
            "inanna-malick-agent-skills",
            "jurgendn-agent-skills",
            "magnus919-agent-skills",
            "radarist-analytic-skills",
            "k-dense-scientific-skills",
            "anthropic-knowledge-work-plugins",
            "anthropic-claude-plugins",
        ):
            self.assertIn(required_src, src_ids)

        reg_path = catalog.OSS_REGISTRY if LAYOUT.mode == "oss" else catalog.REGISTRY_V2
        registry = paths.read_json(ROOT, reg_path)
        # Positive routing for all 8 newly active/vendored skills
        positive_queries = {
            "benchmark-optimization-loop": "benchmark optimization loop keep-or-revert one hypothesis per variant",
            "proptest-praxis": "stateful property-based testing refinement mapping bounded-exhaustive",
            "mutation-challenger": "mutation adequacy surviving mutants semantic edits in a scratch copy",
            "root-and-branch": "trace defects upslope sibling paths whole bug classes verb panning",
            "cross-domain-analogy-finder": "structural twin distant field borrow a solution cross-domain analogy",
            "data-cleaning": "clean messy tabular csv profile dataset reconcile dataset ai-repair ledger",
            "quantitative-sanity-check": "quantitative sanity check cagr unit economics percentage point fermi",
            "analysis-of-competing-hypotheses": "analysis of competing hypotheses fewest inconsistencies ach matrix",
        }
        for expected_id, query in positive_queries.items():
            res = router.route(registry, query, host="antigravity", root=ROOT)
            self.assertEqual(res["status"], "SELECTED", (expected_id, res))
            self.assertEqual(res["primary"]["id"], expected_id, (expected_id, res["primary"]))

        # In Public OSS: verify pruned 5 skills are absent while replacement consumers route cleanly
        if LAYOUT.mode == "oss":
            ids = {row["id"] for row in registry["canonical"]}
            for pruned in ("documentation-writer", "living-docs-governance", "autoplan", "plan-ceo-review", "plan-eng-review"):
                self.assertNotIn(pruned, ids)
            # Replacement consumers still resolve cleanly
            r_docs = router.route(registry, "diataxis tutorials how-to guides reference explanation", host="antigravity", root=ROOT)
            self.assertEqual(r_docs["primary"]["id"], "diataxis-writer")
            r_gov = router.route(registry, "docs-governance documentation drift audit", host="antigravity", root=ROOT)
            self.assertIn(r_gov["primary"]["id"], {"docs-governance", "docs-sync-audit"})
    def test_license_notice_and_csv_dialect(self):
        # 1. THIRD-PARTY-NOTICES.md disallowed license/proprietary content is blocked by verify_upstream_license (Track B P1)
        with tempfile.TemporaryDirectory(prefix=".ag-notice-") as td:
            pack = Path(td).resolve(strict=True) / "demo-pack"
            pack.mkdir()
            (pack / "LICENSE").write_bytes((_skill_script_root() / "inanna-malick-agent-skills/LICENSE").read_bytes())
            (pack / "THIRD-PARTY-NOTICES.md").write_text("Bundled asset is licensed under CC-BY-SA-4.0.\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disallowed license notice"):
                catalog.verify_upstream_license(pack)
            (pack / "THIRD-PARTY-NOTICES.md").write_text("Component X is proprietary software.\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disallowed license notice"):
                catalog.verify_upstream_license(pack)

        # 2. loader._read_manifest_hashes rejects duplicate paths and directory targets
        with tempfile.TemporaryDirectory(prefix=".ag-man-") as td:
            tmp = Path(td).resolve(strict=True)
            man_rel = "02_SKILL_LIBRARY/registry/THIRD_PARTY_SKILL_FILES_SHA256_MANIFEST_V0.1.json"
            (tmp / man_rel).parent.mkdir(parents=True)
            (tmp / man_rel).write_text(
                json.dumps({
                    "schema_version": 1,
                    "files": [
                        {"path": "02_SKILL_LIBRARY/third_party/a/SKILL.md", "sha256": "0" * 64},
                        {"path": "02_SKILL_LIBRARY/third_party/a/SKILL.md", "sha256": "1" * 64},
                    ],
                }),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate path"):
                loader._core_third_party_reference_hashes(tmp)
            (tmp / man_rel).unlink()
            (tmp / man_rel).mkdir()
            with self.assertRaises(ValueError):
                loader._core_third_party_reference_hashes(tmp)

        import csv
        import importlib.util
        prof_path = _skill_script_root() / "magnus919-agent-skills/data-cleaning/scripts/profile_dataset.py"
        pspec = importlib.util.spec_from_file_location("profile_dataset_mod", prof_path)
        pmod = importlib.util.module_from_spec(pspec)
        pspec.loader.exec_module(pmod)
        before_delim = csv.excel.delimiter
        with tempfile.TemporaryDirectory(prefix=".ag-tsv-") as td:
            tsv = Path(td).resolve(strict=True) / "sample.tsv"
            tsv.write_text("a\tb\n1\t2\n", encoding="utf-8")
            pmod.load(tsv)
        self.assertEqual(csv.excel.delimiter, before_delim)
