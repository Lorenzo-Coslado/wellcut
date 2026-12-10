"""Public lifecycle regression tests use disposable worktrees and private homes."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from product import lifecycle


class Lifecycle(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        self.root = self.work / "project with spaces"
        self.data = self.work / "state"
        self.codex = self.work / "private-home"
        context = patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(self.data), "CODEX_HOME": str(self.codex)})
        context.start()
        self.addCleanup(context.stop)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def cli(self, command, **kwargs):
        return lifecycle.run(command, self.root, **kwargs)

    def test_project_cycle_and_config_restoration(self):
        guide = self.root / "AGENTS.md"
        guide.write_bytes(b"Custom instructions.  \r\n")
        guide.chmod(0o600)
        config = self.root / ".codex/config.toml"
        config.parent.mkdir()
        config.write_bytes(b"[agents]\nmax_depth = 4\n")
        claude = self.root / ".claude"
        claude.symlink_to(self.work)
        self.assertEqual(self.cli("status")["state"], "absent")
        self.assertFalse(self.data.exists())
        self.assertTrue(self.cli("init")["changed"])
        self.assertFalse(self.codex.exists())
        self.assertEqual(self.cli("init")["changed"], [])
        self.assertEqual(self.cli("update")["changed"], [])
        self.assertEqual(len(lifecycle.projects()), 1)
        self.assertEqual(self.cli("disable")["state"], "disabled")
        self.assertEqual(guide.read_bytes(), b"Custom instructions.  \r\n")
        self.assertEqual(stat.S_IMODE(guide.stat().st_mode), 0o600)
        self.assertFalse((self.root / ".agents").exists())
        self.assertFalse((self.root / ".codex/hooks.json").exists())
        self.assertEqual(self.cli("enable")["state"], "enabled")
        note = self.root / ".harness/memory/notes/taches/next.md"
        note.parent.mkdir(parents=True)
        note.write_text("Resume checkpoint\n")
        self.cli("uninstall")
        self.assertEqual(note.read_text(), "Resume checkpoint\n")
        self.assertTrue(claude.is_symlink())
        self.assertEqual(config.read_bytes(), b"[agents]\nmax_depth = 4\n")
        self.assertEqual(lifecycle.projects(), [])
        self.assertEqual(list((self.data / "installations").iterdir()), [])

    def test_shared_file_edits_survive_disable(self):
        self.cli("init")
        guide = self.root / "AGENTS.md"
        tail = b"\nUser instruction added after installation.\n"
        guide.write_bytes(guide.read_bytes() + tail)
        hooks = self.root / ".codex/hooks.json"
        value = json.loads(hooks.read_bytes())
        custom = {"hooks": [{"type": "command", "command": "custom-check"}]}
        value["hooks"]["Stop"].append(custom)
        hooks.write_text(json.dumps(value))
        self.cli("disable")
        self.assertEqual(guide.read_bytes(), tail)
        self.assertEqual(json.loads(hooks.read_bytes()), {"hooks": {"Stop": [custom]}})
        self.cli("rollback")
        self.assertIn(tail, guide.read_bytes())
        self.assertIn(custom, json.loads(hooks.read_bytes())["hooks"]["Stop"])
        self.cli("uninstall")
        self.assertEqual(guide.read_bytes(), tail)

    def test_conflict_retains_user_changes(self):
        self.cli("init")
        path = self.root / ".harness/hook.py"
        path.write_text("# local edit\n")
        self.assertEqual(self.cli("status")["conflicts"], [".harness/hook.py"])
        for action in ("disable", "uninstall", "update"):
            with self.assertRaises(ValueError):
                self.cli(action)
        self.assertEqual(path.read_text(), "# local edit\n")
        self.assertTrue((self.root / "verify").exists())

    def test_global_scope_is_explicit_and_independent(self):
        self.codex.mkdir()
        guide = self.codex / "AGENTS.md"
        guide.write_text("User global rules\n")
        self.cli("init")
        self.assertEqual(guide.read_text(), "User global rules\n")
        self.cli("init", global_scope=True)
        self.assertIn("Think Before Coding", guide.read_text())
        self.assertFalse((self.codex / "hooks.json").exists())
        self.cli("disable", global_scope=True)
        self.assertEqual(guide.read_text(), "User global rules\n")
        self.assertEqual(self.cli("status")["state"], "enabled")
        self.cli("uninstall", global_scope=True)

    def test_update_and_rollback_preserve_user_check(self):
        check = self.root / ".harness/checks"
        check.parent.mkdir()
        check.write_text("#!/bin/sh\nexit 0\n")
        check.chmod(0o755)
        self.cli("init")
        hooks = self.root / ".codex/hooks.json"
        original_hooks = hooks.read_bytes()
        check.write_text("#!/bin/sh\n# revised check\nexit 0\n")
        self.assertEqual(self.cli("update")["changed"], [".codex/hooks.json"])
        self.assertNotEqual(hooks.read_bytes(), original_hooks)
        self.cli("rollback")
        self.assertEqual(hooks.read_bytes(), original_hooks)
        self.assertIn("revised", check.read_text())

    def test_pending_recovery_is_journaled_and_confined(self):
        engine = lifecycle.engine
        with patch.object(engine, "finish", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.cli("init")
        self.assertTrue(self.cli("status")["pending"])
        state, = (self.data / "installations").iterdir()
        journal = state / "pending.json"
        original = journal.read_bytes()
        tampered = json.loads(original)
        before_after = next(iter(tampered["changes"].values()))
        tampered["changes"]["private-business.py"] = before_after
        journal.write_text(json.dumps(tampered))
        with self.assertRaisesRegex(ValueError, "Invalid transaction"):
            self.cli("init")
        self.assertFalse((self.root / "private-business.py").exists())
        journal.write_bytes(original)
        self.assertEqual(self.cli("init")["state"], "enabled")
        self.assertFalse(journal.exists())
        self.cli("uninstall")

    def test_rejects_linked_or_in_project_state(self):
        linked = self.work / "linked"
        linked.symlink_to(self.work)
        for location in (self.root / ".wellcut-state", linked / "redirect"):
            with patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(location)}):
                with self.assertRaises(ValueError):
                    self.cli("init")
        (self.root / ".codex").symlink_to(self.work)
        with self.assertRaises(ValueError):
            self.cli("init")
        self.assertFalse((self.work / "hooks.json").exists())

    def test_ignores_stale_project_registration(self):
        self.cli("init")
        self.root.rename(self.work / "moved")
        self.assertEqual(lifecycle.projects()[0]["state"], "unavailable")

    def test_update_records_merged_guidance(self):
        self.cli("init")
        guide = self.root / "AGENTS.md"
        guide.write_bytes(guide.read_bytes() + b"\nUser appendix\n")
        self.cli("update")
        self.assertEqual(self.cli("status")["conflicts"], [])
        self.cli("disable")
        self.assertEqual(guide.read_bytes(), b"\nUser appendix\n")

    def test_malformed_hook_configuration_does_not_change_project(self):
        hooks = self.root / ".codex/hooks.json"
        hooks.parent.mkdir()
        original = b'{"hooks":{"Stop":["custom"]}}'
        hooks.write_bytes(original)
        with self.assertRaises(ValueError):
            self.cli("init")
        self.assertEqual(hooks.read_bytes(), original)
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_global_guide_follows_override_precedence(self):
        self.cli("init", global_scope=True)
        guide = self.codex / "AGENTS.md"
        override = self.codex / "AGENTS.override.md"
        override.write_bytes(b"Local override\n")
        self.assertTrue(self.cli("status", global_scope=True)["warnings"])
        self.cli("update", global_scope=True)
        self.assertFalse(guide.exists())
        self.assertIn(b"Think Before Coding", override.read_bytes())
        self.cli("rollback", global_scope=True)
        self.assertTrue(guide.exists())
        self.assertEqual(override.read_bytes(), b"Local override\n")
        self.cli("uninstall", global_scope=True)

    def test_upgrade_refreshes_retires_and_rolls_back_after_user_edit(self):
        import shutil
        self.cli("init")
        guide = self.root / "AGENTS.md"
        guide.write_bytes(guide.read_bytes() + b"\nUser appendix\n")
        previous_guide = guide.read_bytes()
        workflow = self.root / ".harness/workflow.md"
        previous_workflow = workflow.read_bytes()
        retired = ".harness/revue.md"
        previous_retired = (self.root / retired).read_bytes()
        next_core = self.work / "next-core"
        shutil.copytree(lifecycle.engine.CORE, next_core)
        (next_core / retired).unlink()
        (next_core / ".harness/workflow.md").write_bytes(b"New workflow\n")
        with patch.object(lifecycle.engine, "CORE", next_core), patch.object(lifecycle, "VERSION", "1.0.1"):
            self.assertEqual(self.cli("update")["version"], "1.0.1")
            self.assertFalse((self.root / retired).exists())
            self.assertEqual(workflow.read_bytes(), b"New workflow\n")
            self.assertEqual(self.cli("rollback")["version"], "1.0.0")
        self.assertEqual(workflow.read_bytes(), previous_workflow)
        self.assertEqual(guide.read_bytes(), previous_guide)
        self.assertEqual((self.root / retired).read_bytes(), previous_retired)
        self.cli("uninstall")
        self.assertEqual(guide.read_bytes(), b"\nUser appendix\n")

    def test_block_state_under_another_worktree(self):
        other = self.work / "other-project"
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        with patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(other / "private")}):
            with self.assertRaisesRegex(ValueError, "outside all Git worktrees"):
                self.cli("init")
        self.assertFalse((other / "private").exists())

    def test_interrupted_uninstall_cleans_its_directories_on_retry(self):
        self.cli("init")
        with patch.object(lifecycle, "_remove_empty", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.cli("uninstall")
        self.assertTrue(self.cli("status")["pending"])
        self.cli("uninstall")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [".git"])
        self.assertEqual(list((self.data / "installations").iterdir()), [])

    def test_user_agent_options_remain_in_agents_table_after_disable(self):
        import tomllib
        self.cli("init")
        config = self.root / ".codex/config.toml"
        with config.open("a") as out:
            out.write('job_max_runtime_seconds = 42\n\n[agents.custom]\ndescription = "user"\n')
        self.cli("disable")
        restored = tomllib.loads(config.read_text())
        self.assertEqual(restored, {"agents": {"job_max_runtime_seconds": 42, "custom": {"description": "user"}}})
        self.cli("enable")
        self.assertNotIn(".codex/config.toml", self.cli("status")["managed_files"])

    def test_new_user_agents_table_yields_ownership_to_user_on_update(self):
        import tomllib
        self.cli("init")
        config = self.root / ".codex/config.toml"
        with config.open("a") as out:
            out.write('job_max_runtime_seconds = 42\n')
        self.cli("update")
        self.assertNotIn(".codex/config.toml", self.cli("status")["managed_files"])
        self.assertEqual(tomllib.loads(config.read_text()), {"agents": {"job_max_runtime_seconds": 42}})
        self.cli("rollback")
        self.assertIn("max_threads = 3", config.read_text())
        self.cli("uninstall")
        self.assertEqual(tomllib.loads(config.read_text()), {"agents": {"job_max_runtime_seconds": 42}})

    def test_project_guide_migrates_to_override_and_back(self):
        guide = self.root / "AGENTS.md"
        guide.write_bytes(b"Team instructions\n")
        self.cli("init")
        override = self.root / "AGENTS.override.md"
        override.write_bytes(b"User instructions\n")
        self.cli("update")
        self.assertIn("AGENTS.override.md", self.cli("status")["managed_files"])
        self.assertEqual(guide.read_bytes(), b"Team instructions\n")
        self.assertIn(b"HARNESS-V3:START", override.read_bytes())
        self.cli("disable")
        self.assertEqual(override.read_bytes(), b"User instructions\n")
        override.unlink()
        self.cli("enable")
        self.assertIn("AGENTS.md", self.cli("status")["managed_files"])
        self.cli("uninstall")
        self.assertEqual(guide.read_bytes(), b"Team instructions\n")

    def test_toml_removal_restores_original_whitespace_and_later_user_tables(self):
        config = self.root / ".codex/config.toml"
        config.parent.mkdir()
        original = b'model = "user"   \r\n\r\n\r\n'
        config.write_bytes(original)
        self.cli("init")
        extra = b'\n[features]\ncustom = true\n'
        config.write_bytes(config.read_bytes() + extra)
        self.cli("uninstall")
        self.assertEqual(config.read_bytes(), original + extra)

    def test_migration_of_legacy_state_and_external_guidance(self):
        old = self.work / "terso"
        self.codex.mkdir()
        guide = self.codex / "AGENTS.md"
        guide.write_bytes(b"Keep custom guidance\n")
        legacy_guide = lifecycle.GLOBAL_GUIDE.replace(b"WELLCUT:", b"TERSO:")
        with patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(old), "TERSO_DATA_HOME": str(old)}), \
                patch.object(lifecycle, "GLOBAL_GUIDE", legacy_guide):
            self.cli("init", global_scope=True)
        with patch.dict(os.environ, {"TERSO_DATA_HOME": str(old)}):
            with self.assertRaisesRegex(ValueError, "Terso already manages"):
                self.cli("init", global_scope=True)
        with self.assertRaisesRegex(ValueError, "already managed"):
            self.cli("init", global_scope=True)
        with patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(old)}):
            self.cli("update", global_scope=True)
            self.assertIn(b"WELLCUT:GLOBAL", guide.read_bytes())
            self.cli("rollback", global_scope=True)
            self.assertIn(b"TERSO:GLOBAL", guide.read_bytes())
            self.cli("uninstall", global_scope=True)
            self.assertEqual(guide.read_bytes(), b"Keep custom guidance\n")

    def test_legacy_state_is_scoped_and_duplicate_is_protected(self):
        import shutil
        legacy = self.work / "terso"
        other = self.work / "other-project"
        subprocess.run(["git", "init", "-q", other], check=True)
        with patch.dict(os.environ, {"TERSO_DATA_HOME": str(legacy)}):
            with patch.dict(os.environ, {"WELLCUT_DATA_HOME": str(legacy)}):
                lifecycle.run("init", other)
                lifecycle.run("init", self.root, global_scope=True)
            self.cli("init")
            self.assertEqual(self.cli("update")["changed"], [])
            state, = (self.data / "installations").iterdir()
            shutil.copytree(state, legacy / "installations" / state.name)
            guide = (self.root / "AGENTS.md").read_bytes()
            for action in ("init", "update", "rollback", "disable", "enable", "uninstall"):
                with self.subTest(action=action), self.assertRaisesRegex(ValueError, "another private directory"):
                    self.cli(action)
            self.assertEqual(guide, (self.root / "AGENTS.md").read_bytes())
            self.assertTrue((state / "installation.json").is_file())
