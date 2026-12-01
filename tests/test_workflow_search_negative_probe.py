"""Negative UI probes with fake native server; no real model or HTTP search."""
import io
import json
import unittest
from unittest.mock import patch

import verify
import test_workflow_searxng_probe as searx
import test_workflow_search_ui_probe as ui

DRIVER = searx.DRIVER.replace(
    'ui=True,searxng=origin,ca_file=ca)',
    "ui=True,searxng=origin,ca_file=ca,decision='cancel' if mode.startswith('cancel') else 'decline')")
DRIVER = DRIVER.replace('original_shell=runtime.ChatShell', '''
if mode=='premature-lookup':
 def premature(connection,message):
  runtime.run_search_process(['/usr/bin/bwrap'],b'{}',cwd=root,timeout=1)
 original._respond_search=premature
if mode=='ui-error':
 def ui_error(connection,message):
  connection.search_requests+=1
  raise OSError('PRIVATE-UI-TRACE '+str(root))
 original._respond_search=ui_error
if mode=='cancel-wrong-terminal':
 source=source.replace("'status':'interrupted'", "'status':'completed'")
original_shell=runtime.ChatShell''')


class WorkflowSearchNegativeProbeTests(unittest.TestCase):
    cleanup = ui.WorkflowSearchUIProbeTests.cleanup
    send = ui.WorkflowSearchUIProbeTests.send
    until = ui.WorkflowSearchUIProbeTests.until
    finish = ui.WorkflowSearchUIProbeTests.finish
    start = ui.WorkflowSearchUIProbeTests.start

    def launch(self, mode='decline'):
        return ui.WorkflowSearchUIProbeTests.launch(self, mode, driver=DRIVER)

    def no_lookup(self, report):
        self.assertEqual(report['searchLaunches'], 0)
        self.assertFalse((self.root / 'launches').exists())
        self.assertFalse(report['queryConfirmed'])
        self.assertTrue(report['globalsRestored'])
        self.assertFalse(report['g3Passed'])

    def test_explicit_decline_passes_negative_checks_without_a_lookup(self):
        token = self.start('decline')
        self.send('/status\n/decline-search ' + token + '\n')
        report = self.finish(); self.no_lookup(report)
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS), report)
        self.assertEqual(report['blockedLookupAttempts'], 0)
        self.assertEqual(report['modelTurnsRequested'], 1)
        self.assertEqual(report['terminalStatus'], 'completed')
        for secret in (token, str(self.root), 'PRIVATE-', 'CERTIFICATE'):
            self.assertNotIn(secret, json.dumps(report))

    def test_invalid_utf8_status_line_can_be_retyped_before_decline(self):
        token = self.start('decline')
        self.process.stdin.write(b'\xff/status\n'); self.process.stdin.flush()
        self.until(b'Invalid UTF-8 input discarded')
        self.assertFalse((self.root / 'launches').exists())
        self.send('/status\n/decline-search ' + token + '\n')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['uiExitCode'], 0)
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS), report)
        self.assertEqual(report['modelTurnsRequested'], 1)

    def test_explicit_cancel_requires_interrupted_native_terminal(self):
        self.start('cancel'); self.send('/status\n/cancel\n')
        report = self.finish(); self.no_lookup(report)
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS), report)
        self.assertEqual(report['terminalStatus'], 'interrupted')
        records = [json.loads(line) for line in (self.root / 'trace').read_text().splitlines()]
        self.assertEqual(sum(record.get('method') == 'turn/start' for record in records), 1)
        self.assertEqual(sum(record.get('method') == 'turn/interrupt' for record in records), 1)

    def test_positive_confirmation_is_forbidden_even_with_the_valid_token(self):
        token = self.start('decline')
        self.send('/status\n/confirm-search ' + token + '\n')
        self.until(b'Negative probe forbids search confirmation')
        self.assertFalse((self.root / 'launches').exists())
        self.send('/decline-search ' + token + '\n')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['negativeChoiceObserved'], 'passed')

    def test_eof_never_counts_as_an_explicit_negative_choice(self):
        for mode in ('decline', 'cancel'):
            with self.subTest(mode=mode):
                token = self.start(mode)
                self.send('/status\n' + ('/decline-search ' + token if mode == 'decline' else ''))
                self.process.stdin.close(); self.process.stdin = None
                report = self.finish(); self.no_lookup(report)
                self.assertFalse(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS))

    def test_stale_decline_or_wrong_action_cannot_pass(self):
        for mode in ('decline', 'cancel'):
            with self.subTest(mode=mode):
                token = self.start(mode)
                if mode == 'decline':
                    self.send('/status\n/decline-search stale\n')
                    self.until(b'Invalid or expired search confirmation token.')
                    self.send('/cancel\n')
                else:
                    self.send('/status\n/decline-search ' + token + '\n')
                report = self.finish(); self.no_lookup(report)
                self.assertFalse(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS))

    def test_lookup_tripwire_blocks_before_the_actual_collector(self):
        self.launch('premature-lookup')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['blockedLookupAttempts'], 1)
        self.assertEqual(report['diagnostic'], 'ProbeError')
        self.assertEqual(report['diagnosticLocation']['file'], 'verify.py')
        self.assertEqual(report['diagnosticLocation']['function'], 'collect')
        self.assertFalse(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS))

    def test_ui_error_reports_class_and_location_without_private_exception_text(self):
        self.launch('ui-error')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['uiExitCode'], 1)
        self.assertEqual(report['diagnostic'], 'OSError')
        self.assertEqual(report['diagnosticLocation']['file'], 'modelmate.py')
        self.assertEqual(report['diagnosticLocation']['function'], 'drain')
        self.assertTrue(all(report[key] == 'unverified' for key in verify.WORKFLOW_SEARCH_NEGATIVE_KEYS))
        for secret in ('PRIVATE-UI-TRACE', str(self.root)):
            self.assertNotIn(secret, json.dumps(report))
        self.assertNotIn(b'PRIVATE-UI-TRACE', self.captured)

    def test_completed_terminal_does_not_prove_cancel_was_acknowledged(self):
        self.start('cancel-wrong-terminal'); self.send('/status\n/cancel\n')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['terminalStatus'], 'completed')
        self.assertEqual(report['terminalObserved'], 'unverified')

    def test_decline_is_honored_without_status_but_ui_evidence_stays_unverified(self):
        token = self.start('decline'); self.send('/decline-search ' + token + '\n')
        report = self.finish(); self.no_lookup(report)
        self.assertEqual(report['noSourceReply'], 'passed')
        self.assertEqual(report['inputResponsive'], 'unverified')
        self.assertEqual(report['negativeChoiceObserved'], 'unverified')

    def test_cli_requires_explicit_live_ui_and_all_negative_keys(self):
        for flags in (['--search-decision', 'decline'],
                      ['--run-live', '--probe-workflow-search', 'model', '--search-decision', 'cancel']):
            with self.subTest(flags=flags), patch('sys.argv', ['verify.py', *flags]), \
                    patch('verify.probe_workflow_search') as probe, patch('sys.stderr', new_callable=io.StringIO):
                with self.assertRaises(SystemExit): verify.main()
                probe.assert_not_called()
        for decision in ('decline', 'cancel'):
            for passed in (True, False):
                report = dict.fromkeys(verify.WORKFLOW_SEARCH_NEGATIVE_KEYS, 'passed')
                if not passed: report['negativeChoiceObserved'] = 'unverified'
                with patch('sys.argv', ['verify.py', '--run-live', '--probe-workflow-search-ui', 'model',
                                       '--search-decision', decision]), \
                        patch('verify.probe_workflow_search', return_value=report) as probe, \
                        patch('sys.stdout', new_callable=io.StringIO):
                    self.assertEqual(verify.main(), 0 if passed else 1)
                    self.assertEqual(probe.call_args.kwargs, {'ui': True, 'decision': decision})


if __name__ == '__main__':
    unittest.main()
