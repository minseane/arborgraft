"""Exercise each real CLI once. Keep numerical and malformed cases in-process."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from workbench_core import layout, paths


def _skill_script_root():
    return layout.ROOT / "skills/third-party"


def execute(file, *args):
    if "--selftest" in args or (file.name == "profile_dataset.py" and "profile.json" in args[-1]) or (
            file.name == "reconcile_dataset.py" and args[-1].endswith("reconcile.json") and args[0].endswith("raw.csv")):
        return paths.run_python(layout.ROOT, str(file), *args)
    out, err = io.StringIO(), io.StringIO()
    with patch.object(sys, "argv", [str(file), *args]), redirect_stdout(out), redirect_stderr(err):
        try:
            runpy.run_path(str(file), run_name="__main__")
        except SystemExit as exc:
            if isinstance(exc.code, str):
                print(exc.code, file=err)
            code = exc.code if isinstance(exc.code, int) else 1
        else:
            code = 0
    return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())


class BundledSkillsTests(unittest.TestCase):
    def test_hazards(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "example.py"
            path.write_text("def allocate(a, b, c, d, e, f, g, h, i): pass\n")
            script = _skill_script_root() / "poka-yoke/poka-yoke/scripts/detect_hazards.py"
            result = paths.run_python(layout.ROOT, str(script), "--paths", str(path), "--all", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertGreater(json.loads(result.stdout)["count"], 0)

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
        self.assertEqual(execute(sanity_py, "--selftest").returncode, 0)
        p_cagr = execute(sanity_py, "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "24.8")
        self.assertEqual(p_cagr.returncode, 1)
        self.assertIn("INCONSISTENT", p_cagr.stdout)

        p_pp = execute(sanity_py, "pp", "--before", "10", "--after", "15", "--claim-pct", "5")
        self.assertEqual(p_pp.returncode, 1)
        self.assertIn("UNIT CONFUSION", p_pp.stdout)

        # sanity.py pp without claim must exit 0 cleanly
        p_pp_noclaim = execute(sanity_py, "pp", "--before", "10", "--after", "12")
        self.assertEqual(p_pp_noclaim.returncode, 0, p_pp_noclaim.stderr)
        self.assertIn("+2 percentage points", p_pp_noclaim.stdout)
        self.assertIn("20.0000%", p_pp_noclaim.stdout)

        for bad_num in ("nan", "inf", "-inf"):
            p_bad = execute(sanity_py, "cagr", "--start", bad_num, "--end", "50", "--years", "8")
            self.assertEqual(p_bad.returncode, 2, (bad_num, p_bad.stdout, p_bad.stderr))

        # sanity.py Final QA edge cases: explicit 30.0 vs 30 tolerance, sci notation 1e-5, complex claim, overflows, exclusive share
        p_cagr_30 = execute(sanity_py, "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "30")
        self.assertEqual(p_cagr_30.returncode, 0, p_cagr_30.stdout)
        p_cagr_30_0 = execute(sanity_py, "cagr", "--start", "6.25", "--end", "50", "--years", "8", "--claim", "30.0")
        self.assertEqual(p_cagr_30_0.returncode, 1, p_cagr_30_0.stdout)
        p_cagr_sci = execute(sanity_py, "cagr", "--start", "100", "--end", "100.3", "--years", "1", "--claim", "1e-5")
        self.assertEqual(p_cagr_sci.returncode, 1, p_cagr_sci.stdout)
        for bad_cmd in (
            ["cagr", "--start", "100", "--end", "200", "--years", "2.5", "--claim", "-150"],
            ["cagr", "--start", "100", "--end", "200", "--years", "2000", "--claim", "50"],
            ["cagr", "--start", "1e-300", "--end", "1e300", "--years", "1"],
            ["unit-econ", "--price=1e308", "--cost=-1e308", "--volume=10"],
            ["share", "--part", "1", "--whole-from-share", "5e-324"],
            ["share", "--part", "10", "--whole", "100", "--whole-from-share", "50"],
        ):
            p_edge = execute(sanity_py, *bad_cmd)
            self.assertEqual(p_edge.returncode, 2, (bad_cmd, p_edge.stdout, p_edge.stderr))


        # 2. ach.py selftest + adoption-stall ranking + NaN/Inf & duplicate evidence ID rejection
        self.assertEqual(execute(ach_py, "--selftest").returncode, 0)
        p_ach = execute(ach_py, "score", "--file", str(ach_example))
        self.assertEqual(p_ach.returncode, 0, p_ach.stderr)
        self.assertIn("1. H2", p_ach.stdout)

        with tempfile.TemporaryDirectory(prefix=".ag-ach-") as td:
            bad_nan = Path(td).resolve(strict=True) / "nan.json"
            bad_nan.write_text(
                '{"hypotheses": ["H1: A", "H2: B"], "evidence": [{"id": "E1", "weight": NaN, "marks": {"H1": "C", "H2": "I"}}]}',
                encoding="utf-8",
            )
            self.assertNotEqual(
                execute(ach_py, "score", "--file", str(bad_nan)).returncode,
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
                execute(ach_py, "score", "--file", str(bad_dup)).returncode,
                0,
            )
            # Overflow weight 1e308 * II -> inf must fail closed
            bad_ovf = Path(td).resolve(strict=True) / "ovf.json"
            bad_ovf.write_text(
                json.dumps({
                    "hypotheses": ["H1: A", "H2: B"],
                    "evidence": [{"id": "E1", "weight": 1e308, "marks": {"H1": "II", "H2": "C"}}],
                }),
                encoding="utf-8",
            )
            p_ovf = execute(ach_py, "score", "--file", str(bad_ovf))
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
                execute(ach_py, "score", "--file", str(bad_huge)).returncode,
                0,
            )
            bad_null_id = Path(td).resolve(strict=True) / "null_id.json"
            bad_null_id.write_text(
                json.dumps({"hypotheses": ["H1: A", "H2: B"], "evidence": [{"id": None, "marks": {"H1": "C", "H2": "I"}}]}),
                encoding="utf-8",
            )
            self.assertNotEqual(
                execute(ach_py, "score", "--file", str(bad_null_id)).returncode,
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
            p_diag = execute(ach_py, "diagnosticity", "--file", str(bom_uniform))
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

            p_prof = execute(profile_py, str(raw_csv), "--output", str(prof_json))
            self.assertEqual(p_prof.returncode, 0, p_prof.stderr)
            self.assertEqual(raw_csv.read_bytes(), raw_bytes)
            prof_data = json.loads(prof_json.read_text(encoding="utf-8"))
            self.assertEqual(prof_data["rows_profiled"], 4)
            self.assertEqual(prof_data["duplicate_rows_in_profile"], 1)
            self.assertEqual(prof_data["fields"]["amount"]["missing"], 1)

            # Reject self-overwrite on --output
            p_self = execute(profile_py, str(raw_csv), "--output", str(raw_csv))
            self.assertEqual(p_self.returncode, 2)
            self.assertEqual(raw_csv.read_bytes(), raw_bytes)

            p_rec = execute(reconcile_py, str(raw_csv), str(clean_csv), "--key", "id", "--sum", "amount", "--output", str(rec_json))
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
            p_rec_nan = execute(reconcile_py, str(raw_csv), str(nan_csv), "--key", "id", "--sum", "amount")
            self.assertEqual(p_rec_nan.returncode, 2)

            # Reject missing --key or --sum column instead of matching (None,)
            p_rec_badcol = execute(reconcile_py, str(raw_csv), str(clean_csv), "--key", "typo_col")
            self.assertEqual(p_rec_badcol.returncode, 2)
            self.assertIn("typo_col", p_rec_badcol.stderr)

            # Profile nested JSONL with list/dict values without TypeError
            nested_jsonl = Path(td).resolve(strict=True) / "nested.jsonl"
            nested_jsonl.write_text(
                '{"id": 1, "tags": ["a", "b"], "meta": {"k": 1}}\n'
                '{"id": 1, "tags": ["a", "b"], "meta": {"k": 1}}\n'
                '{"id": 2, "tags": ["c"], "meta": {"k": 2}}\n',
                encoding="utf-8",
            )
            p_nest = execute(profile_py, str(nested_jsonl), "--include-values")
            self.assertEqual(p_nest.returncode, 0, p_nest.stderr)
            nest_data = json.loads(p_nest.stdout)
            self.assertEqual(nest_data["rows_profiled"], 3)
            self.assertEqual(nest_data["duplicate_rows_in_profile"], 1)

            # Final QA script hardening: duplicate CSV headers, ragged overflow cols, multi-char delimiter, sum overflow, 1 vs "1"
            dup_hdr_csv = Path(td).resolve(strict=True) / "dup_hdr.csv"
            dup_hdr_csv.write_bytes(b"id,id\n1,2\n")
            self.assertEqual(
                execute(profile_py, str(dup_hdr_csv)).returncode, 2
            )
            self.assertEqual(
                execute(reconcile_py, str(dup_hdr_csv), str(dup_hdr_csv), "--key", "id").returncode, 2
            )
            ragged_csv = Path(td).resolve(strict=True) / "ragged.csv"
            ragged_csv.write_bytes(b"a,b\n1,2,extra\n")
            self.assertEqual(
                execute(profile_py, str(ragged_csv)).returncode, 2
            )
            self.assertEqual(
                execute(profile_py, str(raw_csv), "--delimiter", "ab").returncode, 2
            )
            self.assertEqual(
                execute(reconcile_py, str(raw_csv), str(clean_csv), "--key", "id", "--delimiter", "ab").returncode, 2
            )
            ovf_csv = Path(td).resolve(strict=True) / "ovf.csv"
            ovf_csv.write_bytes(b"id,amount\n1,1e308\n2,1e308\n")
            p_rec_ovf = execute(reconcile_py, str(ovf_csv), str(ovf_csv), "--key", "id", "--sum", "amount")
            self.assertEqual(p_rec_ovf.returncode, 2)
            self.assertIn("cannot sum amount", p_rec_ovf.stderr)
            typed_jsonl = Path(td).resolve(strict=True) / "typed.jsonl"
            typed_jsonl.write_text('{"k": 1}\n{"k": "1"}\n', encoding="utf-8")
            p_typed = execute(profile_py, str(typed_jsonl), "--include-values")
            self.assertEqual(p_typed.returncode, 0, p_typed.stderr)
            top_vals = json.loads(p_typed.stdout)["fields"]["k"]["top_values"]
            self.assertEqual(len(top_vals), 2)
            self.assertEqual({type(item[0]).__name__ for item in top_vals}, {"int", "str"})

    def test_csv_dialect(self):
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
