"""Flight recorder: every check, request timing, detection, booking step, websocket event and error
goes to logs/sessions/<start time>/events.jsonl, so any run can be replayed and explained afterwards
(`python -m uzrailbot report`). Passport numbers and full names are never written."""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import threading
import time
import traceback

from . import paths

KEEP_SESSIONS = 20
_BOT_TOKEN_RE = re.compile(r"\bbot\d+:[A-Za-z0-9_-]{20,}")


def scrub_secrets(text: str) -> str:
    return _BOT_TOKEN_RE.sub("bot<TOKEN>", str(text))


def _scrub_obj(val):
    if isinstance(val, str):
        return scrub_secrets(val)
    if isinstance(val, dict):
        return {k: _scrub_obj(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_scrub_obj(v) for v in val]
    return val


class SecretFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = scrub_secrets(str(record.msg))
        if record.args:
            if isinstance(record.args, dict):
                record.args = _scrub_obj(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(_scrub_obj(a) for a in record.args)
        if record.exc_info:
            record.exc_text = scrub_secrets("".join(traceback.format_exception(*record.exc_info)))
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = scrub_secrets(record.exc_text)
        return True


class Recorder:
    def __init__(self):
        self.lock = threading.Lock()
        self.f = None
        self.folder = None
        self.listeners = []          # e.g. the desktop app's Activity feed

    def open(self):
        root = paths.app_dir() / "logs" / "sessions"
        root.mkdir(parents=True, exist_ok=True)
        old = sorted(p for p in root.iterdir() if p.is_dir())
        for p in old[:-KEEP_SESSIONS]:
            for child in p.iterdir():
                child.unlink(missing_ok=True)
            p.rmdir()
        self.folder = root / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.f = open(self.folder / "events.jsonl", "a", encoding="utf-8", buffering=1)
        self.ev("session_start", pid=os.getpid())
        return self.folder

    def ev(self, kind: str, **data):
        if self.f is None:
            return
        now = time.time()
        row = {"t": dt.datetime.fromtimestamp(now).strftime("%H:%M:%S.%f")[:-3], "ts": round(now, 3), "kind": kind}
        row.update(_scrub_obj(data))
        line = json.dumps(row, ensure_ascii=False, default=str)
        with self.lock:
            try:
                self.f.write(line + "\n")
            except (OSError, ValueError):
                pass
        for fn in self.listeners:
            try:
                fn(row)
            except Exception:
                pass


rec = Recorder()
