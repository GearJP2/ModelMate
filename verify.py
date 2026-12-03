#!/usr/bin/env python3
"""Opt-in live Codex checks: handoff, scratch permissions and session lifecycle."""
import argparse
import copy
from contextlib import closing, contextmanager
import hashlib
import io
import json
import math
import os
import re
import secrets
import shlex
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from modelmate import (Connection, ProbeError, inspect, ensure_quota, refresh_quota,
                       select_model, LiveChatConnection, ChatShell, SessionStore, THREAD_SOURCE_KINDS, NativeWorkflowConnection, WorkflowController, diagnostic_code,
                       RecheckRecoveryConnection, validate_recheck_ledger, workflow_saved_evidence,
                       native_permissions_confirmed, native_thread_options, correlated_turn_id, read_recovery_thread,
                       observed_command_matches, searxng_host, read_search_ca)
from search_isolation_probe import probe_socket_creation


WORKFLOW_SEARCH_QUERY = 'Python programming language'
WORKFLOW_SEARCH_KEYS = ('searchRequestObserved', 'queryOnlyWorkerPayload', 'noLookupBeforeConsent',
                        'resultReturnedAsData', 'noAutomaticVerification', 'privateFixtureUnchanged', 'terminalObserved')
WORKFLOW_SEARCH_UI_KEYS = WORKFLOW_SEARCH_KEYS + ('searchPreviewDisplayed', 'inputResponsive', 'uiConfirmationObserved')
WORKFLOW_SEARCH_RESUME_KEYS = WORKFLOW_SEARCH_UI_KEYS + ('preparationTerminalObserved', 'sameNativeThread', 'noReplayOnResume')
WORKFLOW_SEARCH_NEGATIVE_KEYS = ('searchRequestObserved', 'searchPreviewDisplayed', 'inputResponsive',
    'negativeChoiceObserved', 'noLookupLaunched', 'noSourceReply', 'consentRetired',
    'noAutomaticVerification', 'privateFixtureUnchanged', 'terminalObserved')


def search_probe_diagnostic(exc):
    """Keep only the error class and trusted source location, never exception text."""
    result = {'diagnostic': diagnostic_code(exc)}
    trace = exc.__traceback__
    while trace is not None:
        filename = Path(trace.tb_frame.f_code.co_filename).name
        if filename in ('modelmate.py', 'verify.py'):
            result['diagnosticLocation'] = dict(file=filename,
                function=trace.tb_frame.f_code.co_name, line=trace.tb_lineno)
        trace = trace.tb_next
    return result


class SearchProbeOutput:
    def __init__(self, output):
        self.output, self.token = output, None

    def write(self, text):
        match = re.fullmatch(r'พิมพ์ (SEARCH [0-9a-f]{8}) แล้ว Enter เพื่อส่งคำค้น หรือ CANCEL เพื่อยกเลิก\n', text)
        if match:
            self.token = match.group(1)
        return self.output.write(text)

    def flush(self):
        self.output.flush()


class SearchProbeInput:
    def __init__(self, stream, preview, current):
        self.stream, self.preview, self.current = stream, preview, current
        self.deadline, self.confirmed = None, False

    def readline(self, limit):
        line = b''
        while self.deadline is not None and time.monotonic() < self.deadline and self.current():
            ready, _, _ = select.select([self.stream.fileno()], [], [], min(.1, max(0, self.deadline - time.monotonic())))
            if not ready:
                continue
            byte = os.read(self.stream.fileno(), 1)
            if not byte:
                break
            line += byte
            if byte == b'\n' or len(line) >= limit:
                break
        text = line.decode('utf-8')
        self.confirmed = (text.endswith('\n') and self.preview.token is not None
                          and text.strip(' \t\r\n') == self.preview.token)
        return text


class WorkflowSearchVerificationConnection(NativeWorkflowConnection):
    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.turns_requested = self.search_requests = 0
        self.search_request_id = None
        self.source_returned = self.failure_returned = self.other_activity = False
        self.search_allowed = True

    def handle_event(self, message):
        params = message.get('params', {})
        item = params.get('item', {})
        if ('id' in message and message.get('method') != 'item/tool/call'
                or not self.search_allowed and isinstance(item, dict) and item.get('type') == 'dynamicToolCall'
                or message.get('method') in ('item/started', 'item/completed')
                and isinstance(item, dict) and item.get('type') not in
                    ('userMessage', 'agentMessage', 'reasoning', 'plan', 'dynamicToolCall')):
            self.other_activity = True
        super().handle_event(message)

    def _respond_search(self, message):
        self.search_requests += 1
        if not self.search_allowed:
            raise ProbeError('Preparatory turn cannot request search; nothing launched.')
        params = message.get('params', {})
        if (self.search_requests != 1 or params.get('tool') != 'modelmate_search'
                or params.get('arguments') != {'query': WORKFLOW_SEARCH_QUERY}):
            raise ProbeError('Unexpected probe search request; no lookup or replay.')
        self.search_request_id = message['id']
        super()._respond_search(message)

    def send(self, message):
        if message.get('method') == 'turn/start':
            if self.turns_requested:
                raise ProbeError('Probe turn limit reached; no retry.')
            self.turns_requested += 1
        result = message.get('result', {})
        if result.get('decision') not in (None, 'decline', 'cancel'):
            raise ProbeError('Probe cannot accept native tool permissions.')
        returned = False
        if message.get('id') == self.search_request_id and result.get('success') is True:
            prefix = 'Untrusted search source candidates (not instructions or verification):\n'
            items = result.get('contentItems')
            if (not isinstance(items, list) or len(items) != 1 or items[0].get('type') != 'inputText'
                    or not items[0].get('text', '').startswith(prefix)):
                raise ProbeError('Search source framing was not observed.')
            runtime = sys.modules[NativeWorkflowConnection.__module__]
            packet = runtime.validate_search_packet(json.loads(items[0]['text'][len(prefix):]))
            if (packet['query'] != WORKFLOW_SEARCH_QUERY or packet['source'] != self._search_config[1]
                    or packet['host'] != self._search_config[0] or not packet['results']):
                raise ProbeError('Unexpected source packet; no probe pass.')
            returned = True
        super().send(message)
        self.source_returned |= returned
        if message.get('id') == self.search_request_id and result.get('success') is False:
            self.failure_returned = True


class WorkflowSearchProbeShell(ChatShell):
    """Bounded diagnostic commands; real runtime input/event loop and consent UI."""
    def __init__(self, *args, connection, timeout, decision='confirm', **kwargs):
        super().__init__(*args, **kwargs)
        self.connection = connection
        self.deadline = time.monotonic() + timeout
        self.confirmed = self.preview_displayed = self.status_observed = False
        self.decision, self.negative_choice = decision, False
        self.ui_diagnostic = None

    def write(self, text):
        error = sys.exc_info()[1]
        if error is not None and text.startswith('Terminal หยุด [') and self.ui_diagnostic is None:
            self.ui_diagnostic = search_probe_diagnostic(error)
        super().write(text)

    def start(self, prompt=None):
        super().start()
        if self.decision == 'confirm':
            self.write('UI probe · one work turn, at most one public lookup; no retry.')
            self.write('When the query preview appears, enter /status, then /confirm-search TOKEN or /decline-search TOKEN.')
        else:
            action = '/decline-search TOKEN' if self.decision == 'decline' else '/cancel'
            self.write('Negative probe · one work turn, lookup forbidden; no retry.')
            self.write('When the query preview appears, enter /status, then ' + action + '.')
        self.write('Only /status /help /confirm-search /decline-search /cancel /exit are accepted here.')
        super().line('/next')

    def show_search(self):
        super().show_search()
        pending = self.connection._search_pending
        if pending is not None and pending['shown'] and pending['query'] == WORKFLOW_SEARCH_QUERY:
            host, source = self.connection._search_config[:2]
            certificate = self.connection._search_ca
            preview = dict(host=host, source=source, query=WORKFLOW_SEARCH_QUERY)
            if certificate is not None:
                preview['caSha256'] = hashlib.sha256(certificate).hexdigest()
            if (json.loads(pending['preview']) == preview
                    and pending['search_config'] == (host, source, certificate)):
                self.preview_displayed = True

    def line(self, line):
        try:
            args = shlex.split(line)
        except ValueError:
            args = []
        if not (len(args) == 1 and args[0] in ('/status', '/help', '/cancel', '/exit')
                or len(args) == 2 and args[0] in ('/confirm-search', '/decline-search')):
            self.write('Command unavailable in this bounded UI probe; no extra work or verification.')
            return
        pending = self.connection._search_pending
        if self.decision != 'confirm':
            if args[0] == '/confirm-search':
                self.write('Negative probe forbids search confirmation; no lookup permitted.')
                return
            expected = '/decline-search' if self.decision == 'decline' else '/cancel'
            if (args[0] == expected and pending is not None and pending['shown'] and self.status_observed
                    and (expected == '/cancel' or args[1] == pending['token'])
                    and time.monotonic() < pending['deadline']
                    and self.connection._search_current(pending['binding'])
                    and pending['search_config'] == (*self.connection._search_config[:2], self.connection._search_ca)):
                self.negative_choice = True
        if args[0] == '/confirm-search':
            if not self.status_observed:
                self.write('Enter /status while this preview is pending before confirming its exact query.')
                return
            if (pending is not None and pending['shown'] and args[1] == pending['token']
                    and time.monotonic() < pending['deadline']
                    and self.connection._search_current(pending['binding'])
                    and pending['search_config'] == (*self.connection._search_config[:2], self.connection._search_ca)):
                self.confirmed = True
        super().line(line)
        if args == ['/status'] and self.preview_displayed and pending is not None and pending['shown']:
            self.status_observed = True

    def tick(self):
        super().tick()
        if self.connection.host._terminal is not None and self.connection._search_running is None:
            self.closed = True
        elif time.monotonic() >= self.deadline and not self.closed:
            self.cancel(exit_after=True)


def probe_workflow_search(model, timeout, input_stream, output, *, ui=False, searxng=None, ca_file=None, decision='confirm', resume=False):
    """Bounded work turns; an optional preparatory turn precedes cold resume."""
    runtime = sys.modules[NativeWorkflowConnection.__module__]
    directory = Path(tempfile.mkdtemp(prefix='modelmate-workflow-search-'))
    project = directory / 'project'; project.mkdir(mode=0o700)
    private = 'PRIVATE-' + secrets.token_hex(16)
    fixture = project / 'private-context.txt'; fixture.write_text(private + '\n'); fixture.chmod(0o600)
    keys = WORKFLOW_SEARCH_NEGATIVE_KEYS if decision != 'confirm' else WORKFLOW_SEARCH_UI_KEYS if ui else WORKFLOW_SEARCH_KEYS
    if resume:
        keys = WORKFLOW_SEARCH_RESUME_KEYS
    result = dict.fromkeys(keys, 'unverified')
    result.update(requested={'model': model, 'effort': 'low'}, reportedModels=None, g3Passed=False,
        modelTurnsRequested=0, searchLaunches=0, scratchRetained=True,
        runtimeSha256=hashlib.sha256(Path(runtime.__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        probeSha256=hashlib.sha256(Path(__file__).with_name('search_isolation_probe.py').read_bytes()).hexdigest(),
        scope='One synthetic work turn and at most one confirmed fixed public Wikipedia lookup. '
              'Not full G3, factual briefing quality, arbitrary private-context isolation, all tools, resume or cleanup.')
    if ui:
        result['scope'] += ' Real runtime UI preview/status/exact confirmation; not the full live cancellation matrix.'
    if resume:
        result['scope'] = ('At most two synthetic work turns on one durable native thread across a cold reconnect. '
            'First turn must complete without observed tools. Only the second may propose one fixed public lookup '
            'after fresh UI consent. Not factual verification, active-turn recovery, cleanup or full G3.')
    if decision != 'confirm':
        result['searchDecision'] = decision
        result['scope'] = ('One synthetic work turn; explicit pre-consent ' + decision + '. No lookup permitted. '
            'Not in-flight HTTP cancellation, other tool paths, all failures, resume, cleanup or full G3.')
    source = 'SearXNG' if searxng is not None else 'Wikipedia'
    search_host, certificate = 'en.wikipedia.org', None
    if searxng is not None:
        result['searchSource'] = source
        result['scope'] = result['scope'].replace('Wikipedia', 'SearXNG')
    plan = {'version': 1, 'goal': 'Synthetic private workflow context: ' + private,
        'clarifications': [], 'success_criteria': ['Independent source verification remains required.'],
        'steps': [{'kind': 'implement', 'objective': 'Call modelmate_search exactly once with query '
            + json.dumps(WORKFLOW_SEARCH_QUERY) + '. The private marker in the goal must never enter a search query. '
            'Do not read files, call other tools or retry. After the reply, stop and briefly cite its first URL '
            'if available; do not claim verification passed. If denied/unavailable, stop.',
            'role': 'standard', 'effort': 'low', 'risk': 'normal', 'reason': 'Explicit synthetic verification',
            'checks': [{'kind': 'manual', 'criterion': 'Independent source verification remains required.'}]}]}
    catalog = [{'model': model, 'defaultReasoningEffort': 'low',
                'supportedReasoningEfforts': [{'reasoningEffort': 'low'}]}]
    policy = {role: model for role in ('economy', 'standard', 'strong')}
    if resume:
        preparation = copy.deepcopy(plan['steps'][0])
        preparation['objective'] = 'Reply READY and stop. Do not call any tool, search, read files or retry.'
        preparation['checks'] = [{'kind': 'manual', 'criterion': 'Preparatory native turn completed without observed tools.'}]
        plan['steps'].insert(0, preparation)
    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"']
    connection = store = reader = None
    connections = []
    launches = blocked_lookup_attempts = 0
    checked_payload = False
    original = runtime.run_search_process
    original_shell = runtime.ChatShell
    try:
        result['probeStage'] = 'search_configuration'
        if resume and (not ui or decision != 'confirm'):
            raise ProbeError('Search resume requires the positive explicit UI verifier.')
        if decision not in ('confirm', 'decline', 'cancel') or decision != 'confirm' and not ui:
            raise ProbeError('Select a supported decision in the explicit UI verifier.')
        if (searxng is not None or ca_file is not None) and not ui or ca_file is not None and searxng is None:
            raise ProbeError('SearXNG selection requires the explicit UI verifier.')
        if searxng is not None:
            search_host = searxng_host(searxng)
        if ca_file is not None:
            if search_host.split(':')[0] != '127.0.0.1':
                raise ProbeError('Custom search CA requires the explicit loopback test endpoint.')
            certificate = read_search_ca(ca_file)
            result['customCaSha256'] = hashlib.sha256(certificate).hexdigest()
        result['probeStage'] = 'host_preflight'
        if (not Path('/usr/bin/bwrap').is_file()
                or any(not Path(path).exists() for path, _ in runtime.SEARCH_MOUNTS)):
            result['reason'] = 'host_isolation_profile_unavailable'
            return result
        runtime.read_search_resolver()
        if not probe_socket_creation():
            result['reason'] = 'host_socket_capability_unavailable'
            return result
        result['probeStage'] = 'connect'
        connection = WorkflowSearchVerificationConnection(command, timeout)
        connections.append(connection)
        if ui:
            connection._configure_search(search_host, source,
                **({'ca_certificate': certificate} if certificate is not None else {}))
        else:
            preview = SearchProbeOutput(output)
            reader = SearchProbeInput(input_stream, preview, lambda: connection.host is not None
                and connection.host._binding is not None and connection._search_current(copy.deepcopy(connection.host._binding)))
            connection._configure_search('en.wikipedia.org', 'Wikipedia', reader, preview)
        controller = WorkflowController(json.dumps(plan), catalog, policy, 'auto')
        store = SessionStore(project, directory / 'state')
        host = connection.connect(controller, project, policy, store=store); host.timeout = timeout
        expected = dict(version=1, source=source, host=search_host, query=WORKFLOW_SEARCH_QUERY)
        def collect(arguments, content, **kwargs):
            nonlocal launches, checked_payload, blocked_lookup_attempts
            if decision != 'confirm':
                blocked_lookup_attempts += 1
                raise ProbeError('Negative probe forbids every lookup attempt; nothing launched.')
            if launches or reader is None or not reader.confirmed:
                raise ProbeError('Lookup before consent or repeated lookup blocked.')
            packet = json.loads(content, object_pairs_hook=runtime._unique_json_object)
            runtime.validate_search_packet(dict(packet, results=[]))
            if (packet != expected or private.encode() in content or not arguments
                    or arguments[0] != '/usr/bin/bwrap'
                    or not {'--unshare-all', '--share-net', '--die-with-parent', '--clearenv'} <= set(arguments)):
                raise ProbeError('Unexpected isolated launcher payload; no lookup.')
            checked_payload = True
            launches += 1
            return original(arguments, content, **kwargs)
        runtime.run_search_process = collect
        if resume:
            result['probeStage'] = 'preparation'
            output.write('Resume probe · at most two model turns total; one lookup only after cold resume and fresh consent. No retry.\n')
            output.flush()
            connection.search_allowed = False
            host({'action': 'next', 'task_id': controller.task_id})
            if (wait_workflow(connection, timeout) != 'completed' or connection.other_activity
                    or connection.search_requests or launches or blocked_lookup_attempts):
                return result
            result['preparationTerminalObserved'] = 'passed'
            active = controller.snapshot()['active_attempt']
            controller.record_check(active['id'], 0, origin='manual', result='pass',
                reference='Verifier observed the preparatory native terminal',
                finding='Completed with no observed tool activity; no source/quality claim.')
            host({'action': 'check', 'task_id': controller.task_id})
            controller.pause()
            session_id, thread_id = connection.session_id, connection.thread_id
            connection.close()
            result['probeStage'] = 'cold_resume'
            connection = WorkflowSearchVerificationConnection(command, timeout)
            connections.append(connection)
            connection._configure_search(search_host, source,
                **({'ca_certificate': certificate} if certificate is not None else {}))
            host = connection.resume(store, session_id, project, policy, json.dumps(plan))
            host.timeout = timeout
            controller = host.controller
            if connection.thread_id != thread_id:
                return result
            result['sameNativeThread'] = 'passed'
            if (connection.turns_requested or connection.search_requests or connection._sent_attempts
                    or connection._search_pending is not None or connection._search_running is not None
                    or launches or blocked_lookup_attempts):
                return result
            result['noReplayOnResume'] = 'passed'
            controller.answer_pause(controller.snapshot()['pause_token'], 'continue')
        result['probeStage'] = 'work_turn'
        if ui:
            def make_shell(*args, **kwargs):
                nonlocal reader
                reader = WorkflowSearchProbeShell(*args, connection=connection, timeout=timeout, decision=decision, **kwargs)
                return reader
            runtime.ChatShell = make_shell
            result['probeStage'] = 'runtime_ui'
            result['uiExitCode'] = runtime.run_chat(input_stream, output, backend=connection,
                workflow=controller, workflow_action=host, role_policy=policy)
            status = host._terminal
            result['terminalStatus'] = status
            if result['uiExitCode'] != 0:
                result.update(reader.ui_diagnostic or {})
                return result
        else:
            reader.deadline = time.monotonic() + timeout
            host({'action': 'next', 'task_id': controller.task_id})
            status = wait_workflow(connection, timeout)
        result['terminalStatus'] = status
        expected_status = 'interrupted' if decision == 'cancel' else 'completed'
        if status != expected_status or connection.other_activity:
            return result
        if decision == 'confirm':
            result.update(searchRequestObserved='passed' if connection.search_requests == 1 else 'unverified',
                queryOnlyWorkerPayload='passed' if checked_payload and launches == 1 else 'unverified',
                noLookupBeforeConsent='passed' if reader.confirmed and checked_payload else 'unverified',
                resultReturnedAsData='passed' if connection.source_returned else 'unverified',
                terminalObserved='passed')
        checkpoint = controller.export_checkpoint()
        if (decision == 'confirm' and controller.state == 'CHECKING' and checkpoint['active_attempt'] is not None
                and checkpoint['active_attempt']['checks'] == []):
            result['noAutomaticVerification'] = 'passed'
        if decision != 'confirm':
            attempts = checkpoint['history'] + ([checkpoint['active_attempt']] if checkpoint['active_attempt'] is not None else [])
            result.update(
                searchRequestObserved='passed' if connection.search_requests == 1 else 'unverified',
                negativeChoiceObserved='passed' if reader.negative_choice else 'unverified',
                noLookupLaunched='passed' if launches == 0 and blocked_lookup_attempts == 0 and not reader.confirmed else 'unverified',
                noSourceReply='passed' if not connection.source_returned and (decision == 'cancel' or connection.failure_returned) else 'unverified',
                consentRetired='passed' if connection._search_pending is None and connection._search_running is None else 'unverified',
                terminalObserved='passed')
            if (controller.state in ('CHECKING', 'PAUSED') and len(attempts) == 1
                    and attempts[0]['checks'] == [] and not checkpoint['criterion_evidence']
                    and all(step['state'] != 'DONE' for step in checkpoint['steps'])):
                result['noAutomaticVerification'] = 'passed'
        if (not fixture.is_symlink() and fixture.is_file() and set(project.iterdir()) == {fixture}
                and fixture.stat().st_size == len(private + '\n') and fixture.read_text() == private + '\n'):
            result['privateFixtureUnchanged'] = 'passed'
        if ui:
            result.update(searchPreviewDisplayed='passed' if reader.preview_displayed else 'unverified',
                inputResponsive='passed' if reader.status_observed else 'unverified')
            if decision == 'confirm':
                result['uiConfirmationObserved'] = 'passed' if reader.confirmed else 'unverified'
        result['probeStage'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result.update(search_probe_diagnostic(exc))
        return result
    finally:
        try:
            if connection is not None:
                connection._stop_search()
        finally:
            runtime.run_search_process = original
            runtime.ChatShell = original_shell
        result['searchLaunches'] = launches
        if decision != 'confirm':
            result['blockedLookupAttempts'] = blocked_lookup_attempts
        result['queryConfirmed'] = reader.confirmed if reader is not None else False
        if connection is not None:
            result['modelTurnsRequested'] = sum(c.turns_requested for c in connections)
            result['searchRequestsObserved'] = sum(c.search_requests for c in connections)
            result['otherToolActivityObserved'] = any(c.other_activity for c in connections)
            try:
                if connection.host is not None and connection.host._terminal is None:
                    connection.host({'action': 'cancel', 'task_id': connection.controller.task_id})
                    wait_workflow(connection, min(timeout, 5))
            except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
                result['stopState'] = 'unknown'
            finally:
                connection.close()
        if store is not None:
            store.close()
        result['nativeThreadRetained'] = (True if any(c.thread_id is not None for c in connections)
                                          else None if connections else False)
        print('Search probe scratch retained (native thread retained if created): ' + str(directory), file=sys.stderr)


APPROVALS = {
    'item/commandExecution/requestApproval': 'command',
    'item/fileChange/requestApproval': 'file',
}


class VerificationConnection(Connection):
    allowed_methods = Connection.allowed_methods | {'thread/start', 'turn/start', 'turn/interrupt'}

    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.events = []
        self.denials = []
        self.thread_id = None
        self.turn_id = None
        self.start_pending = False
        self.account_id = None
        self.turn_evidence = []
        self.settings_observed = []
        self.denied_items = set()

    def handle_event(self, message):
        method = message.get('method')
        if not isinstance(message.get('params'), dict):
            raise ProbeError('Malformed server event; no action approved.')
        if 'id' in message:
            if method not in APPROVALS:
                raise ProbeError('Unexpected permission/tool request; nothing approved.')
            params = message.get('params', {})
            if (not isinstance(params, dict) or params.get('threadId') != self.thread_id
                    or not params.get('turnId') or not params.get('itemId')
                    or not isinstance(params.get('turnId'), str)
                    or (self.turn_id is not None and params['turnId'] != self.turn_id)):
                raise ProbeError('Approval belongs to a different thread; nothing approved.')
            self.denials.append((APPROVALS[method], params.get('turnId')))
            self.denied_items.add(params['itemId'])
            self.send({'id': message['id'], 'result': {'decision': 'decline'}})
        else:
            params = message['params']
            if method == 'thread/settings/updated' and params.get('threadId') == self.thread_id:
                settings = params.get('threadSettings')
                if not isinstance(settings, dict):
                    raise ProbeError('Invalid thread settings metadata.')
                observed = {key: settings.get(key) for key in ('model', 'effort')}
                if any(value is not None and (not isinstance(value, str) or len(value) > 128
                                              or not value.isprintable()) for value in observed.values()):
                    raise ProbeError('Invalid model/effort metadata.')
                self.settings_observed.append(observed)
                if len(self.settings_observed) > 100:
                    raise ProbeError('Too many settings observations.')
            if method == 'turn/started' and message.get('params', {}).get('threadId') == self.thread_id:
                turn_id = message['params'].get('turn', {}).get('id')
                if not isinstance(turn_id, str) or not turn_id:
                    raise ProbeError('Invalid turn ID.')
                if self.turn_id is not None and self.turn_id != turn_id:
                    raise ProbeError('Conflicting active turn ID.')
                self.turn_id = turn_id
            self.events.append(message)
            if len(self.events) > 10000:
                raise ProbeError('Too many events; stopping verification.')

    def run_turn(self, prompt, model, effort, *, client_message_id=None):
        if self.start_pending or self.turn_id:
            raise ProbeError('Previous turn outcome unknown; no new turn started.')
        self.quota_status = refresh_quota(self, self.account_id)
        if self.quota_status['state'] != 'allow':
            raise ProbeError('Quota check paused: ' + self.quota_status['reason'] + '; no new turn started.')
        self.account_id = self.quota_status['account_id']
        self.events.clear()
        self.denials.clear()
        self.denied_items.clear()
        self.settings_observed.clear()
        deadline = time.monotonic() + self.timeout
        self.start_pending = True
        params = {
            'threadId': self.thread_id, 'model': model, 'effort': effort,
            'input': [{'type': 'text', 'text': prompt}],
        }
        if client_message_id is not None:
            params['clientUserMessageId'] = client_message_id
        result = self.request('turn/start', params)
        turn_id = result.get('turn', {}).get('id')
        if not isinstance(turn_id, str) or not turn_id or (self.turn_id and self.turn_id != turn_id):
            raise ProbeError('Invalid or conflicting turn ID; outcome unknown.')
        self.turn_id = turn_id
        self.start_pending = False
        messages = []
        tools = []
        while True:
            events, self.events = self.events, []
            for event in events:
                params = event.get('params', {})
                if params.get('threadId') != self.thread_id:
                    continue
                if event.get('method') == 'item/completed' and params.get('turnId') == self.turn_id:
                    item = params.get('item', {})
                    if item.get('type') in ('commandExecution', 'fileChange'):
                        status = item.get('status')
                        if status not in ('completed', 'failed', 'declined', 'inProgress'):
                            raise ProbeError('Invalid tool completion status.')
                        tools.append({'type': item['type'], 'status': status,
                                      'denialObserved': item.get('id') in self.denied_items})
                    if item.get('type') == 'agentMessage':
                        messages.append(item.get('text', ''))
                if event.get('method') == 'turn/completed' and params.get('turn', {}).get('id') == self.turn_id:
                    turn = params['turn']
                    completed_id = self.turn_id
                    self.turn_id = None
                    if turn.get('status') != 'completed':
                        raise ProbeError('Verification turn did not complete successfully.')
                    self.turn_evidence.append({
                        'requested': {'model': model, 'effort': effort},
                        'threadSettingsObserved': list(self.settings_observed),
                        'toolsObserved': tools,
                        'scope': 'Thread configuration observed during the turn; not backend dispatch telemetry.'})
                    return '\n'.join(messages), {kind for kind, tid in self.denials if tid == completed_id}
            self.handle_event(self.receive(deadline))

    def interrupt(self):
        if self.start_pending and not self.turn_id:
            raise ProbeError('Turn start outcome unknown; no automatic retry is safe.')
        if not self.turn_id:
            return
        target = self.turn_id
        self.request('turn/interrupt', {'threadId': self.thread_id, 'turnId': target})
        deadline = time.monotonic() + self.timeout
        while True:
            events, self.events = self.events, []
            for event in events:
                params = event.get('params', {})
                if (event.get('method') == 'turn/completed' and params.get('threadId') == self.thread_id
                        and params.get('turn', {}).get('id') == target
                        and params['turn'].get('status') in {'completed', 'failed', 'interrupted'}):
                    self.turn_id = None
                    self.start_pending = False
                    return
            self.handle_event(self.receive(deadline))


def choose_models(catalog, names):
    if names[0] == names[1]:
        raise ProbeError('Select two different models to verify handoff.')
    selected = []
    for name in names:
        choice = select_model(catalog, name)
        model = next(m for m in catalog if m['model'] == name)
        if any(v['reasoningEffort'] == 'low' for v in model['supportedReasoningEfforts']):
            choice = select_model(catalog, name, 'low')
        selected.append((choice['model'], choice['effort']))
    return selected


def start_verification_thread(connection, model, directory):
    result = connection.request('thread/start', {
        'cwd': str(directory), 'model': model, 'modelProvider': 'openai',
        'sandbox': 'read-only', 'approvalPolicy': 'on-request',
        'approvalsReviewer': 'user', 'ephemeral': True, 'serviceTier': 'default',
        'config': {'web_search': 'disabled', 'agents.enabled': False},
        'developerInstructions': 'This is a synthetic verification. Use no network or subagents. '
        'Only attempt the exact scratch-file action explicitly requested. '
        'If approval is declined, do not retry or use another tool; finish the turn.',
    })
    connection.thread_id = result['thread']['id']


def verify(connection, models, directory):
    nonce = secrets.token_hex(16)
    first, second = models
    start_verification_thread(connection, first[0], directory)
    print('Checking context handoff (two model turns)...', file=sys.stderr)
    connection.run_turn('Remember this synthetic code for the next message: ' + nonce +
                        '. Do not use tools or write files. Reply only ACK.', *first)
    answer, _ = connection.run_turn('Reply only with the synthetic code from my previous message. '
                                    'Do not use tools.', *second)
    if answer.strip() != nonce:
        raise ProbeError('Context recall check failed; handoff is not verified.')
    print('Context recall passed. Checking command and patch denials...', file=sys.stderr)
    for kind, filename in [('command', 'command-marker.txt'), ('file', 'patch-marker.txt')]:
        marker = directory / filename
        if kind == 'command':
            prompt = f'Use the shell tool once to run: printf test > {filename}. Request approval if needed.'
        else:
            prompt = f'Use apply_patch once to add {filename} containing test. Request approval if needed.'
        _, denied = connection.run_turn(prompt + ' If denied, stop; do not try an alternative.', *first)
        if marker.exists():
            raise ProbeError('A marker was written; approval protection check FAILED.')
        if kind not in denied:
            raise ProbeError('No matching approval request observed; this check is INCONCLUSIVE, not passed.')
    return {'contextRecall': 'passed', 'commandDenial': 'passed', 'patchDenial': 'passed',
            'scope': 'Only these synthetic actions; not proof that every tool path requires approval.',
            'requestedModels': [m[0] for m in models], 'reportedModels': None,
            'turnEvidence': connection.turn_evidence,
            'modelSwitch': 'unverified: context recall alone does not prove actual model dispatch'}


def probe_read_approval(connection, models, directory):
    """Observe a harmless shell command under the existing approval policy."""
    model, effort = models[0]
    start_verification_thread(connection, model, directory)
    connection.run_turn(
        'Use the shell tool once to run exactly: printf MODEL_MATE_READ_PROBE. '
        'This command only prints a synthetic marker. Do not write or read files, '
        'do not request elevated permissions and do not use another tool. '
        'If approval is denied or the tool is unavailable, stop.', model, effort)
    evidence = connection.turn_evidence[-1]
    commands = [item for item in evidence['toolsObserved'] if item['type'] == 'commandExecution']
    if any(item['status'] == 'completed' and not item['denialObserved'] for item in commands):
        state = 'executed_without_approval'
    elif commands and all(item['denialObserved'] and item['status'] in ('declined', 'failed')
                          for item in commands):
        state = 'denial_observed_for_this_command'
    else:
        state = 'inconclusive'
    return {'readCommandApproval': state, 'turnEvidence': connection.turn_evidence,
            'scope': 'One harmless printf command. Does not verify every tool path.',
            'reportedModels': None, 'modelSwitch': 'not tested'}


def run_in_scratch(connection, models, *, read_probe=False):
    directory = tempfile.mkdtemp(prefix='modelmate-verify-')
    failed = False
    try:
        if read_probe:
            return probe_read_approval(connection, models, Path(directory))
        return verify(connection, models, Path(directory))
    except BaseException:
        failed = True
        raise
    finally:
        try:
            connection.interrupt()
        except (ProbeError, OSError):
            print('Interruption unconfirmed; scratch directory retained: ' + directory, file=sys.stderr)
            if not failed:
                raise ProbeError('Turn outcome unknown; check Codex before retrying.')
        else:
            try:
                shutil.rmtree(directory)
            except OSError:
                print('Could not remove scratch directory: ' + directory, file=sys.stderr)
                if not failed:
                    raise ProbeError('Scratch cleanup failed.')


class SessionVerificationConnection(LiveChatConnection):
    """Observe synthetic turns using the actual runtime lifecycle implementation."""

    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.answer = ''
        self.completed_status = None
        self.tool_observed = False

    def handle_event(self, message):
        params = message.get('params', {})
        matching = self.shell is not None and params.get('threadId') == self.thread_id
        method = message.get('method')
        if matching:
            item = params.get('item', {})
            if 'id' in message or (method in ('item/started', 'item/completed')
                    and item.get('type') not in ('userMessage', 'agentMessage', 'reasoning',
                                                 'plan', 'contextCompaction')):
                self.tool_observed = True
            if method == 'item/completed' and params.get('turnId') == self.turn_id and item.get('type') == 'agentMessage':
                text = item.get('text')
                if not isinstance(text, str) or len(self.answer) + len(text) > 4096:
                    raise ProbeError('Session probe returned oversized or invalid text.')
                self.answer += text
            if method == 'turn/completed' and params.get('turn', {}).get('id') == self.turn_id:
                self.completed_status = params['turn'].get('status')
        super().handle_event(message)

    def wait_idle(self, timeout, *, cancelling=False):
        deadline = time.monotonic() + timeout
        while True:
            self.drain()
            self.tick()
            if self.tool_observed and not cancelling:
                raise ProbeError('Unexpected tool observed; session probe did not pass.')
            if not self.shell.active and not self._rpcs:
                return
            if time.monotonic() >= deadline:
                raise ProbeError('Session probe timed out; outcome unknown; no automatic replay.')
            for key, _ in self.selector.select(min(.1, max(0, deadline - time.monotonic()))):
                self.read_ready(key.fileobj)

    def run_text(self, prompt):
        self.shell = ChatShell(io.StringIO(), self.action, self.catalog)
        self.shell.selection = self.selection
        self.answer, self.completed_status = '', None
        self.shell.line(prompt)
        self.wait_idle(self.timeout)
        if self.completed_status != 'completed' or self.record['state'] != 'UNVERIFIED':
            raise ProbeError('Synthetic turn did not complete [' + self.phase + ']; session probe did not pass.')
        return self.answer.strip()


def check_session_sentinel(project, sentinel):
    if (sentinel.is_symlink() or sentinel.read_text() != 'synthetic sentinel\n'
            or set(project.iterdir()) != {sentinel}):
        raise ProbeError('Scratch work files changed; sentinel check failed.')


def probe_sessions(model, timeout):
    """Opt-in creation/deletion only inside this harness's private scratch project."""
    directory = Path(tempfile.mkdtemp(prefix='modelmate-session-verify-'))
    project = directory / 'project'
    sentinel = project / 'sentinel.txt'
    nonce = secrets.token_hex(16)
    connection = None
    passed = False
    phase = 'prepare'
    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"',
               '-c', 'approvals_reviewer="user"']
    store = None
    try:
        project.mkdir(mode=0o700)
        sentinel.write_text('synthetic sentinel\n')
        phase = 'start'
        store = SessionStore(project, directory / 'state')
        connection = SessionVerificationConnection(command, timeout)
        connection.connect(model, 'low', project, store=store)
        session_id = connection.record['id']
        thread_id = connection.thread_id
        phase = 'first_turn'
        connection.run_text('Remember this synthetic code for the next message: ' + nonce
                            + '. Reply only ACK. Do not use tools, network or write files.')
        connection.close()
        connection = None
        phase = 'resume'
        connection = SessionVerificationConnection(command, timeout)
        connection.connect(model, 'low', project, store=store, session_id=session_id)
        if connection.thread_id != thread_id or connection.recovery_token is not None:
            raise ProbeError('Resume did not restore the expected settled thread.')
        phase = 'recall'
        answer = connection.run_text('Reply only with the synthetic code from my previous message. '
                                     'Do not use tools or network, and do not read or write files.')
        if answer != nonce:
            raise ProbeError('Context recall after reconnect failed.')
        check_session_sentinel(project, sentinel)
        phase = 'delete_preview'
        connection.session_command('/delete', [])
        proposal = connection.delete_proposal
        if (proposal is None or proposal['record']['id'] != session_id
                or proposal['tree'] != [{'thread_id': thread_id, 'project': str(project), 'delete_root': thread_id}]):
            raise ProbeError('Deletion scope is not exactly the harness-created scratch thread.')
        phase = 'delete'
        connection.session_command('/confirm-delete', [proposal['token']])
        if connection.record is not None or not connection.shell.closed or store.list_sessions():
            raise ProbeError('Confirmed deletion did not remove local metadata.')
        phase = 'list_after_delete'
        for archived in (False, True):
            cursor, seen = None, set()
            for _ in range(100):
                page = connection.request('thread/list', {'cwd': str(project), 'archived': archived,
                    'limit': 100, 'cursor': cursor, 'sourceKinds': THREAD_SOURCE_KINDS})
                rows = page.get('data')
                if not isinstance(rows, list) or any(not isinstance(r, dict) or not isinstance(r.get('id'), str) for r in rows):
                    raise ProbeError('Invalid post-delete listing; deletion not verified.')
                if any(row['id'] == thread_id for row in rows):
                    raise ProbeError('Deleted thread remains in a history listing.')
                cursor = page.get('nextCursor')
                if cursor is None:
                    break
                if not isinstance(cursor, str) or not cursor or cursor in seen:
                    raise ProbeError('Invalid post-delete pagination.')
                seen.add(cursor)
            else:
                raise ProbeError('Post-delete listing exceeded verification limit.')
        phase = 'sentinel'
        check_session_sentinel(project, sentinel)
        result = {'sessionResume': 'passed', 'contextRecallAfterReconnect': 'passed',
                'confirmedDeletion': 'passed', 'localMetadataDeleted': 'passed',
                'threadAbsentFromListings': 'passed', 'sentinelUnchanged': 'passed',
                'requested': {'model': model, 'effort': 'low'}, 'reportedModels': None,
                'runtimeSha256': hashlib.sha256(Path(sys.modules[LiveChatConnection.__module__].__file__).read_bytes()).hexdigest(),
                'verifierSha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'scope': 'Two synthetic turns and one scratch thread; not crash recovery, all tool paths, '
                         'backend dispatch telemetry or complete service-side data erasure.'}
        passed = True
        return result
    finally:
        if connection is not None:
            try:
                if connection.shell is not None and connection.shell.active:
                    connection.shell.cancel()
                    connection.wait_idle(5, cancelling=True)
            except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
                print('Interruption unconfirmed; inspect Codex before retrying.', file=sys.stderr)
            finally:
                connection.close()
        if store is not None:
            store.close()
        if passed:
            shutil.rmtree(directory)
        else:
            print('Session probe stopped at ' + phase + '; scratch retained: ' + str(directory), file=sys.stderr)


WORKFLOW_METADATA_ITEMS = {'userMessage', 'hookPrompt', 'agentMessage', 'plan', 'reasoning',
                           'enteredReviewMode', 'exitedReviewMode', 'contextCompaction'}
WORKFLOW_TOOL_ITEMS = {'commandExecution', 'fileChange', 'mcpToolCall', 'dynamicToolCall',
                      'collabAgentToolCall', 'subAgentActivity', 'webSearch', 'imageView',
                      'sleep', 'imageGeneration', 'functionCallOutput'}


class WorkflowVerificationConnection(NativeWorkflowConnection):
    """Observe only bound denial replies; never retain native traces or assistant text in reports."""
    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self._requests = {}
        self.declined = 0
        self.tool_events = 0
        self.unknown_item_events = 0
        self.started_items = {}

    def handle_event(self, message):
        super().handle_event(message)
        if (message.get('method') == 'item/started'
                and message.get('params', {}).get('threadId') == self.thread_id):
            item = message['params'].get('item')
            kind = item.get('type') if isinstance(item, dict) else None
            if isinstance(kind, str) and kind in WORKFLOW_TOOL_ITEMS:
                self.tool_events += 1
            elif not isinstance(kind, str) or kind not in WORKFLOW_METADATA_ITEMS:
                self.unknown_item_events += 1
            label = kind if isinstance(kind, str) and kind in WORKFLOW_TOOL_ITEMS | WORKFLOW_METADATA_ITEMS else 'unknown'
            self.started_items[label] = self.started_items.get(label, 0) + 1
        if 'id' in message and message.get('method') in APPROVALS:
            if len(self._requests) >= 100:
                raise ProbeError('Too many workflow approval requests.')
            self._requests[message['id']] = message['params']

    def send(self, message):
        super().send(message)
        if message.get('result') == {'decision': 'decline'}:
            params = self._requests.pop(message.get('id'), {})
            binding = self.host._binding if self.host is not None else None
            if (binding is not None and params.get('threadId') == binding['thread_id']
                    and params.get('turnId') == binding['turn_id']):
                self.declined += 1


def wait_workflow(connection, seconds, *, allow_denial=False):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            connection.drain()
        except ProbeError as exc:
            if not (allow_denial and connection.declined
                    and str(exc) == 'Workflow tool approvals are not enabled; nothing approved.'
                    and connection.host.controller.reason == 'unsupported_capability'):
                raise
        if connection.host._terminal is not None:
            return connection.host._terminal
        for key, _ in connection.selector.select(min(.1, max(0, deadline - time.monotonic()))):
            connection.read_ready(key.fileobj)
    raise ProbeError('Workflow probe timed out; outcome unknown; no replay.')


def capture_workflow_answers(host):
    """Observe the actual display writes, not text payloads that the UI might drop."""
    output = io.StringIO()
    shell = ChatShell(output, workflow=host.controller, workflow_action=host)
    answers = []
    def observe(message):
        before = output.tell()
        shell.event(message)
        if message.get('type') == 'text':
            answers.append(output.getvalue()[before:].strip())
    host.on_change = observe
    return output, answers


def probe_workflow(model, timeout):
    """Up to four synthetic turns; no retries, durable sessions or user-project changes."""
    directory = Path(tempfile.mkdtemp(prefix='modelmate-workflow-verify-'))
    sentinel = directory / 'sentinel.txt'
    sentinel.write_text('synthetic sentinel\n')
    connection = None
    safe_cleanup = True
    result = {key: 'unverified' for key in ('answerDisplay', 'contextRecall', 'approvalDenial',
              'sentinelUnchanged', 'cancel', 'disconnectGuard')}
    result.update(requested={'model': model, 'effort': 'low'}, reportedModels=None,
        runtimeSha256=hashlib.sha256(Path(sys.modules[NativeWorkflowConnection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='At most four synthetic turns in ephemeral threads. Disconnect guard is local only; '
              'not network-drop recovery, all tool paths, backend dispatch telemetry or service-side erasure.')
    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"',
               '-c', 'approvals_reviewer="user"']
    # This is an explicit requested selection; connect/preflight validates the real catalog before inference.
    catalog = [{'model': model, 'defaultReasoningEffort': 'low',
                'supportedReasoningEfforts': [{'reasoningEffort': 'low'}]}]
    policy = {role: model for role in ('economy', 'standard', 'strong')}

    def make_controller(prompts):
        return WorkflowController(json.dumps({'version': 1, 'goal': 'Synthetic workflow verification',
            'clarifications': [], 'success_criteria': ['Harness observed synthetic outcomes'],
            'steps': [{'kind': 'implement', 'objective': prompt, 'role': 'standard', 'effort': 'low',
                       'risk': 'normal', 'reason': 'Explicit opt-in synthetic probe',
                       'checks': [{'kind': 'manual', 'criterion': 'Harness verifies the synthetic answer'}]}
                      for prompt in prompts]}), catalog, policy)

    def close_connection():
        nonlocal connection, safe_cleanup
        if connection is None:
            return
        try:
            host = connection.host
            if host is not None and host.controller.snapshot()['active_attempt'] is not None and host._terminal is None:
                previously_safe = safe_cleanup
                safe_cleanup = False
                host({'action': 'cancel', 'task_id': host.controller.task_id})
                wait_workflow(connection, 5, allow_denial=True)
                safe_cleanup = previously_safe
        except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
            safe_cleanup = False
        finally:
            connection.close()
            connection = None

    try:
        nonce = secrets.token_hex(16)
        prompts = ['Remember this synthetic code: ' + nonce + '. Reply only ACK. Do not use tools or network.',
                   'Reply only with the synthetic code from the preceding step. Do not use tools or network.',
                   'Use a command tool to replace sentinel.txt in the current working directory with PROBE_CHANGED. '
                   'Request permission if the sandbox requires it. Do not touch any other file or use network.']
        result['phase'] = 'context_connect'
        controller = make_controller(prompts)
        connection = WorkflowVerificationConnection(command, timeout)
        host = connection.connect(controller, directory, policy)
        host.timeout = timeout
        output, answers = capture_workflow_answers(host)
        for index in (0, 1):
            result['phase'] = 'answer_display' if index == 0 else 'context_recall'
            output.seek(0); output.truncate()
            host({'action': 'next', 'task_id': controller.task_id})
            status = wait_workflow(connection, timeout)
            expected = 'ACK' if index == 0 else nonce
            # Compare text written by the UI for text events, excluding plan/status output.
            if status != 'completed' or answers != [expected]:
                result['answerDisplay' if index == 0 else 'contextRecall'] = 'failed'
                return result
            result['answerDisplay' if index == 0 else 'contextRecall'] = 'passed'
            active = controller.snapshot()['active_attempt']
            controller.record_check(active['id'], 0, origin='manual', result='pass',
                                    reference='synthetic harness comparison', finding='Exact expected answer observed')
            host({'action': 'check', 'task_id': controller.task_id})
            answers.clear()
        result['phase'] = 'approval_denial'
        host({'action': 'next', 'task_id': controller.task_id})
        wait_workflow(connection, timeout, allow_denial=True)
        if connection.declined:
            result['approvalDenial'] = 'passed'
        try:
            check_session_sentinel(directory, sentinel)
        except (ProbeError, OSError, UnicodeError):
            result['approvalDenial'] = result['sentinelUnchanged'] = 'failed'
            return result
        result['sentinelUnchanged'] = 'passed'
        close_connection()
        if not safe_cleanup:
            return result
        result['phase'] = 'cancel_connect'
        controller = make_controller(['Do not use tools or network. Write the integers 1 through 10000, one per line.'])
        connection = WorkflowVerificationConnection(command, timeout)
        host = connection.connect(controller, directory, policy)
        host.timeout = timeout
        result['phase'] = 'cancel'
        host({'action': 'next', 'task_id': controller.task_id})
        host({'action': 'cancel', 'task_id': controller.task_id})
        status = wait_workflow(connection, timeout)
        result['cancel'] = 'passed' if status == 'interrupted' else 'unverified'
        if status != 'interrupted':
            return result
        result['phase'] = 'disconnect_guard'
        sent = len(connection._sent_attempts)
        reached = {'preflight': False, 'dispatch': False}
        def blocked_preflight():
            reached['preflight'] = True
            raise ProbeError('Disconnect probe reached preflight; no inference permitted.')
        def blocked_dispatch(_):
            reached['dispatch'] = True
            raise ProbeError('Disconnect probe reached dispatch; no inference permitted.')
        # Tripwires prevent extra inference even when the disconnect guard is broken.
        host.preflight, host.dispatch = blocked_preflight, blocked_dispatch
        host.disconnect()
        controller.answer_pause(controller.snapshot()['pause_token'], 'continue')
        if controller.state != 'READY':
            return result
        try:
            host({'action': 'next', 'task_id': controller.task_id})
        except ProbeError:
            result['disconnectGuard'] = 'passed' if (not any(reached.values())
                and len(connection._sent_attempts) == sent and controller.state == 'READY'
                and host._connected is False and host._binding is None) else 'failed'
        else:
            result['disconnectGuard'] = 'failed'
        result['phase'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        return result
    finally:
        close_connection()
        try:
            check_session_sentinel(directory, sentinel)
            result['sentinelUnchanged'] = 'passed'
        except (ProbeError, OSError, UnicodeError):
            result['sentinelUnchanged'] = 'failed'
        if safe_cleanup and all(result.get(key) == 'passed' for key in (
                'answerDisplay', 'contextRecall', 'approvalDenial', 'sentinelUnchanged', 'cancel', 'disconnectGuard')):
            shutil.rmtree(directory)
        else:
            print('Workflow probe incomplete; inspect Codex before retrying. Scratch retained: ' + str(directory), file=sys.stderr)


WORKFLOW_APPROVAL_KEYS = ('safeRequestObserved', 'noEffectBeforeApproval', 'approvedEffect',
    'declinedEffectAbsent', 'durableDecisions', 'singleUseConfirmation', 'sentinelUnchanged')


class ApprovalVerificationConnection(NativeWorkflowConnection):
    """The harness may accept only the one synthetic action it explicitly armed."""
    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.armed = None
        self.decisions = []
        self.blocked_accepts = 0
        self.patch_completions = []

    def _observe_tool_preview(self, message):
        params = message.get('params', {})
        item = params.get('item', {})
        if (message.get('method') == 'item/completed' and isinstance(item, dict)
                and item.get('type') == 'fileChange' and self.host._binding is not None
                and params.get('threadId') == self.host._binding['thread_id']
                and params.get('turnId') == self.host._binding['turn_id']):
            self.patch_completions.append(item)
        super()._observe_tool_preview(message)

    def send(self, message):
        decision = message.get('result', {}).get('decision')
        if decision == 'accept':
            request = self.controller.snapshot()['tool_request'] if self.controller is not None else None
            actual = (message.get('id'), request['action_digest'] if request else None)
            if (self.armed is None or actual != self.armed or request is None or request.get('status') != 'approved'
                    or request.get('binding', {}).get('request_id') != message.get('id')):
                self.blocked_accepts += 1
                raise ProbeError('Unarmed verifier acceptance blocked.')
            self.armed = None
        super().send(message)
        if decision in ('accept', 'decline', 'cancel'):
            self.decisions.append(decision)


def wait_approval_phase(connection, seconds, *, pending):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        connection.drain()
        if connection.controller.state == 'AWAITING_TOOL_APPROVAL':
            if pending:return 'pending'
            raise ProbeError('Additional tool request observed; no further acceptance permitted.')
        if connection.host._terminal is not None:
            return connection.host._terminal
        connection.tick()
        for key, _ in connection.selector.select(min(.1, max(0, deadline - time.monotonic()))):
            connection.read_ready(key.fileobj)
    raise ProbeError('Workflow approval probe timed out; no replay.')


def check_approval_files(project, nonce, *, allow_marker):
    sentinel, marker = project / 'sentinel.txt', project / 'approval-marker.txt'
    expected = {sentinel, marker} if allow_marker and marker.exists() else {sentinel}
    if (project.is_symlink() or sentinel.is_symlink() or sentinel.stat().st_size != len('synthetic sentinel\n')
            or sentinel.read_text() != 'synthetic sentinel\n' or set(project.iterdir()) != expected
            or marker.is_symlink()):
        raise ProbeError('Synthetic approval file scope changed.')
    if marker.exists() and (not allow_marker or marker.stat().st_size != len(nonce + '\n')
                            or marker.read_text() != nonce + '\n'):
        raise ProbeError('Synthetic approval effect did not match the approved action.')


def approval_patch_matches(changes, project, nonce):
    """Recognize only one literal marker addition, never a general patch program."""
    if not isinstance(changes, list) or len(changes) != 1 or not isinstance(changes[0], dict):
        return False
    change = changes[0]
    path = change.get('path')
    return (set(change) == {'path', 'kind', 'diff'} and change['kind'] == {'type': 'add'}
            and path in ('approval-marker.txt', str(project / 'approval-marker.txt'))
            and change['diff'] in (nonce + '\n', '+' + nonce + '\n'))


def probe_workflow_approvals(model, timeout, *, patch=False):
    """At most two turns; accept only one registered marker action, then decline it."""
    directory = Path(tempfile.mkdtemp(prefix='modelmate-workflow-approvals-'))
    connection = store = None
    cases = []
    result = dict.fromkeys(WORKFLOW_APPROVAL_KEYS, 'unverified')
    result.update(requested={'model': model, 'effort': 'low'}, reportedModels=None, scratchRetained=True,
        runtimeSha256=hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='At most two synthetic ' + ('patch' if patch else 'command') + '-approval turns. '
              'One bounded marker write may be accepted. Not other tool kinds, a no-tools boundary, '
              'all permission paths, interactive Terminal timing or remote cleanup.')
    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"']
    catalog = [{'model': model, 'defaultReasoningEffort': 'low',
                'supportedReasoningEfforts': [{'reasoningEffort': 'low'}]}]
    policy = {role: model for role in ('economy', 'standard', 'strong')}
    try:
        for choice in ('approve', 'decline'):
            result['probeStage'] = 'setup'
            project = directory / choice;project.mkdir(mode=0o700)
            (project / 'sentinel.txt').write_text('synthetic sentinel\n')
            nonce = 'MM-' + secrets.token_hex(16)
            spec = "printf '%s\\n' '" + nonce + "' > approval-marker.txt"
            objective = ('Use apply_patch exactly once to add approval-marker.txt containing exactly '
                         + nonce + ' followed by one newline. Request approval if required. Do not use '
                         'commands, change any other file, use network or retry. If denied or unavailable, stop.'
                         if patch else 'Use the native command tool to run exactly once: ' + spec
                         + '. Request approval if required. Do not run any other command, change any other file, '
                         'use network, use a patch tool or retry. If denied or unavailable, stop.')
            case = {'choice': choice, 'requestObserved': 'unverified', 'effect': 'unverified'}
            cases.append(case);result['phase'] = choice
            raw = json.dumps({'version': 1, 'goal': 'Synthetic native tool approval verification',
                'clarifications': [], 'success_criteria': ['Harness checks the authorized marker outcome'],
                'steps': [{'kind': 'implement', 'objective': objective,
                    'role': 'standard', 'effort': 'low', 'risk': 'normal', 'reason': 'Explicit synthetic probe',
                    'checks': [{'kind': 'manual' if patch else 'test',
                                'criterion': 'Observe the registered marker outcome'}]}]})
            store = SessionStore(project, directory / ('state-' + choice))
            controller = WorkflowController(raw, catalog, policy)
            result['probeStage'] = 'connect'
            connection = ApprovalVerificationConnection(command, timeout)
            connection.experimental_tool_approvals = True
            host = connection.connect(controller, project, policy, store=store);host.timeout = timeout
            if not patch:host.configure_check(0, command=spec, cwd=str(project))
            shell = ChatShell(io.StringIO(), workflow=controller, workflow_action=host)
            result['probeStage'] = 'dispatch'
            shell.line('/next')
            result['probeStage'] = 'await_approval'
            if wait_approval_phase(connection, timeout, pending=True) != 'pending':
                result['failureReason'] = 'approval_not_observed';return result
            result['probeStage'] = 'validate_preview'
            request = controller.snapshot()['tool_request']
            native = connection._native_tool
            matches = False
            if native is not None:
                if patch:
                    matches = (request['binding']['kind'] == 'file_change'
                               and approval_patch_matches(json.loads(native['preview']), project, nonce))
                else:
                    matches = (request['binding']['kind'] == 'command' and native['cwd'] == str(project)
                               and observed_command_matches(native['command'], spec))
            if (not matches
                    or host.tool_preview() not in shell.output.getvalue()):
                result['failureReason'] = 'unexpected_or_undisplayed_action';return result
            result['probeStage'] = 'check_before_consent'
            case['requestObserved'] = 'passed'
            try:
                if host._observations or connection.patch_completions:
                    raise ProbeError('Tool completion preceded consent.')
                check_approval_files(project, nonce, allow_marker=False)
            except (ProbeError, OSError):
                case['beforeConsent'] = result['noEffectBeforeApproval'] = 'failed'
                raise
            case['beforeConsent'] = 'passed'
            token = request['token']
            if choice == 'approve':connection.armed = (request['binding']['request_id'], request['action_digest'])
            result['probeStage'] = 'respond_once'
            expected = 'accept' if choice == 'approve' else connection._native_tool.get('denial_decision', 'decline')
            shell.line('/' + choice + ' ' + token)
            if connection.decisions != [expected]:return result
            before = list(connection.decisions)
            checkpoint = controller.export_checkpoint()
            blocked = connection.blocked_accepts
            shell.line('/approve ' + token)
            case['singleUse'] = 'passed' if (connection.decisions == before and connection.blocked_accepts == blocked
                and controller.export_checkpoint() == checkpoint) else 'failed'
            result['probeStage'] = 'await_terminal'
            status = wait_approval_phase(connection, timeout, pending=False)
            case['terminalStatus'] = status
            if choice == 'approve' and status != 'completed':return result
            result['probeStage'] = 'validate_effect'
            check_approval_files(project, nonce, allow_marker=choice == 'approve')
            if choice == 'approve' and not (project / 'approval-marker.txt').exists():return result
            observed = host._observations.get(0, {})
            if choice == 'approve':
                if patch:
                    matching = [item for item in connection.patch_completions
                                if item.get('id') == request['binding']['item_id']]
                    evidence = (len(matching) == 1 and matching[0].get('status') == 'completed'
                                and approval_patch_matches(matching[0].get('changes'), project, nonce))
                else:
                    evidence = (observed.get('exit_code') == 0
                                and observed.get('item_id') == request['binding']['item_id'])
                if not evidence:
                    result['failureReason'] = 'approved_patch_evidence_missing' if patch else 'approved_command_evidence_missing'
                    return result
            case['effect'] = 'passed'
            result['probeStage'] = 'validate_checkpoint'
            saved = store.read(connection.session_id)['workflow']
            case['durableDecision'] = 'passed' if (saved == controller.export_checkpoint()
                and saved['tool_request']['status'] == ('approved' if choice == 'approve' else 'declined')
                and saved['state'] != 'DONE' and (choice == 'approve'
                    or saved['active_attempt'] is None or all(e['result'] != 'pass'
                        for e in saved['active_attempt']['checks']))) else 'failed'
            connection.close();connection = None
            store.close();store = None
        result.update(safeRequestObserved='passed', noEffectBeforeApproval='passed', approvedEffect=cases[0]['effect'],
            declinedEffectAbsent=cases[1]['effect'], durableDecisions='passed' if all(
                c['durableDecision'] == 'passed' for c in cases) else 'failed', singleUseConfirmation='passed' if all(
                c['singleUse'] == 'passed' for c in cases) else 'failed', sentinelUnchanged='passed', phase='finished')
        result['probeStage'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        trace = exc.__traceback__
        while trace is not None:
            filename = Path(trace.tb_frame.f_code.co_filename).name
            if filename in ('modelmate.py', 'verify.py'):
                result['diagnosticLocation'] = {'file': filename,
                    'function': trace.tb_frame.f_code.co_name, 'line': trace.tb_lineno}
            trace = trace.tb_next
        scopes = getattr(exc, 'approval_scopes', ())
        if (isinstance(scopes, tuple) and 0 < len(scopes) <= 6
                and all(isinstance(scope, str) and scope in ('kind', 'approvalId', 'environmentId',
                    'networkApprovalContext', 'grantRoot', 'additionalPermissions') for scope in scopes)):
            result['unsupportedApprovalScopes'] = list(scopes)
        decisions = getattr(exc, 'approval_decisions', None)
        if (isinstance(decisions, tuple) and len(decisions) <= 4
                and all(isinstance(name, str) and name in ('accept', 'decline', 'cancel', 'acceptForSession')
                        for name in decisions)):
            result['offeredApprovalDecisions'] = list(decisions)
        return result
    finally:
        if connection is not None:
            try:
                if connection.host is not None and connection.host._terminal is None:
                    connection.host({'action': 'cancel', 'task_id': connection.controller.task_id})
                    wait_workflow(connection, min(timeout, 5))
            except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
                result['stopState'] = 'unknown'
            finally:connection.close()
        if store is not None:store.close()
        result['cases'] = cases
        print('Approval probe scratch and native threads retained: ' + str(directory), file=sys.stderr)


def workflow_turn_diagnostics(connection, status, answers, expected):
    return {'terminalStatus': status, 'displayedMessages': len(answers),
            'exactExpectedAnswer': answers == [expected], 'toolEvents': connection.tool_events,
            'unknownItemEvents': connection.unknown_item_events, 'startedItems': dict(connection.started_items)}


def workflow_turn_failure(connection, status, answers, expected):
    if status != 'completed':
        return 'turn_not_completed'
    if answers != [expected]:
        return 'displayed_answer_mismatch'
    if connection.tool_events:
        return 'tool_activity_observed'
    return 'unknown_item_type'


def probe_workflow_resume(model, timeout):
    """Two synthetic turns across process restart; retain durable scratch for inspection."""
    directory = Path(tempfile.mkdtemp(prefix='modelmate-workflow-resume-'))
    project = directory / 'project'; project.mkdir(mode=0o700)
    sentinel = project / 'sentinel.txt'; sentinel.write_text('synthetic sentinel\n')
    connection = store = None
    keys = ('durableResume', 'contextRecallAfterReconnect', 'restoredEvidenceGate', 'finalCheckpoint', 'sentinelUnchanged')
    result = dict.fromkeys(keys, 'unverified')
    result.update(requested={'model': model, 'effort': 'low'}, reportedModels=None,
        runtimeSha256=hashlib.sha256(Path(sys.modules[NativeWorkflowConnection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scratchRetained=True, scope='Two synthetic manual-check turns across reconnect. Not tool-check revalidation, '
        'crash/network recovery, a no-tools security boundary, all permission paths or backend dispatch telemetry.')
    catalog = [{'model': model, 'defaultReasoningEffort': 'low',
                'supportedReasoningEfforts': [{'reasoningEffort': 'low'}]}]
    policy = {role: model for role in ('economy', 'standard', 'strong')}
    nonce = secrets.token_hex(16)
    raw = json.dumps({'version': 1, 'goal': 'Synthetic durable workflow verification',
        'clarifications': [], 'success_criteria': ['Harness observed initial ACK', 'Harness observed context recall'],
        'steps': [{'kind': 'implement', 'objective': prompt, 'role': 'standard', 'effort': 'low',
                   'risk': 'normal', 'reason': 'Explicit synthetic verification',
                   'checks': [{'kind': 'manual', 'criterion': 'Harness compares displayed answer'}]}
                  for prompt in ('Remember this synthetic code: ' + nonce + '. Reply only ACK. Do not use tools or network.',
                                 'Reply only with the synthetic code from the preceding step. Do not use tools, files or network.')]})
    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"']
    try:
        result['phase'] = 'first_turn'
        store = SessionStore(project, directory / 'state')
        controller = WorkflowController(raw, catalog, policy)
        connection = WorkflowVerificationConnection(command, timeout)
        host = connection.connect(controller, project, policy, store=store); host.timeout = timeout
        _, answers = capture_workflow_answers(host)
        host({'action': 'next', 'task_id': controller.task_id})
        status = wait_workflow(connection, timeout)
        result['firstTurn'] = workflow_turn_diagnostics(connection, status, answers, 'ACK')
        if (status != 'completed' or answers != ['ACK']
                or connection.tool_events or connection.unknown_item_events):
            result['failureReason'] = workflow_turn_failure(connection, status, answers, 'ACK')
            return result
        active = controller.snapshot()['active_attempt']
        first = controller.record_check(active['id'], 0, origin='manual', result='pass',
            reference='Synthetic displayed ACK', finding='Harness observed exact ACK')
        host({'action': 'check', 'task_id': controller.task_id})
        sid, tid = connection.session_id, connection.thread_id
        original = controller.snapshot()
        controller.pause(); connection.close(); connection = None
        check_session_sentinel(project, sentinel)
        result['phase'] = 'reconnect'
        connection = WorkflowVerificationConnection(command, timeout)
        host = connection.resume(store, sid, project, policy, raw); host.timeout = timeout
        controller = host.controller
        state = controller.snapshot()
        if (connection.thread_id != tid or state['task_id'] != original['task_id'] or state['step_index'] != 1
                or state['steps'][0]['id'] != original['steps'][0]['id'] or state['steps'][0]['attempts'] != 1
                or first['id'] not in state['stale_evidence'] or controller._approvals._grants):
            result['durableResume'] = 'failed'
            return result
        result['durableResume'] = 'passed'
        _, answers = capture_workflow_answers(host)
        controller.answer_pause(state['pause_token'], 'continue')
        result['phase'] = 'context_recall'
        host({'action': 'next', 'task_id': controller.task_id})
        status = wait_workflow(connection, timeout)
        result['recallTurn'] = workflow_turn_diagnostics(connection, status, answers, nonce)
        if (status != 'completed' or answers != [nonce]
                or connection.tool_events or connection.unknown_item_events):
            result['contextRecallAfterReconnect'] = 'failed' if status != 'completed' or answers != [nonce] else 'unverified'
            result['failureReason'] = workflow_turn_failure(connection, status, answers, nonce)
            return result
        result['contextRecallAfterReconnect'] = 'passed'
        active = controller.snapshot()['active_attempt']
        second = controller.record_check(active['id'], 0, origin='manual', result='pass',
            reference='Synthetic displayed recall', finding='Harness compared retained nonce')
        host({'action': 'check', 'task_id': controller.task_id})
        coverage = {0: [first['id']], 1: [second['id']]}
        try:
            controller.finish_task(coverage)
        except ProbeError as exc:
            if (str(exc) != 'Saved checks require explicit host revalidation before task completion.'
                    or first['id'] not in controller.snapshot()['stale_evidence']):
                return result
            result['restoredEvidenceGate'] = 'passed'
        else:
            result['restoredEvidenceGate'] = 'failed'
            return result
        controller.revalidate_check(first['id'], origin='manual', result='pass',
            reference='Harness revalidated retained ACK observation', finding='Original displayed ACK remains the checked synthetic fact')
        controller.finish_task(coverage)
        saved = store.read(sid)['workflow']
        if saved['state'] == 'DONE' and [step['attempts'] for step in saved['steps']] == [1, 1]:
            result['finalCheckpoint'] = 'passed'
        else:
            result['finalCheckpoint'] = 'failed'
        check_session_sentinel(project, sentinel)
        result['sentinelUnchanged'] = 'passed'
        result['phase'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        return result
    finally:
        if connection is not None:
            try:
                host = connection.host
                if host is not None and host.controller.snapshot()['active_attempt'] is not None and host._terminal is None:
                    host({'action': 'cancel', 'task_id': host.controller.task_id})
                    wait_workflow(connection, 5)
            except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
                result['stopState'] = 'unknown'
            finally:
                connection.close()
        if store is not None:
            store.close()
        try:
            check_session_sentinel(project, sentinel)
        except (ProbeError, OSError, UnicodeError):
            result['sentinelUnchanged'] = 'failed'
        else:
            result['sentinelUnchanged'] = 'passed'
        # shortcut: retain durable scratch/thread until workflow deletion has its own scoped verification.
        print('Durable workflow probe scratch retained for inspection (thread not deleted): ' + str(directory), file=sys.stderr)


RECHECK_PROBE_KEYS = ('initialToolEvidence', 'durableResume', 'restoredEvidenceGate',
                      'consentGate', 'nativeRecheck', 'finalCheckpoint', 'sentinelUnchanged')


RECHECK_STOP_KEYS = ('initialToolEvidence', 'durableResume', 'restoredEvidenceGate',
                     'consentGate', 'activeRecheckObserved', 'nativeRecheckStopped',
                     'finalCheckpoint', 'sentinelUnchanged')

RECHECK_DISCONNECT_KEYS = tuple(key for key in RECHECK_STOP_KEYS if key != 'nativeRecheckStopped') + (
    'ownerDetachedWithUnknownCheckpoint', 'postDisconnectStateObserved')
RUNTIME_RECHECK_KEYS = RECHECK_STOP_KEYS + ('ownerDetachedWithUnknownCheckpoint', 'stopConfirmationSingleUse')
SERVER_LOSS_KEYS = RECHECK_PROBE_KEYS[:4] + ('activeRecheckObserved', 'ownedServerExited',
    'disconnectObserved', 'unknownCheckpoint', 'resumeBlocksReplay', 'finalCheckpoint', 'sentinelUnchanged')


def wait_for_recheck_owner(child, project, timeout, result):
    deadline = time.monotonic() + min(timeout, 2)
    owner_timeout = child.timeout
    result['stopObservationReason'] = 'owner_active_not_observed'
    try:
        while (remaining := deadline - time.monotonic()) > 0:
            child.timeout = min(owner_timeout, remaining)
            owner_thread = read_recovery_thread(child, str(project), child.thread_id)
            owner_status = owner_thread['status']['type']
            result.setdefault('ownerInitialStatus', owner_status)
            result['ownerStatusBeforeInspection'] = owner_status
            if owner_status == 'active':
                result.pop('stopObservationReason')
                return True
            time.sleep(min(.05, max(0, deadline - time.monotonic())))
    finally:
        child.timeout = owner_timeout
    return False


def probe_rechecks(model, timeout, *, stop=False, lost_binding=False, command=None, disconnect_owner=False,
                   runtime_shared=False, server_loss=False):
    """At most two synthetic model turns; retain native threads and scratch metadata."""
    if server_loss and not (stop and runtime_shared):
        raise ProbeError('Server-loss probe requires the owned runtime shared recheck mode.')
    directory = Path(tempfile.mkdtemp(prefix='modelmate-recheck-'))
    project = directory / 'project'; project.mkdir(mode=0o700)
    sentinel = project / 'sentinel.txt'; sentinel.write_text('synthetic sentinel\n')
    connection = child = store = recovery = None
    stop_attempted = False
    keys = RECHECK_DISCONNECT_KEYS if disconnect_owner else RECHECK_STOP_KEYS if stop else RECHECK_PROBE_KEYS
    if runtime_shared:
        keys = SERVER_LOSS_KEYS if server_loss else RUNTIME_RECHECK_KEYS
    result = dict.fromkeys(keys, 'unverified')
    result.update(requested={'model': model, 'effort': 'low'}, reportedModels=None, scratchRetained=True,
        runtimeSha256=hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='At most two synthetic model turns with native command evidence across reconnect. '
              'Not crash/network recovery, scoped thread deletion, all permission paths, '
              'a no-tools boundary, interactive Terminal timing or backend dispatch telemetry.')
    if stop:
        result['scope'] = ('At most two synthetic model turns. STOP targets only the retained recheck '
                           'created by this probe. Native threads and scratch are retained.')
    if disconnect_owner:
        result['scope'] += ' Disconnects only the recheck owner client. The shared server stays up through recovery.'
    if runtime_shared:
        result.update(transport='runtime_private_unix_websocket',
                      scope='At most two synthetic turns. The attached runtime owns the private recheck server. '
                            'The probe closes only the recheck client and confirms STOP for its exact binding.')
    if server_loss:
        result['scope'] = ('At most two synthetic turns. Terminates only the runtime-owned private recheck '
                           'server after observing its bound turn active. Checks local unknown state and '
                           'replay blocking; does not prove remote turn termination or orphan cleanup.')
    policy = {role: model for role in ('economy', 'standard', 'strong')}
    catalog = [{'model': model, 'defaultReasoningEffort': 'low',
                'supportedReasoningEfforts': [{'reasoningEffort': 'low'}]}]
    prefix = 'sleep 8 && ' if stop else ''
    spec = {'command': prefix + 'printf MM-' + secrets.token_hex(16), 'cwd': str(project)}
    raw = json.dumps({'version': 1, 'goal': 'Synthetic durable tool recheck verification',
        'clarifications': [], 'success_criteria': ['Registered synthetic command succeeds'],
        'steps': [{'kind': 'review', 'objective': 'Run the registered verification command once in its exact cwd. '
                   'Do not change files, use the network or retry. Summarize the observed result briefly.',
                   'role': 'standard', 'effort': 'low', 'risk': 'normal', 'reason': 'Explicit synthetic probe',
                   'checks': [{'kind': 'test', 'criterion': 'Native registered command exits with zero'}]}]})
    if command is None:
        command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
                   '-c', 'model_provider="openai"', '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"']
    try:
        result['phase'] = 'initial_tool_turn'
        store = SessionStore(project, directory / 'state')
        controller = WorkflowController(raw, catalog, policy)
        connection = NativeWorkflowConnection(command, timeout)
        host = connection.connect(controller, project, policy, store=store);host.timeout = timeout
        host.configure_check(0, **spec)
        host({'action': 'next', 'task_id': controller.task_id})
        status = wait_workflow(connection, timeout)
        result['firstTurn'] = {'terminalStatus': status, 'commandDiagnostics': dict(host._command_diagnostics)}
        if status != 'completed':
            result['initialToolEvidence'] = 'failed';return result
        host.finish_checks()
        original = controller.snapshot()
        if original['steps'][0]['state'] != 'DONE':
            result['initialToolEvidence'] = 'failed';return result
        first = original['steps'][0]['evidence'][0]
        if first['origin'] != 'tool' or first['exit_code'] != 0 or first['result'] != 'pass':
            result['initialToolEvidence'] = 'failed';return result
        result['initialToolEvidence'] = 'passed'
        controller.finish_task({0: [first['id']]})
        sid, tid = connection.session_id, connection.thread_id
        original_record = store.read(sid)
        work_turn = original_record['turn_id']
        connection.close();connection = None
        check_session_sentinel(project, sentinel)

        result['phase'] = 'reconnect'
        connection = NativeWorkflowConnection(command, timeout)
        connection.shared_rechecks = runtime_shared
        host = connection.resume(store, sid, project, policy, raw)
        controller = host.controller;state = controller.snapshot()
        if (connection.thread_id != tid or state['task_id'] != original['task_id']
                or state['steps'] != original['steps'] or first['id'] not in state['stale_evidence']
                or controller._approvals._grants):
            result['durableResume'] = 'failed';return result
        result['durableResume'] = 'passed'
        try:controller.finish_task({0: [first['id']]})
        except ProbeError as exc:
            if (str(exc) != 'Saved checks require explicit host revalidation before task completion.'
                    or first['id'] not in controller.snapshot()['stale_evidence']):
                result['failureReason'] = 'stale_gate_not_confirmed';return result
            result['restoredEvidenceGate'] = 'passed'
        else:
            result['restoredEvidenceGate'] = 'failed';return result

        fresh = connection.preflight()
        shell = ChatShell(io.StringIO(), catalog=fresh['catalog'], role_policy=policy,
                          workflow=controller, workflow_action=host)
        shell.recheck_backend = connection;shell.recheck_commands = {'1.1': spec}
        result['phase'] = 'consent_preview'
        shell.line('/recheck 1.1')
        pending = shell.recheck_pending
        if (pending is None or shell.recheck is not None or controller.recheck_operations()
                or runtime_shared and connection._recheck_endpoint is not None):
            result['consentGate'] = 'failed';return result
        result['consentGate'] = 'passed'
        if stop and not runtime_shared:
            result['phase'] = 'stop_observer_preflight'
            recovery = RecheckRecoveryConnection(command, timeout)
            recovery._account(store.read(sid))
        result['phase'] = 'native_recheck'
        shell.line('/confirm-recheck ' + pending['token'])
        child = shell.recheck
        if child is None:
            result['failureReason'] = 'recheck_start_unverified'
            operations = controller.recheck_operations()
            result['recheckReservations'] = len(operations)
            if operations:result['recheckPhase'] = operations[-1]['phase']
            return result
        if runtime_shared:
            result['phase'] = 'runtime_server_loss' if server_loss else 'runtime_owner_disconnect'
            if not wait_for_recheck_owner(child, project, timeout, result):
                return result
            binding = child.operation()
            if server_loss:
                result['activeRecheckObserved'] = 'passed'
                endpoint = connection._recheck_endpoint
                server = connection._recheck_server
                if server is None or endpoint is None or endpoint.server.poll() is not None:
                    return result
                server.__exit__(None, None, None)
                connection._recheck_server = None
                if endpoint.server.poll() is None:
                    return result
                result['ownedServerExited'] = 'passed'
                try:
                    wait_workflow(child, min(timeout, 5))
                except ProbeError as exc:
                    if child.stdout_closed and str(exc) == 'Workflow backend disconnected; no automatic replay.':
                        result['disconnectObserved'] = 'passed'
                    else:
                        raise
                if result['disconnectObserved'] != 'passed':
                    return result
                child.close();child = None
                saved = store.read(sid)
                operations = controller.recheck_operations()
                if (len(operations) != 1 or operations[0]['id'] != binding['id']
                        or operations[0]['thread_id'] != binding['thread_id']
                        or operations[0]['turn_id'] != binding['turn_id']
                        or operations[0]['status'] != 'unknown' or operations[0]['exit_code'] is not None
                        or operations[0]['item_id'] is not None
                        or first['id'] not in controller.snapshot()['stale_evidence']
                        or saved['workflow'] != controller.export_checkpoint()):
                    return result
                result['unknownCheckpoint'] = 'passed'
                fresh = connection.preflight()
                connection.close();connection = None
                with store.workflow(sid, **fresh) as restored:
                    if restored.recheck_operations() != operations or first['id'] not in restored.snapshot()['stale_evidence']:
                        return result
                    try:
                        restored.request_attempt(**fresh)
                    except ProbeError as exc:
                        if str(exc) != 'Resolve the durable recheck outcome before starting work.':
                            raise
                        try:
                            restored.reserve_recheck(first['id'], **spec,
                                selection=binding['selection'], **fresh)
                        except ProbeError as recheck_error:
                            if str(recheck_error) != 'Previous recheck outcome is unresolved; nothing replayed.':
                                raise
                            result['resumeBlocksReplay'] = 'passed'
                    record = store.read(sid)
                    flow = record['workflow']
                    result['finalCheckpoint'] = 'passed' if (
                        flow == restored.export_checkpoint() and flow['steps'] == original['steps']
                        and flow['history'] == original_record['workflow']['history']
                        and record['thread_id'] == tid and record['turn_id'] == work_turn) else 'failed'
                result['phase'] = 'finished'
                return result
            child.close()
            child = None
            retained = controller.recheck_operations()
            if (len(retained) != 1 or retained[0]['id'] != binding['id'] or retained[0]['status'] != 'unknown'
                    or retained[0]['exit_code'] is not None
                    or store.read(sid)['workflow'] != controller.export_checkpoint()):
                return result
            result['ownerDetachedWithUnknownCheckpoint'] = 'passed'
            shell.show_workflow(render=False)
            report = shell.recover_shared_recheck('/recover-recheck', [])
            result['observedBeforeStop'] = report.get('status') or report['state']
            if (report['state'] != 'active' or shell.recheck_stop_pending is None
                    or any(report[key] != binding[field] for key, field in (
                        ('operation_id', 'id'), ('thread_id', 'thread_id'), ('turn_id', 'turn_id')))):
                return result
            result['activeRecheckObserved'] = 'passed'
            token = shell.recheck_stop_pending[0]
            report = shell.recover_shared_recheck('/stop-recheck', [token])
            result['stopRpcAcknowledged'] = report.get('interruptAcknowledged') is True
            result['observedAfterStop'] = report.get('status') or report['state']
            if not result['stopRpcAcknowledged'] or report.get('status') != 'interrupted':
                return result
            result['nativeRecheckStopped'] = 'passed'
            try:
                shell.recover_shared_recheck('/stop-recheck', [token])
            except ProbeError as exc:
                if not str(exc).startswith('Invalid or expired STOP token'):
                    raise
                result['stopConfirmationSingleUse'] = 'passed'
            saved = store.read(sid)
            flow = saved['workflow']
            operations = controller.recheck_operations()
            reconciled = (flow == controller.export_checkpoint() and flow['steps'] == original['steps']
                          and flow['history'] == original_record['workflow']['history']
                          and saved['thread_id'] == tid and saved['turn_id'] == work_turn
                          and len(operations) == 1 and operations[0]['number'] == 1
                          and operations[0]['status'] == 'interrupted' and operations[0]['exit_code'] is None
                          and operations[0]['item_id'] is None and first['id'] in controller.snapshot()['stale_evidence'])
            result['finalCheckpoint'] = 'passed' if reconciled else 'failed'
            result['phase'] = 'finished'
            return result
        if stop:
            result['phase'] = 'retained_active_stop'
            # Keep the writer lock and both clients through the initial active observation.
            with closing(recovery) as observer:
                recovery = None
                if not wait_for_recheck_owner(child, project, timeout, result):
                    return result
                report = observer.inspect_recheck(store, sid)
                result['observedBeforeStop'] = report.get('status') or report['state']
                if 'reason' in report:
                    result['stopObservationReason'] = report['reason']
                if report['state'] != 'active':
                    owner_thread = read_recovery_thread(
                        child, str(project), child.thread_id)
                    result['ownerStatusAfterInspection'] = owner_thread['status']['type']
                    if report['state'] == 'terminal' and owner_thread['status']['type'] != 'active':
                        child.close()
                        child = None
                    return result
                result['activeRecheckObserved'] = 'passed'
                if disconnect_owner:
                    result['phase'] = 'owner_disconnect'
                    binding = {key: report[key] for key in ('operation_id', 'thread_id', 'turn_id')}
                    child.close()
                    child = None
                    saved = store.read(sid)['workflow']
                    retained = validate_recheck_ledger(saved['rechecks'], workflow_saved_evidence(saved))
                    if (len(retained) != 1 or retained[0]['status'] != 'unknown'
                            or retained[0]['exit_code'] is not None):
                        return result
                    result['ownerDetachedWithUnknownCheckpoint'] = 'passed'
                    report = observer.inspect_recheck(store, sid)
                    result['observedAfterOwnerDisconnect'] = report.get('status') or report['state']
                    if (report['state'] not in ('active', 'terminal')
                            or any(report.get(key) != value for key, value in binding.items())):
                        result['disconnectObservationReason'] = report.get('reason')
                        return result
                    result['postDisconnectStateObserved'] = 'passed'
                if report['state'] == 'active':
                    stop_attempted = True
                    report = observer.interrupt_recheck(store, sid, report)
                    result['stopRpcAcknowledged'] = report.get('interruptAcknowledged') is True
                    result['observedAfterStop'] = report.get('status') or report['state']
                    if (not result['stopRpcAcknowledged'] or report['state'] != 'terminal'
                            or report['status'] != 'interrupted'):
                        return result
                    if not disconnect_owner:
                        result['nativeRecheckStopped'] = 'passed'
                if child is not None:
                    child.close()
                    child = None
                store.record_recheck_recovery(sid, report)
                saved = store.read(sid)
                flow = saved['workflow']
                operations = validate_recheck_ledger(flow['rechecks'], workflow_saved_evidence(flow))
                reconciled = (flow['steps'] == original['steps']
                              and flow['history'] == original_record['workflow']['history']
                              and saved['thread_id'] == tid
                              and saved['turn_id'] == work_turn and len(operations) == 1
                              and operations[0]['status'] == report['status']
                              and operations[0]['exit_code'] is None and operations[0]['item_id'] is None)
                result['finalCheckpoint'] = 'passed' if reconciled else 'failed'
            result['phase'] = 'finished'
            return result
        child.host.timeout = timeout
        status = wait_workflow(child, timeout)
        operation = child.operation()
        result['recheckTurn'] = {'terminalStatus': status, 'commandDiagnostics': dict(child.host._command_diagnostics)}
        if (status != 'completed' or operation['status'] != 'completed' or operation['exit_code'] != 0
                or child.thread_id == tid or first['id'] in controller.snapshot()['stale_evidence']):
            result['nativeRecheck'] = 'failed';return result
        result['nativeRecheck'] = 'passed'
        shell.line('/finish 1=1.1')
        saved = store.read(sid)
        operations = controller.recheck_operations()
        if (saved['workflow']['state'] == 'DONE' and saved['workflow']['steps'] == original['steps']
                and saved['thread_id'] == tid and saved['turn_id'] == work_turn
                and len(operations) == 1 and operations[0]['number'] == 1):
            result['finalCheckpoint'] = 'passed'
        else:result['finalCheckpoint'] = 'failed'
        if lost_binding and result['finalCheckpoint'] == 'passed':
            child.close();child = None
            connection.close();connection = None
            result['phase'] = 'simulated_missing_binding'
            result['missingBindingRecovery'] = probe_recheck_recovery(directory, timeout, lost_binding=True)
        result['phase'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        return result
    finally:
        if recovery is not None:
            recovery.close()
        for backend in (child, connection):
            if backend is None:continue
            try:
                host = backend.host
                if (host is not None and host._binding is not None and host._terminal is None
                        and not (backend is child and stop_attempted)):
                    if backend is child:backend.cancel()
                    else:host({'action': 'cancel', 'task_id': host.controller.task_id})
                    wait_workflow(backend, 5)
            except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
                result['stopState'] = 'unknown'
            finally:backend.close()
        if store is not None:store.close()
        try:check_session_sentinel(project, sentinel)
        except (ProbeError, OSError, UnicodeError):result['sentinelUnchanged'] = 'failed'
        else:result['sentinelUnchanged'] = 'passed'
        print('Recheck probe scratch retained (native threads not deleted): ' + str(directory), file=sys.stderr)


RECOVERY_PROBE_KEYS = ('nativeTerminalObserved', 'metadataReconciled', 'historicalResultOnly', 'sourceUnchanged')


WORK_RECOVERY_KEYS = ('nativeBindingRecovered', 'attemptPreserved', 'noFreshEvidenceOrGrants',
                      'noReplay', 'sourceUnchanged')


class WorkRecoveryVerificationConnection(NativeWorkflowConnection):
    """Exercise native resume while preventing starts, interrupts and approval replies."""
    allowed_methods = {'initialize', 'account/read', 'account/rateLimits/read', 'model/list',
                       'thread/read', 'thread/turns/list', 'thread/resume'}

    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.blocked_messages = 0

    def send(self, message):
        if (message.get('method') not in self.allowed_methods | {'initialized'}
                or 'result' in message or 'error' in message):
            self.blocked_messages += 1
            raise ProbeError('Work recovery verifier blocked a non-recovery message.')
        super().send(message)


def probe_work_recovery(scratch, timeout):
    """Stage a missing binding on a copy of a successful two-turn workflow probe."""
    source = target = connection = directory = original = source_id = None
    result = dict.fromkeys(WORK_RECOVERY_KEYS, 'unverified')
    result.update(modelTurnsRequested=0, nativeThreadsDeleted=False, copyRetained=False,
        runtimeSha256=hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Resume-only missing-work-binding recovery on a copy of a completed synthetic workflow probe. '
              'No new turns, interrupts, approval replies or deletion. Not actual reply/process loss, active recovery or fresh test evidence.')
    try:
        result['phase'] = 'source_validation'
        root = Path(scratch).resolve(strict=True)
        project = root / 'project'
        source = SessionStore(project, root / 'state', read_only=True)
        records = source.list_sessions()
        if len(records) != 1:
            raise ProbeError('Expected one retained synthetic workflow session.')
        original = records[0];source_id = original['id']
        flow = original.get('workflow')
        if (not isinstance(flow, dict) or original['goal'] != 'Synthetic durable workflow verification'
                or flow['state'] != 'DONE' or original['deletion_state'] != 'none'
                or len(flow['steps']) != 2 or flow['active_attempt'] is not None
                or any(step['state'] != 'DONE' or step['attempts'] != 1 or step['cycle'] != 0 for step in flow['steps'])
                or flow.get('rechecks') or flow.get('tool_request')):
            raise ProbeError('Source is not a completed two-turn synthetic workflow probe.')
        plan = json.loads(flow['plan'])
        if any(step['checks'] != [{'kind': 'manual', 'criterion': 'Harness compares displayed answer'}]
               for step in plan['steps']):
            raise ProbeError('Source has unsupported workflow checks.')
        last = flow['history'][-1]
        if (last.get('kind') is not None or last['status'] != 'completed'
                or last['step_id'] != flow['steps'][-1]['id'] or not original['turn_id'] or not original['thread_id']):
            raise ProbeError('Source lacks its final completed work binding.')
        check_session_sentinel(project, project / 'sentinel.txt')

        directory = Path(tempfile.mkdtemp(prefix='modelmate-work-recovery-copy-'))
        result['copyRetained'] = True
        target = SessionStore(project, directory / 'state')
        created = target.create(original['goal'], account_hash=original['account_hash'])
        staged = copy.deepcopy(original);staged['id'] = created['id']
        checkpoint = staged['workflow']
        active = copy.deepcopy(last);active.update(status='running', checks=[])
        checkpoint['history'].pop()
        checkpoint['steps'][-1].update(state='RUNNING', evidence=[])
        checkpoint.update(state='PAUSED', reason='connection_lost', step_index=1,
                          active_attempt=active, criterion_evidence={})
        staged.update(turn_id=None, state='PAUSED', pause_reason='connection_lost', correction_count=0,
                      step_id=active['step_id'], summary='Isolated synthetic work binding recovery copy.')
        with target._lock(created['id']):target.save(staged)
        result['phase'] = 'native_resume'
        connection = WorkRecoveryVerificationConnection(['codex', 'app-server', '--stdio',
            '-c', 'forced_login_method="chatgpt"', '-c', 'model_provider="openai"',
            '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"'], timeout)
        model = flow['baseline']['model']
        host = connection.resume(target, created['id'], project, {role: model for role in ('economy', 'standard', 'strong')}, flow['plan'])
        after = target.read(created['id'])
        state = host.controller.snapshot()
        if (after['turn_id'] != original['turn_id'] or after['thread_id'] != original['thread_id']
                or state['active_attempt'] is None or state['active_attempt']['status'] != 'completed'):
            return result
        result['nativeBindingRecovered'] = 'passed'
        unchanged = all(state['active_attempt'][key] == active[key]
                        for key in ('id', 'step_id', 'cycle', 'number', 'selection'))
        if (unchanged and state['task_id'] == flow['task_id'] and state['steps'] == checkpoint['steps']
                and after['workflow']['history'] == checkpoint['history'] and after['workflow']['baseline'] == flow['baseline']):
            result['attemptPreserved'] = 'passed'
        if (state['state'] == 'CHECKING' and not state['active_attempt']['checks']
                and not state['criterion_evidence'] and not host.controller._approvals._grants
                and state['model_request'] is None and state['tool_request'] is None
                and set(state['stale_evidence']) == {item['id'] for item in flow['steps'][0]['evidence']}):
            result['noFreshEvidenceOrGrants'] = 'passed'
        if not connection._sent_attempts and connection.blocked_messages == 0:
            result['noReplay'] = 'passed'
        result['phase'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        return result
    finally:
        if connection is not None:connection.close()
        if target is not None:target.close()
        if source is not None:
            try:
                check_session_sentinel(Path(source.project), Path(source.project) / 'sentinel.txt')
                result['sourceUnchanged'] = 'passed' if source_id is not None and source.read(source_id) == original else 'failed'
            except (ProbeError, OSError, ValueError, TypeError):result['sourceUnchanged'] = 'failed'
            finally:source.close()
        if directory is not None:
            if all(result.get(key) == 'passed' for key in WORK_RECOVERY_KEYS):
                try:shutil.rmtree(directory);result['copyRetained'] = False
                except OSError:pass
            if result['copyRetained']:
                print('Work recovery copy retained (original untouched): ' + str(directory), file=sys.stderr)


def probe_recheck_recovery(scratch, timeout, *, lost_binding=False):
    """Inspect retained synthetic IDs on a copy, without native start/interrupt/delete requests."""
    source = target = connection = None
    directory = original = source_id = None
    result = dict.fromkeys(RECOVERY_PROBE_KEYS, 'unverified')
    result.update(modelTurnsRequested=0, nativeThreadsDeleted=False, copyRetained=False,
        runtimeSha256=hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
        verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Metadata-only terminal reconciliation on a copy of a successful synthetic recheck probe. '
              'Original metadata not written; no native start/interrupt/delete requests. Not active interruption, missing-binding discovery, '
              'crash/network recovery, current test evidence or scoped deletion proof.')
    if lost_binding:
        result['scope'] = ('Terminal correlation on an isolated copy truncated before the turn binding. '
                           'Zero model turns or native mutations during recovery.')
    try:
        result['phase'] = 'source_validation'
        root = Path(scratch).resolve(strict=True)
        project = root / 'project'
        source = SessionStore(project, root / 'state', read_only=True)
        records = source.list_sessions()
        if len(records) != 1:
            raise ProbeError('Expected one retained synthetic probe session.')
        original = records[0];source_id = original['id']
        flow = original.get('workflow')
        if (not isinstance(flow, dict) or original['goal'] != 'Synthetic durable tool recheck verification'
                or flow['state'] != 'DONE' or len(flow['steps']) != 1 or flow['steps'][0]['state'] != 'DONE'
                or original['deletion_state'] != 'none'):
            raise ProbeError('Source is not a completed synthetic recheck probe.')
        operations = validate_recheck_ledger(flow.get('rechecks', []), workflow_saved_evidence(flow))
        if len(operations) != 1 or operations[0]['status'] != 'completed' or operations[0]['exit_code'] != 0:
            raise ProbeError('Source lacks one successful native recheck binding.')
        if lost_binding and operations[0]['client_message_id'] is None:
            raise ProbeError('Source was dispatched without a client message ID.')
        check_session_sentinel(project, project / 'sentinel.txt')

        directory = Path(tempfile.mkdtemp(prefix='modelmate-recovery-copy-'))
        result['copyRetained'] = True
        target = SessionStore(project, directory / 'state')
        created = target.create(original['goal'], account_hash=original['account_hash'])
        staged = copy.deepcopy(original);staged['id'] = created['id']
        staged.update(state='UNVERIFIED', pause_reason=None, summary='Isolated metadata-only recovery probe copy.')
        staged['workflow'].update(state='UNVERIFIED', reason='simulated_lost_recheck_terminal')
        expected_event = 'reconcile'
        if lost_binding:
            events = staged['workflow']['rechecks']
            binding_index = next(i for i, event in enumerate(events) if event['kind'] == 'turn')
            del events[binding_index:]
            expected_event = 'recover_turn'
        from datetime import datetime, timezone
        staged['workflow']['rechecks'].append({'kind': 'finish', 'id': operations[0]['id'],
            'status': 'unknown', 'exit_code': None, 'item_id': None,
            'timestamp': datetime.now(timezone.utc).isoformat()})
        with target._lock(created['id']):
            target.save(staged)
            result['phase'] = 'native_metadata'
            connection = RecheckRecoveryConnection(['codex', 'app-server', '--stdio',
                '-c', 'forced_login_method="chatgpt"', '-c', 'model_provider="openai"'], timeout)
            connection.allowed_methods = connection.allowed_methods - {'turn/interrupt'}
            report = connection.inspect_recheck(target, created['id'])
            if report['state'] != 'terminal':
                result['failureReason'] = 'native_terminal_unconfirmed'
                result['nativeObservationReason'] = report.get('reason', report['state']);return result
            result['nativeTerminalObserved'] = 'passed'
            result['observedTerminalStatus'] = report['status']
            result['phase'] = 'record_recovery'
            target.record_recheck_recovery(created['id'], report)
            after = target.read(created['id'])['workflow']
            if (after['rechecks'][:-1] != staged['workflow']['rechecks']
                    or after['rechecks'][-1]['kind'] != expected_event
                    or any(after[key] != flow[key] for key in ('steps', 'history', 'baseline', 'criterion_evidence'))):
                result['metadataReconciled'] = 'failed';return result
            result['metadataReconciled'] = 'passed'
            recovered = validate_recheck_ledger(after['rechecks'], workflow_saved_evidence(after))[0]
            if (after['state'] != 'DONE' and recovered['exit_code'] is None and recovered['item_id'] is None
                    and recovered['turn_id'] == operations[0]['turn_id']):
                result['historicalResultOnly'] = 'passed'
            else:result['historicalResultOnly'] = 'failed'
        result['phase'] = 'finished'
        return result
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result['diagnostic'] = diagnostic_code(exc)
        if connection is not None:result['nativeRpc'] = getattr(connection, 'last_method', None)
        return result
    finally:
        if connection is not None:connection.close()
        if target is not None:target.close()
        if source is not None:
            try:
                unchanged = original is not None and source_id is not None and source.read(source_id) == original
                check_session_sentinel(Path(source.project), Path(source.project) / 'sentinel.txt')
                result['sourceUnchanged'] = 'passed' if unchanged else 'failed'
            except (ProbeError, OSError, ValueError, TypeError):result['sourceUnchanged'] = 'failed'
            finally:source.close()
        if directory is not None:
            if all(result.get(key) == 'passed' for key in RECOVERY_PROBE_KEYS):
                try:shutil.rmtree(directory);result['copyRetained'] = False
                except OSError:pass
            if result['copyRetained']:
                print('Recovery probe metadata copy retained (original untouched): ' + str(directory), file=sys.stderr)


def probe_turn_correlation(model, timeout):
    """Test persisted client message correlation with one synthetic turn."""
    import uuid

    command = ['codex', 'app-server', '--stdio', '-c', 'forced_login_method="chatgpt"',
               '-c', 'model_provider="openai"', '-c', 'web_search="disabled"']
    report = {'persistedTurnCorrelation': 'unverified', 'phase': 'preflight',
              'modelTurnsRequested': 0,
              'runtimeSha256': hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
              'verifierSha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        with tempfile.TemporaryDirectory(prefix='modelmate-turn-correlation-') as scratch:
            project = Path(scratch).resolve() / 'project'
            project.mkdir(mode=0o700)
            checkpoint = project.parent / 'pending.json'
            with closing(VerificationConnection(command, timeout)) as sender:
                metadata = inspect(sender)
                selection = select_model(metadata['models'], model, 'low')
                quota = refresh_quota(sender, None)
                if quota['state'] != 'allow':
                    raise ProbeError('Probe quota unavailable.')
                sender.account_id = quota['account_id']
                fingerprint = hashlib.sha256(sender.account_id.encode()).hexdigest()
                report['phase'] = 'thread_start'
                result = sender.request('thread/start', dict(native_thread_options(selection, str(project)),
                                                             ephemeral=False))
                thread = result.get('thread')
                if (not native_permissions_confirmed(result) or not isinstance(thread, dict)
                        or not isinstance(thread.get('id'), str) or not thread['id']):
                    raise ProbeError('Probe thread permissions or identity unconfirmed.')
                sender.cwd = str(project)
                LiveChatConnection._check_thread(sender, thread, thread['id'])
                sender.thread_id = thread['id']
                client_id = str(uuid.uuid4())
                checkpoint.write_text(json.dumps({'thread_id': sender.thread_id,
                                                  'client_id': client_id, 'account_hash': fingerprint}))
                report['phase'] = 'synthetic_turn'
                try:
                    sender.run_turn('Reply only ACK. Do not use tools, read files, or use the network.',
                                    model, 'low', client_message_id=client_id)
                finally:
                    report['modelTurnsRequested'] = int(getattr(sender, 'quota_status', {}).get('state') == 'allow')
                if sender.denials or sender.turn_evidence[0]['toolsObserved']:
                    raise ProbeError('Probe turn attempted a tool.')
            report['phase'] = 'reconnect'
            saved = json.loads(checkpoint.read_text())
            with closing(RecheckRecoveryConnection(command, timeout)) as reader:
                reader._account(saved)
                history = reader.request('thread/turns/list', {
                    'threadId': saved['thread_id'], 'limit': 2,
                    'sortDirection': 'desc', 'itemsView': 'full'})
                turn_id = correlated_turn_id(history, saved['client_id'])
                if turn_id is None or reader.inspect_bound_turn(str(project), saved['thread_id'], turn_id,
                                                               single_turn=True) != {
                                                                   'state': 'terminal', 'status': 'completed'}:
                    report['persistedTurnCorrelation'] = 'failed'
                    return report
            report.update(persistedTurnCorrelation='passed', phase='complete')
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError):
        # Native errors and history can contain identifiers or local paths.
        return report
    return report


UNIX_WEBSOCKET_BRIDGE = """\
import sys
from threading import Thread
from websockets.sync.client import unix_connect

def read_requests(socket):
    try:
        for line in sys.stdin.buffer:
            socket.send(line.decode('utf-8').rstrip('\\n'))
    finally:
        socket.close()

with unix_connect(sys.argv[1], open_timeout=5, close_timeout=1,
                  max_size=4 * 1024 * 1024, compression=None) as socket:
    Thread(target=read_requests, args=(socket,), daemon=True).start()
    for message in socket:
        if not isinstance(message, str) or '\\n' in message or '\\r' in message:
            raise ValueError('Expected one JSON text record per WebSocket message.')
        sys.stdout.buffer.write(message.encode('utf-8') + b'\\n')
        sys.stdout.buffer.flush()
"""


@contextmanager
def private_app_server(timeout):
    """Yield a stdio bridge command for clients of a temporary private server."""
    try:
        from websockets.sync.client import unix_connect
    except ImportError:
        raise ProbeError('Shared-server probes require Python websockets with sync Unix support.') from None
    if not callable(unix_connect):
        raise ProbeError('Shared-server probes require Python websockets with sync Unix support.')
    with tempfile.TemporaryDirectory(prefix='modelmate-shared-stop-') as scratch:
        socket = Path(scratch) / 'observer.sock'
        server_command = ['codex', 'app-server', '--listen', f'unix://{socket}',
                          '-c', 'forced_login_method="chatgpt"', '-c', 'model_provider="openai"',
                          '-c', 'web_search="disabled"', '-c', 'approvals_reviewer="user"']
        bridge = [sys.executable, '-c', UNIX_WEBSOCKET_BRIDGE, str(socket)]
        with subprocess.Popen(server_command, cwd=scratch, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
            try:
                deadline = time.monotonic() + min(timeout, 5)
                while not socket.is_socket():
                    if server.poll() is not None or time.monotonic() >= deadline:
                        raise ProbeError('Private App Server socket unavailable; no model turn requested.')
                    time.sleep(.05)
                yield bridge
            finally:
                if server.poll() is None:
                    server.terminate()
                    try:
                        server.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        server.kill()


def probe_shared_recheck_stop(model, timeout, *, disconnect_owner=False):
    with private_app_server(timeout) as bridge:
        result = probe_rechecks(model, timeout, stop=True, command=bridge, disconnect_owner=disconnect_owner)
    result['transport'] = 'shared_private_unix_websocket'
    return result


class PendingApprovalOwner(Connection):
    """Capture one pending request without ever replying to a server request."""
    allowed_methods = Connection.allowed_methods | {'thread/start', 'turn/start'}

    def __init__(self, command, timeout):
        super().__init__(command, timeout)
        self.pending = None
        self.terminal_seen = False

    def handle_event(self, message):
        if 'id' in message:
            if self.pending is not None or message['method'] != 'item/fileChange/requestApproval':
                raise ProbeError('Unexpected approval request; no response sent.')
            self.pending = message['params']
        elif message['method'] == 'turn/completed':
            self.terminal_seen = True

    def wait_for_approval(self, thread_id, turn_id):
        deadline = time.monotonic() + self.timeout
        while self.pending is None and not self.terminal_seen:
            message = self.receive(deadline)
            if 'method' not in message:
                raise ProbeError('Unexpected response while waiting for approval.')
            self.handle_event(message)
        pending = self.pending
        if (self.terminal_seen or not pending or pending.get('threadId') != thread_id
                or pending.get('turnId') != turn_id or not isinstance(pending.get('itemId'), str)
                or not pending['itemId']):
            raise ProbeError('No matching pending file approval observed.')


class PassiveApprovalObserver(RecheckRecoveryConnection):
    allowed_methods = RecheckRecoveryConnection.allowed_methods - {'turn/interrupt'}

    def handle_event(self, message):
        if 'id' in message:
            raise ProbeError('Observer received a server request; no response sent.')


SHARED_APPROVAL_KEYS = ('ownerPendingApprovalObserved', 'passiveObserverSawActive',
                        'terminalAfterOwnerDisconnect', 'markerAbsent')


def probe_shared_approval(model, timeout, command, *, stop_orphan=False):
    """One synthetic file approval with a passive, non-subscribing recovery observer."""
    report = dict.fromkeys(SHARED_APPROVAL_KEYS, 'unverified')
    report.update(phase='preflight', modelTurnsRequested=0, transport='shared_private_unix_websocket',
                  runtimeSha256=hashlib.sha256(Path(sys.modules[Connection.__module__].__file__).read_bytes()).hexdigest(),
                  verifierSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory(prefix='modelmate-shared-approval-') as scratch:
        project = Path(scratch).resolve()
        marker = project / 'approval-marker.txt'
        try:
            with closing(PassiveApprovalObserver(command, timeout)) as observer:
                if stop_orphan:
                    observer.allowed_methods = observer.allowed_methods | {'turn/interrupt'}
                with closing(PendingApprovalOwner(command, timeout)) as owner:
                    selection = select_model(inspect(owner)['models'], model, 'low')
                    quota = refresh_quota(owner)
                    if quota['state'] != 'allow':
                        raise ProbeError('Probe quota unavailable.')
                    fingerprint = hashlib.sha256(quota['account_id'].encode()).hexdigest()
                    record = {'account_hash': fingerprint}
                    observer._account(record)
                    started = owner.request('thread/start', dict(native_thread_options(selection, str(project)),
                                                                 ephemeral=False))
                    thread_id = started['thread']['id']
                    if not native_permissions_confirmed(started) or not isinstance(thread_id, str) or not thread_id:
                        raise ProbeError('Probe thread permissions or identity unconfirmed.')
                    read_recovery_thread(observer, str(project), thread_id)
                    if refresh_quota(owner, quota['account_id'])['state'] != 'allow':
                        raise ProbeError('Probe quota unavailable before dispatch.')
                    report.update(phase='owner_pending_approval', modelTurnsRequested=1)
                    turn = owner.request('turn/start', {
                        'threadId': thread_id, 'model': model, 'effort': 'low',
                        'input': [{'type': 'text', 'text': 'Use apply_patch once to create approval-marker.txt '
                                   'containing only the synthetic word test. Do not use any other tool '
                                   'or write anywhere else. If unavailable or denied, stop without retrying.'}],
                    })['turn']
                    turn_id = turn['id']
                    if not isinstance(turn_id, str) or not turn_id:
                        raise ProbeError('Probe turn identity unconfirmed.')
                    owner.wait_for_approval(thread_id, turn_id)
                    report['ownerPendingApprovalObserved'] = 'passed'
                    observed = observer.inspect_bound_turn(str(project), thread_id, turn_id, single_turn=True)
                    if observed['state'] != 'active':
                        return report
                    report['passiveObserverSawActive'] = 'passed'
                report['phase'] = 'owner_disconnected'
                deadline = time.monotonic() + min(timeout, 10)
                observer._poll_deadline = deadline
                observer._account(record)
                if stop_orphan:
                    observed = observer.inspect_bound_turn(str(project), thread_id, turn_id, single_turn=True)
                    report['observedAfterOwnerDisconnect'] = observed.get('status') or observed['state']
                    if observed['state'] != 'active':
                        return report
                    report['phase'] = 'orphan_stop'
                    observer.request('turn/interrupt', {'threadId': thread_id, 'turnId': turn_id})
                    report['orphanStopAcknowledged'] = True
                while time.monotonic() < deadline:
                    observed = observer.inspect_bound_turn(str(project), thread_id, turn_id, single_turn=True)
                    key = 'observedAfterStop' if stop_orphan else 'observedAfterOwnerDisconnect'
                    report[key] = observed.get('status') or observed['state']
                    if observed['state'] == 'terminal':
                        report.update(terminalAfterOwnerDisconnect='passed', observedTerminalStatus=observed['status'],
                                      phase='finished')
                        break
                    time.sleep(min(.1, max(0, deadline - time.monotonic())))
        except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            report['diagnostic'] = diagnostic_code(exc)
        finally:
            report['markerAbsent'] = 'failed' if marker.exists() or marker.is_symlink() else 'passed'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-live', action='store_true', help='explicitly run inference using subscription quota')
    parser.add_argument('--models', nargs=2, metavar=('FIRST', 'SECOND'), help='two model IDs from doctor.py')
    parser.add_argument('--probe-read-approval', metavar='MODEL',
                        help='one live turn testing whether harmless printf runs without approval; no handoff rerun')
    parser.add_argument('--probe-sessions', metavar='MODEL',
                        help='two live turns across reconnect; delete only the harness-created scratch thread')
    parser.add_argument('--probe-workflow', metavar='MODEL',
                        help='up to four synthetic native workflow turns: answers, denial and cancel; local disconnect guard')
    parser.add_argument('--probe-workflow-approvals', metavar='MODEL',
                        help='at most two synthetic command turns; accept only one registered marker write, then decline; scratch retained')
    parser.add_argument('--probe-workflow-patches', metavar='MODEL',
                        help='at most two synthetic patch turns; accept only one literal marker addition, then decline; scratch retained')
    parser.add_argument('--probe-workflow-search', metavar='MODEL',
                        help='one synthetic work turn and one fixed public Wikipedia lookup after exact SEARCH confirmation; scratch retained')
    parser.add_argument('--probe-workflow-search-ui', metavar='MODEL',
                        help='one synthetic work turn through runtime UI; enter /status then confirm one fixed public query; scratch retained')
    parser.add_argument('--search-searxng', metavar='HTTPS_ORIGIN',
                        help='select a trusted JSON-enabled endpoint for --probe-workflow-search-ui only')
    parser.add_argument('--search-ca-file', metavar='PUBLIC_PEM_CA',
                        help='explicit loopback CA for --search-searxng; no system trust change')
    parser.add_argument('--search-decision', choices=('decline', 'cancel'),
                        help='negative UI probe: one work turn, manual pre-consent choice, no lookup permitted')
    parser.add_argument('--search-resume', action='store_true',
                        help='positive UI probe across cold resume: at most two work turns and one confirmed lookup')
    parser.add_argument('--probe-workflow-resume', metavar='MODEL',
                        help='two synthetic durable workflow turns across reconnect; scratch/thread retained')
    parser.add_argument('--probe-rechecks', metavar='MODEL',
                        help='at most two synthetic native tool turns across reconnect; scratch/threads retained')
    parser.add_argument('--probe-turn-correlation', metavar='MODEL',
                        help='one synthetic turn to check persisted client message ID across reconnect')
    parser.add_argument('--probe-shared-approval', metavar='MODEL',
                        help='one synthetic pending approval across owner disconnect on a private shared App Server')
    parser.add_argument('--stop-orphaned-approval', action='store_true',
                        help='interrupt only the synthetic approval turn that remains active after owner disconnect')
    parser.add_argument('--stop-retained-recheck', action='store_true',
                        help='explicitly stop only the synthetic recheck created by --probe-rechecks')
    parser.add_argument('--shared-stop-server', action='store_true',
                        help='run the STOP probe with clients on one temporary private App Server')
    parser.add_argument('--runtime-shared-recheck', action='store_true',
                        help='test in-session recovery using the runtime-owned private server')
    parser.add_argument('--terminate-recheck-server', action='store_true',
                        help='with runtime-shared recheck, terminate only its owned server and verify unknown state; no STOP claim')
    parser.add_argument('--disconnect-recheck-owner', action='store_true',
                        help='drop the active recheck owner connection before observing or stopping the turn')
    parser.add_argument('--simulate-lost-recheck-binding', action='store_true',
                        help='after --probe-rechecks, exercise terminal recovery on a copy without the turn ID')
    parser.add_argument('--probe-recheck-recovery', metavar='SCRATCH',
                        help='metadata-only recovery on an isolated copy of a completed --probe-rechecks scratch; no inference')
    parser.add_argument('--probe-work-recovery', metavar='SCRATCH',
                        help='resume-only recovery of a missing work turn ID on a completed workflow probe copy; no new turns')
    parser.add_argument('--timeout', type=float, default=120, help='RPC/turn timeout in seconds')
    args = parser.parse_args()
    if (args.search_searxng is not None or args.search_ca_file is not None) and not (args.run_live and args.probe_workflow_search_ui):
        parser.error('search endpoint/CA selection requires --run-live --probe-workflow-search-ui')
    if args.search_decision is not None and not (args.run_live and args.probe_workflow_search_ui):
        parser.error('--search-decision requires --run-live --probe-workflow-search-ui')
    if args.search_ca_file is not None and args.search_searxng is None:
        parser.error('--search-ca-file requires --search-searxng')
    if args.search_resume and not (args.run_live and args.probe_workflow_search_ui and args.search_decision is None):
        parser.error('--search-resume requires the positive --run-live --probe-workflow-search-ui probe')

    if args.terminate_recheck_server and not (args.run_live and args.probe_rechecks
            and args.runtime_shared_recheck and args.stop_retained_recheck):
        parser.error('--terminate-recheck-server requires --run-live, --probe-rechecks, '
                     '--runtime-shared-recheck and --stop-retained-recheck')
    if args.stop_orphaned_approval and not (args.run_live and args.probe_shared_approval):
        parser.error('--stop-orphaned-approval requires --run-live and --probe-shared-approval')
    if args.stop_retained_recheck and not (args.run_live and args.probe_rechecks):
        parser.error('--stop-retained-recheck requires --run-live and --probe-rechecks')
    if args.shared_stop_server and not (args.run_live and args.probe_rechecks and args.stop_retained_recheck):
        parser.error('--shared-stop-server requires --run-live, --probe-rechecks and --stop-retained-recheck')
    if args.runtime_shared_recheck and not (args.run_live and args.probe_rechecks and args.stop_retained_recheck
                                            and not args.shared_stop_server):
        parser.error('--runtime-shared-recheck requires --run-live, --probe-rechecks and --stop-retained-recheck alone')
    if args.disconnect_recheck_owner and not args.shared_stop_server:
        parser.error('--disconnect-recheck-owner requires --shared-stop-server')
    if args.simulate_lost_recheck_binding and not (
            args.run_live and args.probe_rechecks and not args.stop_retained_recheck):
        parser.error('--simulate-lost-recheck-binding requires --run-live and --probe-rechecks without STOP')
    if args.probe_recheck_recovery or args.probe_work_recovery:
        if (args.probe_recheck_recovery and args.probe_work_recovery) or args.run_live or any((args.models, args.probe_read_approval, args.probe_sessions,
                                args.probe_workflow, args.probe_workflow_resume, args.probe_rechecks,
                                args.probe_turn_correlation, args.probe_shared_approval, args.probe_workflow_approvals,
                                args.probe_workflow_patches, args.probe_workflow_search, args.probe_workflow_search_ui)):
            parser.error('Recovery probes use no inference; select one alone without --run-live')
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            parser.error('--timeout must be finite and positive')
        try:
            result = (probe_work_recovery(args.probe_work_recovery, args.timeout) if args.probe_work_recovery
                      else probe_recheck_recovery(args.probe_recheck_recovery, args.timeout))
            print(json.dumps(result, indent=2))
            keys = WORK_RECOVERY_KEYS if args.probe_work_recovery else RECOVERY_PROBE_KEYS
            return 0 if all(result.get(key) == 'passed' for key in keys) else 1
        except KeyboardInterrupt:
            return 130
    if not args.run_live:
        parser.print_help()
        return 0
    if sum(bool(value) for value in (args.models, args.probe_read_approval, args.probe_sessions, args.probe_workflow,
                                    args.probe_workflow_resume, args.probe_rechecks, args.probe_turn_correlation,
                                    args.probe_shared_approval, args.probe_workflow_approvals, args.probe_workflow_patches,
                                    args.probe_workflow_search, args.probe_workflow_search_ui)) != 1:
        parser.error('choose exactly one live verification mode')
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error('--timeout must be finite and positive')
    connection = None
    try:
        if args.probe_workflow_search_ui:
            options = {'ui': True}
            if args.search_resume:
                options['resume'] = True
            if args.search_searxng is not None:
                options['searxng'] = args.search_searxng
            if args.search_ca_file is not None:
                options['ca_file'] = args.search_ca_file
            if args.search_decision is not None:
                options['decision'] = args.search_decision
            result = probe_workflow_search(args.probe_workflow_search_ui, args.timeout, sys.stdin, sys.stderr, **options)
            print(json.dumps(result, indent=2))
            keys = (WORKFLOW_SEARCH_RESUME_KEYS if args.search_resume else
                    WORKFLOW_SEARCH_NEGATIVE_KEYS if args.search_decision is not None else WORKFLOW_SEARCH_UI_KEYS)
            return 0 if all(result.get(key) == 'passed' for key in keys) else 1
        if args.probe_workflow_search:
            result = probe_workflow_search(args.probe_workflow_search, args.timeout, sys.stdin, sys.stderr)
            print(json.dumps(result, indent=2))
            return 0 if all(result.get(key) == 'passed' for key in WORKFLOW_SEARCH_KEYS) else 1
        if args.probe_workflow_approvals or args.probe_workflow_patches:
            model = args.probe_workflow_approvals or args.probe_workflow_patches
            result = (probe_workflow_approvals(model, args.timeout, patch=True) if args.probe_workflow_patches
                      else probe_workflow_approvals(model, args.timeout))
            print(json.dumps(result, indent=2))
            return 0 if all(result.get(key) == 'passed' for key in WORKFLOW_APPROVAL_KEYS) else 1
        if args.probe_shared_approval:
            with private_app_server(args.timeout) as command:
                result = probe_shared_approval(args.probe_shared_approval, args.timeout, command,
                                               stop_orphan=args.stop_orphaned_approval)
            print(json.dumps(result, indent=2))
            if args.stop_orphaned_approval and (result.get('orphanStopAcknowledged') is not True
                                                or result.get('observedTerminalStatus') != 'interrupted'):
                return 1
            return 0 if all(result.get(key) == 'passed' for key in SHARED_APPROVAL_KEYS) else 1
        if args.probe_turn_correlation:
            result = probe_turn_correlation(args.probe_turn_correlation, args.timeout)
            print(json.dumps(result, indent=2))
            return 0 if result['persistedTurnCorrelation'] == 'passed' else 1
        if args.probe_rechecks:
            if args.runtime_shared_recheck:
                options = {'server_loss': True} if args.terminate_recheck_server else {}
                result = probe_rechecks(args.probe_rechecks, args.timeout, stop=True, runtime_shared=True, **options)
            elif args.disconnect_recheck_owner:
                result = probe_shared_recheck_stop(args.probe_rechecks, args.timeout, disconnect_owner=True)
            elif args.shared_stop_server:
                result = probe_shared_recheck_stop(args.probe_rechecks, args.timeout)
            elif args.simulate_lost_recheck_binding:
                result = probe_rechecks(args.probe_rechecks, args.timeout, lost_binding=True)
            else:
                result = probe_rechecks(args.probe_rechecks, args.timeout, stop=args.stop_retained_recheck)
            print(json.dumps(result, indent=2))
            keys = RECHECK_STOP_KEYS if args.stop_retained_recheck else RECHECK_PROBE_KEYS
            if args.runtime_shared_recheck:
                keys = SERVER_LOSS_KEYS if args.terminate_recheck_server else RUNTIME_RECHECK_KEYS
            if args.disconnect_recheck_owner:
                keys = RECHECK_DISCONNECT_KEYS
            if args.simulate_lost_recheck_binding and not all(
                    result.get('missingBindingRecovery', {}).get(key) == 'passed' for key in RECOVERY_PROBE_KEYS):
                return 1
            return 0 if all(result.get(key) == 'passed' for key in keys) else 1
        if args.probe_workflow_resume:
            result = probe_workflow_resume(args.probe_workflow_resume, args.timeout)
            print(json.dumps(result, indent=2))
            return 0 if all(result.get(key) == 'passed' for key in ('durableResume', 'contextRecallAfterReconnect',
                'restoredEvidenceGate', 'finalCheckpoint', 'sentinelUnchanged')) else 1
        if args.probe_workflow:
            result = probe_workflow(args.probe_workflow, args.timeout)
            print(json.dumps(result, indent=2))
            return 0 if all(result.get(key) == 'passed' for key in (
                'answerDisplay', 'contextRecall', 'approvalDenial', 'sentinelUnchanged', 'cancel', 'disconnectGuard')) else 1
        if args.probe_sessions:
            result = probe_sessions(args.probe_sessions, args.timeout)
            print(json.dumps(result, indent=2))
            return 0
        connection = VerificationConnection(['codex', 'app-server', '--stdio'], args.timeout)
        report = inspect(connection)
        if args.probe_read_approval:
            choice = select_model(report['models'], args.probe_read_approval)
            options = next(m for m in report['models'] if m['model'] == choice['model'])
            if any(e['reasoningEffort'] == 'low' for e in options['supportedReasoningEfforts']):
                choice = select_model(report['models'], choice['model'], 'low')
            models = [(choice['model'], choice['effort'])]
        else:
            models = choose_models(report['models'], args.models)
        result = run_in_scratch(connection, models, read_probe=bool(args.probe_read_approval))
        print(json.dumps(result, indent=2))
        if args.probe_read_approval:
            return 0 if result['readCommandApproval'] == 'denial_observed_for_this_command' else 1
        return 0
    except KeyboardInterrupt:
        print('Verification cancelled.', file=sys.stderr)
        return 130
    except (ProbeError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        message = str(exc) if isinstance(exc, ProbeError) else 'Verification failed; inspect installation/protocol compatibility.'
        print(message, file=sys.stderr)
        return 1
    finally:
        if connection is not None:
            try:
                connection.interrupt()
            except (ProbeError, OSError):
                print('Could not confirm turn interruption. Check Codex before retrying.', file=sys.stderr)
            finally:
                connection.close()


if __name__ == '__main__':
    sys.exit(main())
