import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "bin/wellcut.cjs"


class CliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "demo"
        self.env = {**os.environ, "WELLCUT_DATA_HOME": str(base/"state"), "CODEX_HOME": str(base/"codex"),
                    "TMPDIR": tmp.name, "NO_COLOR": "1"}
        subprocess.run(["git", "init", "-q", self.root], check=True)

    def cli(self, *args, ok=True, cwd=None):
        p = subprocess.run([CLI, *args], env=self.env, cwd=cwd or self.root, capture_output=True, text=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr + p.stdout)
        self.assertNotIn("\033", p.stdout)
        return p

    def test_project_detection_and_preexisting_verify(self):
        (self.root/"package.json").write_text(json.dumps({"packageManager":"pnpm@9", "workspaces":["pkgs/*"],
                                                        "dependencies":{"react":"*", "next":"*","typescript":"*"}}))
        (self.root/"verify").write_text("#!/bin/sh\nexit 0\n")
        (self.root/"verify").chmod(0o755)
        child = self.root/"child"; child.mkdir()
        result = json.loads(self.cli("init", "--json", cwd=child).stdout)
        self.assertEqual(result["detection"]["stack"], ["Next.js","React","TypeScript","Node.js","pnpm","monorepo"])
        self.assertTrue(result["hook_integrity"]["matches"])
        self.cli("doctor")
        self.assertEqual(json.loads(self.cli("report","--json").stdout)["observations"], [])
        self.assertEqual(json.loads(self.cli("init","--json").stdout)["changed"], [])
        checks = self.root/".harness/checks"; checks.write_text("#!/bin/sh\nexit 0\n"); checks.chmod(0o755)
        self.cli("doctor", ok=False)
        self.cli("update", "--all")
        self.cli("doctor")
        self.cli("rollback")
        self.cli("doctor", ok=False)
        self.cli("disable"); self.cli("enable"); self.cli("uninstall")
        self.assertTrue((self.root/"verify").exists())
        self.assertEqual(json.loads(self.cli("projects","--json").stdout)["projects"], [])

    def test_malformed_and_ambiguous_configs(self):
        p = self.root/"package.json"
        p.write_text("[")
        failure = self.cli("init", "--json", ok=False)
        self.assertIn("error", json.loads(failure.stderr))
        self.assertFalse((self.root/"AGENTS.md").exists())
        p.write_text('{"scripts":{"test":"exit 0"}}')
        result = json.loads(self.cli("init","--json").stdout)
        self.assertIn("ambiguous", result["detection"]["issues"][0])
        self.cli("doctor", ok=False)
        self.cli("uninstall")
        cfg = self.root/".codex/hooks.json"; cfg.parent.mkdir(exist_ok=True)
        cfg.write_text('{"hooks":{"Stop":[4]}}')
        self.assertIn("hook", self.cli("init", ok=False).stderr)
        self.assertFalse((self.root/"AGENTS.md").exists())

    def test_brand_and_plain_terminal_contract(self):
        self.assertEqual(self.cli("--version").stdout.strip(), "wellcut 1.0.0")
        self.assertIn("wellcut", self.cli().stdout)
        out = self.cli("init", "--ascii").stdout
        self.assertIn("wellcut v1.0.0", out)
        self.assertIn("[ok] Karpathy guidelines configured", out)
        self.assertIn("[!] Verification needs review", out)
        self.assertIn("hook approvals", out)
        self.assertNotIn("verification configured", out)
        self.assertTrue(out.isascii())
        self.assertEqual(self.cli("update", "--project", ".", "--all", ok=False).returncode, 2)
