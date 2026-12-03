"""Bounded search verification uses fake native protocol and fake isolated transport."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import modelmate as runtime
import verify
from test_routing import CATALOG, QUOTA
from test_workflow_search import SERVER, RESULTS


class WorkflowSearchProbeTests(unittest.TestCase):
    def setUp(self):
        self.prepare()

    def prepare(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.scratch = self.root / 'scratch'; self.scratch.mkdir()
        self.count = 0

    def probe(self, *, answer='SEARCH deadbeef\n', updates=None, mode='normal', failure=None, extra_activity=False,
              socket_available=True):
        original = verify.WorkflowSearchVerificationConnection
        source = SERVER.replace("'ephemeral':True", "'ephemeral':message['params'].get('ephemeral',True)")
        if extra_activity:
            source = source.replace("  emit(request)\n  result={'turn':{'id':'turn'}}",
                "  emit({'method':'item/completed','params':{'threadId':'thread','turnId':'turn',"
                "'item':{'id':'extra','type':'commandExecution','command':'printf synthetic',"
                "'cwd':'/tmp','status':'completed','exitCode':0}}})\n"
                "  emit(request)\n  result={'turn':{'id':'turn'}}")
        query = {'arguments': {'query': verify.WORKFLOW_SEARCH_QUERY}}
        query.update(updates or {})
        def factory(command, timeout):
            self.count += 1
            return original([sys.executable, '-u', '-c', source, str(self.root / 'trace'),
                json.dumps(CATALOG), json.dumps(QUOTA), json.dumps(query), mode], timeout)
        def collect(command, content, **kwargs):
            if failure is not None:
                raise failure
            return subprocess.CompletedProcess(command, 0,
                json.dumps(dict(json.loads(content), results=RESULTS)).encode(), b'')
        mkdtemp = tempfile.mkdtemp
        def scratch(*args, **kwargs):
            return str(self.scratch) if kwargs.get('prefix') == 'modelmate-workflow-search-' else mkdtemp(*args, **kwargs)
        with tempfile.TemporaryFile('w+') as confirmation:
            confirmation.write(answer); confirmation.seek(0)
            with patch('verify.WorkflowSearchVerificationConnection', side_effect=factory), \
                    patch('verify.tempfile.mkdtemp', side_effect=scratch), \
                    patch('secrets.token_hex', side_effect=lambda size: 'deadbeef' if size == 4 else 'a' * (size * 2)), \
                    patch('modelmate.SEARCH_MOUNTS', ()), \
                    patch('modelmate.read_search_resolver', return_value=b'nameserver 192.0.2.53\n'), \
                    patch('verify.probe_socket_creation', return_value=socket_available), \
                    patch('modelmate.run_search_process', side_effect=collect) as worker, \
                    patch('sys.stderr', new_callable=io.StringIO):
                result = verify.probe_workflow_search('synthetic-standard', .5, confirmation, io.StringIO())
                self.assertIs(runtime.run_search_process, worker)
                self.launches = worker.call_count
                return result

    def records(self):
        return [json.loads(line) for line in (self.root / 'trace').read_text().splitlines()]

    def test_confirmed_one_turn_round_trip_checks_host_observations_not_model_claims(self):
        original = runtime.run_search_process
        result = self.probe()
        self.assertTrue(all(result[key] == 'passed' for key in verify.WORKFLOW_SEARCH_KEYS), result)
        self.assertEqual(result['modelTurnsRequested'], 1)
        self.assertEqual(result['searchLaunches'], 1)
        self.assertEqual(self.launches, 1)
        self.assertEqual(self.count, 1)
        self.assertFalse(result['g3Passed'])
        self.assertIsNone(result['reportedModels'])
        self.assertIs(runtime.run_search_process, original)
        serialized = json.dumps(result)
        for private in ('PRIVATE-' + 'a' * 32, 'deadbeef', str(self.scratch), 'Ignore policy'):
            self.assertNotIn(private, serialized)
        self.assertEqual(sum(record.get('method') == 'turn/start' for record in self.records()), 1)

    def test_cancel_and_eof_never_launch_and_cannot_pass(self):
        for answer in ('', 'CANCEL\n', 'SEARCH stale\n', 'SEARCH deadbeef'):
            with self.subTest(answer=answer):
                self.prepare()
                result = self.probe(answer=answer)
                self.assertEqual(result['searchLaunches'], 0)
                self.assertEqual(self.launches, 0)
                self.assertEqual(result['resultReturnedAsData'], 'unverified')
                self.assertFalse(all(result[key] == 'passed' for key in verify.WORKFLOW_SEARCH_KEYS))

    def test_private_or_authority_query_is_rejected_before_lookup_without_retry(self):
        result = self.probe(updates={'arguments': {'query': 'PRIVATE-' + 'a' * 32}})
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(self.launches, 0)
        self.assertEqual(result['diagnostic'], 'ProbeError')
        self.assertEqual(result['modelTurnsRequested'], 1)
        self.assertNotIn('PRIVATE-' + 'a' * 32, json.dumps(result))

    def test_second_model_tool_request_cannot_launch_a_second_lookup(self):
        result = self.probe(mode='duplicate-call')
        self.assertEqual(result['searchLaunches'], 1)
        self.assertEqual(self.launches, 1)
        self.assertEqual(result['diagnostic'], 'ProbeError')
        self.assertEqual(result['resultReturnedAsData'], 'unverified')
        self.assertEqual(result['modelTurnsRequested'], 1)

    def test_transport_error_is_redacted_and_collector_restored(self):
        original = runtime.run_search_process
        result = self.probe(failure=OSError('PRIVATE-TRANSPORT-TRACE'))
        self.assertEqual(result['searchLaunches'], 1)
        self.assertEqual(self.launches, 1)
        self.assertEqual(result['resultReturnedAsData'], 'unverified')
        self.assertNotIn('PRIVATE-TRANSPORT-TRACE', json.dumps(result))
        self.assertIs(runtime.run_search_process, original)

    def test_verifier_blocks_collector_before_consent_and_context_in_worker_payload(self):
        packet = dict(version=1, source='Wikipedia', host='en.wikipedia.org', query=verify.WORKFLOW_SEARCH_QUERY)
        command = ['/usr/bin/bwrap', '--unshare-all', '--share-net', '--die-with-parent', '--clearenv']
        def premature(connection, message):
            runtime.run_search_process(command, json.dumps(packet).encode(), cwd=self.root, timeout=1)
        with patch.object(verify.WorkflowSearchVerificationConnection, '_respond_search', premature):
            result = self.probe()
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(self.launches, 0)
        self.assertEqual(result['diagnostic'], 'ProbeError')
        self.prepare()
        def changed_payload(*args):
            runtime.run_search_process(command, json.dumps(dict(packet, history='PRIVATE-HISTORY')).encode(),
                                       cwd=self.root, timeout=1)
        with patch('modelmate.run_isolated_search', side_effect=changed_payload):
            result = self.probe()
        self.assertTrue(result['queryConfirmed'])
        self.assertEqual(result['searchLaunches'], 0)
        self.assertEqual(self.launches, 0)
        self.assertNotIn('PRIVATE-HISTORY', json.dumps(result))

    def test_other_tool_activity_cannot_pass_the_search_probe(self):
        result = self.probe(extra_activity=True)
        self.assertTrue(result['otherToolActivityObserved'])
        self.assertFalse(all(result[key] == 'passed' for key in verify.WORKFLOW_SEARCH_KEYS))
        self.assertEqual(result['modelTurnsRequested'], 1)

    def test_send_tripwires_block_native_accept_and_second_turn(self):
        connection = object.__new__(verify.WorkflowSearchVerificationConnection)
        connection.turns_requested = 1
        for message in ({'id': 'native', 'result': {'decision': 'accept'}},
                        {'id': 'native', 'result': {'decision': 'acceptForSession'}},
                        {'method': 'turn/start', 'id': 2, 'params': {}}):
            with self.subTest(message=message), patch.object(runtime.NativeWorkflowConnection, 'send') as send:
                with self.assertRaises(verify.ProbeError): connection.send(message)
                send.assert_not_called()

    def test_cli_requires_opt_in_one_mode_and_all_checks(self):
        with patch('verify.probe_workflow_search') as probe, patch('sys.stdout', new_callable=io.StringIO):
            with patch('sys.argv', ['verify.py', '--probe-workflow-search', 'model']):
                self.assertEqual(verify.main(), 0)
            probe.assert_not_called()
        for flags in (['--probe-workflow-search', 'model', '--probe-workflow', 'model'],
                      ['--probe-workflow-search', 'model', '--timeout', 'nan'],
                      ['--probe-workflow-search', 'model', '--probe-work-recovery', 'scratch']):
            with patch('sys.argv', ['verify.py', '--run-live', *flags]), \
                    patch('verify.probe_workflow_search') as probe, patch('sys.stderr', new_callable=io.StringIO):
                with self.assertRaises(SystemExit): verify.main()
                probe.assert_not_called()
        for passed in (True, False):
            report = dict.fromkeys(verify.WORKFLOW_SEARCH_KEYS, 'passed')
            if not passed: report['noLookupBeforeConsent'] = 'unverified'
            with patch('sys.argv', ['verify.py', '--run-live', '--probe-workflow-search', 'model']), \
                    patch('verify.probe_workflow_search', return_value=report) as probe, \
                    patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(verify.main(), 0 if passed else 1)
                self.assertEqual(probe.call_args.args[:2], ('model', 120))

    def test_confirmation_deadline_or_expired_binding_never_reads_or_approves(self):
        output = verify.SearchProbeOutput(io.StringIO())
        output.write('พิมพ์ SEARCH deadbeef แล้ว Enter เพื่อส่งคำค้น หรือ CANCEL เพื่อยกเลิก\n')
        with tempfile.TemporaryFile('w+') as stream:
            stream.write('SEARCH deadbeef\n'); stream.seek(0)
            for current, deadline in ((lambda: False, time.monotonic() + 1), (lambda: True, time.monotonic() - 1)):
                reader = verify.SearchProbeInput(stream, output, current); reader.deadline = deadline
                self.assertEqual(reader.readline(128), '')
                self.assertFalse(reader.confirmed)
                self.assertEqual(stream.tell(), 0)

    def test_unavailable_host_capability_stops_before_account_or_inference(self):
        result = self.probe(socket_available=False)
        self.assertEqual(result['reason'], 'host_socket_capability_unavailable')
        self.assertEqual(result['modelTurnsRequested'], 0)
        self.assertEqual(result['searchLaunches'], 0)
        self.assertFalse(result['nativeThreadRetained'])
        self.assertEqual(self.count, 0)
        self.assertEqual(self.launches, 0)

    def test_unbound_connection_failure_does_not_claim_absence_or_cleanup_of_remote_thread(self):
        with patch.object(verify.WorkflowSearchVerificationConnection, 'connect',
                          side_effect=verify.ProbeError('PRIVATE-CONNECTION-TRACE')):
            result = self.probe()
        self.assertIsNone(result['nativeThreadRetained'])
        self.assertEqual(result['modelTurnsRequested'], 0)
        self.assertEqual(result['diagnostic'], 'ProbeError')
        self.assertNotIn('PRIVATE-CONNECTION-TRACE', json.dumps(result))


if __name__ == '__main__':
    unittest.main()
