r"""Checks that the official client is signed in to the Reborn test account
before a run (ADR 0044: runs use a secondary test account; ADR 0055 stage
1: shadow comparisons need the official client and rebornd on the same
account). Experiment 38 found a run where they were not.

Sources of truth, both files the official client writes:
- `config\loginusers.vdf` in the Steam folder: one entry per account that
  signed in on this computer, with `AccountName` and a `timestamp` the
  client updates at each sign-in. The entry with the newest timestamp is
  the account signed in last. (The registry value
  `HKCU\Software\Valve\Steam\ActiveProcess\ActiveUser` is not used: inside
  the Claude desktop app the registry is virtualized and showed a stale
  value.)
- The official client must be running (`steam.exe`), else a fresh start
  could sign in another account.
The newest entry must be the test account (name starting `reborn_dev`),
and, if Reborn's shadow cloud folder exists (`shadow-cloud/<account ID>`,
filled by rebornd with the stored test login), its account ID must be
that entry's.

Prints only yes/no lines, never an ID, number or name.
Exit code 0 when all checks pass, 1 otherwise.
Usage: python -I tools/shim/check_account.py
"""
import os
import re
import subprocess
import sys

TEST_PREFIX = "reborn_dev"
STEAM = r"C:\Program Files (x86)\Steam"


def steam_running():
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq steam.exe", "/NH"],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "steam.exe" in out.lower()


def reborn_accounts():
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Reborn", "data", "shadow-cloud")
    try:
        return {int(d) for d in os.listdir(base) if d.isdigit()}
    except OSError:
        return set()


def main():
    if not steam_running():
        print("official client running: no -> STOP")
        return 1
    try:
        with open(STEAM + r"\config\loginusers.vdf", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        print("official client accounts: loginusers.vdf not readable -> STOP")
        return 1
    entries = []
    for steam_id, body in re.findall(r'"(\d{17})"\s*\{(.*?)\}', text, re.S):
        name = re.search(r'"AccountName"\s*"([^"]*)"', body)
        stamp = re.search(r'"timestamp"\s*"(\d+)"', body, re.I)
        if name and stamp:
            entries.append((int(stamp.group(1)), name.group(1), int(steam_id) & 0xFFFFFFFF))
    if not entries:
        print("official client accounts: none found -> STOP")
        return 1
    _, name, account = max(entries)
    if not name.startswith(TEST_PREFIX):
        print("account signed in last: NOT the test account -> STOP")
        return 1
    reborn = reborn_accounts()
    if reborn and account not in reborn:
        print("account signed in last: a test account, but not Reborn's -> STOP")
        return 1
    print("account signed in last: the test account" + (", same as Reborn's" if reborn else "") + " -> ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
