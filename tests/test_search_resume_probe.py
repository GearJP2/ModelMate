"""Cold-resume verifier through real pipes; synthetic native server/HTTP only."""
import io
import json
import sys
import unittest
from unittest.mock import patch

import verify
import test_workflow_search_ui_probe as ui_probe


SERVER_SETUP = r'''
from test_native_resume import SERVER as PERSISTED_SERVER
source=PERSISTED_SERVER.replace("if method is None or 'id' not in req:continue",
 "if method is None:\n"
 "  print(json.dumps({'method':'turn/completed','params':{'threadId':'thread','turn':data['latest']}}),flush=True)\n"
 "  continue\n"
 " if 'id' not in req:continue")
source=source.replace("elif method=='thread/start':", "elif method=='thread/start':\n  data['tools']=p.get('dynamicTools',[])")
source=source.replace(" if method=='turn/start':\n",
 " if method=='turn/start' and (data['count']>1 or mode=='prep-search'):\n"
 "  assert data['tools'][0]['name']=='modelmate_search'\n"
 "  print(json.dumps({'id':'search-request','method':'item/tool/call','params':{\n"
 "   'threadId':'thread','turnId':str(data['count']),'callId':'search-call',\n"
 "   'tool':'modelmate_search','arguments':{'query':"+repr(verify.WORKFLOW_SEARCH_QUERY)+"}}}),flush=True)\n"
 "  continue\n"
 " if method=='turn/start':\n")
def factory(command,timeout):
 return original([sys.executable,'-u','-c',source,str(root/'trace'),mode],timeout)
'''
DRIVER = (ui_probe.DRIVER[:ui_probe.DRIVER.index('source=SERVER.replace(')] + SERVER_SETUP
          + ui_probe.DRIVER[ui_probe.DRIVER.index('def collect('):])
DRIVER = DRIVER.replace('sys.stdin,sys.stdout,ui=True)', 'sys.stdin,sys.stdout,ui=True,resume=True)')


class SearchResumeProbeTests(unittest.TestCase):
    cleanup = ui_probe.WorkflowSearchUIProbeTests.cleanup
    send = ui_probe.WorkflowSearchUIProbeTests.send
    until = ui_probe.WorkflowSearchUIProbeTests.until
    finish = ui_probe.WorkflowSearchUIProbeTests.finish
    start = ui_probe.WorkflowSearchUIProbeTests.start
    confirm = ui_probe.WorkflowSearchUIProbeTests.confirm

    def launch(self, mode='normal'):
        ui_probe.WorkflowSearchUIProbeTests.launch(self, mode, driver=DRIVER)

    def test_two_turn_cold_resume_requires_fresh_consent_and_one_lookup(self):
        token = self.start()
        self.assertFalse((self.root / 'launches').exists())
        self.confirm(token)
        result = self.finish()
        self.assertTrue(all(result[k] == 'passed' for k in verify.WORKFLOW_SEARCH_RESUME_KEYS), result)
        self.assertEqual(result['modelTurnsRequested'], 2)
        self.assertEqual(result['searchRequestsObserved'], 1)
        self.assertEqual(result['searchLaunches'], 1)
        self.assertFalse(result['g3Passed'])
        self.assertTrue(result['globalsRestored'])
        records = [json.loads(line) for line in (self.root / 'trace').read_text().splitlines()]
        methods = [r.get('method') for r in records]
        self.assertEqual(methods.count('initialize'), 2)
        self.assertEqual(methods.count('thread/start'), 1)
        self.assertEqual(methods.count('thread/resume'), 1)
        self.assertEqual(methods.count('turn/start'), 2)
        self.assertNotIn('dynamicTools', next(r['params'] for r in records if r.get('method') == 'thread/resume'))
        self.assertEqual((self.root / 'launches').read_text(), 'lookup\n')

    def test_search_in_preparation_stops_without_resume_lookup_or_retry(self):
        self.launch('prep-search')
        result = self.finish()
        self.assertEqual(result['modelTurnsRequested'], 1)
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(result['preparationTerminalObserved'], 'unverified')
        self.assertEqual(result['sameNativeThread'], 'unverified')
        self.assertFalse((self.root / 'launches').exists())
        records = (self.root / 'trace').read_text()
        self.assertNotIn('thread/resume', records)

    def test_eof_after_resume_never_authorizes_lookup(self):
        self.start()
        self.process.stdin.close()
        self.process.stdin = None
        result = self.finish()
        self.assertEqual(result['modelTurnsRequested'], 2)
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(result['uiConfirmationObserved'], 'unverified')
        self.assertEqual(result['resultReturnedAsData'], 'unverified')

    def test_resume_identity_mismatch_stops_before_second_turn(self):
        self.launch('project')
        result = self.finish()
        self.assertEqual(result['modelTurnsRequested'], 1)
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(result['preparationTerminalObserved'], 'passed')
        self.assertEqual(result['sameNativeThread'], 'unverified')
        self.assertEqual(result['noReplayOnResume'], 'unverified')
        self.assertFalse((self.root / 'launches').exists())

    def test_failed_lookup_does_not_pass_or_retry_after_resume(self):
        token = self.start('transport-fail')
        self.confirm(token)
        result = self.finish()
        self.assertEqual(result['modelTurnsRequested'], 2)
        self.assertEqual(result['searchLaunches'], 1)
        self.assertEqual(result['resultReturnedAsData'], 'unverified')
        self.assertNotIn('PRIVATE-TRANSPORT-TRACE', json.dumps(result))

    def test_resume_option_rejects_other_modes_before_connection(self):
        for options in ({'resume': True}, {'resume': True, 'ui': True, 'decision': 'decline'}):
            with self.subTest(options=options), patch('verify.WorkflowSearchVerificationConnection') as connection, \
                    patch('sys.stderr', new_callable=io.StringIO):
                result = verify.probe_workflow_search('synthetic-standard', 1, io.StringIO(), io.StringIO(), **options)
                connection.assert_not_called()
                self.assertEqual(result['probeStage'], 'search_configuration')
                self.assertEqual(result['modelTurnsRequested'], 0)
                self.assertEqual(result['searchLaunches'], 0)

    def test_cli_requires_explicit_positive_live_ui_and_all_resume_checks(self):
        for args in (['--search-resume'],
                     ['--run-live', '--probe-workflow-search', 'synthetic-standard', '--search-resume'],
                     ['--run-live', '--probe-workflow-search-ui', 'synthetic-standard', '--search-resume', '--search-decision', 'cancel']):
            with self.subTest(args=args), patch.object(sys, 'argv', ['verify.py', *args]), \
                    patch('sys.stderr', new_callable=io.StringIO), \
                    patch('verify.probe_workflow_search') as probe, self.assertRaises(SystemExit):
                verify.main()
            probe.assert_not_called()
        args = ['verify.py', '--run-live', '--probe-workflow-search-ui', 'synthetic-standard', '--search-resume']
        for keys, code in ((verify.WORKFLOW_SEARCH_UI_KEYS, 1), (verify.WORKFLOW_SEARCH_RESUME_KEYS, 0)):
            with patch.object(sys, 'argv', args), patch('sys.stdout', new_callable=io.StringIO), \
                    patch('verify.probe_workflow_search', return_value=dict.fromkeys(keys, 'passed')) as probe:
                self.assertEqual(verify.main(), code)
                self.assertEqual(probe.call_args.kwargs, {'ui': True, 'resume': True})


if __name__ == '__main__':
    unittest.main()
