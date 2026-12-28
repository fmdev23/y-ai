"""A server that drops an idle kept-alive socket must not cost the patient the next model call."""
import http.client
import socket
import threading
import time
import unittest
from unittest.mock import patch

import cloud_api

PAYLOAD = b'{"ok": true}'


class OneAnswerPerSocket:
    """Answers one request on each socket, then closes it while still claiming keep-alive."""

    def __init__(self, replies=1):
        self.requests, self.replies = 0, replies
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen()
        threading.Thread(target=self.serve, daemon=True).start()

    @property
    def host(self):
        return f"127.0.0.1:{self.sock.getsockname()[1]}"

    def serve(self):
        while True:
            try:
                client, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self.answer, args=(client,), daemon=True).start()

    def answer(self, client):
        data = b""
        while b"\r\n\r\n" not in data:
            data += client.recv(4096)
        head, _, body = data.partition(b"\r\n\r\n")
        length = next((int(line.split(b":")[1]) for line in head.split(b"\r\n")
                       if line.lower().startswith(b"content-length")), 0)
        while len(body) < length:
            body += client.recv(4096)
        self.requests += 1
        if self.requests <= self.replies:
            client.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                           b"Content-Length: %d\r\n\r\n%s" % (len(PAYLOAD), PAYLOAD))
        time.sleep(0.05)
        client.close()


class Plain(http.client.HTTPConnection):
    def __init__(self, host, timeout=None, context=None):
        super().__init__(host, timeout=timeout)


class ConnectionReuseTest(unittest.TestCase):
    def call(self, server, times=1):
        with patch.object(cloud_api.http.client, "HTTPSConnection", Plain), \
                patch.dict(cloud_api.API_ORIGINS, {"groq": (server.host, "")}), \
                patch.object(cloud_api, "_CONNECTIONS", threading.local()):
            replies = []
            for _ in range(times):
                replies.append(cloud_api.api_request("groq", "/chat/completions", "test", body={}))
                time.sleep(0.2)
        server.sock.close()
        return replies

    def test_a_dropped_idle_connection_is_opened_again(self):
        server = OneAnswerPerSocket(replies=10)
        replies = self.call(server, times=3)
        self.assertEqual([reply.failure for reply in replies], [None, None, None])
        self.assertEqual(server.requests, 3)

    def test_a_new_connection_that_gets_no_answer_is_not_retried(self):
        server = OneAnswerPerSocket(replies=0)
        reply, = self.call(server)
        self.assertEqual(reply.failure, "connection_error")
        self.assertEqual(server.requests, 1)


if __name__ == "__main__":
    unittest.main()
