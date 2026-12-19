"""Serve editable synthetic patient replays on this computer."""

import argparse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from export import write_outputs
from scenario import Profile, RANGES
from simulate import Case


ARTIFACTS = {
    "replay.html": "text/html; charset=utf-8",
    "plots.svg": "image/svg+xml",
    "actions.csv": "text/csv; charset=utf-8",
    "trace.csv": "text/csv; charset=utf-8",
    "transcript.md": "text/plain; charset=utf-8",
    "decision_table.md": "text/plain; charset=utf-8",
    "variables.md": "text/plain; charset=utf-8",
}
DEFAULT = "/case/default/replay.html"


class ReplayServer(HTTPServer):
    def __init__(self, port):
        super().__init__(("127.0.0.1", port), ReplayHandler)
        self.cases = OrderedDict()
        self.origin = f"http://127.0.0.1:{self.server_port}"

    def build(self, case_id, profile):
        with TemporaryDirectory(prefix="anesthesiology-case-") as scratch:
            out = Path(scratch)
            write_outputs(out, False, Case, profile, editable=True)
            artifacts = {name: (out / name).read_bytes() for name in ARTIFACTS}
        if len(self.cases) >= 8:
            self.cases.popitem(last=False)
        self.cases[case_id] = artifacts


class ReplayHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        # The editor is for local synthetic profiles. Keep requests out of logs.
        pass

    def redirect(self, path):
        self.send_response(303)
        self.send_header("Location", path)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            return self.redirect(DEFAULT)
        pieces = path.strip("/").split("/")
        if len(pieces) != 3 or pieces[0] != "case" or pieces[2] not in ARTIFACTS:
            return self.send_error(404)
        _, case_id, name = pieces
        if case_id == "default" and case_id not in self.server.cases:
            self.server.build(case_id, Profile())
        if case_id not in self.server.cases:
            return self.send_error(404, "Case expired. Return to the start page to run a new case.")
        self.server.cases.move_to_end(case_id)
        data = self.server.cases[case_id][name]
        self.send_response(200)
        self.send_header("Content-Type", ARTIFACTS[name])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/patients":
            return self.send_error(404)
        if self.headers.get("Origin") != self.server.origin:
            return self.send_error(403, "Open the editor at the local URL printed by the server.")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 1024:
                raise ValueError("Invalid patient form.")
            form = parse_qs(self.rfile.read(size).decode("utf-8"), max_num_fields=12)
            sex = form.get("sex", [""])[0]
            flags = {key: form.get(key, [""])[0] == "yes"
                     for key in ("family_hf", "reflux", "aspiration_risk")}
            urgency = form.get("urgency", [""])[0]
            values = {}
            for key, (label, *_bounds) in RANGES.items():
                try:
                    values[key] = float(form.get(key, [""])[0])
                except ValueError:
                    raise ValueError(f"Enter a numerical value for {label.lower()}.") from None
            profile = Profile(sex=sex, urgency=urgency, **flags, **values)
        except ValueError as error:
            return self.send_error(400, str(error))
        case_id = uuid4().hex
        self.server.build(case_id, profile)
        self.redirect(f"/case/{case_id}/replay.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ReplayServer(args.port) as server:
        print(f"Open {server.origin} to edit a patient profile. Press Ctrl-C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
