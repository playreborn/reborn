"""Picks the process whose proxy log a run counts, by its image name
(experiment 59 in docs/shim/meanings.md).

`run.sh` counts the process of the first `[S_API]` line by default. Some
games start a helper that loads the Steam API before the game does:
Satisfactory's stub `FactoryGameSteam.exe` before
`FactoryGameSteam-Win64-Shipping.exe`, Cyberpunk 2077's `REDlauncher.exe`
before `Cyberpunk2077.exe` (experiment 58). With `EXE=<image name>`,
`run.sh` calls this script after the capture: it reads the process IDs
of the capture's lines (`dbwin.ps1`: `HH:MM:SS.mmm pid <n>: <text>`) in
order, asks Windows for each one's image name (`tasklist /FO CSV`, which
prints the full name; the table format cuts long names), prints one line
per process, and as its last line `chosen <pid> <image name>` for the
first process whose image name equals the wanted one (ignoring case), or
`chosen none`. It prints only process IDs and image names, never a path
or a text of the capture.

Usage: python -I tools/shim/pick_pid.py <run-live.txt> <image name>
       python -I tools/shim/pick_pid.py --self-check
(the second checks the parsing and the choice on made-up captures and
made-up tasklist output; it starts no process and reads no file)
"""
import csv
import re
import subprocess
import sys

PID = re.compile(r"^\S+ pid (\d+): ")


def capture_pids(text):
    """The distinct process IDs of the capture's lines, in order of first
    appearance."""
    out = []
    for line in text.splitlines():
        m = PID.match(line)
        if m and int(m.group(1)) not in out:
            out.append(int(m.group(1)))
    return out


def parse_tasklist(output, pid):
    """The image name in `tasklist /FO CSV /NH` output for `pid`, or None
    (no such process: tasklist then prints a localized notice, no CSV)."""
    for line in output.splitlines():
        if not line.startswith('"'):
            continue
        fields = next(csv.reader([line]))
        if len(fields) >= 2 and fields[1] == str(pid):
            return fields[0]
    return None


def image_name(pid):
    """The image name of a running process, or None."""
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True, errors="replace").stdout
    return parse_tasklist(out, pid)


def choose(pids, images, wanted):
    """The first process ID whose image name equals `wanted` (ignoring
    case), or None."""
    for pid in pids:
        image = images.get(pid)
        if image is not None and image.lower() == wanted.lower():
            return pid
    return None


def main(text, wanted, lookup=image_name):
    """Prints one line per process and the `chosen` line; returns the
    chosen process ID or None."""
    pids = capture_pids(text)
    images = {}
    for pid in pids:
        images[pid] = lookup(pid)
        print(f"S_API pid {pid}: {images[pid] or 'not running'}")
    chosen = choose(pids, images, wanted)
    print(f"chosen {chosen} {images[chosen]}" if chosen is not None else "chosen none")
    return chosen


def self_check():
    import contextlib
    import io

    capture = "\n".join([
        "12:31:30.100 launched",
        "12:31:47.200 pid 41120: [S_API] SteamAPI_Init(): Loaded 'C:\\made-up\\steamclient64.dll'",
        "12:31:47.300 pid 41120: [S_API] secret-text",
        "12:31:59.000 pid 57552: [S_API] SteamAPI_Init(): Loaded 'C:\\made-up\\steamclient64.dll'",
        "12:32:00.000 note pid 99: not a capture line",
    ])
    tasks = {
        41120: '"FactoryGameSteam.exe","41120","Console","1","12.345 K"\n',
        57552: '"FactoryGameSteam-Win64-Shipping.exe","57552","Console","1","9.876.543 K"\n',
    }
    missing = "INFORMATION: Es werden keine Aufgaben mit den angegebenen Kriterien ausgefuehrt.\n"

    def lookup(pid):
        return parse_tasklist(tasks.get(pid, missing), pid)

    cases = []

    def case(name, got, want):
        ok = got == want
        cases.append(ok)
        print(f"self-check '{name}': got {got!r}, expected {want!r} -> {'match' if ok else 'MISMATCH'}")

    case("capture pids in order, once each", capture_pids(capture), [41120, 57552])
    case("tasklist CSV, full long name", lookup(57552), "FactoryGameSteam-Win64-Shipping.exe")
    case("tasklist notice for a missing process", lookup(1), None)
    case("tasklist line of another pid", parse_tasklist(tasks[41120], 4112), None)

    def run(wanted, lookup_):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            got = main(capture, wanted, lookup_)
        return got, buffer.getvalue().splitlines()

    got, lines = run("FactoryGameSteam-Win64-Shipping.exe", lookup)
    case("the second process is chosen by name", (got, lines), (57552, [
        "S_API pid 41120: FactoryGameSteam.exe",
        "S_API pid 57552: FactoryGameSteam-Win64-Shipping.exe",
        "chosen 57552 FactoryGameSteam-Win64-Shipping.exe"]))
    got, lines = run("factorygamesteam.EXE", lookup)
    case("case is ignored, first match wins", (got, lines[-1]), (41120, "chosen 41120 FactoryGameSteam.exe"))
    got, lines = run("Cyberpunk2077.exe", lookup)
    case("no process of that name", (got, lines[-1]), (None, "chosen none"))
    got, lines = run("FactoryGameSteam-Win64-Shipping.exe", lambda pid: lookup(pid) if pid != 57552 else None)
    case("the wanted process is gone", (got, lines), (None, [
        "S_API pid 41120: FactoryGameSteam.exe",
        "S_API pid 57552: not running",
        "chosen none"]))
    got, lines = run("x.exe", lookup)
    case("nothing of the capture text is printed",
         any(t in line for line in lines for t in ("made-up", "secret-text", "Loaded")), False)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        got = main("12:00:00.000 launched\n", "x.exe", lookup)
    case("a capture without S_API lines", (got, buffer.getvalue().splitlines()), (None, ["chosen none"]))
    print("self-check:", "all cases as expected" if all(cases) else "FAILED")
    return all(cases)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if len(sys.argv) != 3:
        sys.exit(__doc__.split("\n\n")[0])
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        chosen = main(f.read(), sys.argv[2])
    sys.exit(0 if chosen is not None else 1)
