#!/usr/bin/env python3
"""A throwaway static file server on 127.0.0.1, for tools that drive a browser.

Playwright needs the site over HTTP, not file://: root-absolute paths such as
/style.css only resolve against a server, and fetch() refuses file: URLs. The
tools that render pages or image templates start this server on a free port,
point the browser at it, and shut it down when they finish.

It binds to loopback only, so nothing else on the network can reach it, and it
serves the repo as it is on disk with no security headers. That makes it a
fair preview of markup and layout and a poor preview of anything the
production Content-Security-Policy would block (see docker-compose.yml for
that).

    from local_server import find_free_port, serve_repo

    port = find_free_port()
    server = serve_repo(port)
    ...                       # browser goes to http://127.0.0.1:<port>/
    server.shutdown()
"""

from __future__ import annotations

import http.server
import socket
import socketserver
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def find_free_port() -> int:
    """Ask the OS for a port nobody is using right now."""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args, **_kwargs) -> None:
        """Say nothing per request; the calling tool prints its own progress."""


def serve_repo(port: int, root: Path = REPO_ROOT) -> socketserver.ThreadingTCPServer:
    """Serve `root` on 127.0.0.1:`port` from a background thread.

    Returns the server so the caller can call `.shutdown()` when it is done.
    """
    def handler(*args, **kwargs):
        return _QuietHandler(*args, directory=str(root), **kwargs)

    server = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
