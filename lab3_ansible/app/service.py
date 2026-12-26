"""Управление локальным процессом Waitress без системных привилегий."""

import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PID = DATA / "server.pid"
opener = build_opener(ProxyHandler({}))


def status(port):
    """Не останавливать посторонний процесс, даже если его PID совпал."""
    try:
        with opener.open(f"http://127.0.0.1:{port}/health", timeout=3) as response:
            state = json.load(response)
    except URLError as error:
        if isinstance(error.reason, ConnectionRefusedError):
            return None
        raise RuntimeError(f"Порт {port} занят или сервер не отвечает.") from error
    if state.get("app") != "notes-forms" or not PID.exists():
        raise RuntimeError(f"Порт {port} занят другим приложением.")
    pid = int(PID.read_text())
    if pid <= 1 or state.get("pid") != pid:
        raise RuntimeError("Идентификатор сервера не совпал, остановка отменена.")
    return pid


def manage(action, port):
    pid = status(port)
    if pid and action == "start":
        return "running"
    if pid:
        os.kill(pid, signal.SIGTERM)
        for _ in range(60):
            time.sleep(0.1)
            try:
                if status(port) is None:
                    break
            except (OSError, RuntimeError):
                continue
        else:
            raise RuntimeError("Сервер не завершил работу вовремя.")
        PID.unlink(missing_ok=True)
    if action == "stop":
        return "stopped" if pid else "absent"
    with (DATA / "server.log").open("ab") as log:
        proc = subprocess.Popen(
            [sys.executable, "-B", "web.py", str(DATA / "forms.sqlite3"), str(port)],
            cwd=ROOT / "app", stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True, close_fds=True,
        )
    PID.write_text(str(proc.pid))
    for _ in range(100):
        if proc.poll() is not None:
            break
        time.sleep(0.1)
        if status(port) == proc.pid:
            return "started"
    if proc.poll() is None:
        proc.terminate()
    raise RuntimeError(f"Не удалось запустить приложение. Журнал: {DATA / 'server.log'}")


if __name__ == "__main__":
    os.umask(0o077)
    command, port = sys.argv[1:]
    if command not in ("start", "restart", "stop"):
        sys.exit("Допустимы start, restart, stop.")
    with (DATA / "service.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print(manage(command, int(port)))
