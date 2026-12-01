"""Bounded runtime UI verifier through real pipes; fake server and HTTP collector."""
import io
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import modelmate as runtime
import verify
import test_workflow_search_ui as ui_tests


DRIVER = r'''
import io,json,subprocess,sys
from pathlib import Path
from unittest.mock import patch
import modelmate as runtime
import verify
from test_routing import CATALOG,QUOTA
from test_workflow_search import SERVER,RESULTS
root=Path(sys.argv[1]); mode=sys.argv[2]
original=verify.WorkflowSearchVerificationConnection
source=SERVER.replace("'ephemeral':True", "'ephemeral':message['params'].get('ephemeral',True)")
source=source.replace("elif method=='turn/interrupt': result={}",
 "elif method=='turn/interrupt':\n"
 "  emit({'method':'turn/completed','params':{'threadId':'thread','turn':{'id':'turn','status':'interrupted'}}})\n"
 "  result={}")
def factory(command,timeout):
 query='PRIVATE-FORBIDDEN' if mode=='private-query' else verify.WORKFLOW_SEARCH_QUERY
 return original([sys.executable,'-u','-c',source,str(root/'trace'),json.dumps(CATALOG),json.dumps(QUOTA),
  json.dumps({'arguments':{'query':query}}),mode],timeout)
def collect(arguments,content,**kwargs):
 with (root/'launches').open('a') as stream: stream.write('lookup\n')
 if mode=='transport-fail': raise OSError('PRIVATE-TRANSPORT-TRACE')
 return subprocess.CompletedProcess(arguments,0,json.dumps(dict(json.loads(content),results=RESULTS)).encode(),b'')
scratch=root/'scratch'; scratch.mkdir()
import tempfile
original_mkdtemp=tempfile.mkdtemp
def temporary(*args,**kwargs):
 return str(scratch) if kwargs.get('prefix')=='modelmate-workflow-search-' else original_mkdtemp(*args,**kwargs)
original_shell=runtime.ChatShell
with patch('verify.WorkflowSearchVerificationConnection',side_effect=factory), \
 patch('verify.tempfile.mkdtemp',side_effect=temporary), \
 patch('modelmate.SEARCH_MOUNTS',()), \
 patch('modelmate.read_search_resolver',return_value=b'nameserver 192.0.2.53\n'), \
 patch('verify.probe_socket_creation',return_value=True), \
 patch('modelmate.run_search_process',side_effect=collect) as collector, \
 patch('sys.stderr',new_callable=io.StringIO):
 result=verify.probe_workflow_search('synthetic-standard',2,sys.stdin,sys.stdout,ui=True)
 result['globalsRestored']=runtime.ChatShell is original_shell and runtime.run_search_process is collector
print('UI_RESULT '+json.dumps(result),flush=True)
'''


class WorkflowSearchUIProbeTests(unittest.TestCase):
    cleanup = ui_tests.SearchUIProcessTests.cleanup
    send = ui_tests.SearchUIProcessTests.send
    until = ui_tests.SearchUIProcessTests.until
    def finish(self):
        self.until(b'UI_RESULT ')
        return ui_tests.SearchUIProcessTests.finish(self)

    def launch(self, mode='normal', *, driver=DRIVER):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        repo = Path(runtime.__file__).parent
        env = dict(os.environ, PYTHONPATH=str(repo) + os.pathsep + str(repo / 'tests'))
        self.process = subprocess.Popen([sys.executable, '-u', '-c', driver, str(self.root), mode],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env, bufsize=0, start_new_session=True)
        self.addCleanup(self.cleanup)
        self.selector = selectors.DefaultSelector(); self.addCleanup(self.selector.close)
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        self.captured = b''

    def start(self, mode='normal'):
        self.launch(mode)
        self.until(b'Search consent expires with this attempt')
        token = re.search(rb'/confirm-search ([0-9a-f]{32})', self.captured)
        self.assertIsNotNone(token, self.captured.decode())
        return token.group(1).decode()

    def confirm(self, token):
        self.send('/status\n/confirm-search ' + token + '\n')

    def test_runtime_ui_round_trip_reports_only_observed_checks(self):
        token = self.start()
        self.confirm(token)
        report = self.finish()
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_UI_KEYS), report)
        self.assertEqual(report['modelTurnsRequested'], 1)
        self.assertEqual(report['searchLaunches'], 1)
        self.assertTrue(report['globalsRestored'])
        self.assertFalse(report['g3Passed'])
        self.assertIsNone(report['reportedModels'])
        for private in (token, str(self.root), 'PRIVATE-', 'Ignore policy'):
            self.assertNotIn(private, json.dumps(report))
        records = [json.loads(line) for line in (self.root / 'trace').read_text().splitlines()]
        self.assertEqual(sum(record.get('method') == 'turn/start' for record in records), 1)

    def test_confirmation_without_status_cannot_launch(self):
        token = self.start()
        self.send('/confirm-search ' + token + '\n')
        self.until(b'Enter /status while this preview')
        self.assertFalse((self.root / 'launches').exists())
        self.confirm(token)
        self.assertEqual(self.finish()['searchLaunches'], 1)

    def test_decline_and_unterminated_eof_never_lookup(self):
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

    def test_extra_work_native_approval_and_self_verification_are_rejected(self):
        token = self.start()
        self.send('/next\n/verify 1 pass\n/approve arbitrary\nanother prompt\n')
        self.until(b'Command unavailable in this bounded UI probe')
        self.confirm(token)
        report = self.finish()
        self.assertTrue(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_UI_KEYS), report)
        self.assertEqual(report['modelTurnsRequested'], 1)

    def test_private_query_is_rejected_before_preview_or_lookup(self):
        self.launch('private-query')
        report = self.finish()
        self.assertEqual(report['searchLaunches'], 0)
        self.assertEqual(report['searchPreviewDisplayed'], 'unverified')
        self.assertNotIn('PRIVATE-FORBIDDEN', json.dumps(report))
        self.assertEqual(report['uiExitCode'], 1)

    def test_duplicate_request_or_failed_transport_cannot_pass(self):
        for mode in ('duplicate-call', 'transport-fail'):
            with self.subTest(mode=mode):
                token = self.start(mode)
                self.confirm(token)
                report = self.finish()
                self.assertEqual(report['searchLaunches'], 1)
                self.assertFalse(all(report[key] == 'passed' for key in verify.WORKFLOW_SEARCH_UI_KEYS))
                self.assertTrue(report['globalsRestored'])
                self.assertNotIn('PRIVATE-TRANSPORT-TRACE', json.dumps(report))

    def test_cli_requires_live_opt_in_one_mode_and_all_ui_checks(self):
        with patch('sys.argv', ['verify.py', '--probe-workflow-search-ui', 'model']), \
                patch('verify.probe_workflow_search') as probe, patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(verify.main(), 0)
            probe.assert_not_called()
        for flags in (['--probe-workflow-search', 'model'], ['--probe-workflow', 'model'],
                      ['--timeout', 'nan'], ['--probe-work-recovery', 'scratch']):
            with patch('sys.argv', ['verify.py', '--run-live', '--probe-workflow-search-ui', 'model', *flags]), \
                    patch('sys.stderr', new_callable=io.StringIO), patch('verify.probe_workflow_search') as probe:
                with self.assertRaises(SystemExit): verify.main()
                probe.assert_not_called()
        for passed in (True, False):
            report = dict.fromkeys(verify.WORKFLOW_SEARCH_UI_KEYS, 'passed')
            if not passed: report['inputResponsive'] = 'unverified'
            with patch('sys.argv', ['verify.py', '--run-live', '--probe-workflow-search-ui', 'model']), \
                    patch('verify.probe_workflow_search', return_value=report) as probe, \
                    patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(verify.main(), 0 if passed else 1)
                self.assertEqual(probe.call_args.kwargs, {'ui': True})


if __name__ == '__main__':
    unittest.main()
