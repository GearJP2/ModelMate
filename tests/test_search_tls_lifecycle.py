"""Real isolated HTTPS against a synthetic loopback peer; no search engines/model."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs

import modelmate as runtime


def loopback_tls(root):
    certificate, key = root / 'ca.pem', root / 'key.pem'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
        '-keyout', str(key), '-out', str(certificate), '-days', '1',
        '-subj', '/CN=synthetic loopback test',
        '-addext', 'subjectAltName=IP:127.0.0.1',
        '-addext', 'basicConstraints=critical,CA:TRUE'],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certificate, key)
    return context, certificate.read_bytes()


class SearchTLSLifecycleTests(unittest.TestCase):
    def test_actual_tls_success_cancellation_and_peer_failure_without_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context, ca = loopback_tls(root)
            if not Path('/usr/bin/bwrap').is_file() or any(not Path(p).exists() for p, _ in runtime.SEARCH_MOUNTS):
                with self.assertRaises(runtime.ProbeError):
                    runtime.run_isolated_search('public query', '127.0.0.1:8443', 'SearXNG', ca_certificate=ca)
                return
            for mode in ('success', 'cancel', 'disconnect', 'malformed', 'timeout', 'http_error', 'truncated', 'trickle'):
                with self.subTest(mode=mode):
                    received, release, cancelled = threading.Event(), threading.Event(), threading.Event()
                    requests, outcomes, processes, workdirs, chunks = [], [], [], [], []
                    class Peer(BaseHTTPRequestHandler):
                        def log_message(self, *args):
                            pass

                        def do_POST(self):
                            requests.append((self.path, parse_qs(self.rfile.read(
                                int(self.headers['Content-Length'])).decode('ascii'))))
                            received.set()
                            if not release.wait(10) or mode == 'disconnect':
                                self.close_connection = True
                                return
                            body = (b'{"results":[{"title":"Public","url":"https://example.org/","content":"Unverified"}]}'
                                    if mode == 'success' else b'not-json')
                            try:
                                self.send_response(503 if mode == 'http_error' else 200)
                                self.send_header('Content-Length', str(100000 if mode == 'trickle'
                                    else len(body) + (100 if mode == 'truncated' else 0)))
                                self.end_headers()
                                if mode == 'trickle':
                                    # Keep each read alive without completing the response body.
                                    for _ in range(80):
                                        if cancelled.wait(.25):
                                            break
                                        self.wfile.write(b' ')
                                        self.wfile.flush()
                                        chunks.append(time.monotonic())
                                    return
                                self.wfile.write(body)
                            except (OSError, ssl.SSLError):
                                pass
                    server = HTTPServer(('127.0.0.1', 0), Peer)
                    server.socket = context.wrap_socket(server.socket, server_side=True)
                    serving = threading.Thread(target=server.serve_forever, daemon=True)
                    serving.start()
                    popen = subprocess.Popen
                    def launch(*args, **kwargs):
                        process = popen(*args, **kwargs)
                        processes.append(process)
                        workdirs.append(Path(kwargs['cwd']))
                        return process
                    def lookup():
                        try:
                            outcomes.append(runtime.run_isolated_search('public query',
                                '127.0.0.1:' + str(server.server_port), 'SearXNG',
                                ca_certificate=ca, cancelled=cancelled.is_set))
                        except Exception as exc:
                            outcomes.append(exc)
                    worker = threading.Thread(target=lookup, daemon=True)
                    try:
                        with patch('modelmate.subprocess.Popen', side_effect=launch):
                            started = time.monotonic()
                            worker.start()
                            self.assertTrue(received.wait(5), repr(outcomes))
                            self.assertTrue(worker.is_alive())
                            if mode == 'cancel':
                                started = time.monotonic()
                                cancelled.set()
                                worker.join(3)
                                self.assertFalse(worker.is_alive())
                                self.assertLess(time.monotonic() - started, 3)
                            elif mode == 'timeout':
                                # Keep the real socket idle beyond the runtime's eight-second read limit.
                                worker.join(10)
                                self.assertFalse(cancelled.is_set())
                                self.assertFalse(release.is_set())
                            else:
                                release.set()
                                worker.join(15 if mode == 'trickle' else 5)
                            self.assertFalse(worker.is_alive())
                        self.assertEqual(requests, [('/search', {'q': ['public query'], 'format': ['json']})])
                        self.assertEqual(len(processes), 1)
                        self.assertIsNotNone(processes[0].poll())
                        self.assertFalse(workdirs[0].exists())
                        self.assertEqual(len(outcomes), 1)
                        if mode == 'success':
                            self.assertEqual(outcomes[0], [{'title': 'Public', 'url': 'https://example.org/', 'excerpt': 'Unverified'}])
                        else:
                            self.assertIsInstance(outcomes[0], runtime.ProbeError)
                            if mode == 'cancel':
                                self.assertIn('unknown', str(outcomes[0]))
                            elif mode == 'trickle':
                                self.assertEqual(str(outcomes[0]), 'Isolated search timed out; no retry was attempted.')
                                self.assertFalse(cancelled.is_set())
                                self.assertGreater(chunks[-1] - chunks[0], 8)
                                self.assertLess(time.monotonic() - started, 15)
                    finally:
                        cancelled.set()
                        release.set()
                        worker.join(5)
                        server.shutdown()
                        server.server_close()
                        serving.join(3)


if __name__ == '__main__':
    unittest.main()
