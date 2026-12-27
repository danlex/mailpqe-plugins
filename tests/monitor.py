#!/usr/bin/env python3
"""Session monitor lifecycle tests using a fake CLI, no live mail or model calls."""
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
MONITOR = ROOT / "plugins/claude/scripts/monitor.sh"


class Monitor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="mailpqe-monitor-")
        self.home = Path(self.tmp.name) / "owner's home"
        self.config = self.home / ".claude"
        (self.config / "mailpqe").mkdir(parents=True, mode=0o700)
        self.config.chmod(0o700)
        self.helper = self.home / ".local/share/mailpqe-cloud/bin/mailpqe-bm77"
        self.helper.parent.mkdir(parents=True, mode=0o700)
        self.helper.write_text('''#!/bin/sh
set -eu
[ "${2:-}" != --help ] || exit 2
printf '%s\n' "$$ $*" >>"$HOME/calls"
if [ -f "$HOME/crash-once" ]; then rm "$HOME/crash-once"; exit 13; fi
printf '%s\n' '{"event":"mailpqe.pending","count":1,"latestId":"test-only"}'
exec /bin/sleep 300
''')
        self.helper.chmod(0o700)
        self.env = os.environ.copy()
        for key in list(self.env):
            if key.startswith("MAILPQE_"):
                self.env.pop(key)
        self.env.update(HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.config))
        self.proc = None

    def tearDown(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc.communicate(timeout=5)
        self.tmp.cleanup()

    def binding(self, **overrides):
        path = self.config / "mailpqe/binding.json"
        path.write_text(json.dumps(dict(agent="bm77", provider="anthropic", runtime="claude", **overrides)))
        path.chmod(0o600)

    def start(self):
        self.proc = subprocess.Popen(["sh", str(MONITOR)], env=self.env,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return self.proc

    def event(self):
        with selectors.DefaultSelector() as selector:
            selector.register(self.proc.stdout, selectors.EVENT_READ)
            self.assertTrue(selector.select(timeout=6), "monitor produced no event")
        return json.loads(self.proc.stdout.readline())

    def calls(self):
        path = self.home / "calls"
        return path.read_text().splitlines() if path.exists() else []

    def test_managed_binding_works_without_launch_environment(self):
        self.binding()
        self.start()
        self.assertEqual(self.event()["count"], 1)
        self.assertIn("watch --name=bm77 --automatic --parent-pid", self.calls()[0])

    def test_case_only_assignment_keeps_original_binding_and_helper(self):
        self.binding()
        self.env["MAILPQE_AGENT"] = "BM77"
        self.start()
        self.assertEqual(self.event()["count"], 1)
        self.assertIn("--name=bm77", self.calls()[0])

    def test_crashed_child_restarts_and_session_stop_reaps_it(self):
        self.binding()
        (self.home / "crash-once").touch()
        self.start()
        self.assertEqual(self.event()["count"], 1)
        self.assertEqual(len(self.calls()), 2)
        child_pid = int(self.calls()[-1].split()[0])
        self.proc.terminate()
        self.proc.communicate(timeout=5)
        with self.assertRaises(ProcessLookupError):
            os.kill(child_pid, 0)
        time.sleep(0.1)
        self.assertEqual(len(self.calls()), 2)

    def test_conflicting_agent_or_helper_fails_without_starting(self):
        self.binding()
        for key, value in [("MAILPQE_AGENT", "other"), ("MAILPQE_BIN", "/different/helper")]:
            with self.subTest(key=key):
                env = dict(self.env, **{key: value})
                result = subprocess.run(["sh", str(MONITOR)], env=env, capture_output=True, timeout=3)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.calls())

    def test_symlink_binding_is_rejected(self):
        self.binding()
        path = self.config / "mailpqe/binding.json"
        target = path.with_name("other.json")
        path.rename(target)
        path.symlink_to(target)
        result = subprocess.run(["sh", str(MONITOR)], env=self.env, capture_output=True, timeout=3)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.calls())

    def test_wrong_provider_is_rejected(self):
        path = self.config / "mailpqe/binding.json"
        path.write_text('{"agent":"bm77","provider":"openai","runtime":"claude"}')
        path.chmod(0o600)
        result = subprocess.run(["sh", str(MONITOR)], env=self.env, capture_output=True, timeout=3)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.calls())

    def test_installation_can_finish_after_monitor_start(self):
        tools = self.home / "tools"
        tools.mkdir(mode=0o700)
        sleep = tools / "sleep"
        sleep.write_text('#!/bin/sh\nexec /bin/sleep 0.1\n')
        sleep.chmod(0o700)
        self.env["PATH"] = str(tools) + os.pathsep + self.env["PATH"]
        self.start()
        time.sleep(0.2)
        self.assertFalse(self.calls())
        self.binding()
        self.assertEqual(self.event()["count"], 1)

    def test_explicit_local_assignment_still_works(self):
        self.env.update(MAILPQE_AGENT="bm77", MAILPQE_BIN=str(self.helper))
        self.start()
        self.assertEqual(self.event()["count"], 1)

    def test_disabled_monitor_exits_without_polling(self):
        self.env["MAILPQE_POLL_DISABLED"] = "1"
        result = subprocess.run(["sh", str(MONITOR)], env=self.env, capture_output=True, timeout=3)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(self.calls())

    def test_managed_cloud_profile_uses_native_monitor_not_plugin_autostart(self):
        self.binding()
        control = self.config / "mailpqe/monitor.json"
        control.write_text('{"enabled":true,"strategy":"native-monitor","timeoutMs":1800000}')
        control.chmod(0o600)
        result = subprocess.run(["sh", str(MONITOR), "--plugin"], env=self.env, capture_output=True, timeout=3)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(self.calls())
        self.start()
        self.assertEqual(self.event()["count"], 1)

    def test_installer_embeds_identical_recovery_scripts(self):
        installer = (ROOT / "plugins/claude/bootstrap/mailpqe-install.sh").read_text()
        for name, marker in [("monitor.sh", "MAILPQE_MONITOR_SCRIPT"), ("start-monitor.sh", "MAILPQE_START_MONITOR_SCRIPT")]:
            embedded = installer.split("<<'" + marker + "'\n", 1)[1].split("\n" + marker + "\n", 1)[0] + "\n"
            self.assertEqual(embedded, (ROOT / "plugins/claude/scripts" / name).read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
