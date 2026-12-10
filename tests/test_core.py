"""Regression checks through the installed entry points, in disposable repositories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]


class CoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.repo = self.work / "app"
        self.repo.mkdir()
        self.env = {**os.environ, "WELLCUT_DATA_HOME": str(self.work / "state"), "TMPDIR": tmp.name, "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_NOSYSTEM": "1"}
        self.cmd("git", "init", "-q")
        self.cmd(KIT / "bin/wellcut.cjs", "init")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                 "commit", "-qm", "base")

    def cmd(self, *args, data=None, check=True):
        return subprocess.run(args, cwd=self.repo, env=self.env, input=data, text=True,
                              capture_output=True, check=check)

    def hook(self, event, **fields):
        groups = json.loads((self.repo / ".codex/hooks.json").read_text())["hooks"][event]
        command = groups[0]["hooks"][0]["command"]
        event_data = {"session_id": "test/session", **fields}
        return json.loads(self.cmd("sh", "-c", command, data=json.dumps(event_data)).stdout or "{}")

    def test_existing_change_and_subsequent_edit(self):
        draft = self.repo / "user draft"
        draft.write_text("abc")
        self.assertIn("level 4", self.hook("UserPromptSubmit", prompt="[n4] lire")["systemMessage"])
        self.assertIn("Skipped ./verify", self.hook("Stop")["systemMessage"])
        draft.write_text("def")
        self.assertEqual(self.hook("Stop")["decision"], "block")
        self.assertIn("failed", self.hook("Stop")["systemMessage"])
        (self.repo / "test_app.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n")
        self.assertIn("passed", self.hook("Stop", stop_hook_active=True)["systemMessage"])
        report = self.cmd(sys.executable, "-IB", ".harness/hook.py", "report").stdout
        record = json.loads(report)
        self.assertNotIn("baseline", record)
        self.assertNotIn("user draft", report)
        self.assertEqual(len(record["attempts"]), 3)
        self.cmd(sys.executable, "-IB", ".harness/hook.py", "purge")
        self.assertEqual(self.cmd(sys.executable, "-IB", ".harness/hook.py", "report").stdout, "")

    def test_staged_only_and_new_commit(self):
        path = self.repo / "test_app.py"
        path.write_text("import unittest\nclass Test(unittest.TestCase):\n def test_ok(self): pass\n")
        self.hook("UserPromptSubmit", prompt="vérifier")
        self.cmd("git", "add", path.name)
        self.assertIn("passed", self.hook("Stop")["systemMessage"])
        self.hook("UserPromptSubmit", prompt="commit")
        self.cmd("git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                 "commit", "-qm", "feature")
        self.assertIn("passed", self.hook("Stop")["systemMessage"])

    def test_next_turn_preserves_failed_check(self):
        red = self.repo / "test_app.py"
        self.hook("UserPromptSubmit", prompt="corriger")
        red.write_text("import unittest\nclass Test(unittest.TestCase):\n def test_limit(self): self.fail()\n")
        self.assertEqual(self.hook("Stop")["decision"], "block")
        report_cmd = (sys.executable, "-IB", ".harness/hook.py", "report")
        self.assertEqual(json.loads(self.cmd(*report_cmd).stdout)["phase"], "reprise demandée")
        self.hook("Stop", stop_hook_active=True)
        record = json.loads(self.cmd(*report_cmd).stdout)
        self.assertEqual(record["phase"], "arrêt autorisé")
        self.assertIn("échec", record["verification"])
        submit = self.hook("UserPromptSubmit", prompt="reprendre")
        self.assertIn("failed", submit.get("systemMessage", ""))
        stop = self.hook("Stop")
        self.assertNotIn("decision", stop)
        self.assertIn("failed", stop["systemMessage"])
        self.hook("UserPromptSubmit", prompt="corriger")
        red.write_text(red.read_text().replace("self.fail()", "self.assertTrue(True)"))
        self.assertIn("passed", self.hook("Stop")["systemMessage"])
        self.assertFalse(self.hook("UserPromptSubmit", prompt="expliquer"))
        self.assertIn("Skipped ./verify", self.hook("Stop")["systemMessage"])

    def test_interrupted_turn_with_changes_checked_on_resume(self):
        self.hook("UserPromptSubmit", prompt="commencer")
        (self.repo / "test_app.py").write_text(
            "import unittest\nclass Test(unittest.TestCase):\n def test_limit(self): pass\n")
        submit = self.hook("UserPromptSubmit", prompt="[n1] reprendre")
        self.assertIn("interrupted", submit["systemMessage"])
        self.assertIn("passed", self.hook("Stop")["systemMessage"])

    def test_timeout_and_retry(self):
        (self.repo / ".harness/verify-timeout").write_text("1")
        (self.repo / "test_slow.py").write_text("import time\ntime.sleep(10)\n")
        self.assertIn("timed out", self.hook("Stop")["reason"])
        (self.repo / ".harness/verify-timeout").write_text("0")
        self.assertIn("incomplete", self.hook("Stop", stop_hook_active=True)["systemMessage"])

    def test_auto_check_uses_only_runtime_environment(self):
        self.env["HARNESS_TEST_PRIVATE_VALUE"] = "synthetic"
        (self.repo / "test_env.py").write_text(
            "import os, unittest\nclass Test(unittest.TestCase):\n"
            " def test_env(self): self.assertNotIn('HARNESS_TEST_PRIVATE_VALUE', os.environ)\n")
        self.assertIn("passed", self.hook("Stop")["systemMessage"])
        setting = self.repo / ".harness/verify-timeout"
        setting.symlink_to(self.repo / "test_env.py")
        self.assertIn("incomplete", self.hook("Stop", stop_hook_active=True)["systemMessage"])

    def test_checkpoint_retrieval(self):
        folder = self.repo / ".harness/memory/notes/taches"
        folder.mkdir(parents=True)
        note = folder / "reprise.md"
        note.write_text("# Facturation en attente\nTags: seuil\nDétail confidentiel à ouvrir sur demande.")
        args = (sys.executable, "-B", ".harness/memory/search.py", "seuil", "--kind", "taches")
        result = self.cmd(*args).stdout
        self.assertIn("reprise.md", result)
        self.assertNotIn("confidentiel", result)
        note.write_text(note.read_text() + "\nStatut: archivée\n")
        self.assertIn("No matches", self.cmd(*args).stdout)

    def test_pytest_project_with_passing_unittest_needs_explicit_command(self):
        (self.repo / "test_app.py").write_text(
            "import unittest\nclass Test(unittest.TestCase):\n def test_green(self): pass\n"
            "def test_red(): assert False\n")
        (self.repo / "pyproject.toml").write_text("[tool.pytest.ini_options]\n")
        result = self.cmd("./verify", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Detected pytest configuration", result.stderr)

    @unittest.skipUnless(shutil.which("npm"), "npm absent")
    def test_js_scripts_and_mixed_project(self):
        package = {"scripts": {"typecheck": "node -e 'process.exit(0)'",
                               "lint": "node -e 'process.exit(0)'",
                               "test": "node -e 'process.exit(3)'"}}
        (self.repo / "package-lock.json").write_text("{}")
        path = self.repo / "package.json"
        path.write_text(json.dumps(package))
        run = self.cmd("./verify", check=False)
        self.assertEqual(run.returncode, 3)
        self.assertIn("+ npm run lint", run.stdout)
        package["scripts"]["test"] = "node -e 'process.exit(0)'"
        path.write_text(json.dumps(package))
        self.cmd("./verify")
        (self.repo / "test_api.py").write_text("def test_example(): assert False\n")
        self.assertNotEqual(self.cmd("./verify", check=False).returncode, 0)
        (self.repo / "test_api.py").unlink()
        (self.repo / "pyproject.toml").write_text("")
        self.assertNotEqual(self.cmd("./verify", check=False).returncode, 0)
