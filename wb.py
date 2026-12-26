"""Run this checkout directly, even from outside its directory."""
import importlib.util
import json
import os
import stat
import sys

PUBLIC_TREE_SHA256 = 'dd59eb36343bb9915e99d64e7d0d71654f2f2cef80355ab1a6e21bf223d10fa3'


def launch():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    sys.dont_write_bytecode = True
    try:
        if sys.version_info < (3, 11):
            raise ValueError("Use Python 3.11 or newer to run wb.py.")
        root = os.path.dirname(os.path.abspath(__file__))
        if "site-packages" in root.lower().split(os.sep):
            raise ValueError("Use the complete source folder outside site-packages.")
        src = os.path.join(root, "src")
        pkg = os.path.join(src, "workbench_core")
        for name in [__file__, src, pkg, os.path.join(root, "pyproject.toml")] + [
                os.path.join(pkg, item + ".py") for item in
                ("__init__", "cli", "layout", "paths", "projects", "linter", "skills",
                 "doctor", "frontmatter", "upgrade", "bridges")]:
            info = os.lstat(name)
            if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                    or (name not in (src, pkg) and not stat.S_ISREG(info.st_mode))):
                raise ValueError("Linked or invalid module in local source")
        sys.path.insert(0, src)
        for module, file in (("workbench_core", "__init__"), ("workbench_core.cli", "cli")):
            spec = importlib.util.find_spec(module)
            if not spec or spec.origin != os.path.join(pkg, file + ".py"):
                raise ValueError("Local source is shadowed. Run python -I -B wb.py diagnose.")
        from workbench_core.cli import main
    except Exception as exc:
        message = str(exc) + " Open a complete clean ArborGraft folder. For interrupted upgrades use its launcher to recover."
        if "--json" in sys.argv:
            print(json.dumps({"ok": False, "error": message}))
        else:
            print(message, file=sys.stderr)
        return 2
    return main()


if __name__ == "__main__":
    sys.exit(launch())
