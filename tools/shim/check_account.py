r"""Checks that the official client is signed in to the Reborn test account
before a run (ADR 0044: runs use a secondary test account; ADR 0055 stage
1: shadow comparisons need the official client and rebornd on the same
account). Experiment 38 found a run where they were not.

The official client's active account is `ActiveUser` under
HKCU\Software\Valve\Steam\ActiveProcess (0 when nobody is signed in);
`config\loginusers.vdf` in the Steam folder maps each signed-in-before
Steam ID to its account name. The test account's name starts with
`reborn_dev`. Prints only yes/no lines, never an ID, number or name.

Exit code 0 when the active account is the test account, 1 otherwise.
Usage: python -I tools/shim/check_account.py
"""
import re
import sys
import winreg

TEST_PREFIX = "reborn_dev"


def steam_folder():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        path, _ = winreg.QueryValueEx(key, "SteamPath")
        return path
    except OSError:
        return r"C:\Program Files (x86)\Steam"


def main():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess")
        active, _ = winreg.QueryValueEx(key, "ActiveUser")
    except OSError:
        print("official client account: not readable -> STOP")
        return 1
    if not active:
        print("official client account: nobody signed in -> STOP")
        return 1
    try:
        with open(steam_folder() + r"\config\loginusers.vdf", encoding="utf-8",
                  errors="replace") as f:
            text = f.read()
    except OSError:
        print("official client account: loginusers.vdf not readable -> STOP")
        return 1
    for steam_id, body in re.findall(r'"(\d{17})"\s*\{(.*?)\}', text, re.S):
        if int(steam_id) & 0xFFFFFFFF != active:
            continue
        name = re.search(r'"AccountName"\s*"([^"]*)"', body)
        if name and name.group(1).startswith(TEST_PREFIX):
            print("official client account: the test account -> ok")
            return 0
        print("official client account: NOT the test account -> STOP")
        return 1
    print("official client account: not in loginusers.vdf -> STOP")
    return 1


if __name__ == "__main__":
    sys.exit(main())
