"""Configured SearXNG workflow handoff with fake model/HTTP; no account or search."""
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import modelmate as runtime
from test_search_ca import CA
from test_routing import PLAN, POLICY
from test_workflow_search import RESULTS
import test_workflow_search_ui as ui

CONFIG = dict(host='127.0.0.1:8443', source='SearXNG', ca_certificate=CA)
DRIVER = ui.DRIVER.replace('c,controller,host=open_backend(Path(sys.argv[1]),server_mode)',
    "from test_workflow_searxng import CONFIG\nc,controller,host=open_backend(Path(sys.argv[1]),server_mode,search=CONFIG)")


class WorkflowSearxngTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.secret = self.root / 'private.txt'; self.secret.write_text('SYNTHETIC-PRIVATE-CONTEXT')
        plan = copy.deepcopy(PLAN); plan['goal'] += ' SYNTHETIC-PRIVATE-CONTEXT'
        self.c, self.controller, self.host = ui.open_backend(self.root, search=CONFIG, plan=plan)
        self.addCleanup(self.c.close)
        self.output = io.StringIO()
        self.shell = runtime.ChatShell(self.output, workflow=self.controller, workflow_action=self.host, role_policy=POLICY)
        self.shell.search_backend = self.c; self.c._search_output = self.shell.write
        self.host({'action': 'next', 'task_id': self.controller.task_id})
        deadline = time.monotonic() + 2
        while self.c._search_pending is None and time.monotonic() < deadline:
            self.c.drain()
            for key, _ in self.c.selector.select(.01): self.c.read_ready(key.fileobj)
        self.assertIsNotNone(self.c._search_pending)
        self.token = self.c._search_pending['token']

    def finish_lookup(self):
        self.c._search_running['thread'].join(2)
        self.c._poll_search()

    def test_exact_query_ca_and_endpoint_reach_query_only_launcher_once(self):
        captured = []
        def collect(command, content, **kwargs):
            packet = json.loads(content); captured.append(packet)
            self.assertEqual(packet, dict(version=1, source='SearXNG', host=CONFIG['host'], query='minimum public query'))
            self.assertNotIn(b'PRIVATE', content); self.assertNotIn(b'CERTIFICATE', content)
            sources = [command[i+1] for i, arg in enumerate(command) if arg == '--ro-bind' and command[i+2] == '/public-ca.pem']
            self.assertEqual(len(sources), 1); self.assertEqual(Path(sources[0]).read_bytes(), CA)
            return subprocess.CompletedProcess(command, 0, json.dumps(dict(packet, results=RESULTS)).encode(), b'')
        self.shell.show_search()
        self.assertIn(hashlib.sha256(CA).hexdigest(), self.output.getvalue())
        self.assertIn(CONFIG['host'], self.output.getvalue())
        with patch('modelmate.run_search_process', side_effect=collect) as process:
            self.shell.line('/confirm-search ' + self.token); self.finish_lookup()
            self.shell.line('/confirm-search ' + self.token)
            self.assertEqual(process.call_count, 1)
        self.assertEqual(len(captured), 1)
        self.assertIn('unverified source data', self.output.getvalue())
        self.assertEqual(self.controller.export_checkpoint()['active_attempt']['checks'], [])
        self.assertEqual(self.secret.read_text(), 'SYNTHETIC-PRIVATE-CONTEXT')

    def test_decline_stale_or_undisplayed_tokens_never_launch(self):
        with patch('modelmate.run_isolated_search') as search:
            with self.assertRaises(runtime.ProbeError):
                self.c._answer_search('foreign', True)
            self.assertIsNotNone(self.c._search_pending)
            self.c._answer_search(self.token, True)  # Never displayed.
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_displayed_decline_never_launches(self):
        self.shell.show_search()
        with patch('modelmate.run_isolated_search') as search:
            self.shell.line('/decline-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_changed_endpoint_or_ca_invalidates_existing_consent(self):
        self.shell.show_search()
        self.c._search_ca = None
        with patch('modelmate.run_isolated_search') as search:
            self.shell.line('/confirm-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_inflight_configuration_change_cancels_and_discards_result(self):
        import threading
        started, release = threading.Event(), threading.Event(); self.addCleanup(release.set)
        def lookup(*args, **kwargs):
            started.set(); release.wait(2); return RESULTS
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', side_effect=lookup), patch.object(self.c, 'send') as send:
            self.shell.line('/confirm-search ' + self.token)
            self.assertTrue(started.wait(1))
            self.c._search_ca = None; self.c._poll_search()
            self.assertTrue(self.c._search_running['cancel'].is_set())
            release.set(); self.finish_lookup()
            self.assertFalse(send.call_args.args[0]['result']['success'])
        self.assertNotIn('Search candidates', self.output.getvalue())

    def test_model_cannot_choose_endpoint_or_trust_anchor(self):
        self.c._search_pending = None
        request = {'id': 'bad-trust', 'method': 'item/tool/call', 'params': {
            'threadId': 'thread', 'turnId': 'turn', 'callId': 'bad-trust-call', 'tool': 'modelmate_search',
            'arguments': {'query': 'public', 'host': 'attacker.invalid', 'ca_certificate': 'MODEL AUTHORITY'}}}
        with patch('modelmate.run_isolated_search') as search, patch.object(self.c, 'send') as send:
            self.c._respond_search(request)
            self.assertFalse(send.call_args.args[0]['result']['success'])
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_dedicated_consent_displays_ca_and_uses_the_same_certificate(self):
        self.c._search_pending = None
        self.c._search_config = (*self.c._search_config[:2], io.StringIO('SEARCH deadbeef\n'), self.output)
        request = {'id': 'dedicated', 'method': 'item/tool/call', 'params': {
            'threadId': 'thread', 'turnId': 'turn', 'callId': 'dedicated-call', 'tool': 'modelmate_search',
            'arguments': {'query': 'public query'}}}
        with patch('secrets.token_hex', return_value='deadbeef'), patch('modelmate.run_isolated_search', return_value=RESULTS) as search:
            self.c._respond_search(request)
            search.assert_called_once_with('public query', CONFIG['host'], 'SearXNG', ca_certificate=CA)
        self.assertIn(hashlib.sha256(CA).hexdigest(), self.output.getvalue())

    def test_invalid_or_remote_custom_ca_configuration_fails_before_connect(self):
        for host, certificate in (('search.example.org', CA), (CONFIG['host'], b'PRIVATE KEY')):
            candidate = object.__new__(runtime.NativeWorkflowConnection)
            candidate._closed = False
            candidate.websocket = candidate.host = candidate.thread_id = candidate._search_config = None
            with self.subTest(host=host), self.assertRaises(runtime.ProbeError):
                candidate._configure_search(host, 'SearXNG', ca_certificate=certificate)
            self.assertIsNone(candidate._search_config)


class WorkflowSearxngPipeTests(unittest.TestCase):
    cleanup = ui.SearchUIProcessTests.cleanup
    send = ui.SearchUIProcessTests.send
    until = ui.SearchUIProcessTests.until
    finish = ui.SearchUIProcessTests.finish
    def start(self, mode='normal'):
        return ui.SearchUIProcessTests.start(self, mode, driver=DRIVER)

    def test_confirmed_searxng_result_is_visible_and_never_auto_verified(self):
        token = self.start()
        self.assertIn(hashlib.sha256(CA).hexdigest().encode(), self.captured)
        self.send('/status\n/confirm-search ' + token + '\n')
        self.until('สถานะ: CHECKING'.encode()); self.send('/exit\n')
        report = self.finish()
        self.assertEqual(report['calls'], 1); self.assertEqual(report['checks'], [])
        self.assertIn(RESULTS[0]['url'].encode(), self.captured)

    def test_searxng_decline_does_not_lookup(self):
        token = self.start(); self.send('/decline-search ' + token + '\n')
        self.until('สถานะ: CHECKING'.encode()); self.send('/exit\n')
        self.assertEqual(self.finish()['calls'], 0)

    def test_cancel_during_searxng_lookup_discards_late_results(self):
        token = self.start('lookup-cancel'); self.send('/confirm-search ' + token + '\n')
        self.until(b'Search started')
        self.send('/cancel\n/exit\n'); report = self.finish()
        self.assertEqual(report['calls'], 1); self.assertFalse(report['running'])
        self.assertEqual(report['checks'], []); self.assertNotIn(b'Search candidates', self.captured)


if __name__ == '__main__':
    unittest.main()
