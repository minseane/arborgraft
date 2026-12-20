import hashlib
import re
import subprocess
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parents[1] if TESTS.parent.name == "03_CAPABILITY_ROUTING" else TESTS.parent
SRC = TESTS.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from workbench_core import layout
LAYOUT = layout.detect_layout(ROOT)
from workbench_core import catalog
from workbench_core.paths import digest
from workbench_core.router import route, search_skills
from workbench_core.loader import load


GOOD = b"---\nname: proof\ndescription: Check release evidence\n---\n[details](notes.md) [helper](helper.py). See `witness.md`.\n"

def sha(data):
    return hashlib.sha256(data).hexdigest()


def skill(skill_id, description="", partition="main", **fields):
    return dict(id=skill_id, name=skill_id, description=description, partition=partition,
                status="canonical", route_enabled=True, dependencies=[], **fields)

def registry():
    return {
        "canonical": [
            skill("proof", "verify release evidence", negative_triggers=["draft only"]),
            skill("captions", "normalize subtitle timing", "secondary_design"),
            skill("receipt-a", "reconcile transaction receipts"),
            skill("receipt-b", "reconcile transaction receipts"),
            dict(skill("runtime-tool"), dependencies=["cli:missing"]),
            skill("web-proof", supported_hosts=["chatgpt"]),
        ],
        "exclusions": ["slack-gif-creator"],
        "candidates": [dict(skill("pending"), status="candidate", route_enabled=False)],
        "variants": [dict(skill("proof"), key="proof@fork", status="variant", route_enabled=False)],
    }

def job(**fields):
    from workbench_core.models import Job
    data = dict(job_id="demo", objective="verify output", intent="release review", project="fixture",
                scope="sample", inputs=[], allowed_reads=["library", "out"], allowed_writes=["out"],
                forbidden_side_effects=["network"], risk="low", constraints=["offline"],
                outputs=[{"path":"out/report.txt","sha256":sha(b"done")}],
                acceptance_criteria=["hash matches"], required_capabilities=[],
                approval_gates={"delivery":"APPROVED"}, integrator="owner")
    return Job(**(data | fields))


class SearchTests(unittest.TestCase):
    def test_discovery_obeys_filters_even_for_exact_ids(self):
        data = registry()
        data["schema_version"] = 2
        data["canonical"].extend([
            dict(skill("review"), lifecycle_tier="COLD_ARCHIVE", route_enabled=False),
            skill("my-review", project_scopes=["TEST"]),
            dict(skill("blocked-review"), route_enabled=False),
        ])
        def ids(q, **options):
            result = search_skills(data, q, **options)
            self.assertIsNone(result["primary"])
            self.assertIsNone(result["plan"])
            self.assertEqual(result["status"], "MATCHES" if result["candidates"] else "NO_MATCH")
            return [entry["id"] for entry in result["candidates"]]
        self.assertEqual(ids("review"), ["my-review"])
        self.assertEqual(ids("review", include_cold=True)[0], "review")
        self.assertEqual(route(data, "review")["primary"]["id"], "review")
        self.assertFalse(ids("review", project_scope="OTHER"))
        self.assertFalse(ids("review", secondary=True))
        self.assertEqual(ids("proof draft only"), ["web-proof"])
        self.assertFalse(ids("skip review"))
        self.assertFalse(ids("pending"))
        # An inactive ID must not suppress other skills matching the same words.
        data["canonical"].append(skill("pending-checks"))
        self.assertEqual(ids("pending"), ["pending-checks"])
        self.assertFalse(ids("slack-gif-creator"))
        self.assertEqual(ids("proof")[0], "proof")
        self.assertEqual(ids("receipt"), ["receipt-a", "receipt-b"])

    def cli(self, *args, rc=0):
        proc = subprocess.run([sys.executable, "-B", "wb.py", "--json", *args],
                              cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, rc, proc.stderr[-500:])
        return json.loads(proc.stdout) if not rc else proc.stderr

    def test_excluded_skill_cannot_return_by_description_or_support(self):
        data = registry()
        data["canonical"].extend([
            skill("data-cleaning", "validate tabular data"),
            dict(skill("python-testing"), name="Python Checks"),
        ])
        for query in ("không dùng skill data-cleaning nhưng validate tabular data",
                      "do not use the data-cleaning skill but validate tabular data",
                      "validate tabular data, đừng dùng data-cleaning",
                      "validate tabular data except data-cleaning",
                      "no data-cleaning, just validate tabular data"):
            with self.subTest(query=query):
                self.assertIsNone(route(data, query)["primary"])
                self.assertNotIn("data-cleaning", [x["id"] for x in search_skills(data, query)["candidates"]])
        for name in ("python-testing", "python testing", "Python Checks"):
            query = f"không dùng skill {name} nhưng validate tabular data"
            result = route(data, query, supporting={"python-testing": "check"})
            self.assertEqual(result["plan"]["skill_ids"], ["data-cleaning"])
            self.assertIn(("python-testing", "NEGATED_IN_QUERY"),
                          [(r["id"], r["reason"]) for r in result["rejected"]])
        self.assertEqual(route(data, "skip proof, use web-proof")["primary"]["id"], "web-proof")
        for key in ("proof", "skill-creator", "root-and-branch", "using-superpowers", "book-to-skill"):
            if key != "proof":
                data["canonical"].append(skill(key))
            result = route(data, f"no {key}, just validate tabular data", supporting={key: "check"})
            self.assertEqual(result["plan"]["skill_ids"], ["data-cleaning"], key)

    def test_routing_intent_on_shipped_index(self):
        for query, expected in (
            ("Giúp tôi chạy python testing cho module này", "python-testing"),
            ("Hãy giúp anh làm data cleaning cho file CSV này", "data-cleaning"),
            ("avoid data-cleaning and run python tests", "python-testing"),
            ("thay vì dùng data-cleaning, hãy python testing", "python-testing"),
            ("đừng bỏ qua python testing", "python-testing"),
        ):
            with self.subTest(query=query):
                self.assertEqual((self.cli("route", query)["primary"] or {}).get("id"), expected)
        for query in ("clean and validate invoice csv spreadsheet",
                      "clean and validate circuit diagram hardware"):
            self.assertEqual(self.cli("route", query)["status"], "NO_MATCH")
        error = self.cli("load", "desktop-web-app", rc=2)
        self.assertIn(b"UNKNOWN_SKILL_ID", error)
        self.assertNotIn(b"(SELECTED)", error)

    def test_cli_distinguishes_search_and_selection(self):
        self.assertIn(b"--support", self.cli("search", "review", "--support", "proof=why", rc=2))
        self.assertIn(b"--support", subprocess.check_output([sys.executable, "-B", "wb.py", "route", "--help"], cwd=ROOT))
        for query in ("fix typo", "format json", "csv validation"):
            self.assertEqual(self.cli("route", query)["status"], "NO_MATCH")
        self.assertEqual(self.cli("route", "code review")["status"], "NEEDS_REVIEW")
        self.assertEqual(self.cli("search", "skip review")["status"], "NO_MATCH")
        pdf = self.cli("search", "pdf")
        self.assertIn("anthropic-pdf" if LAYOUT.mode == "oss" else "pdf",
                      [item["id"] for item in pdf["candidates"]])
        if LAYOUT.mode == "oss":
            self.assertEqual(self.cli("route", "pdf")["status"], "NO_MATCH")
        else:
            self.assertEqual(self.cli("route", "review")["primary"]["id"], "review")
            self.assertIn("review", [x["id"] for x in self.cli("search", "review", "--include-cold")["candidates"]])

    def test_documented_examples_against_shipped_index(self):
        # Only replay read-only examples with a literal query or skill ID.
        files = ["README.md"]
        if LAYOUT.mode == "oss":
            files.extend(["docs/readme.vi.md", "docs/user-guide.md", "docs/user-guide.vi.md",
                          "skills/core/workbench-router/SKILL.md"])
        else:
            files.extend(["01_ARCHITECTURE/SKILL_ROUTER.md", "03_CAPABILITY_ROUTING/README.md"])
        examples = set()
        for rel in files:
            text = (ROOT / rel).read_text(encoding="utf-8")
            found = re.findall(r'\b(route|search) "([^"\n]+)"', text)
            self.assertTrue(found, rel)
            examples.update(found)
            examples.update(("load", key) for key in re.findall(
                r'(?:wb\.py |[\x60])load ([a-z0-9][a-z0-9-]*)[\x60\n]', text))
        for command, arg in sorted(examples):
            with self.subTest(command=command, arg=arg):
                result = self.cli(command, arg)
                if command == "route":
                    self.assertEqual(result["status"], "SELECTED")
                    self.assertEqual(result["primary"]["id"], "data-cleaning")
                elif command == "search":
                    self.assertEqual(result["status"], "MATCHES")
                    self.assertIsNone(result["primary"])
                    self.assertIsNone(result["plan"])
                    self.assertTrue(result["candidates"])
                    self.assertFalse(any(row["archived"] for row in result["candidates"]))
                else:
                    self.assertEqual(result["status"], "read")
                    self.assertEqual(result["bytes"]["encoding"], "base64")
                    self.assertEqual(sha((ROOT / result["path"]).read_bytes()), result["sha256"])

class FrontmatterTests(unittest.TestCase):
    def test_frontmatter(self):
        from workbench_core.frontmatter import parse
        meta = parse(b"---\nname: test\ndescription: >-\n  Read the input\n  safely.\nallowed-tools: [Read, Grep]\nmetadata:\n  author: somebody\n---\nbody")
        self.assertEqual(meta["description"], "Read the input safely.")
        self.assertEqual(meta["allowed-tools"], ["Read", "Grep"])
        self.assertEqual(meta["metadata"], {"author":"somebody"})
        self.assertIn("missing:license", meta["issues"])
        self.assertIn("unclosed", parse(b"---\nname: demo")["issues"])
        malformed = parse(b"---\nname: a\nname: b\ndescription: !unsafe example\n---\n")
        self.assertIn("duplicate:name", malformed["issues"])
        self.assertIsNone(malformed["name"])
        self.assertIsNone(malformed["description"])

class RoutingTests(unittest.TestCase):
    def test_cases(self):
        for case in (
            {'id': 'approved-main', 'query': 'verify release evidence', 'status': 'SELECTED', 'primary': 'proof', 'tier': 'main', 'rejected': {}},
            {'id': 'anti-trigger', 'query': 'verify release evidence draft only', 'status': 'NO_MATCH', 'primary': None, 'rejected': {'proof': 'ANTI_TRIGGER'}},
            {'id': 'secondary-fallback', 'query': 'normalize subtitle timing', 'status': 'SELECTED', 'primary': 'captions', 'tier': 'secondary', 'rejected': {}},
            {'id': 'explicit-secondary', 'query': 'verify release evidence', 'secondary': True, 'status': 'NO_MATCH', 'primary': None, 'rejected': {}},
            {'id': 'ambiguous', 'query': 'reconcile transaction receipts', 'status': 'NEEDS_REVIEW', 'primary': None, 'rejected': {}},
            {'id': 'no-match', 'query': 'quokka moonbase hematite', 'status': 'NO_MATCH', 'primary': None, 'rejected': {}},
            {'id': 'retired', 'query': 'slack-gif-creator', 'status': 'NO_MATCH', 'primary': None, 'rejected': {'slack-gif-creator': 'NO_ROUTE'}},
            {'id': 'candidate', 'query': 'pending', 'status': 'NO_MATCH', 'primary': None, 'rejected': {'pending': 'CANDIDATE_NOT_ENABLED'}},
            {'id': 'variant', 'query': 'proof@fork', 'status': 'NO_MATCH', 'primary': None, 'rejected': {'proof@fork': 'VARIANT_NOT_PROMOTED'}},
            {'id': 'dependency-local-read', 'query': 'runtime-tool', 'status': 'SELECTED', 'primary': 'runtime-tool', 'tier': 'main', 'rejected': {}},
            {'id': 'host-unsupported-local-read', 'query': 'web-proof', 'status': 'SELECTED', 'primary': 'web-proof', 'tier': 'main', 'rejected': {}},
            {'id': 'host-local-catalog-route', 'query': 'proof', 'host': 'antigravity', 'status': 'SELECTED', 'primary': 'proof', 'tier': 'main', 'rejected': {}},
            {'id': 'host-native-unknown-local-read', 'query': 'proof', 'host': 'chatgpt', 'status': 'SELECTED', 'primary': 'proof', 'tier': 'main', 'rejected': {}},
        ):
            with self.subTest(case=case["id"]):
                result = route(registry(), case["query"], host=case.get("host","codex"),
                               secondary=case.get("secondary",False))
                self.assertEqual(result["status"], case["status"])
                self.assertEqual(result["primary"]["id"] if result["primary"] else None, case["primary"])
                if "tier" in case:
                    self.assertEqual(result["tier"], case["tier"])
                for key, reason in case["rejected"].items():
                    self.assertIn((key, reason), {(item["id"], item["reason"]) for item in result["rejected"]})

    def test_unknown_dependency_does_not_block_local_skill_selection(self):
        result = route(registry(), "runtime tool")
        self.assertEqual(result["status"], "SELECTED")
        self.assertEqual(result["primary"]["id"], "runtime-tool")
        self.assertIn(("runtime-tool", "DEPENDENCY_UNKNOWN"),
                      {(row["id"], row["reason"]) for row in result["warnings"]})
        self.assertTrue(result["plan"]["local_read_required"])
        self.assertEqual(result["native_invocation"], "NOT_EXECUTED_BY_ROUTER")

    def test_unknown_native_host_does_not_block_local_skill_selection(self):
        result = route(registry(), "proof", host="chatgpt")
        self.assertEqual(result["status"], "SELECTED")
        self.assertEqual(result["primary"]["id"], "proof")
        self.assertEqual(result["host_capabilities"]["skill:native-invoke"], "UNKNOWN")
        self.assertEqual(result["native_invocation"], "NOT_EXECUTED_BY_ROUTER")

    def test_all_source_partitions_compete_in_one_ranking(self):
        data = {
            "canonical": [
                skill("main-brief", "review a source file", "main"),
                skill("secondary-precise", "review a source file terminology and context", "secondary"),
            ],
            "exclusions": [],
            "candidates": [],
            "variants": [],
        }
        result = route(data, "review source file terminology context")
        self.assertEqual(result["status"], "SELECTED")
        self.assertEqual(result["primary"]["id"], "secondary-precise")
        self.assertEqual(result["searched"], ["main", "secondary"])

    def test_multi_skill_and_authority(self):
        result = route(registry(), "proof", contract=job(),
                       supporting={"captions":"independent timing check", "proof":"duplicate"})
        self.assertEqual([row["id"] for row in result["supporting"]], ["captions"])
        self.assertIn("DUPLICATE", {row["reason"] for row in result["rejected"]})
        self.assertEqual(result["plan"]["integrator"], "owner")
        self.assertFalse(result["plan"]["executes_skills"])
        self.assertTrue(job().allows("out/report.txt", write=True, gate="delivery"))
        self.assertFalse(job().allows("out/report.txt", write=True))
        self.assertFalse(job().allows("outside/report.txt", write=True, gate="delivery"))
        self.assertFalse(job().allows("out/report.txt", write=True, gate="delivery", effect="network"))
        self.assertFalse(job().allows("out/../outside.txt"))
        denied = route(registry(), "proof", contract=job(required_capabilities=["mcp:unknown"]))
        self.assertEqual(denied["status"], "NEEDS_REVIEW")

class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=".wpb-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve(strict=True)
        self.lib = self.root / "library"
        self.lib.mkdir()
        self.file = self.lib / "SKILL.md"
        self.file.write_bytes(GOOD)
        (self.lib / "notes.md").write_bytes(b"notes")
        (self.lib / "witness.md").write_bytes(b"witness")
        (self.lib / "helper.py").write_bytes(b"raise Exception('never execute')")
        self.item = dict(skill("proof"), path="library/SKILL.md", sha256=sha(GOOD))

    def test_exact_bytes_and_link(self):
        from workbench_core.loader import load
        result = load(self.root, self.item, approved_roots=["library"], references=["notes.md"])
        self.assertEqual(result["bytes"], GOOD)
        self.assertEqual(result["references"][0]["sha256"], sha(b"notes"))
        self.assertEqual(result["references"][0]["bytes"], b"notes")

    def test_explicit_inline_reference(self):
        from workbench_core.loader import load
        result = load(self.root,self.item,approved_roots=["library"],references=["witness.md"])
        self.assertEqual(result["references"][0]["bytes"],b"witness")

    def test_traversal_unlinked_script_and_drift(self):
        from workbench_core.loader import load
        for ref in ["../notes.md", "unlinked.md", "helper.py", "C:/notes.md", "notes.md:secret"]:
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                load(self.root, self.item, approved_roots=["library"], references=[ref])
        with self.assertRaises(ValueError):
            load(self.root, dict(self.item,path="../SKILL.md"), approved_roots=["library"])
        with self.assertRaises(ValueError):
            load(self.root, self.item, approved_roots=["out"])
        self.file.write_bytes(b"drift")
        with self.assertRaisesRegex(ValueError, "hash"):
            load(self.root, self.item, approved_roots=["library"])
        self.file.unlink()
        with self.assertRaises(FileNotFoundError):
            load(self.root, self.item, approved_roots=["library"])

    def test_symlink_escape(self):
        from workbench_core.loader import load
        outside = self.root / "outside.md"
        outside.write_bytes(b"secret")
        (self.lib / "notes.md").unlink()
        try:
            (self.lib / "notes.md").symlink_to(outside)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows did not grant symlink creation (WinError 1314)")
            raise
        with self.assertRaises(ValueError):
            load(self.root, self.item, approved_roots=["library"], references=["notes.md"])

    def test_symlink_guard(self):
        from workbench_core.loader import load
        symlink = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda path: path.name == "notes.md" or symlink(path)):
            with self.assertRaisesRegex(ValueError, "symlink"):
                load(self.root, self.item, approved_roots=["library"], references=["notes.md"])

class HostRoutingRegressionTests(unittest.TestCase):
    def test_local_catalog_selection_is_independent_of_host_local_read(self):
        for host in ("codex", "antigravity", "chatgpt"):
            with self.subTest(host=host):
                result = route(registry(), "proof", host=host)
                self.assertEqual(result["status"], "SELECTED")
                self.assertEqual(result["primary"]["id"], "proof")
                self.assertEqual(result["native_invocation"], "NOT_EXECUTED_BY_ROUTER")
                self.assertEqual(result["plan"]["executes_skills"], False)
                self.assertEqual(result["plan"]["native_invocation"], "NOT_EXECUTED_BY_ROUTER")

    def test_native_invocation_requirement_is_a_separate_gate(self):
        chatgpt = route(
            registry(), "proof", host="chatgpt",
            contract=job(required_capabilities=["skill:native-invoke"]),
        )
        self.assertEqual(chatgpt["status"], "NEEDS_REVIEW")
        self.assertEqual(chatgpt["missing_capabilities"]["skill:native-invoke"], "UNKNOWN")

        codex = route(
            registry(), "proof", host="codex",
            contract=job(required_capabilities=["skill:native-invoke"]),
        )
        self.assertEqual(codex["status"], "NEEDS_REVIEW")
        self.assertEqual(codex["missing_capabilities"]["skill:native-invoke"], "DECLARED")

        antigravity = route(
            registry(), "proof", host="antigravity",
            contract=job(required_capabilities=["skill:native-invoke"]),
        )
        self.assertEqual(antigravity["status"], "SELECTED")
        self.assertEqual(antigravity["host_capabilities"]["skill:native-invoke"], "AVAILABLE")

    def test_declared_capability_is_not_misreported_as_unknown_or_available(self):
        from workbench_core.host import Host
        runtime = Host("fixture", "fixture", None, (), ("skill:native-invoke",), (), ())
        self.assertEqual(runtime.capability("skill:native-invoke"), "DECLARED")

    def test_free_text_compatibility_is_not_misreported_as_host_unknown(self):
        from workbench_core.host import Host
        runtime = Host("codex", "fixture", None, (), (), (), ())
        candidate = skill("requires-cli", compatibility="Requires an external CLI")
        self.assertEqual(runtime.assess(candidate), "SKILL_COMPATIBILITY_UNVERIFIED")

class RouterAndLoaderTests(unittest.TestCase):
    def test_loader_detects_sha256_tampering(self):
        with tempfile.TemporaryDirectory(prefix=".aw-load-") as td:
            tmp = Path(td).resolve(strict=True)
            skill_rel = "skills/core/demo-skill/SKILL.md"
            skill_file = tmp / skill_rel
            skill_file.parent.mkdir(parents=True)
            original = b"---\nname: demo-skill\ndescription: Demo\n---\n# Demo\n"
            skill_file.write_bytes(original)

            entry = {
                "id": "demo-skill",
                "status": "selected",
                "version": "1.0.0",
                "source": "core",
                "path": skill_rel,
                "sha256": digest(original),
            }
            loaded = load(tmp, entry, approved_roots=["skills/core"])
            self.assertEqual(loaded["status"], "read")
            self.assertEqual(loaded["sha256"], entry["sha256"])

            skill_file.write_bytes(original + b"\n# tampered\n")
            with self.assertRaises(ValueError):
                load(tmp, entry, approved_roots=["skills/core"])

    def test_validate_oss_reports_rebuild_hint_on_skill_drift(self):
        with tempfile.TemporaryDirectory(prefix=".aw-cat-") as td:
            tmp = Path(td).resolve(strict=True)
            (tmp / "src/workbench_core").mkdir(parents=True)
            (tmp / "config").mkdir()
            (tmp / "skills/core/sample").mkdir(parents=True)
            (tmp / "skills/third-party").mkdir(parents=True)
            (tmp / "skills/registry").mkdir(parents=True)
            shutil.copy2(ROOT / LAYOUT.curated_sources_path, tmp / "skills/curated_skill_sources.json")
            skill_md = tmp / "skills/core/sample/SKILL.md"
            skill_md.write_text("---\nname: sample\ndescription: Sample skill\nlicense: MIT\n---\n", encoding="utf-8")

            counts = catalog.write_oss_registry(tmp)
            self.assertEqual(counts["canonical"], 1)

            skill_md.write_text("---\nname: sample\ndescription: Edited sample\nlicense: MIT\n---\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "build-registry"):
                catalog.validate_oss(tmp)
