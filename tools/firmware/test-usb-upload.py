#!/usr/bin/env python3
"""Host protocol tests, including the real CLI against a Linux pseudo-terminal."""
import base64
import importlib.util
import io
import json
import os
import pty
import select
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name('usb-upload.py').resolve()
MODULE = importlib.util.spec_from_file_location('boxbert_usb_upload', TOOL)
USB = importlib.util.module_from_spec(MODULE)
MODULE.loader.exec_module(USB)


class UploadTest(unittest.TestCase):
    def test_bad_offset_aborts_before_commit(self):
        class Mock:
            ops = []

            def request(self, op, args=None, **kw):
                self.ops.append(op)
                return {'offset': 0}

        mock = Mock()
        with self.assertRaisesRegex(USB.UploadError, 'unexpected offset'):
            USB.upload(mock, io.BytesIO(b'abc'), 'test.mp3', 3, 'sounds')
        self.assertEqual(mock.ops, ['uploadBegin', 'uploadChunk', 'uploadAbort'])

    def test_existing_file_never_aborts_another_upload(self):
        class Mock:
            ops = []

            def request(self, op, args=None, **kw):
                self.ops.append(op)
                raise USB.UploadError('exists')

        mock = Mock()
        with self.assertRaisesRegex(USB.UploadError, 'exists'):
            USB.upload(mock, io.BytesIO(b'a'), 'test.mp3', 1, 'sounds')
        self.assertEqual(mock.ops, ['uploadBegin'])

    def test_cli_with_real_pty(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'tier-vogel.mp3'
            payload = bytes(range(256)) * 3 + b'tail'
            path.write_bytes(payload)
            received = bytearray()
            operations = []
            errors = []
            master, slave = pty.openpty()
            port = os.ttyname(slave)

            def device():
                try:
                    pending = bytearray()
                    deadline = time.monotonic() + 8
                    while time.monotonic() < deadline:
                        if not select.select([master], [], [], 0.1)[0]:
                            continue
                        pending.extend(os.read(master, 2048))
                        while (end := pending.find(b'\n')) >= 0:
                            line = bytes(pending[:end]); del pending[:end + 1]
                            if line == b'\0':
                                continue
                            self.assertTrue(line.startswith(USB.PREFIX))
                            self.assertLess(len(line) + 1, 256)
                            request = json.loads(line[len(USB.PREFIX):])
                            op, args = request['op'], request['args']
                            operations.append(op)
                            if op == 'usbInfo':
                                result = {'protocol': 1, 'sd': True, 'configHealthy': True, 'playing': False, 'uploadActive': False}
                            elif op == 'uploadBegin':
                                self.assertEqual(args, {'name': path.name, 'size': len(payload), 'category': 'sounds'})
                                result = {'offset': 0}
                            elif op == 'uploadChunk':
                                self.assertEqual(args['offset'], len(received))
                                part = base64.b64decode(args['data'], validate=True)
                                self.assertTrue(0 < len(part) <= USB.CHUNK)
                                received.extend(part)
                                result = {'offset': len(received)}
                            elif op == 'uploadCommit':
                                result = {'path': '/' + path.name, 'size': len(received)}
                            else:
                                raise AssertionError(f'Unexpected operation {op}')
                            os.write(master, b'BOXBERT unrelated status\r\n')
                            response = json.dumps({'id': request['id'], 'ok': True, 'result': result}).encode() + b'\r\n'
                            os.write(master, response[:9]); os.write(master, response[9:])
                            if op == 'uploadCommit':
                                return
                    raise AssertionError('Mock device timed out')
                except Exception as error:
                    errors.append(error)

            worker = threading.Thread(target=device)
            worker.start()
            try:
                proc = subprocess.run([sys.executable, str(TOOL), '--port', port, str(path)], capture_output=True, text=True, timeout=9)
                worker.join(timeout=9)
                self.assertFalse(errors, errors)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn('no button or tag assignment changed', proc.stdout)
                chunks = (len(payload) + USB.CHUNK - 1) // USB.CHUNK
                self.assertEqual(operations, ['usbInfo', 'uploadBegin'] + ['uploadChunk'] * chunks + ['uploadCommit'])
                self.assertEqual(received, payload)
            finally:
                os.close(master)
                os.close(slave)
                worker.join(timeout=1)


if __name__ == '__main__':
    unittest.main()
