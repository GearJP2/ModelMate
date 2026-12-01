"""Search resume uses saved synthetic tools, fresh consent and no replay."""
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

import modelmate as runtime
import test_native_resume as resume_tests
from test_routing import POLICY
from test_workflow_search import RESULTS


SERVER = resume_tests.SERVER.replace(
    "if method is None or 'id' not in req:continue",
    "if method is None:\n"
    "  print(json.dumps({'method':'turn/completed','params':{'threadId':'thread','turn':data['latest']}}),flush=True)\n"
    "  continue\n"
    " if 'id' not in req:continue")
SERVER = SERVER.replace("elif method=='thread/start':", "elif method=='thread/start':\n  data['tools']=p.get('dynamicTools',[])")
SERVER = SERVER.replace(" if method=='turn/start':\n", " if method=='turn/start':\n"
    "  assert data['tools'][0]['name']=='modelmate_search'\n"
    "  print(json.dumps({'id':'search-'+str(data['count']),'method':'item/tool/call','params':{\n"
    "   'threadId':'thread','turnId':str(data['count']),'callId':'call-'+str(data['count']),\n"
    "   'tool':'modelmate_search','arguments':{'query':'minimum public query'}}}),flush=True)\n"
    "  continue\n")


class SearchResumeTests(unittest.TestCase):
    setUp = resume_tests.NativeResumeTests.setUp
    records = resume_tests.NativeResumeTests.records

    def backend(self):
        connection = runtime.NativeWorkflowConnection(
            [sys.executable, '-u', '-c', SERVER, str(self.trace), 'normal'], 1)
        self.addCleanup(connection.close)
        return connection

    def wait(self, connection):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            connection.drain()
            connection.tick()
            if connection.host._terminal is not None:
                return
            for key, _ in connection.selector.select(.01):
                connection.read_ready(key.fileobj)
        self.fail('Synthetic resumed search did not finish')

    def pending(self, connection):
        deadline = time.monotonic() + 2
        while connection._search_pending is None and time.monotonic() < deadline:
            connection.drain()
            for key, _ in connection.selector.select(.01):
                connection.read_ready(key.fileobj)
        self.assertIsNotNone(connection._search_pending)
        return connection._search_pending['token']

    def saved_search(self):
        connection = self.backend()
        connection._configure_search('en.wikipedia.org', 'Wikipedia')
        host = connection.connect(self.c, self.project, POLICY, store=self.store)
        sid = connection.session_id
        host({'action': 'next', 'task_id': self.c.task_id})
        token = self.pending(connection)
        connection._answer_search(token, False)
        self.wait(connection)
        active = self.c.snapshot()['active_attempt']
        self.c.record_check(active['id'], 0, origin='manual', result='pass', reference='user', finding='checked')
        host({'action': 'check', 'task_id': self.c.task_id})
        self.c.pause()
        connection.close()
        self.assertNotIn(token, json.dumps(self.store.read(sid)))
        return sid, token

    def test_fresh_configuration_and_consent_after_resume_never_replay_old_token(self):
        sid, old_token = self.saved_search()
        connection = self.backend()
        connection._configure_search('search.example.org', 'SearXNG')
        with patch('modelmate.run_isolated_search', return_value=RESULTS) as search:
            host = connection.resume(self.store, sid, self.project, POLICY, self.raw)
            search.assert_not_called()
            self.assertEqual(sum(r.get('method') == 'turn/start' for r in self.records()), 1)
            with self.assertRaises(runtime.ProbeError):
                connection._answer_search(old_token, True)
            controller = host.controller
            controller.answer_pause(controller.snapshot()['pause_token'], 'continue')
            host({'action': 'next', 'task_id': controller.task_id})
            token = self.pending(connection)
            self.assertNotEqual(token, old_token)
            self.assertEqual(connection._search_pending['search_config'][:2], ('search.example.org', 'SearXNG'))
            with self.assertRaises(runtime.ProbeError):
                connection._answer_search(old_token, True)
            search.assert_not_called()
            connection._search_pending['shown'] = True
            connection._answer_search(token, True)
            self.wait(connection)
            search.assert_called_once()
            self.assertEqual(search.call_args.args, ('minimum public query', 'search.example.org', 'SearXNG'))
            self.assertEqual(controller.state, 'CHECKING')
            self.assertEqual(controller.snapshot()['active_attempt']['checks'], {})
            self.assertIsNone(connection._search_pending)
            self.assertIsNone(connection._search_running)
        records = self.records()
        self.assertEqual(sum(r.get('method') == 'thread/start' for r in records), 1)
        self.assertEqual(sum(r.get('method') == 'turn/start' for r in records), 2)
        resumed = next(r['params'] for r in records if r.get('method') == 'thread/resume')
        self.assertNotIn('dynamicTools', resumed)
        initialized = [r['params'] for r in records if r.get('method') == 'initialize']
        self.assertTrue(all(p['capabilities']['experimentalApi'] for p in initialized))

    def test_active_native_turn_refuses_resume_without_state_change_or_search(self):
        sid, _ = self.saved_search()
        path = self.store.directory / (sid + '.json')
        before = path.read_bytes()
        state_path = Path(str(self.trace) + '.state')
        state = json.loads(state_path.read_text())
        state['latest']['status'] = 'inProgress'
        state_path.write_text(json.dumps(state))
        connection = self.backend()
        connection._configure_search('en.wikipedia.org', 'Wikipedia')
        with patch('modelmate.run_isolated_search') as search:
            with self.assertRaises(runtime.ProbeError):
                connection.resume(self.store, sid, self.project, POLICY, self.raw)
            search.assert_not_called()
        connection.close()
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(any(r.get('method') == 'thread/resume' for r in self.records()))
        self.assertEqual(sum(r.get('method') == 'turn/start' for r in self.records()), 1)

    def resumed_proposal(self):
        sid, _ = self.saved_search()
        connection = self.backend()
        ca = Path(__file__).with_name('fixtures').joinpath('search-ca.pem').read_bytes()
        connection._configure_search('127.0.0.1:8443', 'SearXNG', ca_certificate=ca)
        host = connection.resume(self.store, sid, self.project, POLICY, self.raw)
        controller = host.controller
        controller.answer_pause(controller.snapshot()['pause_token'], 'continue')
        host({'action': 'next', 'task_id': controller.task_id})
        return connection, self.pending(connection)

    def test_resumed_search_decline_is_terminal_without_lookup_or_verification(self):
        connection, token = self.resumed_proposal()
        with patch('modelmate.run_isolated_search') as search:
            connection._answer_search(token, False)
            self.wait(connection)
            search.assert_not_called()
        self.assertEqual(connection.controller.state, 'CHECKING')
        self.assertEqual(connection.controller.snapshot()['active_attempt']['checks'], {})
        self.assertIsNone(connection._search_pending)
        self.assertIsNone(connection._search_running)
        replies = [r['result'] for r in self.records() if 'result' in r]
        self.assertEqual(len(replies), 2)
        self.assertTrue(all(not reply['success'] for reply in replies))

    def test_resumed_search_trust_change_retires_consent_without_lookup(self):
        connection, token = self.resumed_proposal()
        connection._search_pending['shown'] = True
        connection._search_ca = None
        with patch('modelmate.run_isolated_search') as search:
            self.assertFalse(connection._answer_search(token, True))
            self.wait(connection)
            with self.assertRaises(runtime.ProbeError):
                connection._answer_search(token, True)
            search.assert_not_called()
        self.assertIsNone(connection._search_pending)
        self.assertEqual(connection.controller.snapshot()['active_attempt']['checks'], {})


if __name__ == '__main__':
    unittest.main()
