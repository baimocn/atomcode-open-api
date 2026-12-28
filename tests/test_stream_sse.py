"""
test_stream_sse - SSE 流式终止与分帧边界测试
"""

import io
import json
import os
import sys
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from atomcode_open_api.gateway import Gateway  # noqa: E402
from atomcode_open_api.server import ProxyHandler, RequestStats  # noqa: E402


class _HangingStreamResponse:
    """模拟发送完 [DONE] 后不会关闭连接的上游响应。"""

    def __init__(self, chunks):
        self._chunks = list(chunks)
        self.read_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, _size=4096):
        self.read_calls += 1
        if self._chunks:
            return self._chunks.pop(0)
        raise AssertionError("read() should not be called after SSE [DONE] sentinel")


class TestGatewayStreamSSE(unittest.TestCase):
    def test_content_containing_done_text_is_not_truncated(self):
        payload1 = b'data: {"choices":[{"delta":{"content":"SSE ends with [DONE]"}}]}\n\n'
        payload2 = b'data: {"choices":[{"delta":{"content":" and continues"}}]}\n\n'
        sentinel = b"data: [DONE]\n\n"
        fake_resp = _HangingStreamResponse([payload1, payload2, sentinel])

        gw = Gateway(access_token="tok", gateway_url="https://example.invalid")
        with patch("atomcode_open_api.gateway.urllib.request.urlopen", return_value=fake_resp):
            lines = list(gw.chat_completions_stream(b'{"stream":true}'))

        self.assertEqual(
            lines,
            [payload1.strip(), payload2.strip(), b"data: [DONE]"],
        )
        self.assertEqual(fake_resp.read_calls, 3)

    def test_done_without_space_terminates_stream(self):
        fake_resp = _HangingStreamResponse([b'data: {"id":"1"}\ndata:[DONE]\n'])
        gw = Gateway(access_token="tok", gateway_url="https://example.invalid")
        with patch("atomcode_open_api.gateway.urllib.request.urlopen", return_value=fake_resp):
            lines = list(gw.chat_completions_stream(b'{"stream":true}'))

        self.assertEqual(lines, [b'data: {"id":"1"}', b"data:[DONE]"])
        self.assertEqual(fake_resp.read_calls, 1)


class _DummyHandler(ProxyHandler):
    """脱离真实 socket，直接校验 _handle_stream 写出的响应头与 SSE 字节流。"""

    def __init__(self, gateway):
        self.gateway = gateway
        self.gateway_pool = None
        self.stats = RequestStats()
        self.log_writer = None
        self.verbose = False
        self.close_connection = False
        self.sent_status = None
        self.sent_headers = []
        self.wfile = io.BytesIO()

    def send_response(self, code, message=None):
        self.sent_status = code

    def send_header(self, keyword, value):
        self.sent_headers.append((keyword, value))

    def end_headers(self):
        pass


class TestServerStreamSSE(unittest.TestCase):
    def test_normal_stream_headers_and_blank_line_delimiters(self):
        class _FakeGateway:
            gateway_url = "https://example.invalid"

            def chat_completions_stream(self, _body):
                yield b'data: {"delta":"hi"}'
                yield b"data: [DONE]"

        handler = _DummyHandler(_FakeGateway())
        handler._handle_stream(b"{}", 0.0, "m", "m")

        self.assertEqual(handler.sent_status, 200)
        self.assertIn(("Connection", "close"), handler.sent_headers)
        self.assertTrue(handler.close_connection)
        self.assertEqual(
            handler.wfile.getvalue(),
            b'data: {"delta":"hi"}\n\ndata: [DONE]\n\n',
        )

    def test_error_stream_also_uses_double_newline_delimiters(self):
        class _FailingGateway:
            gateway_url = "https://example.invalid"

            def chat_completions_stream(self, _body):
                raise RuntimeError("boom")
                yield b""  # pragma: no cover

        handler = _DummyHandler(_FailingGateway())
        handler._handle_stream(b"{}", 0.0, "m", "m")

        raw = handler.wfile.getvalue()
        events = [e for e in raw.split(b"\n\n") if e]
        self.assertEqual(len(events), 2)
        self.assertTrue(events[0].startswith(b"data: "))
        self.assertEqual(json.loads(events[0][6:])["error"]["message"], "boom")
        self.assertEqual(events[1], b"data: [DONE]")
        self.assertTrue(raw.endswith(b"\n\n"))


if __name__ == "__main__":
    unittest.main()
