"""ClaudeRunner - Fusion add-in that runs Python scripts dropped into a queue folder.

A background thread polls QUEUE every second. For each *.py (oldest first) it
fires a custom event; the handler runs on Fusion's main thread, executes the
script, writes OUT/<name>.log (first line OK or ERROR) and moves the script to
DONE/<timestamp>_<name>.py. No message boxes, never blocks the UI.
"""
import contextlib
import io
import os
import shutil
import threading
import time
import traceback

import adsk.core
import adsk.fusion  # noqa: F401  (made available to scripts via import)

ROOT = r'C:\Users\User\Documents\Claude\BLEash\Mech\fusion'
QUEUE = os.path.join(ROOT, 'queue')
OUT = os.path.join(ROOT, 'out')
DONE = os.path.join(ROOT, 'done')
EVENT_ID = 'ClaudeRunnerEvt'
POLL_S = 1.0
MIN_AGE_S = 1.0          # skip files still being written
SCRIPT_TIMEOUT_S = 900   # give up waiting on the handler after this

_app = None
_event = None
_handler = None
_thread = None
_stop = threading.Event()
_handled = threading.Event()


def _ensure_dirs():
    for d in (QUEUE, OUT, DONE):
        os.makedirs(d, exist_ok=True)


def _write_log(name, status, body):
    try:
        with open(os.path.join(OUT, os.path.splitext(name)[0] + '.log'), 'w', encoding='utf-8') as f:
            f.write('%s %s %s\n' % (status, name, time.strftime('%Y-%m-%d %H:%M:%S')))
            f.write(body)
    except Exception:
        pass


def _run_script(path):
    name = os.path.basename(path)
    buf = io.StringIO()
    log = []
    status = 'OK'
    try:
        with open(path, 'r', encoding='utf-8') as f:
            src = f.read()
        g = {
            '__name__': '__claude__',
            '__file__': path,
            'adsk': adsk,
            'app': _app,
            'ui': _app.userInterface,
            'LOG': log,
        }
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(compile(src, path, 'exec'), g)
    except Exception:
        status = 'ERROR'
        buf.write('\n' + traceback.format_exc())
    body = buf.getvalue()
    if log:
        body += '\n--- LOG ---\n' + '\n'.join(str(x) for x in log) + '\n'
    _write_log(name, status, body)
    try:
        dst = os.path.join(DONE, time.strftime('%Y%m%d-%H%M%S') + '_' + name)
        shutil.move(path, dst)
    except Exception:
        _write_log(name, 'ERROR', body + '\nCould not move script to done:\n' + traceback.format_exc())
        try:
            os.remove(path)
        except Exception:
            pass


class _Handler(adsk.core.CustomEventHandler):
    def notify(self, args):
        try:
            path = args.additionalInfo
            if path and os.path.isfile(path):
                _run_script(path)
        except Exception:
            try:
                _write_log('ClaudeRunner_internal.py', 'ERROR', traceback.format_exc())
            except Exception:
                pass
        finally:
            _handled.set()


def _next_script():
    try:
        now = time.time()
        files = []
        for n in os.listdir(QUEUE):
            p = os.path.join(QUEUE, n)
            if n.lower().endswith('.py') and os.path.isfile(p):
                m = os.path.getmtime(p)
                if now - m >= MIN_AGE_S:
                    files.append((m, p))
        files.sort()
        return files[0][1] if files else None
    except Exception:
        return None


def _loop():
    while not _stop.is_set():
        try:
            path = _next_script()
            if path:
                _handled.clear()
                _app.fireCustomEvent(EVENT_ID, path)
                if not _handled.wait(SCRIPT_TIMEOUT_S):
                    # Handler never ran: drop the script so we don't loop on it.
                    _write_log(os.path.basename(path), 'ERROR', 'Timed out waiting for Fusion main thread.\n')
                    try:
                        shutil.move(path, os.path.join(DONE, time.strftime('%Y%m%d-%H%M%S') + '_TIMEOUT_' + os.path.basename(path)))
                    except Exception:
                        pass
                continue
        except Exception:
            pass
        _stop.wait(POLL_S)


def run(context):
    global _app, _event, _handler, _thread
    try:
        _app = adsk.core.Application.get()
        _ensure_dirs()
        try:
            _app.unregisterCustomEvent(EVENT_ID)
        except Exception:
            pass
        _event = _app.registerCustomEvent(EVENT_ID)
        _handler = _Handler()
        _event.add(_handler)
        _stop.clear()
        _thread = threading.Thread(target=_loop, name='ClaudeRunner', daemon=True)
        _thread.start()
    except Exception:
        _write_log('ClaudeRunner_startup.py', 'ERROR', traceback.format_exc())


def stop(context):
    global _event, _handler, _thread
    try:
        _stop.set()
        _handled.set()
        if _thread is not None:
            _thread.join(2.0)
        if _event is not None and _handler is not None:
            _event.remove(_handler)
        if _app is not None:
            _app.unregisterCustomEvent(EVENT_ID)
    except Exception:
        pass
    _event = None
    _handler = None
    _thread = None
