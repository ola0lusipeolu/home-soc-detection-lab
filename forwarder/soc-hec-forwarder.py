#!/usr/bin/env python3
"""Forward SSH journal entries to a privately reachable Splunk HEC."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time

CONFIG = Path("/etc/soc-hec-forwarder")
STATE = Path("/var/lib/soc-hec-forwarder/cursor")
URL = "https://REPLACE_WITH_MAC_TAILNET_ADDRESS:8088/services/collector/event"
JOURNAL = ["journalctl", "-u", "ssh.service", "-o", "json", "--no-pager", "--quiet"]


def checkpoint(cursor):
    temp = STATE.with_suffix(".tmp")
    with temp.open("w") as f:
        f.write(cursor + "\n")
        f.flush()
        os.fsync(f.fileno())
    temp.replace(STATE)


def initial_cursor():
    if STATE.exists():
        return STATE.read_text().strip()
    result = subprocess.check_output(JOURNAL + ["-n", "1"], text=True)
    rows = [json.loads(line) for line in result.splitlines() if line.strip()]
    if not rows:
        raise RuntimeError("No SSH journal entries available for initial cursor")
    cursor = rows[-1]["__CURSOR"]
    checkpoint(cursor)
    print("Initialized cursor; forwarding new SSH events only.", flush=True)
    return cursor


def payload(entry):
    epoch = int(entry["__REALTIME_TIMESTAMP"]) / 1_000_000
    stamp = dt.datetime.fromtimestamp(epoch, dt.timezone.utc).isoformat(timespec="microseconds")
    host = entry.get("_HOSTNAME", "raspberry-pi-4")
    ident = entry.get("SYSLOG_IDENTIFIER", "sshd")
    pid = entry.get("_PID", "")
    msg = entry["MESSAGE"]
    if isinstance(msg, list) and all(isinstance(x, int) for x in msg):
        msg = bytes(msg).decode("utf-8", errors="replace")
    label = f"{ident}[{pid}]" if pid else ident
    return json.dumps({"time": epoch, "host": host, "index": "soc_linux",
                       "sourcetype": "linux:ssh:journal",
                       "source": "ssh-journal-live",
                       "event": f"{stamp} {host} {label}: {msg}"})


def send(entry):
    pin = (CONFIG / "pin").read_text().strip()
    result = subprocess.run(
        ["curl", "-ksS", "--pinnedpubkey", pin, "--connect-timeout", "5",
         "--max-time", "15", "--fail-with-body",
         "-H", "@" + str(CONFIG / "headers"), "--data-binary", "@-", URL],
        input=payload(entry), text=True, capture_output=True,
    )
    try:
        return result.returncode == 0 and json.loads(result.stdout).get("code") == 0
    except (ValueError, AttributeError):
        return False


def main():
    cursor = initial_cursor()
    print("SSH forwarder running.", flush=True)
    while True:
        with subprocess.Popen(JOURNAL + ["--after-cursor", cursor],
                              stdout=subprocess.PIPE, text=True) as proc:
            for line in proc.stdout:
                if not line.strip():
                    continue
                entry = json.loads(line)
                while not send(entry):
                    print("HEC unavailable; retrying in 15 seconds.", flush=True)
                    time.sleep(15)
                cursor = entry["__CURSOR"]
                checkpoint(cursor)
                print("HEC accepted SSH journal event.", flush=True)
            if proc.wait() != 0:
                raise RuntimeError("journalctl failed; cursor preserved.")
        time.sleep(5)


if __name__ == "__main__":
    main()
