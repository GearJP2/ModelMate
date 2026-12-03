"""Search consent in the Terminal loop; fake App Server, synthetic/local TLS peers."""
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import modelmate as runtime
from test_routing import CATALOG, PLAN, POLICY, QUOTA
from test_workflow_search import SERVER, RESULTS
from test_search_tls_lifecycle import loopback_tls


def open_backend(root, mode='normal', *, search=None, plan=None):
    source = SERVER.replace('trace,catalog,quota,updates,mode=sys.argv[1:]',
        'trace,catalog,quota,updates,mode,barrier=sys.argv[1:]\nimport time\nfrom pathlib import Path')
    source = source.replace("elif method=='turn/interrupt': result={}",
        "elif method=='turn/interrupt':\n"
        "  emit({'method':'turn/completed','params':{'threadId':'thread','turn':{'id':'turn','status':'interrupted'}}})\n"
        "  result={}")
    source = source.replace(" emit({'id':message['id'],'result':result})",
        " emit({'id':message['id'],'result':result})\n"
        " if method=='turn/start' and mode in ('terminal-pending','disconnect-pending'):\n"
        "  deadline=time.monotonic()+5\n"
        "  while not Path(barrier).exists() and time.monotonic()<deadline: time.sleep(.01)\n"
        "  if mode=='disconnect-pending': sys.exit(0)\n"
        "  emit({'method':'turn/completed','params':{'threadId':'thread','turn':{'id':'turn','status':'completed'}}})")
    connection = runtime.NativeWorkflowConnection([sys.executable, '-u', '-c', source,
        str(root / 'trace'), json.dumps(CATALOG), json.dumps(QUOTA), '{}', mode, str(root / 'finish')], 1)
    connection._configure_search(**(search or {'host': 'en.wikipedia.org', 'source': 'Wikipedia'}))
    controller = runtime.WorkflowController(json.dumps(PLAN if plan is None else plan), CATALOG, POLICY, 'auto')
    host = connection.connect(controller, root, POLICY)
    host.configure_check(0, command='python3 --version', cwd=str(root))
    return connection, controller, host


DRIVER = r'''
import json,sys
from pathlib import Path
import modelmate as runtime
from test_workflow_search_ui import open_backend,RESULTS
mode=sys.argv[2]
server_mode={'lookup-terminal':'terminal-pending','lookup-disconnect':'disconnect-pending'}.get(mode,mode)
c,controller,host=open_backend(Path(sys.argv[1]),server_mode)
calls=[]
def lookup(*args, **kwargs):
 calls.append(args)
 if mode.startswith('lookup-'):
  import time
  Path(sys.argv[1],'lookup.started').touch()
  deadline=time.monotonic()+5
  while not kwargs['cancelled']() and not Path(sys.argv[1],'lookup.release').exists() and time.monotonic()<deadline:
   time.sleep(.01)
 if mode=='lookup-failure':
  raise runtime.ProbeError('Synthetic transport failure')
 return RESULTS
runtime.run_isolated_search=lookup
try:
 code=runtime.run_chat(sys.stdin,sys.stdout,backend=c,workflow=controller,workflow_action=host,role_policy=c.role_policy)
 print('UI_RESULT '+json.dumps({'code':code,'calls':len(calls),'pending':c._search_pending is not None,'running':c._search_running is not None,
  'state':controller.state,'checks':(controller.export_checkpoint()['active_attempt'] or {}).get('checks',[])}),flush=True)
finally: c.close()
'''


class SearchUIUnitTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.c, self.controller, self.host = open_backend(self.root)
        self.addCleanup(self.c.close)
        self.output = io.StringIO()
        self.shell = runtime.ChatShell(self.output, catalog=CATALOG, role_policy=POLICY,
            workflow=self.controller, workflow_action=self.host)
        self.shell.search_backend = self.c
        self.c._search_output = self.shell.write
        self.host({'action': 'next', 'task_id': self.controller.task_id})
        deadline = time.monotonic() + 2
        while self.c._search_pending is None and time.monotonic() < deadline:
            self.c.drain()
            for key, _ in self.c.selector.select(.01): self.c.read_ready(key.fileobj)
        self.assertIsNotNone(self.c._search_pending)
        self.token = self.c._search_pending['token']

    def test_confirmation_without_display_never_searches(self):
        with patch('modelmate.run_isolated_search') as search:
            self.assertFalse(self.c._answer_search(self.token, True))
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_displayed_exact_confirmation_runs_once_and_replay_fails(self):
        self.shell.show_search()
        self.assertIn('minimum public query', self.output.getvalue())
        self.assertIn('en.wikipedia.org', self.output.getvalue())
        with patch('modelmate.run_isolated_search', return_value=RESULTS) as search:
            self.shell.line('/confirm-search ' + self.token)
            self.shell.line('/confirm-search ' + self.token)
            self.c._search_running['thread'].join(timeout=2)
            self.c._poll_search()
            self.assertEqual(search.call_count, 1)
            self.assertEqual(search.call_args.args, ('minimum public query', 'en.wikipedia.org', 'Wikipedia'))
            self.assertTrue(callable(search.call_args.kwargs['cancelled']))
        self.assertIn('Invalid or expired', self.output.getvalue())
        self.assertIsNone(self.c._search_pending)
        self.assertEqual(self.output.getvalue().count('Search candidates · unverified source data'), 1)
        self.assertEqual(self.output.getvalue().count(RESULTS[0]['url']), 1)
        self.assertEqual(self.controller.export_checkpoint()['active_attempt']['checks'], [])

    def test_expired_attempt_late_result_is_never_sent_as_success(self):
        import threading
        started, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        def lookup(*args, **kwargs):
            started.set()
            release.wait(2)
            return RESULTS
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', side_effect=lookup), patch.object(self.c, 'send') as send:
            self.assertIsNone(self.c._answer_search(self.token, True))
            self.assertTrue(started.wait(1))
            self.host._deadline = time.monotonic() - 1
            self.c._poll_search()
            self.assertTrue(self.c._search_running['cancel'].is_set())
            release.set()
            self.c._search_running['thread'].join(2)
            self.c._poll_search()
            self.assertFalse(send.call_args.args[0]['result']['success'])
        self.assertIsNone(self.c._search_running)
        self.assertNotIn('Search candidates · unverified source data', self.output.getvalue())

    def test_competing_request_cancels_active_lookup_without_a_second_launch(self):
        import threading
        started, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        def lookup(*args, **kwargs):
            started.set()
            release.wait(2)
            return RESULTS
        request = {'id': 'competing', 'method': 'item/tool/call', 'params': {
            'threadId': 'thread', 'turnId': 'turn', 'callId': 'competing-call',
            'tool': 'modelmate_search', 'arguments': {'query': 'other query'}}}
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', side_effect=lookup) as search, patch.object(self.c, 'send') as send:
            self.c._answer_search(self.token, True)
            self.assertTrue(started.wait(1))
            self.c._respond_search(request)
            self.assertTrue(self.c._search_running['cancel'].is_set())
            release.set()
            self.c._search_running['thread'].join(2)
            self.c._poll_search()
            self.c._respond_search(dict(request, id='new-rpc-same-call'))
            self.assertEqual(search.call_count, 1)
            self.assertTrue(all(not call.args[0]['result']['success'] for call in send.call_args_list))
        self.assertIsNone(self.c._search_pending)
        self.assertIsNone(self.c._search_running)

    def test_local_lookup_cancel_precedes_remote_interrupt_response(self):
        import threading
        started, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        def lookup(*args, **kwargs):
            started.set()
            release.wait(2)
            return RESULTS
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', side_effect=lookup):
            self.c._answer_search(self.token, True)
            self.assertTrue(started.wait(1))
            def interrupt_request(method, params):
                self.assertEqual(method, 'turn/interrupt')
                self.assertTrue(self.c._search_running['cancel'].is_set())
                return {}
            with patch.object(self.c, 'request', side_effect=interrupt_request):
                self.c.interrupt(self.host._binding)
            release.set()
            self.c._search_running['thread'].join(2)
            with patch.object(self.c, 'send') as send:
                self.c._poll_search()
                self.assertFalse(send.call_args.args[0]['result']['success'])

    def test_empty_packet_is_displayed_without_claiming_verification(self):
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', return_value=[]):
            self.c._answer_search(self.token, True)
            self.c._search_running['thread'].join(2)
            self.c._poll_search()
        self.assertIn('No source candidates returned.', self.output.getvalue())
        self.assertIn('unverified source data', self.output.getvalue())
        self.assertEqual(self.controller.export_checkpoint()['active_attempt']['checks'], [])

    def test_display_failure_never_replays_the_sent_result(self):
        self.shell.show_search()
        with patch('modelmate.run_isolated_search', return_value=RESULTS), patch.object(self.c, 'send') as send:
            self.c._answer_search(self.token, True)
            self.c._search_running['thread'].join(2)
            self.c._search_output = unittest.mock.Mock(side_effect=OSError('synthetic closed output'))
            with self.assertRaises(OSError):
                self.c._poll_search()
            self.c._poll_search()
            self.assertEqual(send.call_count, 1)
        self.assertIsNone(self.c._search_running)
        self.assertEqual(self.controller.export_checkpoint()['active_attempt']['checks'], [])

    def test_search_and_native_model_tokens_are_not_interchangeable(self):
        self.shell.show_search()
        before = self.controller.export_checkpoint()
        with patch('modelmate.run_isolated_search') as search:
            self.shell.line('/approve ' + self.token)
            self.shell.line('/confirm-search foreign-model-token')
            search.assert_not_called()
        self.assertEqual(self.controller.export_checkpoint(), before)
        self.assertEqual(self.c._search_pending['token'], self.token)

    def test_decline_never_searches(self):
        self.shell.show_search()
        with patch('modelmate.run_isolated_search') as search:
            self.shell.line('/decline-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_expiry_invalidates_without_consent_or_lookup(self):
        self.c._search_pending['deadline'] = time.monotonic() - 1
        with patch('modelmate.run_isolated_search') as search:
            self.shell.show_search()
            self.shell.line('/confirm-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_attempt_deadline_cannot_be_extended_by_a_fresh_search_nonce(self):
        self.shell.show_search()
        self.host._deadline = time.monotonic() - 1
        with patch('modelmate.run_isolated_search') as search:
            self.shell.line('/confirm-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_partial_dedicated_stream_configuration_is_rejected(self):
        candidate = object.__new__(runtime.NativeWorkflowConnection)
        candidate._closed = False
        candidate.websocket = candidate.host = candidate.thread_id = candidate._search_config = None
        with self.assertRaises(runtime.ProbeError):
            candidate._configure_search('en.wikipedia.org', 'Wikipedia', io.StringIO(), None)
        self.assertIsNone(candidate._search_config)

    def test_competing_request_expires_old_token_and_cannot_be_replayed(self):
        request = {'id': 'other-request', 'method': 'item/tool/call', 'params': {
            'threadId': 'thread', 'turnId': 'turn', 'callId': 'other-call',
            'tool': 'modelmate_search', 'arguments': {'query': 'other query'}}}
        with patch('modelmate.run_isolated_search') as search, patch.object(self.c, '_search_current', return_value=True):
            self.c._respond_search(request)
            self.c._respond_search(request)
            self.c._respond_search(dict(request, id='different-rpc-same-call'))
            self.shell.line('/confirm-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)

    def test_terminal_observation_invalidates_pending_token(self):
        self.c.handle_event({'method': 'turn/completed', 'params': {'threadId': 'thread',
            'turn': {'id': 'turn', 'status': 'completed'}}})
        with patch('modelmate.run_isolated_search') as search:
            self.c.drain(); self.shell.show_search()
            self.shell.line('/confirm-search ' + self.token)
            search.assert_not_called()
        self.assertIsNone(self.c._search_pending)


class SearchUIProcessTests(unittest.TestCase):
    def test_cancel_during_actual_isolated_tls_request(self):
        self.isolated_tls_exit('cancel')

    def test_eof_during_actual_isolated_tls_request(self):
        self.isolated_tls_exit('eof')

    def test_disconnect_during_actual_isolated_tls_request(self):
        self.isolated_tls_exit('lookup-disconnect')

    def test_terminal_during_actual_isolated_tls_request(self):
        self.isolated_tls_exit('lookup-terminal')

    def isolated_tls_exit(self, mode):
        with tempfile.TemporaryDirectory() as directory:
            context, ca = loopback_tls(Path(directory))
            if not Path('/usr/bin/bwrap').is_file() or any(not Path(p).exists() for p, _ in runtime.SEARCH_MOUNTS):
                with self.assertRaises(runtime.ProbeError):
                    runtime.run_isolated_search('public query', '127.0.0.1:8443', 'SearXNG', ca_certificate=ca)
                return
            received, release = threading.Event(), threading.Event()
            requests = []
            class Peer(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass

                def do_POST(self):
                    requests.append((self.path, self.rfile.read(int(self.headers['Content-Length']))))
                    received.set()
                    release.wait(10)
                    self.close_connection = True
            server = HTTPServer(('127.0.0.1', 0), Peer)
            server.socket = context.wrap_socket(server.socket, server_side=True)
            serving = threading.Thread(target=server.serve_forever, daemon=True)
            serving.start()
            setup = DRIVER[:DRIVER.index('calls=[]')].replace(
                'open_backend(Path(sys.argv[1]),server_mode)',
                'open_backend(Path(sys.argv[1]),server_mode,search=' + repr({
                    'host': '127.0.0.1:' + str(server.server_port), 'source': 'SearXNG', 'ca_certificate': ca}) + ')')
            driver = setup + r'''
calls=[]
processes=[]
original_popen=runtime.subprocess.Popen
def observed_popen(*args, **kwargs):
 process=original_popen(*args, **kwargs)
 processes.append((process,Path(kwargs['cwd'])))
 return process
runtime.subprocess.Popen=observed_popen
original_search=runtime.run_isolated_search
def lookup(*args, **kwargs):
 calls.append(args)
 try: return original_search(*args, **kwargs)
 finally:
  Path(sys.argv[1],'worker.done').write_text(json.dumps([
   {'reaped':p.poll() is not None,'removed':not cwd.exists()} for p,cwd in processes]))
runtime.run_isolated_search=lookup
''' + DRIVER[DRIVER.index('try:\n code='):]
            try:
                token = self.start(mode if mode.startswith('lookup-') else 'normal', driver=driver)
                self.assertFalse(received.is_set())
                self.send('/confirm-search ' + token + '\n')
                self.until(b'Search started')
                self.assertTrue(received.wait(4))
                position = len(self.captured)
                self.send('/status\n')
                self.until('เวลาในแชต'.encode(), position)
                if mode == 'eof':
                    self.process.stdin.close()
                    self.process.stdin = None
                elif mode.startswith('lookup-'):
                    (self.root / 'finish').touch()
                    if mode == 'lookup-terminal':
                        self.until('สถานะ: CHECKING'.encode())
                        self.send('/exit\n')
                else:
                    self.send('/cancel\n/exit\n')
                report = self.finish()
                self.assertEqual(report['code'], 1 if mode == 'lookup-disconnect' else 0)
                self.assertEqual(report['calls'], 1)
                self.assertFalse(report['pending'])
                self.assertFalse(report['running'])
                self.assertEqual(report['checks'], [])
                self.assertNotEqual(report['state'], 'DONE')
                self.assertNotIn(b'Search candidates', self.captured)
                self.assertEqual(requests, [('/search', b'q=minimum+public+query&format=json')])
                self.assertEqual(json.loads((self.root / 'worker.done').read_text()),
                    [{'reaped': True, 'removed': True}])
                self.assertFalse(release.is_set())
            finally:
                release.set()
                server.shutdown()
                server.server_close()
                serving.join(3)

    def start(self, mode='normal', *, driver=DRIVER):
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
        self.send('/next\n')
        self.until(b'/decline-search ')
        match = re.search(rb'/confirm-search ([0-9a-f]{32})', self.captured)
        self.assertIsNotNone(match, self.captured.decode())
        return match.group(1).decode()

    def cleanup(self):
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait(timeout=2)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if stream is not None: stream.close()

    def send(self, text):
        self.process.stdin.write(text.encode()); self.process.stdin.flush()

    def until(self, marker, after=0):
        deadline = time.monotonic() + 4
        while marker not in self.captured[after:] and time.monotonic() < deadline:
            for key, _ in self.selector.select(.05):
                data = os.read(key.fd, 65536)
                if not data: self.fail(self.captured.decode(errors='replace'))
                self.captured += data
        self.assertIn(marker, self.captured[after:])

    def finish(self):
        output, error = self.process.communicate(timeout=4)
        self.captured += output
        self.assertFalse(error, error.decode())
        match = re.search(rb'UI_RESULT (.+)\n', self.captured)
        self.assertIsNotNone(match, self.captured.decode())
        return json.loads(match.group(1))

    def test_input_loop_remains_responsive_before_one_use_confirmation(self):
        token = self.start()
        position = len(self.captured)
        self.send('/status\n')
        self.until('เวลาในแชต'.encode(), position)
        self.send('/confirm-search ' + token + '\n')
        self.until('สถานะ: CHECKING'.encode())
        self.send('/confirm-search ' + token + '\n')
        self.until(b'Invalid or expired search confirmation token.')
        self.send('/exit\n')
        report = self.finish()
        self.assertEqual(report['calls'], 1)
        self.assertEqual(self.captured.count(b'Search candidates'), 1)
        self.assertIn(RESULTS[0]['url'].encode(), self.captured)
        self.assertFalse(report['pending'])
        self.assertEqual(report['checks'], [])
        self.assertNotEqual(report['state'], 'DONE')

    def lookup_started(self, mode='lookup-cancel'):
        token = self.start(mode)
        self.send('/confirm-search ' + token + '\n')
        self.until(b'Search started')
        deadline = time.monotonic() + 2
        while not (self.root / 'lookup.started').exists() and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertTrue((self.root / 'lookup.started').exists())

    def test_status_and_cancel_are_processed_during_lookup(self):
        self.lookup_started()
        position = len(self.captured)
        self.send('/status\n')
        self.until('เวลาในแชต'.encode(), position)
        self.send('/cancel\n/exit\n')
        report = self.finish()
        self.assertEqual(report['calls'], 1)
        self.assertFalse(report['running'])
        self.assertEqual(report['checks'], [])
        self.assertNotIn(b'Search candidates', self.captured)
        self.assertNotEqual(report['state'], 'DONE')

    def test_lookup_failure_keeps_ui_responsive_without_replay_or_verification(self):
        self.lookup_started('lookup-failure')
        token = re.search(rb'/confirm-search ([0-9a-f]{32})', self.captured).group(1).decode()
        position = len(self.captured)
        self.send('/status\n')
        self.until('เวลาในแชต'.encode(), position)
        (self.root / 'lookup.release').touch()
        self.until('สถานะ: CHECKING'.encode())
        self.send('/confirm-search ' + token + '\n')
        self.until(b'Invalid or expired search confirmation token.')
        self.send('/exit\n')
        report = self.finish()
        self.assertEqual(report['calls'], 1)
        self.assertEqual(report['state'], 'PAUSED')  # Explicit /exit pauses the checked-but-unverified step.
        self.assertFalse(report['pending'])
        self.assertFalse(report['running'])
        self.assertEqual(report['checks'], [])
        self.assertNotIn(b'Search candidates', self.captured)
        self.assertNotIn(b'Synthetic transport failure', self.captured)
        replies = [json.loads(line)['result'] for line in (self.root / 'trace').read_text().splitlines()
                   if 'result' in json.loads(line)]
        self.assertEqual(len(replies), 1)
        self.assertFalse(replies[0]['success'])

    def test_eof_cancels_an_inflight_lookup(self):
        self.lookup_started()
        self.process.stdin.close(); self.process.stdin = None
        report = self.finish()
        self.assertEqual(report['calls'], 1)
        self.assertFalse(report['running'])

    def test_native_terminal_cancels_an_inflight_lookup(self):
        self.lookup_started('lookup-terminal')
        (self.root / 'finish').touch()
        self.until('สถานะ: CHECKING'.encode())
        self.send('/exit\n')
        report = self.finish()
        self.assertFalse(report['running'])
        self.assertEqual(report['calls'], 1)
        self.assertEqual(report['checks'], [])

    def test_disconnect_cancels_an_inflight_lookup(self):
        self.lookup_started('lookup-disconnect')
        (self.root / 'finish').touch()
        report = self.finish()
        self.assertEqual(report['code'], 1)
        self.assertFalse(report['running'])
        self.assertEqual(report['calls'], 1)

    def test_invalid_utf8_cannot_be_dropped_to_form_a_valid_confirmation(self):
        token = self.start()
        self.process.stdin.write(b'/confirm-search ' + token.encode() + b'\xff\n')
        self.process.stdin.flush()
        self.until(b'Invalid UTF-8 input discarded')
        self.assertNotIn(b'Search started', self.captured)
        self.send('/decline-search ' + token + '\n')
        self.until('สถานะ: CHECKING'.encode()); self.send('/exit\n')
        report = self.finish()
        self.assertEqual(report['code'], 0)
        self.assertEqual(report['calls'], 0)
        self.assertEqual(report['checks'], [])

    def test_eof_with_invalid_utf8_discards_input_and_cancels_without_lookup(self):
        token = self.start()
        self.process.stdin.write(b'/confirm-search ' + token.encode() + b'\xe0')
        self.process.stdin.flush()
        self.process.stdin.close(); self.process.stdin = None
        report = self.finish()
        self.assertEqual(report['calls'], 0)
        self.assertEqual(report['code'], 0)
        self.assertFalse(report['pending'])
        self.assertIn(b'Invalid UTF-8 input discarded', self.captured)
        self.assertNotIn(b'Terminal ', self.captured)

    def test_eof_with_unterminated_confirmation_never_authorizes(self):
        token = self.start()
        self.send('/confirm-search ' + token)
        self.process.stdin.close(); self.process.stdin = None
        report = self.finish()
        self.assertEqual(report['calls'], 0)
        self.assertFalse(report['pending'])
        self.assertIn(b'Incomplete command discarded at EOF', self.captured)

    def test_explicit_decline_does_not_search(self):
        token = self.start()
        self.send('/decline-search ' + token + '\n')
        self.until('สถานะ: CHECKING'.encode())
        self.send('/exit\n')
        self.assertEqual(self.finish()['calls'], 0)

    def test_native_terminal_event_is_processed_while_consent_is_pending(self):
        token = self.start('terminal-pending')
        (self.root / 'finish').touch()
        self.until('สถานะ: CHECKING'.encode())
        self.send('/confirm-search ' + token + '\n')
        self.until(b'Invalid or expired search confirmation token.')
        self.send('/exit\n')
        self.assertEqual(self.finish()['calls'], 0)

    def test_disconnect_during_pending_consent_exits_without_lookup(self):
        self.start('disconnect-pending')
        (self.root / 'finish').touch()
        report = self.finish()
        self.assertEqual(report['calls'], 0)
        self.assertFalse(report['pending'])
        self.assertEqual(report['code'], 1)
        self.assertNotEqual(report['state'], 'DONE')


if __name__ == '__main__':
    unittest.main()
