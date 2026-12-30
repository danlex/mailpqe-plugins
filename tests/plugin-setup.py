#!/usr/bin/env python3
"""Plugin setup command routing only; no enrollment, network or model calls."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PluginSetup(unittest.TestCase):
    def run_setup(self, runtime, args, assigned=None):
        with tempfile.TemporaryDirectory(prefix="mailpqe-plugin-test-") as temporary:
            plugin = Path(temporary) / "owner's plugin"
            (plugin / "scripts").mkdir(parents=True)
            (plugin / "bootstrap").mkdir()
            shutil.copyfile(ROOT / "plugins" / runtime / "scripts/setup.sh", plugin / "scripts/setup.sh")
            (plugin / "bootstrap/mailpqe-install.sh").write_text('#!/bin/sh\nprintf "<%s>\\n" "$@"\n')
            env = os.environ.copy()
            env.pop("MAILPQE_AGENT", None)
            if assigned is not None:
                env["MAILPQE_AGENT"] = assigned
            return subprocess.run(["sh", str(plugin / "scripts/setup.sh"), *args], env=env,
                                  text=True, capture_output=True, timeout=5)

    def test_claude_routes_one_name_and_anthropic_runtime(self):
        result = self.run_setup("claude", ["analyst"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "<analyst>\n<claude>\n<--auto-read-if-unset>\n")

    def test_continuous_monitoring_requires_an_explicit_supported_flag(self):
        for flag in ["--monitor", "--no-monitor"]:
            result = self.run_setup("claude", ["analyst", flag])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, f"<analyst>\n<claude>\n<{flag}>\n<--auto-read-if-unset>\n")
        self.assertNotEqual(self.run_setup("claude", ["analyst", "--dispatch"]).returncode, 0)

    def test_explicit_reading_choice_overrides_the_first_time_default(self):
        for runtime,args in [("claude",["analyst","--monitor","--auto-read"]),("openai",["analyst","codex-cloud","--auto-read"])]:
            result=self.run_setup(runtime,args)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn("<--auto-read>",result.stdout)
            self.assertNotIn("<--auto-read-if-unset>",result.stdout)
        for runtime,args in [("claude",["analyst","--no-auto-read"]),("openai",["analyst","codex-cloud","--no-auto-read"])]:
            result=self.run_setup(runtime,args)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn("<--no-auto-read>",result.stdout)
            self.assertNotIn("<--auto-read-if-unset>",result.stdout)
        self.assertNotEqual(self.run_setup("claude",["analyst","--auto-read","--no-auto-read"]).returncode,0)

    def test_codex_requires_explicit_supported_coordinator(self):
        for runtime in ["codex", "codex-cloud"]:
            result = self.run_setup("openai", ["reviewer", runtime])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, f"<reviewer>\n<{runtime}>\n<--auto-read-if-unset>\n")
        self.assertNotEqual(self.run_setup("openai", ["reviewer", "claude"]).returncode, 0)
        self.assertNotEqual(self.run_setup("openai", ["reviewer"]).returncode, 0)

    def test_existing_assignment_cannot_silently_change(self):
        self.assertNotEqual(self.run_setup("claude", ["other"], assigned="current").returncode, 0)
        self.assertNotEqual(self.run_setup("openai", ["other", "codex"], assigned="current").returncode, 0)
        self.assertEqual(self.run_setup("claude", ["current"], assigned="current").returncode, 0)

    def test_case_only_assignment_keeps_the_same_identity(self):
        self.assertEqual(self.run_setup("claude", ["tvlragy"], assigned="TVLRAGY").returncode, 0)
        self.assertEqual(self.run_setup("openai", ["TVLRAGY", "codex"], assigned="tvlragy").returncode, 0)

    def test_shell_metacharacters_remain_an_argument_not_code(self):
        value = "$(echo SHOULD_NOT_RUN)"
        result = self.run_setup("claude", [value])
        self.assertEqual(result.stdout, f"<{value}>\n<claude>\n<--auto-read-if-unset>\n")

    def test_bundled_bootstraps_match_and_preserve_native_release_pin(self):
        expected = (ROOT / "plugins/claude/bootstrap/mailpqe-install.sh").read_bytes()
        self.assertEqual((ROOT / "plugins/openai/bootstrap/mailpqe-install.sh").read_bytes(), expected)
        self.assertIn(b'https://mailpqe.tvl.tech/releases/0.6.6/native-install.sh', expected)
        self.assertIn(b'e0c48e7e0bf71344d849ce6a2b994e13137c719067cc7e4838ca9eef32c86248', expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
