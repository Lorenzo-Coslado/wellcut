"""Install a local npm tarball and exercise its public commands from a disposable checkout."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def test_package(archive):
    with tempfile.TemporaryDirectory() as work:
        base = Path(work).resolve()
        package = base / archive.name
        shutil.copyfile(archive, package)
        repo = base / "parcel"
        repo.mkdir()
        home = base / "home"
        home.mkdir()
        prefix = base / "tools"
        env = {
            "PATH": str(prefix / "bin") + os.pathsep + os.environ["PATH"],
            "HOME": str(home), "TMPDIR": str(base),
            "CODEX_HOME": str(base / "codex"), "WELLCUT_DATA_HOME": str(base / "state"),
            "npm_config_cache": str(base / "cache"), "npm_config_offline": "true",
            "npm_config_ignore_scripts": "true", "npm_config_audit": "false",
            "npm_config_fund": "false", "npm_config_update_notifier": "false",
            "NO_COLOR": "1", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
        }

        def run(*cmd, expect=0):
            proc = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
            if proc.returncode != expect:
                raise RuntimeError(f"{cmd[0]} returned {proc.returncode}: {proc.stderr}")
            return proc

        def cli(*args):
            return json.loads(run("wellcut", *args, "--json").stdout)

        run("git", "init", "-q")
        guide = repo / "AGENTS.md"
        original = b"Keep this project instruction.\r\n"
        guide.write_bytes(original)
        (repo / "test_size.py").write_text("import unittest\nclass TestSize(unittest.TestCase):\n"
                                          "    def test_size(self): self.assertEqual(len('abc'), 3)\n")
        before = sorted(repo.iterdir())
        run("npm", "install", "-g", "--prefix", str(prefix), str(package))
        assert before == sorted(repo.iterdir()) and guide.read_bytes() == original
        assert not (base / "state").exists() and not (base / "codex").exists()
        metadata = json.loads((prefix / "lib/node_modules/wellcut/package.json").read_text())
        assert run("wellcut", "--version").stdout.strip() == f"wellcut {metadata['version']}"
        assert "--help" in run("wellcut", "--help").stdout

        # Exercise npm exec resolution independently of the global binary and cache.
        env["PATH"] = os.environ["PATH"]
        env["npm_config_cache"] = str(base / "npx-cache")
        result = run("npx", "--yes", "--package", str(package), "wellcut", "init", "--json")
        assert json.loads(result.stdout)["state"] == "enabled"
        env["PATH"] = str(prefix / "bin") + os.pathsep + os.environ["PATH"]
        assert cli("init")["changed"] == []
        assert cli("doctor")["state"] == "enabled"
        assert cli("projects")["projects"][0]["root"] == str(repo)
        assert cli("report")["observations"] == []
        output = run("wellcut", "status", "--ascii").stdout
        assert output.isascii() and "\033" not in output
        run("./verify")
        assert cli("disable")["state"] == "disabled" and guide.read_bytes() == original
        assert cli("rollback")["state"] == "enabled"
        assert cli("update", "--all")["updates"][0]["changed"] == []
        assert cli("uninstall")["state"] == "absent" and guide.read_bytes() == original
        cli("init", "--global")
        cli("uninstall", "--global")
        invalid = run("wellcut", "init", "--project", str(home), "--json", expect=1)
        assert not invalid.stdout and "error" in json.loads(invalid.stderr)
        run("npm", "uninstall", "-g", "--prefix", str(prefix), "wellcut")
        assert not (prefix / "bin/wellcut").exists()
        print("Offline npm and npx installation, verification and lifecycle passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    test_package(parser.parse_args().archive.resolve())
