import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "rlog"
FLAG = ROOT / "timer.json"
INTERVAL = 15 * 60


def current():
    if os.name != "nt" and FLAG.exists():
        data = json.loads(FLAG.read_text())
        if data["until"] > time.time():
            try:
                os.kill(data["pid"], 0)
                return data
            except ProcessLookupError:
                pass
    return None


def tick(now, due, until):
    if now >= until:
        return False, None
    if now < due:
        return False, due
    return now - due < 60, now + INTERVAL


def notification():
    if os.name == "nt":
        raise SystemExit("Desktop reminders require macOS or Linux.")
    if sys.platform == "darwin":
        return [
            "/usr/bin/osascript",
            "-e",
            'display notification "What are you working on and why?" with title "Work log"',
        ]
    if shutil.which("notify-send"):
        return ["notify-send", "Work log", "What are you working on and why?"]
    raise SystemExit("Install notify-send for desktop reminders on this system.")


def run(token):
    due = None
    while True:
        data = current()
        if not data or data["token"] != token:
            return
        now = time.time()
        notify, due = tick(now, due or data["next"], data["until"])
        if due is None:
            return
        if notify:
            subprocess.run(notification(), timeout=15)
        time.sleep(min(10, due - now))


def control(args):
    if args == ["off"]:
        FLAG.unlink(missing_ok=True)
        print("Timer off.")
        return
    data = current()
    if args == ["status"] or data:
        print(
            "Timer on until " + dt.datetime.fromtimestamp(data["until"]).strftime("%H:%M")
            if data
            else "Timer off."
        )
        return
    if len(args) > 2:
        raise SystemExit("Usage: rlog on [HH:MM]")
    now = dt.datetime.now()
    try:
        end = dt.datetime.strptime(args[1] if len(args) == 2 else "18:00", "%H:%M").time()
    except ValueError:
        raise SystemExit("Use local 24-hour time, e.g. rlog on 19:30")
    until = dt.datetime.combine(now.date(), end).timestamp()
    if until <= now.timestamp() + INTERVAL:
        raise SystemExit("Set a later end time today, e.g. rlog on 21:00")
    notification()
    token = uuid.uuid4().hex
    with (ROOT / "timer.log").open("a") as log:
        proc = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), token],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
            env={
                k: os.environ[k]
                for k in (
                    "HOME",
                    "PATH",
                    "XDG_STATE_HOME",
                    "DISPLAY",
                    "XDG_RUNTIME_DIR",
                    "DBUS_SESSION_BUS_ADDRESS",
                    "WAYLAND_DISPLAY",
                )
                if k in os.environ
            },
        )
    data = dict(token=token, pid=proc.pid, until=until, next=now.timestamp() + INTERVAL)
    tmp = ROOT / token
    tmp.write_text(json.dumps(data))
    tmp.replace(FLAG)
    print(f"Timer on every 15 minutes until {end:%H:%M} local time. Use rlog off to stop.")


if __name__ == "__main__":
    time.sleep(1)
    run(sys.argv[1])
