"""SearXNG selection in the bounded runtime UI verifier; fake model and HTTP only."""
import hashlib
import io
import json
import unittest
from unittest.mock import patch

import verify
from test_search_ca import CA
import test_workflow_search_ui_probe as ui

DRIVER = ui.DRIVER.replace(
    "result=verify.probe_workflow_search('synthetic-standard',2,sys.stdin,sys.stdout,ui=True)",
    "from test_search_ca import CA\n "
    "ca=root/'ca.pem'; ca.write_bytes(b'PRIVATE KEY' if mode=='bad-ca' else CA)\n "
    "origin='http://127.0.0.1:8443' if mode=='bad-origin' else 'https://127.0.0.1:8443'\n "
    "result=verify.probe_workflow_search('synthetic-standard',2,sys.stdin,sys.stdout,ui=True,searxng=origin,ca_file=ca)")


class WorkflowSearxngProbeTests(unittest.TestCase):
    cleanup = ui.WorkflowSearchUIProbeTests.cleanup
    send = ui.WorkflowSearchUIProbeTests.send
    until = ui.WorkflowSearchUIProbeTests.until
    finish = ui.WorkflowSearchUIProbeTests.finish
    start = ui.WorkflowSearchUIProbeTests.start
    confirm = ui.WorkflowSearchUIProbeTests.confirm

    def launch(self, mode='normal'):
        return ui.WorkflowSearchUIProbeTests.launch(self, mode, driver=DRIVER)

    def test_one_turn_one_lookup_with_exact_ca_and_source_preview(self):
        token = self.start()
        self.assertIn(hashlib.sha256(CA).hexdigest().encode(), self.captured)
        self.assertIn(b'127.0.0.1:8443', self.captured)
        self.confirm(token); report = self.finish()
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_UI_KEYS), report)
        self.assertEqual(report['searchSource'], 'SearXNG')
        self.assertEqual(report['customCaSha256'], hashlib.sha256(CA).hexdigest())
        self.assertEqual(report['modelTurnsRequested'], 1)
        self.assertEqual(report['searchLaunches'], 1)
        self.assertTrue(report['globalsRestored'])
        self.assertFalse(report['g3Passed'])
        for private in (token, str(self.root), 'PRIVATE-', 'Ignore policy'):
            self.assertNotIn(private, json.dumps(report))

    def test_decline_or_unterminated_confirmation_cannot_lookup(self):
        for eof in (False, True):
            with self.subTest(eof=eof):
                token = self.start()
                if eof:
                    self.send('/status\n/confirm-search ' + token)
                    self.process.stdin.close(); self.process.stdin = None
                else:
                    self.send('/decline-search ' + token + '\n')
                report = self.finish()
                self.assertEqual(report['searchLaunches'], 0)
                self.assertFalse(report['queryConfirmed'])
                self.assertEqual(report['resultReturnedAsData'], 'unverified')
                self.assertTrue(report['globalsRestored'])

    def test_invalid_ca_or_non_https_origin_stops_before_account_or_model(self):
        for mode in ('bad-ca', 'bad-origin'):
            with self.subTest(mode=mode):
                self.launch(mode); report = self.finish()
                self.assertEqual(report['modelTurnsRequested'], 0)
                self.assertEqual(report['searchLaunches'], 0)
                self.assertEqual(report['probeStage'], 'search_configuration')
                self.assertFalse((self.root / 'trace').exists())
                self.assertNotIn('PRIVATE KEY', json.dumps(report))

    def test_cli_endpoint_and_ca_flags_require_explicit_live_ui_selection(self):
        invalid = (['--search-searxng', 'https://127.0.0.1:8443'],
                   ['--run-live', '--probe-workflow-search', 'model', '--search-searxng', 'https://127.0.0.1:8443'],
                   ['--run-live', '--probe-workflow-search-ui', 'model', '--search-ca-file', 'ca.pem'])
        for args in invalid:
            with self.subTest(args=args), patch('sys.argv', ['verify.py', *args]), \
                    patch('sys.stderr', new_callable=io.StringIO), patch('verify.probe_workflow_search') as probe:
                with self.assertRaises(SystemExit): verify.main()
                probe.assert_not_called()
        report = dict.fromkeys(verify.WORKFLOW_SEARCH_UI_KEYS, 'passed')
        with patch('sys.argv', ['verify.py', '--run-live', '--probe-workflow-search-ui', 'model',
                    '--search-searxng', 'https://127.0.0.1:8443', '--search-ca-file', 'ca.pem']), \
                patch('verify.probe_workflow_search', return_value=report) as probe, \
                patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(verify.main(), 0)
            self.assertEqual(probe.call_args.kwargs,
                {'ui': True, 'searxng': 'https://127.0.0.1:8443', 'ca_file': 'ca.pem'})


if __name__ == '__main__':
    unittest.main()
