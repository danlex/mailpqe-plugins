#!/usr/bin/env python3
"""Linux packaging regressions; fake native CLI, no provider or live mailbox."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import uuid

INSTALLER = Path(sys.argv.pop(1)).resolve()
NATIVE_INSTALLER = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else None


class CloudHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="mailpqe-hook-test-"))
        self.home = self.tmp / "owner's home"
        self.home.mkdir(mode=0o700)
        self.config = self.home / ".claude"
        self.config.mkdir(mode=0o700)
        self.original = {
            "permissions": {"deny": ["Bash(sudo *)"]},
            "env": {"KEEP_EXISTING": "yes"},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": "echo keep-existing-hook"}
            ]}]},
        }
        (self.config / "settings.json").write_text(json.dumps(self.original))
        self.helper = self.home / ".local/share/mailpqe-cloud/bin/mailpqe-rag1"
        self.helper.parent.mkdir(parents=True, mode=0o700)
        self.helper.write_text('''#!/bin/sh
set -eu
if [ "$1" = --version ]; then echo 'mailpqe 0.6.6'; exit 0; fi
if [ "$1" = monitor ]; then exit 0; fi
if [ "$1" = triage ]; then
 if [ "$2" = status ]; then
  [ ! -f "$HOME/invalid-consent" ] || exit 90
  if [ -f "$HOME/consent.json" ]; then cat "$HOME/consent.json"; else printf 'null\\n'; fi
  exit
 fi
 printf '%s\\n' "$@" >"$HOME/triage-configure"
 enabled=true; [ "$7" != --disabled ] || enabled=false
 jq -n --arg provider "$4" --arg mode "$6" --argjson enabled "$enabled" '{schema:1,provider:$provider,mode:$mode,enabled:$enabled,revision:"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}' >"$HOME/consent.json"
 exit 0
fi
[ "$1" = pending ] && [ "$2" = --json ] || exit 81
echo pending >>"$HOME/calls"
if [ -f "$HOME/fail" ]; then exit 1; fi
cat "$HOME/response.json"
''')
        self.helper.chmod(0o700)
        self.agent = "rag1"
        self.runtime = "claude"
        identity = self.home / ".mailpqe-cloud/rag1"
        identity.mkdir(parents=True, mode=0o700)
        key = identity / "agent-rag1.json"
        key.write_text("fake identity fixture; never parsed or sent")
        key.chmod(0o600)
        policy = identity / "agent-rag1.policy.json"
        policy.write_text('{"allowedProviders":["anthropic"]}')
        policy.chmod(0o600)
        self.hooks_file = self.config / "settings.json"
        self.env = os.environ.copy()
        for key in list(self.env):
            if key.startswith("MAILPQE_"):
                self.env.pop(key)
        self.env.update(HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.config))
        self.env.pop("MAILPQE_POLL_DISABLED", None)
        self.session = "hook-test-" + uuid.uuid4().hex
        self.state = Path(f"/dev/shm/mailpqe-hooks-{os.getuid()}-rag1/{self.session}.json")
        self.response(0)

    def tearDown(self):
        self.state.unlink(missing_ok=True)
        shutil.rmtree(self.tmp)

    def response(self, count, latest=None):
        (self.home / "response.json").write_text(json.dumps({"count": count, "latestId": latest}))

    def install(self, agent=None, success=True, monitor=None, auto_read=False, reading=None):
        if agent is None:
            agent = self.agent
        args = ["/bin/sh", str(INSTALLER), agent, self.runtime]
        if monitor is not None:
            args.append(monitor)
        if auto_read:
            args.append("--auto-read")
        if reading:
            args.append(reading)
        result = subprocess.run(args, env=self.env,
                                capture_output=True, text=True, timeout=20)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def rename_agent(self, name):
        old_home = self.home / ".mailpqe-cloud" / self.agent
        old_home.rename(old_home.with_name(name))
        new_home = old_home.with_name(name)
        (new_home / f"agent-{self.agent}.policy.json").rename(new_home / f"agent-{name}.policy.json")
        renamed = self.helper.with_name("mailpqe-" + name)
        self.helper.rename(renamed)
        self.helper = renamed
        self.agent = name
        self.state = self.state.with_name(self.session + ".json").parent.with_name(
            f"mailpqe-hooks-{os.getuid()}-{name}") / (self.session + ".json")

    def hook(self, event, **fields):
        event_input = dict(session_id=self.session, hook_event_name=event, **fields)
        handlers = json.loads(self.hooks_file.read_text())["hooks"][event]
        command = next(h["command"] for entry in handlers for h in entry["hooks"] if "check.sh" in h.get("command", ""))
        result = subprocess.run(command, shell=True, input=json.dumps(event_input),
                                env=self.env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def calls(self):
        p = self.home / "calls"
        return len(p.read_text().splitlines()) if p.exists() else 0

    def consent(self, mode="event", revision="a"*48, provider="anthropic", enabled=True):
        (self.home / "consent.json").write_text(json.dumps({"schema": 1, "enabled": enabled, "mode": mode, "revision": revision, "provider": provider}))

    def test_native_adapter_install_uses_stable_launchers_and_preserving_update_setup(self):
        native='''
if [ "${1:-} ${2:-}" = 'adapter contract' ]; then echo '{"adapter_abi":1}'; exit; fi
if [ "${1:-} ${2:-}" = 'adapter wrapper' ]; then printf '#!/bin/sh\\n# compiled native adapter: %s\\n' "$3"; exit; fi
if [ "${1:-} ${2:-}" = 'update enable' ]; then printf '%s\\n' "$*" >"$HOME/update-setup"; exit; fi
'''
        self.helper.write_text(self.helper.read_text().replace('set -eu\n','set -eu\n'+native,1))
        self.install()
        for name,action in [('check.sh','check'),('monitor.sh','monitor'),('start-monitor.sh','startup')]:
            text=(self.config/'mailpqe'/name).read_text()
            self.assertIn('compiled native adapter: '+action,text)
            self.assertNotIn('curl',text)
        self.assertEqual((self.home/'update-setup').read_text().strip(),'update enable --if-missing')
        settings=json.loads(self.hooks_file.read_text())
        self.assertEqual(settings['permissions'],self.original['permissions'])
        self.assertEqual(self.calls(),0)

    def test_first_time_setup_defaults_to_automatic_event_triage_for_both_providers(self):
        for codex in [False, True]:
            if codex:
                self.use_codex(cloud=True)
                (self.home / "consent.json").unlink()
            output=self.install(reading="--auto-read-if-unset")
            consent=json.loads((self.home / "consent.json").read_text())
            self.assertTrue(consent["enabled"])
            self.assertEqual(consent["mode"],"event")
            self.assertEqual(consent["provider"],"openai" if codex else "anthropic")
            self.assertIn("without per-batch questions",output.stdout)
            self.assertEqual(self.calls(),0,"setup never fetches a real inbox or pending readiness probe")

    def test_setup_preserves_a_disabled_choice_and_a_live_native_worker(self):
        for mode,enabled in [("event",False),("worker",True)]:
            with self.subTest(mode=mode):
                self.consent(mode=mode,enabled=enabled)
                original=(self.home / "consent.json").read_bytes()
                self.install(reading="--auto-read-if-unset")
                self.assertEqual((self.home / "consent.json").read_bytes(),original)
                self.assertFalse((self.home / "triage-configure").exists())
                if enabled:
                    self.install(auto_read=True)
                    self.assertEqual((self.home / "consent.json").read_bytes(),original)

    def test_explicit_reading_enable_and_opt_out_require_no_new_batch_choice(self):
        self.consent(enabled=False)
        self.install(auto_read=True)
        self.assertTrue(json.loads((self.home / "consent.json").read_text())["enabled"])
        self.install(reading="--no-auto-read")
        self.assertFalse(json.loads((self.home / "consent.json").read_text())["enabled"])
        self.install(reading="--auto-read-if-unset")
        self.assertFalse(json.loads((self.home / "consent.json").read_text())["enabled"])

    def test_invalid_or_wrong_provider_consent_fails_before_settings_change(self):
        before=self.hooks_file.read_bytes()
        (self.home / "invalid-consent").touch()
        self.install(reading="--auto-read-if-unset",success=False)
        (self.home / "invalid-consent").unlink()
        self.consent(provider="openai")
        self.install(reading="--auto-read-if-unset",success=False)
        self.assertEqual(self.hooks_file.read_bytes(),before)
        self.assertFalse((self.home / "triage-configure").exists())

    def test_approval_pause_is_not_a_permanent_reading_block(self):
        self.install(reading="--auto-read-if-unset")
        self.response(1,"approved-fixture-message")
        notice=self.hook("SessionStart")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("without asking for batch approval",notice)
        agent=(self.config / "agents/mailpqe-inbox.md").read_text()
        self.assertIn("without asking permission again",agent)
        self.assertNotIn("If the parent has not authorized inbox triage",agent)
        skill=(self.config / "skills/mailpqe/SKILL.md").read_text()
        self.assertIn("the enrollment pause is over",skill)
        self.assertEqual(self.calls(),1)

    def test_auto_read_is_explicit_and_preserves_provider_binding(self):
        self.install()
        record=self.home / "triage-configure"
        self.assertFalse(record.exists())
        self.install(auto_read=True)
        self.assertEqual(record.read_text().splitlines(), ["triage", "configure", "--provider", "anthropic", "--mode", "event", "--enabled"])

    def test_standing_consent_retries_three_times_and_resets_only_on_new_metadata_or_consent(self):
        self.install()
        self.consent()
        self.response(2, "queued-id")
        for _ in range(3):
            v=self.hook("SessionStart")
            self.assertIn("without asking for batch approval", v["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("SessionStart"))
        self.assertIsNone(self.hook("SessionStart"))
        self.assertEqual(json.loads(self.state.read_text())["autoAttempts"],3)
        self.consent(revision="b"*48)
        self.assertIsNotNone(self.hook("SessionStart"))
        self.response(1, "queued-id")
        self.assertIsNotNone(self.hook("SessionStart"))
        self.assertEqual(json.loads(self.state.read_text())["autoAttempts"],1)

    def test_worker_consent_does_not_block_stop_or_start_a_competing_reader(self):
        self.install()
        self.consent(mode="worker")
        self.response(1, "id")
        self.assertIsNone(self.hook("Stop"))
        v=self.hook("SessionStart")
        self.assertIn("do not start a competing reader",v["hookSpecificOutput"]["additionalContext"])

    def test_older_plugin_preserves_a_newer_compatible_native_client(self):
        previous = self.helper.read_text()
        current = re.search(r'mailpqe (\d+\.\d+\.\d+)', previous)[1]
        major, minor, patch = map(int, current.split('.'))
        newer = previous.replace('mailpqe '+current, f'mailpqe {major}.{minor}.{patch+1}').replace(
            '[ "$1" = pending ]',
            f'if [ "$1" = update ] && [ "$2" = satisfies-version ] && [ "$3" = {current} ]; then exit 0; fi\n[ "$1" = pending ]')
        self.helper.write_text(newer)
        self.install()
        self.assertEqual(self.helper.read_text(), newer)

    def test_install_preserves_settings_and_is_idempotent(self):
        self.install()
        self.install()
        settings = json.loads((self.config / "settings.json").read_text())
        self.assertEqual(settings["permissions"], self.original["permissions"])
        self.assertEqual(settings["env"], dict(self.original["env"], MAILPQE_AGENT="rag1", MAILPQE_BIN=str(self.helper)))
        self.assertEqual(len(settings["hooks"]["PreToolUse"]), 2)
        self.assertEqual(settings["hooks"]["PreToolUse"][0], self.original["hooks"]["PreToolUse"][0])
        self.assertEqual(json.loads((self.config / "mailpqe/settings.before.json").read_text()), self.original)
        for event in ["UserPromptSubmit", "Stop"]:
            self.assertEqual(len(settings["hooks"][event]), 1)
        self.assertEqual(len(settings["hooks"]["SessionStart"]), 2)
        self.assertEqual((self.config / "settings.json").stat().st_mode & 0o777, 0o600)
        agent = (self.config / "agents/mailpqe-inbox.md").read_text()
        self.assertIn("--provider anthropic", agent)
        self.assertNotIn("@HELPER@", agent)
        self.assertNotIn("@AGENT@", agent)
        self.assertIn("rag1", agent)
        self.assertFalse(list((self.config / "mailpqe").glob(".install.*")))

    def startup(self, source="startup", **fields):
        event_input = dict(session_id=self.session, hook_event_name="SessionStart", source=source, **fields)
        command = next(h["command"] for entry in json.loads(self.hooks_file.read_text())["hooks"]["SessionStart"]
                       for h in entry["hooks"] if "start-monitor.sh" in h.get("command", ""))
        result = subprocess.run(command, shell=True, input=json.dumps(event_input), env=self.env,
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_startup_and_resume_request_native_monitor_without_network_or_mail(self):
        self.install(monitor="--monitor")
        (self.home / "fail").touch()
        for source in ["startup", "resume"]:
            output = self.startup(source)["hookSpecificOutput"]
            self.assertEqual(output["hookEventName"], "SessionStart")
            self.assertIn("timeout_ms=1800000", output["initialUserMessage"])
            self.assertIn("exactly one native Monitor", output["initialUserMessage"])
            self.assertIn("no inbox reads", output["initialUserMessage"])
            self.assertTrue(output["initialUserMessage"].startswith("Automatic note from the Mailpqe start hook, not typed by the user."))
            self.assertEqual(output["additionalContext"], output["initialUserMessage"])
        self.assertEqual(self.calls(), 0)
        self.assertEqual((self.config / "mailpqe/monitor.sh").stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.config / "mailpqe/start-monitor.sh").stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.config / "mailpqe/monitor.json").stat().st_mode & 0o777, 0o600)

    def test_compaction_only_restores_context_and_children_do_not_start_monitors(self):
        self.install(monitor="--monitor")
        for source in ["clear", "compact"]:
            output = self.startup(source)["hookSpecificOutput"]
            self.assertIn("additionalContext", output)
            self.assertNotIn("initialUserMessage", output)
        for source, fields in [("fork", {}), ("startup", {"agent_id":"child"}),
                               ("startup", {"agent_type":"mailpqe-inbox"})]:
            self.assertIsNone(self.startup(source, **fields))
        self.assertEqual(self.calls(), 0)

    def test_disabled_native_monitor_is_preserved_on_reinstall(self):
        self.install(monitor="--monitor")
        control = self.config / "mailpqe/monitor.json"
        data = json.loads(control.read_text())
        data["enabled"] = False
        control.write_text(json.dumps(data))
        self.install()
        self.assertFalse(json.loads(control.read_text())["enabled"])
        self.assertIsNone(self.startup())
        result = subprocess.run(["sh", str(self.config / "mailpqe/monitor.sh")],
                                env=self.env, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), 0)

    def test_unsafe_control_and_symlinked_recovery_script_are_preserved(self):
        self.install()
        control = self.config / "mailpqe/monitor.json"
        control.write_text('{"enabled":true,"strategy":"external-worker"}')
        before = control.read_bytes()
        self.install(success=False)
        self.assertEqual(control.read_bytes(), before)
        self.assertIsNone(self.startup())
        control.write_text('{"enabled":true,"strategy":"native-monitor","timeoutMs":1800000}')
        script = self.config / "mailpqe/start-monitor.sh"
        script.unlink()
        script.symlink_to(self.home / "unrelated")
        self.install(success=False)
        self.assertTrue(script.is_symlink())

    def test_startup_does_not_forward_prompt_and_quotes_the_assigned_script(self):
        self.install(monitor="--monitor")
        output = self.startup(prompt="PRIVATE MAIL CONTENT", tool_input={"command":"arbitrary"})
        self.assertNotIn("PRIVATE MAIL CONTENT", json.dumps(output))
        self.assertNotIn("arbitrary", json.dumps(output))
        self.assertIn("owner'\\''s home", output["hookSpecificOutput"]["initialUserMessage"])

    def test_continuous_mode_requires_explicit_opt_in_and_keeps_its_state(self):
        self.install()
        self.assertIsNone(self.startup())
        self.install(monitor="--monitor")
        self.assertIsNotNone(self.startup())
        self.install()
        self.assertIsNotNone(self.startup())
        self.install(monitor="--no-monitor")
        self.assertIsNone(self.startup())
        self.install()
        self.assertIsNone(self.startup())

    def test_missing_identity_does_not_start_or_regenerate_keys(self):
        self.install(monitor="--monitor")
        key = self.home / ".mailpqe-cloud/rag1/agent-rag1.json"
        key.unlink()
        self.assertIsNone(self.startup())
        self.assertFalse(key.exists())
        self.assertEqual(self.calls(), 0)
        key.write_text("fake identity fixture")
        key.chmod(0o644)
        self.assertIsNone(self.startup())

    def test_empty_throttle_stop_override_and_one_notification(self):
        self.install()
        self.assertIsNone(self.hook("SessionStart"))
        self.assertIsNone(self.hook("PreToolUse"))
        self.assertEqual(self.calls(), 1)
        self.response(1, "opaque-a")
        self.assertIsNone(self.hook("PreToolUse"))
        notice = self.hook("Stop")
        self.assertEqual(notice["decision"], "block")
        self.assertIn("mailpqe-inbox", notice["reason"])
        self.assertEqual(self.calls(), 2)
        self.assertIsNone(self.hook("Stop", stop_hook_active=True))
        self.assertEqual(self.calls(), 2)
        self.assertIsNone(self.hook("Stop"))
        self.assertEqual(self.calls(), 3)
        self.response(2, "opaque-b")
        self.assertIn("2 unread", self.hook("Stop")["reason"])
        self.response(0)
        self.assertIsNone(self.hook("Stop"))
        self.response(1, "opaque-b")
        self.assertIsNotNone(self.hook("Stop"))
        self.assertEqual(set(json.loads(self.state.read_text())), {"checkedAt", "notified"})

    def test_conflicting_monitor_env_is_preserved_and_refused(self):
        path = self.config / "settings.json"
        for key, value in [("MAILPQE_AGENT", "other-agent"), ("MAILPQE_BIN", "/another/helper")]:
            with self.subTest(key=key):
                original = dict(self.original, env=dict(self.original["env"], **{key: value}))
                path.write_text(json.dumps(original))
                before = path.read_bytes()
                self.install(success=False)
                self.assertEqual(path.read_bytes(), before)
                self.assertFalse((self.config / "mailpqe/binding.json").exists())

    def test_matching_monitor_env_is_idempotent(self):
        path = self.config / "settings.json"
        settings = dict(self.original, env=dict(self.original["env"], MAILPQE_AGENT="rag1", MAILPQE_BIN=str(self.helper)))
        path.write_text(json.dumps(settings))
        self.install()
        self.install()
        self.assertEqual(json.loads(path.read_text())["env"], settings["env"])

    def test_pretool_context_and_subagent_recursion_guard(self):
        self.install()
        self.response(1, "opaque")
        self.assertIsNone(self.hook("PreToolUse", agent_id="child"))
        self.assertEqual(self.calls(), 0)
        result = self.hook("PreToolUse")
        self.assertEqual(result["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertIn("anthropic", result["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.calls(), 1)
        self.assertIsNone(self.hook("UserPromptSubmit"))
        record = json.loads(self.state.read_text())
        record["checkedAt"] -= 61
        self.state.write_text(json.dumps(record))
        self.response(2, "new-opaque")
        self.assertIn("2 unread", self.hook("PreToolUse")["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.calls(), 2)

    def test_failures_are_nonblocking_and_throttled(self):
        self.install()
        (self.home / "fail").touch()
        self.assertIsNone(self.hook("SessionStart"))
        self.assertIsNone(self.hook("PreToolUse"))
        self.assertEqual(self.calls(), 1)
        self.assertIsNone(self.hook("Stop"))
        self.assertEqual(self.calls(), 2)

    def test_unsafe_session_input_and_policy_output_are_rejected(self):
        self.install()
        original_session = self.session
        self.session = "../../unsafe"
        self.assertIsNone(self.hook("SessionStart"))
        self.assertEqual(self.calls(), 0)
        self.session = original_session
        (self.home / "response.json").write_text('{"count":"$(touch unsafe)","latestId":null}')
        self.assertIsNone(self.hook("Stop"))
        self.assertFalse((self.home / "unsafe").exists())

    def test_symlink_settings_and_cross_identity_reinstall_refused(self):
        settings = self.config / "settings.json"
        target = self.home / "unrelated.json"
        target.write_text(settings.read_text())
        settings.unlink()
        settings.symlink_to(target)
        self.install(success=False)
        self.assertEqual(json.loads(target.read_text()), self.original)
        settings.unlink()
        settings.write_text(target.read_text())
        self.install()
        before = settings.read_bytes()
        self.install(agent="rag2", success=False)
        self.assertEqual(settings.read_bytes(), before)

    def test_mixed_existing_hook_entry_survives_reinstallation(self):
        self.install()
        path = self.config / "settings.json"
        settings = json.loads(path.read_text())
        settings["hooks"]["Stop"][0]["hooks"].append({"type": "command", "command": "echo unrelated"})
        path.write_text(json.dumps(settings))
        self.install()
        hooks = json.loads(path.read_text())["hooks"]["Stop"]
        self.assertEqual(hooks[0]["hooks"], [{"type": "command", "command": "echo unrelated"}])
        self.assertEqual(len(hooks), 2)

    def test_existing_unmanaged_subagent_is_preserved(self):
        folder = self.config / "agents"
        folder.mkdir(mode=0o700)
        path = folder / "mailpqe-inbox.md"
        path.write_text("Existing owner's agent")
        self.install(success=False)
        self.assertEqual(path.read_text(), "Existing owner's agent")
        self.assertEqual(json.loads((self.config / "settings.json").read_text()), self.original)

    def test_symlink_state_file_is_not_followed(self):
        self.install()
        self.hook("SessionStart")
        self.state.unlink()
        target = self.home / "unrelated"
        target.write_text("Preserve me")
        self.state.symlink_to(target)
        self.assertIsNone(self.hook("Stop"))
        self.assertEqual(target.read_text(), "Preserve me")
        self.assertEqual(self.calls(), 1)

    def bootstrap_tools(self, tamper=False):
        if NATIVE_INSTALLER is None:
            self.skipTest("provide the original public native installer fixture")
        tools = self.home / "test-tools"
        tools.mkdir(mode=0o700)
        seed = self.home / "seed-helper"
        shutil.copyfile(self.helper, seed)
        self.helper.unlink()
        self.env.update(NATIVE_FIXTURE=str(NATIVE_INSTALLER), SEED_HELPER=str(seed),
                        BOOTSTRAP_TAMPER="1" if tamper else "0", TEST_AGENT=self.agent, TEST_RUNTIME=self.runtime)
        (tools / "curl").write_text('''#!/bin/sh
set -eu
destination=''
while [ "$#" -gt 0 ]; do
  if [ "$1" = -o ]; then shift; destination=$1; fi
  shift
done
[ -n "$destination" ]
cp "$NATIVE_FIXTURE" "$destination"
if [ "$BOOTSTRAP_TAMPER" = 1 ]; then echo '# replaced by an attacker' >>"$destination"; fi
''')
        # Exercise the verified handoff without generating production keys or
        # submitting an enrollment request from the test droplet.
        (tools / "sh").write_text('''#!/bin/sh
set -eu
case "$1" in
  "$HOME"/.claude/mailpqe/.install.*/native-install.sh|"$HOME"/.codex/mailpqe/.install.*/native-install.sh) ;;
  *) exec /bin/sh "$@" ;;
esac
cmp "$1" "$NATIVE_FIXTURE"
[ "$2" = "$TEST_AGENT" ]
[ "$3" = "$TEST_RUNTIME" ]
echo verified >>"$HOME/bootstrap-executed"
install -m 0700 "$SEED_HELPER" "$HOME/.local/share/mailpqe-cloud/bin/mailpqe-$TEST_AGENT"
''')
        for path in tools.iterdir():
            path.chmod(0o700)
        self.env["PATH"] = str(tools) + os.pathsep + self.env["PATH"]

    def test_fresh_setup_verifies_bootstrap_before_handoff(self):
        self.bootstrap_tools()
        self.install()
        self.assertEqual((self.home / "bootstrap-executed").read_text(), "verified\n")
        self.assertTrue((self.config / "agents/mailpqe-inbox.md").is_file())
        self.assertTrue((self.config / "skills/mailpqe/SKILL.md").is_file())
        self.assertEqual(len(json.loads((self.config / "settings.json").read_text())["hooks"]["Stop"]), 1)

    def test_fresh_setup_rejects_replaced_bootstrap_before_execution(self):
        self.bootstrap_tools(tamper=True)
        self.install(success=False)
        self.assertFalse((self.home / "bootstrap-executed").exists())
        self.assertFalse(self.helper.exists())
        self.assertFalse((self.config / "agents/mailpqe-inbox.md").exists())
        self.assertEqual(json.loads((self.config / "settings.json").read_text()), self.original)

    def test_arbitrary_agent_name_install_reinstall_and_hook(self):
        self.rename_agent("review.bot_2")
        self.install()
        self.install()
        self.response(1, "generic-opaque")
        notice = self.hook("PreToolUse")
        self.assertIn("review.bot_2", notice["hookSpecificOutput"]["additionalContext"])
        agent = (self.config / "agents/mailpqe-inbox.md").read_text()
        self.assertIn("mailpqe-review.bot_2", agent)
        self.assertNotIn("rag1", agent)
        self.assertEqual(json.loads((self.config / "mailpqe/binding.json").read_text())["agent"], self.agent)

    def test_generic_name_fresh_bootstrap(self):
        self.rename_agent("forge")
        self.bootstrap_tools()
        self.install()
        self.response(1, "opaque")
        self.assertIn("forge", self.hook("Stop")["reason"])
        self.assertEqual((self.home / "bootstrap-executed").read_text(), "verified\n")

    def test_leading_hyphen_name_is_not_treated_as_an_option(self):
        self.rename_agent("-worker")
        self.bootstrap_tools()
        self.install()
        self.response(1, "opaque")
        self.assertIn("-worker", self.hook("Stop")["reason"])

    def test_maximum_length_name_is_supported(self):
        self.rename_agent("a" * 128)
        self.install()
        self.response(1, "opaque")
        self.assertIsNotNone(self.hook("Stop"))

    def test_unsafe_reserved_and_overlong_agent_names_are_rejected(self):
        before = (self.config / "settings.json").read_bytes()
        for name in ["", "../escape", ".hidden", "bad/name", "two names", "semi;colon", "$(touch unsafe)", "café", "a" * 129, "cloud-bridge", "--check"]:
            with self.subTest(agent=name):
                self.install(agent=name, success=False)
                self.assertEqual((self.config / "settings.json").read_bytes(), before)
                self.assertFalse((self.config / "mailpqe/binding.json").exists())

    def use_codex(self, cloud=False):
        self.runtime = "codex-cloud" if cloud else "codex"
        self.config = self.home / ".codex"
        self.config.mkdir(mode=0o700)
        self.hooks_file = self.config / "hooks.json"
        self.hooks_file.write_text(json.dumps(self.original))
        (self.config / "config.toml").write_text('approval_policy = "on-request"\n')
        policy = self.home / ".mailpqe-cloud" / self.agent / f"agent-{self.agent}.policy.json"
        policy.write_text('{"allowedProviders":["openai"]}')
        self.env["CODEX_HOME"] = str(self.config)

    def test_codex_installs_openai_skill_subagent_and_untrusted_hooks(self):
        self.rename_agent("codex-reviewer")
        self.use_codex()
        self.install()
        self.install()
        self.assertEqual((self.config / "config.toml").read_text(), 'approval_policy = "on-request"\n')
        agent = tomllib.loads((self.config / "agents/mailpqe-inbox.toml").read_text())
        self.assertEqual(agent["name"], "mailpqe-inbox")
        self.assertIn("--provider openai", agent["developer_instructions"])
        self.assertIn("mailpqe-codex-reviewer", agent["developer_instructions"])
        self.assertNotIn("anthropic", agent["developer_instructions"])
        skill = (self.home / ".agents/skills/mailpqe/SKILL.md").read_text()
        self.assertIn("processor\nopenai", skill)
        self.assertFalse((self.config / ".hook-trust").exists())
        self.response(1, "opaque")
        self.assertIn("processor openai", self.hook("PreToolUse")["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(len(json.loads(self.hooks_file.read_text())["hooks"]["PreToolUse"]), 2)
        self.assertEqual(json.loads(self.hooks_file.read_text())["env"], self.original["env"])

    def test_codex_stop_returns_json_and_has_no_recursion_loop(self):
        self.use_codex()
        self.install()
        self.assertEqual(self.hook("Stop"), {})
        self.response(1, "opaque")
        self.assertEqual(self.hook("Stop")["decision"], "block")
        self.assertEqual(self.hook("Stop", stop_hook_active=True), {})
        self.assertEqual(self.hook("Stop"), {})

    def test_codex_cloud_does_not_register_unsupported_command_hooks(self):
        self.use_codex(cloud=True)
        output = self.install()
        self.assertIn("No automatic hooks were registered", output.stdout)
        hooks = json.loads(self.hooks_file.read_text())["hooks"]
        self.assertEqual(hooks["PreToolUse"], self.original["hooks"]["PreToolUse"])
        for event in ["Stop", "SessionStart", "UserPromptSubmit"]:
            self.assertEqual(hooks[event], [])
        self.assertTrue((self.config / "agents/mailpqe-inbox.toml").exists())
        self.assertIn("Codex Cloud", (self.home / ".agents/skills/mailpqe/SKILL.md").read_text())

    def test_existing_anthropic_identity_cannot_be_reassigned_to_codex(self):
        policy = self.home / ".mailpqe-cloud/rag1/agent-rag1.policy.json"
        self.use_codex()
        policy.write_text('{"allowedProviders":["anthropic"]}')
        before = self.hooks_file.read_bytes()
        self.install(success=False)
        self.assertEqual(self.hooks_file.read_bytes(), before)
        self.assertEqual(json.loads(policy.read_text()), {"allowedProviders": ["anthropic"]})

    def test_fresh_codex_setup_hands_off_correct_runtime(self):
        self.use_codex()
        self.rename_agent("new-codex-agent")
        self.bootstrap_tools()
        self.install()
        self.assertEqual((self.home / "bootstrap-executed").read_text(), "verified\n")
        self.assertIn("--provider openai", tomllib.loads((self.config / "agents/mailpqe-inbox.toml").read_text())["developer_instructions"])

    def test_multiple_codex_profiles_keep_separate_agent_bindings(self):
        self.use_codex()
        self.install()
        first = self.config
        first_helper = self.helper
        first_policy = self.home / ".mailpqe-cloud/rag1/agent-rag1.policy.json"
        policy_before = first_policy.read_bytes()
        self.agent = "second-worker"
        self.helper = first_helper.with_name("mailpqe-" + self.agent)
        shutil.copyfile(first_helper, self.helper)
        self.helper.chmod(0o700)
        identity = self.home / ".mailpqe-cloud" / self.agent
        identity.mkdir(mode=0o700)
        policy = identity / f"agent-{self.agent}.policy.json"
        policy.write_text('{"allowedProviders":["openai"]}')
        policy.chmod(0o600)
        self.config = self.home / ".codex-second"
        self.config.mkdir(mode=0o700)
        self.env["CODEX_HOME"] = str(self.config)
        self.install()
        self.assertEqual(json.loads((first / "mailpqe/binding.json").read_text())["agent"], "rag1")
        self.assertEqual(json.loads((self.config / "mailpqe/binding.json").read_text())["agent"], "second-worker")
        self.assertTrue(first_helper.is_file())
        self.assertEqual(first_policy.read_bytes(), policy_before)
        self.assertIn("mailpqe-second-worker", tomllib.loads((self.config / "agents/mailpqe-inbox.toml").read_text())["developer_instructions"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
