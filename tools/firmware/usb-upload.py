#!/usr/bin/env python3
"""Upload a single new MP3 to Boxbert via its physical USB CDC port (Linux)."""
import argparse
import base64
import fcntl
import json
import os
import re
import secrets
import select
import stat
import termios
import time
from contextlib import contextmanager
from pathlib import Path

PORT = '/dev/serial/by-id/usb-Adafruit_Feather_ESP32-S3_Reverse_TFT_d0:cf:13:0b:fb:c8-if00'
PREFIX = b'@BBU1 '
MAX_SIZE = 16 * 1024 * 1024
# Keep the entire encoded request below the ESP32 Arduino CDC's 256-byte
# default RX queue, even with a 10-digit request ID and an 8-digit offset.
CHUNK = 120


class UploadError(Exception):
    pass


@contextmanager
def open_port(port):
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)
        settings = termios.tcgetattr(fd)
        settings[0] = settings[1] = settings[3] = 0
        settings[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        settings[4] = settings[5] = termios.B115200
        settings[6][termios.VMIN] = settings[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, settings)
        termios.tcflush(fd, termios.TCIFLUSH)
        yield fd
    finally:
        try:
            fcntl.ioctl(fd, termios.TIOCNXCL)
        except OSError:
            pass
        os.close(fd)


class Connection:
    def __init__(self, fd):
        self.fd = fd
        self.received = bytearray()
        self.next_id = secrets.randbelow(1_000_000_000) + 1

    def send(self, data, deadline):
        remaining = memoryview(data)
        while remaining:
            if not select.select([], [self.fd], [], max(0, deadline - time.monotonic()))[1]:
                raise UploadError('USB write timed out')
            try:
                count = os.write(self.fd, remaining)
            except BlockingIOError:
                continue
            if not count:
                raise UploadError('USB disconnected while writing')
            remaining = remaining[count:]

    def request(self, op, args=None, *, timeout=10):
        request_id = self.next_id
        self.next_id += 1
        packet = json.dumps({'id': request_id, 'op': op, 'args': args or {}}, separators=(',', ':')).encode('ascii')
        deadline = time.monotonic() + timeout
        self.send(PREFIX + packet + b'\n', deadline)
        while time.monotonic() < deadline:
            while (newline := self.received.find(b'\n')) >= 0:
                line = bytes(self.received[:newline]).rstrip(b'\r')
                del self.received[:newline + 1]
                if not line.startswith(b'{'):
                    continue  # Other firmware diagnostics, never print their payloads.
                try:
                    response = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(response, dict) or type(response.get('id')) is not int or response['id'] != request_id:
                    continue
                if response.get('ok') is True and isinstance(response.get('result'), dict):
                    return response['result']
                err = response.get('error')
                code = err.get('code', 'error') if isinstance(err, dict) else 'error'
                raise UploadError(f'{op}: {code}')
            if len(self.received) > 4096:
                self.received.clear()
            if select.select([self.fd], [], [], max(0, deadline - time.monotonic()))[0]:
                try:
                    data = os.read(self.fd, 2048)
                except BlockingIOError:
                    continue
                if not data:
                    raise UploadError('USB disconnected')
                self.received.extend(data)
        raise UploadError(f'{op}: no matching reply; check the USB-upload firmware and close other serial tools')


def upload(client, file, name, size, category):
    started = False
    try:
        result = client.request('uploadBegin', {'name': name, 'size': size, 'category': category})
        started = True
        if result.get('offset') != 0:
            raise UploadError('Unexpected initial offset')
        offset = 0
        while offset < size:
            chunk = file.read(min(CHUNK, size - offset))
            if not chunk:
                raise UploadError('Local input changed during upload')
            result = client.request('uploadChunk', {'offset': offset, 'data': base64.b64encode(chunk).decode('ascii')})
            offset += len(chunk)
            if result.get('offset') != offset:
                raise UploadError(f'Device acknowledged an unexpected offset (expected {offset})')
        if file.read(1):
            raise UploadError('Local input grew during upload')
        result = client.request('uploadCommit')
        started = False
        if result.get('path') != '/' + name or result.get('size') != size:
            raise UploadError('Unexpected commit reply; check the device before retrying')
        return result
    except (UploadError, OSError, KeyboardInterrupt) as error:
        if started:
            try:
                client.request('uploadAbort', timeout=2)
            except (UploadError, OSError):
                pass  # The device also expires inactive uploads. No automatic retry.
        if isinstance(error, KeyboardInterrupt):
            raise UploadError('Interrupted; check the device before retrying') from None
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default=PORT)
    parser.add_argument('--category', choices=('sounds', 'musik'), default='sounds')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--info', action='store_true', help='Read USB uploader/device status without writing')
    mode.add_argument('file', nargs='?', type=Path, help='One local MP3, copied under its basename; no overwrite')
    args = parser.parse_args()
    name = None if args.info else args.file.name
    if name and (not 5 <= len(name) <= 64 or name.startswith('.') or not re.fullmatch(r'[A-Za-z0-9_.-]+\.mp3', name)):
        parser.error('File name must use ASCII letters, digits, dot, underscore or hyphen and end in .mp3')
    try:
        with open_port(args.port) as fd:
            client = Connection(fd)
            client.send(b'\0\n', time.monotonic() + 2)  # Reject any partial frame without executing it.
            info = client.request('usbInfo')
            if info.get('protocol') != 1:
                raise UploadError('Unsupported USB protocol')
            if args.info:
                print(json.dumps(info, ensure_ascii=True))
                return
            if info.get('sd') is not True or info.get('configHealthy') is not True:
                raise UploadError('Device SD/config is not healthy')
            if info.get('playing') is not False or info.get('uploadActive') is not False:
                raise UploadError('Stop playback or wait for the other upload first')
            with args.file.open('rb') as file:
                meta = os.fstat(file.fileno())
                if not stat.S_ISREG(meta.st_mode) or not 1 <= meta.st_size <= MAX_SIZE:
                    raise UploadError('A regular MP3 file between 1 byte and 16 MiB is required')
                result = upload(client, file, name, meta.st_size, args.category)
            print(f"Uploaded {result['path']} ({result['size']} bytes); no button or tag assignment changed.")
    except (OSError, UploadError) as error:
        raise SystemExit(f'Boxbert USB: {error}') from None


if __name__ == '__main__':
    main()
