"""Explicit loopback CA trust; fake lookups only, never a real search."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import modelmate as runtime
import search_isolation_probe as probe

CA = Path(__file__).with_name('fixtures').joinpath('search-ca.pem').read_bytes()


class SearchCATests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.ca = self.root / 'ca.pem'; self.ca.write_bytes(CA)

    def input(self, text):
        stream = tempfile.TemporaryFile('w+'); self.addCleanup(stream.close)
        stream.write(text); stream.seek(0)
        return stream

    def test_only_one_public_ca_is_accepted(self):
        self.assertEqual(runtime.validate_search_ca(CA), CA)
        for content in (b'', b'x' * 65537, CA.decode(), CA + CA,
                        CA + b'-----BEGIN PRIVATE KEY-----\nPRIVATE\n-----END PRIVATE KEY-----',
                        b'-----BEGIN CERTIFICATE-----\nnotvalid\n-----END CERTIFICATE-----'):
            with self.subTest(content=type(content).__name__), self.assertRaises(runtime.ProbeError):
                runtime.validate_search_ca(content)

    def test_custom_trust_is_rejected_outside_loopback_searxng_before_launch(self):
        with patch('modelmate.run_search_process') as launch:
            for host, source in (('search.example.org', 'SearXNG'), ('127.0.0.11:8443', 'SearXNG'),
                                 ('en.wikipedia.org', 'Wikipedia')):
                with self.subTest(host=host), self.assertRaises(runtime.ProbeError):
                    runtime.run_isolated_search('public query', host, source, ca_certificate=CA)
            launch.assert_not_called()

    def test_only_existing_certificate_mounts_change_and_payload_stays_query_only(self):
        trust = '/etc/ssl/certs/ca-certificates.crt'
        mounts = ((trust, '/public-ca.pem'), (trust, '/usr/lib/ssl/cert.pem'))
        roots = []
        def collect(command, content, **kwargs):
            packet = json.loads(content)
            self.assertEqual(set(packet), {'version', 'source', 'host', 'query'})
            self.assertNotIn(b'CERTIFICATE', content)
            binds = [(command[i+1], command[i+2]) for i, flag in enumerate(command) if flag == '--ro-bind']
            ca_binds = [(source, target) for source, target in binds if target in ('/public-ca.pem', '/usr/lib/ssl/cert.pem')]
            self.assertEqual(len(ca_binds), 2)
            self.assertTrue(all(Path(source).read_bytes() == CA for source, _ in ca_binds))
            self.assertEqual(len(binds), 4)  # Two existing trust targets, runtime and resolver.
            roots.append(Path(kwargs['cwd']))
            return subprocess.CompletedProcess(command, 0, json.dumps(dict(packet, results=[])).encode(), b'')
        with patch('modelmate.SEARCH_MOUNTS', mounts), patch('modelmate.read_search_resolver', return_value=b'nameserver 192.0.2.53\n'), \
                patch('modelmate.run_search_process', side_effect=collect):
            self.assertEqual(runtime.run_isolated_search('public query', '127.0.0.1:8443', 'SearXNG', ca_certificate=CA), [])
        self.assertTrue(roots)
        self.assertTrue(all(not root.exists() for root in roots))

    def test_fresh_consent_includes_ca_fingerprint_and_is_still_required(self):
        for answer in ('', 'CANCEL\n', 'SEARCH stale\n', 'SEARCH deadbeef', 'SEARCH deadbeef\n'):
            with self.subTest(answer=answer), patch.object(probe.secrets, 'token_hex', return_value='deadbeef'), \
                    patch.object(probe, 'probe_socket_creation', return_value=True), \
                    patch.object(probe, 'run_isolated_search', return_value=[]) as launch:
                output = io.StringIO()
                report = probe.live_searxng('https://127.0.0.1:8443', self.input(answer), output, ca_file=self.ca)
                self.assertIn(hashlib.sha256(CA).hexdigest(), output.getvalue())
                self.assertNotIn(str(self.ca), json.dumps(report))
                if answer.endswith('deadbeef\n'):
                    launch.assert_called_once_with('Python programming language', '127.0.0.1:8443', 'SearXNG', ca_certificate=CA)
                    self.assertEqual(report['searchLaunches'], 1)
                    self.assertFalse(report['g3Passed'])
                else:
                    launch.assert_not_called()
                    self.assertEqual(report['status'], 'cancelled')

    def test_ca_is_snapshotted_before_confirmation_and_not_reread(self):
        certificate_file = self.ca
        class ChangeAfterPreview(io.StringIO):
            def write(self, text):
                if text.startswith('Type SEARCH '):
                    certificate_file.write_bytes(b'PRIVATE KEY changed after preview')
                return super().write(text)
        with patch.object(probe.secrets, 'token_hex', return_value='deadbeef'), \
                patch.object(probe, 'probe_socket_creation', return_value=True), \
                patch.object(probe, 'run_isolated_search', return_value=[]) as launch:
            probe.live_searxng('https://127.0.0.1:8443', self.input('SEARCH deadbeef\n'),
                ChangeAfterPreview(), ca_file=self.ca)
            self.assertEqual(launch.call_args.kwargs['ca_certificate'], CA)

    def test_invalid_private_nonregular_or_remote_ca_never_reaches_lookup(self):
        link = self.root / 'link'; link.symlink_to(self.ca)
        fifo = self.root / 'fifo'; os.mkfifo(fifo)
        bad = self.root / 'bad'; bad.write_bytes(CA + b'PRIVATE KEY')
        for origin, path in (('https://127.0.0.1:8443', link), ('https://127.0.0.1:8443', fifo),
                             ('https://127.0.0.1:8443', bad), ('https://search.example.org', self.ca)):
            with self.subTest(path=path.name), patch.object(probe, 'run_isolated_search') as launch:
                report = probe.live_searxng(origin, self.input('SEARCH anything\n'), io.StringIO(), ca_file=path)
                self.assertEqual(report['reason'], 'invalid_local_ca')
                self.assertEqual(report['searchLaunches'], 0)
                launch.assert_not_called()

    def test_ca_cli_is_scoped_to_explicit_searxng(self):
        for args in (['--ca-file', str(self.ca)], ['--live-wikipedia', 'en', '--ca-file', str(self.ca)]):
            with patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit):
                probe.main(args)
        with patch.object(probe, 'live_searxng', return_value={'status': 'cancelled'}) as live, \
                patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(probe.main(['--live-searxng', 'https://127.0.0.1:8443', '--ca-file', str(self.ca)]), 2)
            self.assertEqual(live.call_args.kwargs, {'ca_file': str(self.ca)})

    def test_actual_namespace_loads_only_selected_ca_and_keeps_verification_on(self):
        if not Path('/usr/bin/bwrap').is_file() or any(not Path(path).exists() for path, _ in runtime.SEARCH_MOUNTS):
            with self.assertRaises(runtime.ProbeError):
                runtime.run_isolated_search('public query', '127.0.0.1:8443', 'SearXNG', ca_certificate=CA)
            return
        code = """
import json,ssl,sys
from pathlib import Path
request=json.load(sys.stdin)
context=ssl.create_default_context()
assert context.check_hostname and context.verify_mode==ssl.CERT_REQUIRED
assert context.cert_store_stats()['x509_ca']==1
assert not Path('/tls/server.key').exists() and not Path('/home').exists()
assert Path('/public-ca.pem').read_bytes()==Path('/usr/lib/ssl/cert.pem').read_bytes()
print(json.dumps(dict(request,results=[])))
"""
        with patch('modelmate.SEARCH_WORKER_CODE', code), \
                patch('modelmate.read_search_resolver', return_value=b'nameserver 192.0.2.53\n'):
            self.assertEqual(runtime.run_isolated_search('public query', '127.0.0.1:8443', 'SearXNG', ca_certificate=CA), [])


if __name__ == '__main__':
    unittest.main()
