"""Transactions on disposable installs. No network or live workspaces."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from workbench_core import upgrade as u

LAUNCHER = b"""PUBLIC_TREE_SHA256 = ''
import json, pathlib, sys, tomllib
root = pathlib.Path.cwd()
version = tomllib.loads((root/'pyproject.toml').read_text())['project']['version']
if sys.argv[1:] == ['--version']:
    print(version)
elif sys.argv[1:] == ['--json', 'diagnose']:
    print(json.dumps(dict(ok=True, root=str(root), version=version)))
else:
    sys.exit(2)
"""


def fixture(version, files, launcher=LAUNCHER):
    payload = {"pyproject.toml": f'[project]\nname="arborgraft"\nversion="{version}"\n'.encode(),
               "wb.py": launcher, **files}
    payload[u.MANIFEST] = u.make_manifest(payload, version)
    return payload


def archive(files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return data.getvalue()


class Upgrade(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "install"
        self.root.mkdir()
        self.old = fixture("3.0.0", {"README.md": b"old", "docs/obsolete.md": b"retire"})
        self.new = fixture("3.0.1", {"README.md": b"new", "docs/new.md": b"added"})
        self.private = {"workspaces/job/result.txt": b"private", "config/prefs.local.json": b"private"}
        for name, data in (self.old | self.private).items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        self.path = self.base / "arborgraft-v3.0.1-source.zip"
        self.write_release()
        # Only the craft/content lint is substituted for this miniature release.
        self.lint = self.enterContext(patch("workbench_core.linter.check_public", return_value=[]))

    def write_release(self):
        self.path.write_bytes(archive(self.new))
        self.pin = hashlib.sha256(self.path.read_bytes()).hexdigest()
        (self.base / "SHA256SUMS.txt").write_text(f"{self.pin}  {self.path.name}\n", encoding="ascii")
        self.apply = ["--zip", str(self.path), "--pin", self.pin, "--allow-retire"]

    def upgrade(self, *argv):
        parser = argparse.ArgumentParser()
        u.add_arguments(parser)
        return u.run(self.root, parser.parse_args(argv))

    def test_recover_with_publication_alias(self):
        # Recreate the exact two names left by a crash between link() and unlink().
        pending = self.root / u.PENDING
        create = tempfile.NamedTemporaryFile
        names = []

        def observe(**kwargs):
            stream = create(**kwargs)
            if Path(stream.name).parent == pending.parent:
                names.append(Path(stream.name))
            return stream

        with patch.object(tempfile, "NamedTemporaryFile", observe), \
                patch.object(u, "_post_check", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            self.upgrade(*self.apply)
        self.assertEqual(len(names), 1)
        names[0].hardlink_to(pending)
        self.assertEqual(self.upgrade("--recover")["status"], "RECOVERED")
        self.assertEqual(self.upgrade("--recover")["status"], "NOTHING_TO_RECOVER")

    def test_three_sides(self):
        a, b, c = "old", "new", "edited"
        for values, outcome in [
            ((a, a, a), "keep"), ((a, a, b), "replace"), ((a, b, b), "keep"),
            ((a, c, a), "conflict"), ((a, None, b), "conflict"), ((a, a, None), "retire"),
            ((a, c, None), "conflict"), ((a, None, None), "keep"), ((None, None, b), "add"),
            ((None, b, b), "conflict"), ((None, c, None), "keep"),
        ]:
            self.assertEqual(u._decision(*values), outcome, values)

    def test_preview_no_writes_conflicts_and_pin(self):
        preview = ["--zip", str(self.path), "--check-only"]
        self.assertEqual(self.upgrade(*preview)["retire"], ["docs/obsolete.md"])
        with self.assertRaisesRegex(ValueError, "pin"):
            self.upgrade("--zip", str(self.path), "--pin", "1" * 64)
        with self.assertRaisesRegex(ValueError, "allow-retire"):
            self.upgrade(*self.apply[:-1])
        with self.assertRaisesRegex(ValueError, "allow-retire"):
            with patch.object(u, "_latest", return_value="v3.0.1"), patch.object(
                    u, "_fetch", side_effect=[(self.base / "SHA256SUMS.txt").read_bytes(), self.path.read_bytes()]):
                self.upgrade("--latest", "--pin", self.pin)
        (self.root / "docs/new.md").write_bytes(b"added")
        (self.root / "README.md").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "UPGRADE_LOCAL_CONFLICT") as failure:
            self.upgrade(*preview)
        self.assertIn("docs/new.md", str(failure.exception))
        self.assertIn("README.md", str(failure.exception))
        self.assertFalse((self.root / u.STORE).exists())

    def test_manifest_ownership_and_invalid_sources(self):
        for path in ["workspaces/.gitkeep", "workspaces/data", "10_PROJECTS/job", ".git/config",
                     "config/foo.local.json", "skills/local_catalog/x", "../a", "docs/NUL.txt",
                     "Docs/wrong.md", "docs/X.txt", "docs/sub.lock"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                u.unpack(archive(self.new | {path: b"", "docs/x.txt": b""}))
        forged = json.loads(self.old[u.MANIFEST])
        forged["files"]["docs/user.md"] = forged["files"]["README.md"]
        (self.root / u.MANIFEST).write_bytes(u.json_bytes(forged))
        with self.assertRaisesRegex(ValueError, "seal"):
            self.upgrade(*self.apply)
        wrong = self.new[u.MANIFEST].replace(b"arborgraft", b"another")
        with self.assertRaises(ValueError):
            u.unpack(archive(self.new | {u.MANIFEST: wrong}))
        for name in ("wb.py", u.MANIFEST):
            (self.root / name).write_bytes(self.new[name])
        with self.assertRaisesRegex(ValueError, "downgrade"):
            u._plan(self.root, self.old, "3.0.0")
        with patch.object(u, "_fetch", return_value=b'{"draft":false,"prerelease":true,"tag_name":"v3.0.1"}'):
            with self.assertRaises(ValueError):
                u._latest()
        link = zipfile.ZipInfo("docs/link")
        link.external_attr = 0o120777 << 16
        with self.assertRaisesRegex(ValueError, "Unsafe ZIP"):
            u.unpack(archive(self.new | {link: b"file"}))
        with self.assertRaisesRegex(ValueError, "redirect"):
            u._GitHub().redirect_request(None, None, 302, "", {}, "https://example.org/untrusted")

    def test_swaps_noop_backup_scope_and_real_post_checks(self):
        with patch.object(u, "run_python", wraps=u.run_python) as calls:
            result = self.upgrade(*self.apply)
            self.assertTrue(result["post_check"])
            backup = self.root / result["backup"]
            self.assertEqual({p.relative_to(backup).as_posix() for p in backup.rglob("*") if p.is_file()},
                             set(self.old))
            for name, data in (self.new | self.private).items():
                self.assertEqual((self.root / name).read_bytes(), data)
            self.assertFalse((self.root / "docs/obsolete.md").exists())
            with patch.object(u, "_latest", return_value="v3.0.1"), patch.object(
                    u, "_fetch", side_effect=[(self.base / "SHA256SUMS.txt").read_bytes(), self.path.read_bytes()]):
                self.assertEqual(self.upgrade("--latest", "--pin", self.pin)["status"], "NOOP")
            self.assertEqual([call.args[1:] for call in calls.call_args_list],
                             [("wb.py", "--version"), ("wb.py", "--json", "diagnose")] * 2)

    def test_interrupted_before_manifest_preserves_post_crash_edits(self):
        real = u._set_file

        def interrupt(root, name, before, data):
            if name == u.MANIFEST:
                raise InterruptedError
            real(root, name, before, data)

        with patch.object(u, "_set_file", side_effect=interrupt), self.assertRaises(InterruptedError):
            self.upgrade(*self.apply)
        (self.root / "README.md").write_bytes(b"my changes")
        with self.assertRaisesRegex(ValueError, "Edited"):
            self.upgrade("--recover")
        self.assertEqual((self.root / "README.md").read_bytes(), b"my changes")
        (self.root / "README.md").write_bytes(b"new")
        self.assertEqual(self.upgrade("--recover")["status"], "RECOVERED")
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_broken_new_launcher_recovery_from_clean_sibling_twice(self):
        self.new = fixture("3.0.2", {"README.md": b"new"}, LAUNCHER.splitlines(keepends=True)[0] + b"raise SystemExit(3)")
        self.path = self.base / "arborgraft-v3.0.2-source.zip"
        self.write_release()
        with self.assertRaisesRegex(ValueError, "launcher version"):
            self.upgrade(*self.apply)
        self.assertEqual((self.root / u.MANIFEST).read_bytes(), self.new[u.MANIFEST])
        for expected in ("RECOVERED", "NOTHING_TO_RECOVER"):
            process = u.run_python(u.layout.ROOT, "wb.py", "--json", "upgrade", "--recover", str(self.root))
            self.assertEqual(process.returncode, 0, process.stderr + process.stdout)
            self.assertEqual(json.loads(process.stdout)["status"], expected)
        for name, data in self.old.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def test_recovery_preflights_journal_and_all_backup_bytes(self):
        with patch.object(u, "_post_check", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            self.upgrade(*self.apply)
        journal = self.root / u.PENDING
        raw = journal.read_bytes()
        partial = json.loads(raw)
        partial["changes"].remove("README.md")
        journal.write_bytes(u.json_bytes(partial))
        with self.assertRaisesRegex(ValueError, "Journal changed"):
            self.upgrade("--recover")
        journal.write_bytes(raw)
        backup = next(path for path in (self.root / u.STORE).iterdir() if path.is_dir())
        (backup / "README.md").unlink()
        with self.assertRaises(FileNotFoundError):
            self.upgrade("--recover")
        for name, data in self.new.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertEqual(journal.read_bytes(), raw)

    def test_worktree_never_opens_zip_and_no_base_uses_sibling(self):
        with patch.object(u, "_release", side_effect=AssertionError):
            (self.root / u.MANIFEST).unlink()
            self.assertEqual(self.upgrade(*self.apply)["status"], "PATH_C")
            (self.root / ".git").write_bytes(b"gitdir: elsewhere")
            with patch.object(u, "_git_details", return_value={}):
                self.assertEqual(self.upgrade(*self.apply)["status"], "PATH_B")
        self.assertFalse((self.root / u.STORE).exists())

    def test_writer_and_reminder_backoff(self):
        with u._writer(self.root), self.assertRaises((ValueError, OSError)):
            self.upgrade("--zip", str(self.path), "--check-only")
        (self.root / u.LOCK).write_bytes(b"1")
        self.assertEqual(self.upgrade("--recover")["status"], "NOTHING_TO_RECOVER")
        self.assertEqual((self.root / u.LOCK).read_bytes(), b"")
        with patch.object(u, "_latest", side_effect=OSError) as remote:
            self.assertEqual(self.upgrade("--check-reminder")["status"], "DISABLED")
            (self.root / "config/user_preferences.local.json").write_text('{"upgrade_reminder":true}')
            self.assertEqual(self.upgrade("--check-reminder", "--check-only")["status"], "DUE")
            remote.assert_not_called()
            self.assertEqual(self.upgrade("--check-reminder")["status"], "UNREACHABLE")
            record = json.loads((self.root / u.REMINDER).read_bytes())
            self.assertNotIn("last_success", record)
            self.assertEqual(self.upgrade("--check-reminder")["status"], "NOT_DUE")
            with patch.object(u.time, "time", return_value=record["last_attempt"] + 7 * 86400):
                self.assertEqual(self.upgrade("--check-reminder", "--check-only")["status"], "DUE")
            remote.assert_called_once()
        week = 7 * 86400
        success = record["last_attempt"] + week
        with patch.object(u.time, "time", return_value=success), patch.object(u, "_latest", return_value="v3.0.1"):
            self.assertTrue(self.upgrade("--check-reminder")["update_available"])
        with patch.object(u.time, "time", return_value=success + week), patch.object(u, "_latest", side_effect=OSError):
            self.assertEqual(self.upgrade("--check-reminder")["status"], "UNREACHABLE")
        record = json.loads((self.root / u.REMINDER).read_bytes())
        self.assertEqual((record["last_success"], record["last_attempt"]), (success, success + week))
