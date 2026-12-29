"""The editor's web server: the site as it is on disk, plus a small JSON API for saving.

tools/edit_site.py starts it (`main` below); tools/EDIT_SITE_README.md is
the guide for the person editing.

It listens on 127.0.0.1 only. A page is served with a comment in front of
each run of text (srcmap.py), one script tag added (static/editor.js), and
the `integrity=` hashes taken off its stylesheet and script tags; the file
itself is never changed by being viewed. Everything else is served as it is.

The API is under /__edit__/api/: `state` (GET) reports the saved changes
and the check results, and `save`, `undo`, `discard`, `fix` and `push`
(POST) are the methods of `Editor` named in ROUTES. After each write the
repo's checks run in the background (gates.py), and Push hands over to
gitflow.py.

Three checks stand between another web page in the same browser and this
server, because a browser will send a request to 127.0.0.1 for any site
that asks it to:

- `Host` must name this server's own address. A hostile site that points
  its own domain at 127.0.0.1 sends its own name and is refused, so it
  cannot read a page (and with it the token).
- Every API call carries a random token made at start-up. It is written
  into the pages this server serves, which another origin cannot read.
- A POST must carry this server's own address in `Origin` and be JSON. The
  browser writes `Origin` itself, so a page on another site cannot claim
  this one, and a cross-site form cannot send JSON as its content type.

Only files git tracks are served, so an untracked `.env` in the checkout is
not reachable, and a save can write only a tracked page outside tools/.
"""

from __future__ import annotations

import dataclasses
import hashlib
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from site_editor.gates import GATES, Gate, GateResult, run_fix, run_gates
from site_editor.gitflow import GitError, Repo, ensure_worktree, is_page
from site_editor.srcmap import EditError, annotate, apply_edits, build_map

STATIC = Path(__file__).resolve().parent / "static"
STATIC_FILES = {"editor.js": "text/javascript; charset=utf-8", "editor.css": "text/css; charset=utf-8"}
API = "/__edit__/api/"
MAX_BODY = 2_000_000

# A local checkout's SRI stamps (the integrity= hash on each stylesheet and
# script tag, written by update_sri.py) can be behind its assets, because the
# deploy re-stamps them. The browser would then drop the stylesheet, so the
# served copy carries none.
_ASSET_TAG = re.compile(r"<(?:link|script)\b[^>]*>", re.I)
_INTEGRITY = re.compile(r"\s+integrity=(\"[^\"]*\"|'[^']*')", re.I)

STALE = ("This page's file changed after it was loaded (another session or tab edited it). "
         "Your text is still on screen: copy what you need, then reload the page.")


class ApiError(Exception):
    def __init__(self, status: int, message: str, **extra) -> None:
        super().__init__(message)
        self.status = status
        self.payload = {"error": message, **extra}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Editor:
    """Everything the server knows between requests: the token, undo, and the gate results."""

    def __init__(self, root: Path, repo: Repo, gate_list: list[Gate] | None = None, can_push: bool = True) -> None:
        self.root = Path(root)
        self.repo = repo
        self.gates = GATES if gate_list is None else gate_list
        self.can_push = can_push
        self.token = secrets.token_urlsafe(32)
        self.port = 0
        self.lock = threading.RLock()          # held for every write to the worktree
        self.undo: list[tuple[str, bytes, str]] = []   # (page, bytes before the save, hash after it)
        self.baseline: dict[str, bool] | None = None   # which gates passed before any edit
        self.generation = 0
        self.gate_state: dict = {"status": "idle", "results": []}
        self.log = lambda message: None        # main() points this at the terminal
        self._tracked: set[str] = set()

    # -- files -------------------------------------------------------------

    def tracked(self, rel: str) -> bool:
        if rel not in self._tracked:
            self._tracked = set(self.repo.git("ls-files", "-z").split("\0"))
        return rel in self._tracked and (self.root / rel).is_file()

    def page_path(self, rel: object) -> Path:
        if not isinstance(rel, str) or not is_page(rel) or not self.tracked(rel):
            raise ApiError(404, "That is not a page of the site.")
        return self.root / rel

    def render(self, rel: str, data: bytes) -> bytes:
        """The page as the browser gets it: run comments, no SRI stamps, and the editor's script tag."""
        try:
            pm = build_map(data.decode("utf-8"), rel)
        except UnicodeDecodeError:
            return data
        served = _ASSET_TAG.sub(lambda m: _INTEGRITY.sub("", m.group(0)), annotate(pm) if pm.ok else pm.source)
        attrs = {
            "data-token": self.token, "data-page": rel, "data-sha": _sha(data),
            "data-locks": json.dumps(pm.locks), "data-readonly": "" if pm.ok else pm.why,
            "data-can-push": "1" if self.can_push else "",
        }
        tag = '<script defer src="/__edit__/editor.js" ' + " ".join(
            f'{k}="{html.escape(v, quote=True)}"' for k, v in attrs.items()) + "></script>\n"
        m = re.search(r"</head\s*>", served, re.I) or re.search(r"</body\s*>", served, re.I)
        at = m.start() if m else len(served)
        return (served[:at] + tag + served[at:]).encode("utf-8")

    def _write(self, path: Path, data: bytes) -> None:
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".site-editor-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            shutil.copymode(path, tmp_name)
            os.replace(tmp_name, path)
        except BaseException:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    # -- gates -------------------------------------------------------------

    def _run_gates(self, generation: int) -> list[GateResult] | None:
        """Run the gates for one generation of the worktree. Returns None when a later write overtook it."""
        clean = self.baseline is None and not self.repo.changed_files()
        results = run_gates(self.root, self.gates, self.baseline)
        with self.lock:
            if generation != self.generation:
                return None
            if clean:
                self.baseline = {r.id: r.ok for r in results}
                for r in results:
                    r.was_failing = not r.ok
            self.gate_state = {"status": "done", "results": [dataclasses.asdict(r) for r in results]}
        return results

    def start_gates(self) -> None:
        with self.lock:
            self.generation += 1
            generation = self.generation
            self.gate_state = {"status": "running", "results": self.gate_state["results"]}
        threading.Thread(target=self._run_gates, args=(generation,), daemon=True).start()

    # -- the API -----------------------------------------------------------

    def state(self) -> dict:
        try:
            unpushed = self.repo.unpushed_commits()
        except GitError:
            unpushed = 0
        return {
            "branch": self.repo.git("branch", "--show-current"),
            "changes": [{**self.repo.pairs(f), "is_page": is_page(f)} for f in self.repo.changed_files()],
            "gates": self.gate_state,
            "can_undo": bool(self.undo),
            "can_push": self.can_push,
            "unpushed": unpushed,
        }

    def save(self, body: dict) -> dict:
        path = self.page_path(body.get("page"))
        edits = body.get("edits")
        if not isinstance(edits, list) or not all(
                isinstance(e, dict) and isinstance(e.get("n"), int) and isinstance(e.get("old"), str)
                and isinstance(e.get("new"), str) for e in edits):
            raise ApiError(400, "The save was not understood.")
        with self.lock:
            data = path.read_bytes()
            if _sha(data) != body.get("sha"):
                raise ApiError(409, STALE, code="stale")
            try:
                text = data.decode("utf-8")
                new = apply_edits(build_map(text, body["page"]), edits)
            except EditError as e:
                raise ApiError(409, e.message, code=e.code) from None
            if new != text:
                new_bytes = new.encode("utf-8")
                self._write(path, new_bytes)
                self.undo.append((body["page"], data, _sha(new_bytes)))
                self.start_gates()
        self.log(f"save {body['page']}: {len(edits)} edit(s) written")
        return {"ok": True}

    def undo_last(self, body: dict) -> dict:
        with self.lock:
            if not self.undo:
                raise ApiError(409, "There is no save to undo.")
            rel, before, after_sha = self.undo[-1]
            path = self.root / rel
            if not path.is_file() or _sha(path.read_bytes()) != after_sha:
                raise ApiError(409, f"{rel} has changed since that save, so it was left alone.")
            self._write(path, before)
            self.undo.pop()
            self.start_gates()
        self.log(f"undo: {rel} restored")
        return {"ok": True, "page": rel}

    def discard(self, body: dict) -> dict:
        rel = body.get("page")
        with self.lock:
            # Anything in the change list can be discarded: a fixer may have changed a file that is not a page.
            if not isinstance(rel, str) or rel not in self.repo.changed_files():
                raise ApiError(404, "That file has no saved changes.")
            self.repo.discard(rel)
            self.undo = [u for u in self.undo if u[0] != rel]
            self.start_gates()
        self.log(f"discard {rel}: saved changes thrown away")
        return {"ok": True}

    def fix(self, body: dict) -> dict:
        with self.lock:
            try:
                output = run_fix(self.root, str(body.get("gate")), self.gates)
            except ValueError as e:
                raise ApiError(400, str(e)) from None
            # A fixer may rewrite any page, so the saved bytes no longer describe a state worth returning to.
            self.undo.clear()
            self.start_gates()
        self.log(f"fix {body.get('gate')}: fixer ran")
        return {"ok": True, "output": output}

    def push(self, body: dict) -> dict:
        if not self.can_push:
            raise ApiError(409, "Push is off when the editor is started with --here.")
        self.log("push: started")
        with self.lock:
            self.generation += 1
            self.gate_state = {"status": "running", "results": self.gate_state["results"]}
            results = self._run_gates(self.generation) or []
            blocking = [dataclasses.asdict(r) for r in results if not r.ok and not r.warn_only and not r.was_failing]
            must = [g["label"] for g in blocking if g["must_pass"]]
            if must:
                raise ApiError(409, f"This has to pass before a pull request is opened: {', '.join(must)}.",
                               gates=blocking, forceable=False)
            if blocking and not body.get("force"):
                raise ApiError(409, "Some checks fail with these edits.", gates=blocking, forceable=True)
            try:
                out = self.repo.push()
            except GitError as e:
                raise ApiError(409, str(e)) from None
            self.undo.clear()
        self.log(f"push: pull request {'opened' if out['created'] else 'updated'} {out['url']}")
        return out


ROUTES = {"save": Editor.save, "undo": Editor.undo_last, "discard": Editor.discard, "fix": Editor.fix, "push": Editor.push}


class Handler(BaseHTTPRequestHandler):
    editor: Editor
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args) -> None:
        """Quiet: a page load is dozens of requests, and the terminal is for the editor's own messages."""

    # -- replies -----------------------------------------------------------

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        # No other site may show these pages in a frame and steer clicks onto the editor's buttons.
        self.send_header("Content-Security-Policy", "frame-ancestors 'self'")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        if status >= 400:
            # A refused request may have left its body unread. Closing stops that body being read as a new request.
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def _refuse(self, status: int, why: str) -> None:
        self._send(status, why.encode("utf-8"), "text/plain; charset=utf-8")

    # -- request checks ----------------------------------------------------

    def _own_hosts(self) -> tuple[str, str]:
        port = self.editor.port
        return f"127.0.0.1:{port}", f"localhost:{port}"

    def _host_ok(self) -> bool:
        hosts = self.headers.get_all("Host") or []
        return len(hosts) == 1 and hosts[0] in self._own_hosts()

    def _token_ok(self) -> bool:
        try:
            return secrets.compare_digest(self.headers.get("X-Site-Editor-Token", ""), self.editor.token)
        except TypeError:       # a header that is not ASCII
            return False

    def _body_length(self) -> int | None:
        """The declared length of the request body, or None when it cannot be trusted or is too long."""
        lengths = self.headers.get_all("Content-Length") or []
        if self.headers.get("Transfer-Encoding") is not None or len(lengths) > 1:
            return None
        if not lengths:
            return 0
        value = lengths[0].strip()
        if not (value.isascii() and value.isdigit()) or int(value) > MAX_BODY:
            return None
        return int(value)

    # -- GET ---------------------------------------------------------------

    def do_GET(self) -> None:
        if not self._host_ok():
            return self._refuse(403, "This server answers only at its own local address.")
        if self._body_length() != 0:
            return self._refuse(400, "This request carries a body, which a page request never does.")
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path.startswith("/__edit__/"):
            name = path[len("/__edit__/"):]
            if name in STATIC_FILES:
                return self._send(200, (STATIC / name).read_bytes(), STATIC_FILES[name])
            if name == "api/state":
                if not self._token_ok():
                    return self._refuse(403, "Missing or wrong editor token.")
                return self._json(200, self.editor.state())
            return self._refuse(404, "Not found.")
        rel = path.lstrip("/")
        if rel == "" or rel.endswith("/"):
            rel += "index.html"
        if not self.editor.tracked(rel):
            return self._refuse(404, "Not found.")
        data = (self.editor.root / rel).read_bytes()
        if is_page(rel):
            return self._send(200, self.editor.render(rel, data), "text/html; charset=utf-8")
        ctype = mimetypes.guess_type(rel)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        self._send(200, data, ctype)

    do_HEAD = do_GET

    # -- POST --------------------------------------------------------------

    def do_POST(self) -> None:
        length = self._body_length()
        if length is None:
            self.editor.log("refused a request whose length could not be trusted")
            return self._refuse(400, "The request's length is missing, unclear or too long.")
        raw = self.rfile.read(length)
        own_origins = tuple(f"http://{h}" for h in self._own_hosts())
        path = urllib.parse.urlsplit(self.path).path
        name = path[len(API):] if path.startswith(API) else ""
        if not self._host_ok() or not self._token_ok() or self.headers.get("Origin") not in own_origins \
                or self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.editor.log(f"refused a request that did not come from the editor's own page ({name or 'unknown'})")
            return self._refuse(403, "This request did not come from the editor.")
        route = ROUTES.get(name)
        if route is None:
            return self._refuse(404, "Not found.")
        try:
            body = json.loads(raw.decode("utf-8"))
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"error": "The request was not understood."})
        label = name + (f" {body['page']}" if name in ("save", "discard") and isinstance(body.get("page"), str) else "")
        try:
            result = route(self.editor, body)
        except ApiError as e:
            self.editor.log(f"{label}: refused ({e.payload['error']})")
            return self._json(e.status, e.payload)
        except GitError as e:
            self.editor.log(f"{label}: refused ({e})")
            return self._json(409, {"error": str(e)})
        except Exception as e:  # noqa: BLE001  a bug must show on the page and in the terminal, not vanish
            self.editor.log(f"{label}: failed ({type(e).__name__}: {e})")
            return self._json(500, {"error": f"The editor hit an error ({type(e).__name__}: {e}). Nothing more was done."})
        self._json(200, result)


class _Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address) -> None:
        """A browser closing a connection it no longer wants is routine, not an error worth a traceback."""
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)


def make_server(editor: Editor, port: int = 0) -> ThreadingHTTPServer:
    """A server for `editor` on 127.0.0.1. Port 0 asks the OS for a free one."""
    handler = type("EditorHandler", (Handler,), {"editor": editor})
    httpd = _Server(("127.0.0.1", port), handler)
    httpd.daemon_threads = True
    editor.port = httpd.server_address[1]
    return httpd


def main(args) -> int:
    start = Path.cwd()
    try:
        if args.here:
            root = Path(Repo(start).git("rev-parse", "--show-toplevel"))
            repo = Repo(root)
            status = "Editing this checkout in place. Push is off; use the edit worktree for that."
        else:
            root = ensure_worktree(start, Path(args.worktree).expanduser().resolve() if args.worktree else None)
            repo = Repo(root)
            status = repo.sync_to_main()
    except GitError as e:
        print(f"Could not start: {e}")
        return 1

    editor = Editor(root, repo, can_push=not args.here)
    editor.log = lambda message: print(f"  {time.strftime('%H:%M:%S')}  {message}", flush=True)
    httpd = None
    for port in range(args.port, args.port + 20):
        try:
            httpd = make_server(editor, port)
            break
        except OSError:
            continue
    if httpd is None:
        print(f"No free port between {args.port} and {args.port + 19}.")
        return 1

    url = f"http://127.0.0.1:{editor.port}/"
    print(f"Site editor: {url}")
    print(f"Editing:     {root}")
    print(f"Status:      {status}")
    print("Press Ctrl+C to stop.", flush=True)
    editor.start_gates()
    if not args.no_open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Saved edits stay in the worktree until you push or discard them.")
    finally:
        httpd.server_close()
    return 0
