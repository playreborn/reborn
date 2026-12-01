"""Experiment 40 (docs/shim/meanings.md, loop iteration 21): the
ISteamClient positions SteamClient020 34, SteamClient021 32 and
SteamClient023 30, candidate SetWarningMessageHook. Candidate from
https://partner.steamgames.com/doc/api/ISteamClient (read 2026-12-01):
"void SetWarningMessageHook( SteamAPIWarningMessageHook_t pFunction )",
"Passing NULL unhooks".

Games (tools/shim/games.json):
  Cave Crawlers (2143030)          SteamClient020, position 34
  Bongo Cat (3419430)              SteamClient021, position 32
  Cartapli : Fold Quest (4314560)  SteamClient023, position 30

Needs READS (crates/shim-observe, ADR 0053 and 0058), added on the plan's
branch: (version, position, Read::Executable("rdx")) for the three rows
above. After each such call the proxy logs `after rdx: executable (in
steamclient64)`, `after rdx: executable (outside steamclient64)` or
`after rdx: not executable`; only the page protection is asked for, no
byte at the address is read. Without the entries W2 mismatches.

Assumptions (stated in the plan, as in experiment 31):
  A1  A bool, 8-, 16- or 32-bit argument (a handle, an enum, a uint16
      port included) arrives with the upper 32 bits of its 64-bit register
      zero (x64 zero-extends 32-bit register writes; an assumption about
      the compiled code, not from the page).
  A2  A register the game did not set for the call does not point into
      executable memory outside steamclient64 at the first call of every
      run.

Predictions, per game (V = the game's SteamClient version, N = its
position from the table above):
W0  The game asked for V (the first SteamClient version other than 017,
    observelog.first_steam_client).
W1  V position N is called at least once. The first call's rdx has
    non-zero upper 32 bits; every call's rdx is 0 or has non-zero upper
    32 bits; no call has a text at rdx, r8 or r9.
W2  The first call, and every call with a non-zero rdx, logged exactly
    `after rdx: executable (outside steamclient64)`; every call with rdx 0
    logged exactly `after rdx: not executable`.
W3  At least one call has non-zero upper 32 bits in r8.
W4  Every call returned (a rax line). The value is not predicted: the
    candidate returns nothing, so rax is whatever was left in it.

What each prediction rules out (every function of the page; the table in
meanings.md): the 22 GetISteam... accessors take a version text (W1: no
text anywhere; GetISteamUtils also a pipe handle in rdx, W1 under A1);
BReleaseSteamPipe, ConnectToGlobalUser, ReleaseUser (a handle first) and
SetLocalIPBinding (uint32 first) by W1 under A1; CreateSteamPipe,
BShutdownIfAllPipesClosed and GetIPCCallCount (no arguments) by W2 under
A2; CreateLocalUser (HSteamPipe *, EAccountType) by W3 under A1, and
also by W2 (its first argument points to data, not code). Only
SetWarningMessageHook is left, which W1 and W2 fit (a function, or NULL).
W2 cannot detect a false A2: a function without arguments called while rdx
still held a stale code pointer into the game's steam_api64 would match it
too, so a confirmation holds only under A1 and A2.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, one log per game, all
three needed. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes
starts.log) of the commit that holds the final plan text and this script;
the main session sets it before the runs. While it is None, every log is
rejected.

Prints only positions, counts and match/MISMATCH; no addresses, no
register values, no texts, no account data.

Usage: python tools/shim/experiments/040_client_warning_hook.py <log> <log> <log>
       python tools/shim/experiments/040_client_warning_hook.py --self-check
(the second runs made-up logs, written to a temporary folder, through
every check; no real log and no starts.log is read)
"""
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

GAMES = {
    2143030: ("Cave Crawlers", "SteamClient020", 34),
    3419430: ("Bongo Cat", "SteamClient021", 32),
    4314560: ("Cartapli : Fold Quest", "SteamClient023", 30),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 2, 51, 18)  # commit c5385af on loop/plan-21-warning-hook
# (plan after review, local committer time)
EXECUTABLE = "after rdx: executable (outside steamclient64)"
NOT_EXECUTABLE = "after rdx: not executable"


def verdict(ok):
    return "match" if ok else "MISMATCH"


def wide(value):
    """A value with non-zero upper 32 bits (not a 32-bit value under A1)."""
    return value is not None and value >> 32 != 0


def check(path, version, position, label):
    """W0 to W4 for one log; True if all match."""
    verdicts = []

    def say(point, ok, text):
        verdicts.append(ok)
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    asked = observelog.first_steam_client(path)
    say("W0", asked == version, f"asked for {asked}, expected {version}")

    hooks = [c for c in observelog.calls(path)
             if c.interface == version and c.position == position]
    first = hooks[0] if hooks else None
    first_wide = first is not None and wide(first.reg("rdx"))
    bad_rdx = [c for c in hooks if c.reg("rdx") is None or (c.reg("rdx") != 0 and not wide(c.reg("rdx")))]
    texts = [c for c in hooks if c.texts]
    nulls = [c for c in hooks if c.reg("rdx") == 0]
    say("W1", bool(hooks) and first_wide and not bad_rdx and not texts,
        f"{len(hooks)} calls of position {position} ({len(nulls)} with rdx 0), first rdx wide: "
        f"{first_wide}, {len(bad_rdx)} with a missing or 32-bit non-zero rdx, {len(texts)} with a text")

    def after_ok(c):
        expected = NOT_EXECUTABLE if c.reg("rdx") == 0 else EXECUTABLE
        return expected in c.extra

    bad_after = [c for c in hooks if not after_ok(c)]
    first_exec = first is not None and EXECUTABLE in first.extra
    say("W2", bool(hooks) and first_exec and not bad_after,
        f"first call executable outside steamclient64: {first_exec}, "
        f"{len(bad_after)} calls without the expected 'after rdx' line")

    wide_r8 = [c for c in hooks if wide(c.reg("r8"))]
    say("W3", bool(wide_r8), f"{len(wide_r8)} calls with a wide r8")

    unreturned = [c for c in hooks if c.rax is None]
    say("W4", bool(hooks) and not unreturned, f"{len(unreturned)} calls without a result line")

    ok = all(verdicts)
    print(f"{label}: {verdict(ok)}")
    return ok


def main(paths, app_of=observelog.app_of, start_of=observelog.start_of, plan=None):
    """Checks the logs; returns True if experiment 40 matched. `plan`
    defaults to PLAN_COMMITTED (the self-check passes its own)."""
    plan = PLAN_COMMITTED if plan is None else plan
    verdicts, seen = [], set()
    if plan is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        verdicts.append(False)
    if len({Path(p).resolve() for p in paths}) != len(paths):
        print("a log was given twice -> MISMATCH")
        verdicts.append(False)
    for path in paths:
        name, app = Path(path).name, app_of(path)
        if app not in GAMES or app in seen:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            verdicts.append(False)
            continue
        game, version, position = GAMES[app]
        started = start_of(path)
        if plan is None or started is None or started < plan:
            print(f"{name} ({game}): started {started}, before the plan commit {plan} -> MISMATCH")
            verdicts.append(False)
            continue
        seen.add(app)
        verdicts.append(check(path, version, position, f"{name} ({game})"))
    if seen != set(GAMES):
        print(f"{len(seen)} of {len(GAMES)} games with an accepted log -> MISMATCH")
        verdicts.append(False)
    ok = all(verdicts)
    print("experiment 40:", verdict(ok))
    return ok


def made_up_log(version, position, calls, other_version=None):
    """Lines of a made-up proxy log: CreateInterface for SteamClient017 and
    `version`, then the given calls of `position` as (rdx, r8, after line or
    None, returned). Values are small made-up numbers, not recordings."""
    asked = other_version or version
    lines = [
        '0 ms ThreadId(1) CreateInterface call 1 rcx=0x10 rdx=0x0 r8=0x0 r9=0x1 rcx->"SteamClient017"',
        '1 ms ThreadId(1) CreateInterface return 1 rax=0x20',
        f'2 ms ThreadId(1) CreateInterface call 2 rcx=0x10 rdx=0x0 r8=0x0 r9=0x1 rcx->"{asked}"',
        '3 ms ThreadId(1) CreateInterface return 2 rax=0x20',
        f'4 ms ThreadId(1) {version}#0 call 1 rcx=0x20 rdx=0x0 r8=0x0 r9=0x0',
        f'5 ms ThreadId(1) {version}#0 return 1 rax=0x1',
        f'6 ms ThreadId(1) {version}#12 call 1 rcx=0x20 rdx=0x1 r8=0x1 r9=0x30 r9->"SteamUtils009"',
        f'7 ms ThreadId(1) {version}#12 return 1 rax=0x40',
    ]
    for n, (rdx, r8, after, returned) in enumerate(calls, 1):
        ms = 10 + n
        p = f"{ms} ms ThreadId(1) {version}#{position}"
        lines.append(f"{p} call {n} rcx=0x20 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x5")
        if returned:
            lines.append(f"{p} return {n} rax=0x0")
            if after:
                lines.append(f"{p} return {n} {after}")
    return "\n".join(lines) + "\n"


def self_check():
    """Made-up logs through check() and main(); reads no real log."""
    hook, heap, small = 0x7ff0_0000_1000, 0x1f0_0000_2000, 0x15_0000
    good = [(hook, heap, EXECUTABLE, True), (0, 1, NOT_EXECUTABLE, True)]
    cases = [
        ("hook then NULL", good, True),
        ("hook only", [(hook, heap, EXECUTABLE, True)], True),
        ("no call", [], False),
        ("first call NULL", [(0, heap, NOT_EXECUTABLE, True), (hook, heap, EXECUTABLE, True)], False),
        ("a 32-bit rdx", [(hook, heap, EXECUTABLE, True), (0x1, heap, NOT_EXECUTABLE, True)], False),
        ("not executable", [(hook, heap, NOT_EXECUTABLE, True)], False),
        ("executable inside steamclient64",
         [(hook, heap, "after rdx: executable (in steamclient64)", True)], False),
        ("no after line", [(hook, heap, None, True)], False),
        ("NULL logged as executable", [(hook, heap, EXECUTABLE, True), (0, 1, EXECUTABLE, True)], False),
        ("no wide r8", [(hook, small, EXECUTABLE, True), (0, 1, NOT_EXECUTABLE, True)], False),
        ("did not return", [(hook, heap, EXECUTABLE, False)], False),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)

        def write(name, text):
            path = folder / name
            path.write_text(text, encoding="utf-8")
            return str(path)

        for at, (name, calls, expected) in enumerate(cases):
            path = write(f"case-{at}.log", made_up_log("SteamClient020", 34, calls))
            got = check(path, "SteamClient020", 34, f"self-check '{name}'")
            if got != expected:
                failed += 1
                print(f"self-check '{name}': got {got}, expected {expected} -> MISMATCH")
        path = write("version.log", made_up_log("SteamClient020", 34, good, other_version="SteamClient021"))
        if check(path, "SteamClient020", 34, "self-check 'other version'"):
            failed += 1
            print("self-check 'other version': matched, expected a mismatch -> MISMATCH")

        # main(): one log per game, the start times and duplicates.
        logs = {app: write(f"observe-{app}.log", made_up_log(v, n, [(hook, heap, EXECUTABLE, True)]))
                for app, (_, v, n) in GAMES.items()}
        apps = {Path(p).name: app for app, p in logs.items()}
        plan = datetime(2026, 12, 1, 12, 0, 0)
        late, early = datetime(2026, 12, 1, 13, 0, 0), datetime(2026, 12, 1, 11, 0, 0)

        def app_of(p):
            return apps.get(Path(p).name)

        def runs(paths, start, plan_time):
            return main(paths, app_of, lambda p: start, plan_time)

        all_three = list(logs.values())
        main_cases = [
            ("three fresh logs", all_three, late, plan, True),
            ("a log given twice", all_three + [all_three[0]], late, plan, False),
            ("two games only", all_three[:2], late, plan, False),
            ("started before the plan", all_three, early, plan, False),
            ("no start in starts.log", all_three, None, plan, False),
            ("unknown game", all_three + [write("observe-1.log", "")], late, plan, False),
        ]
        for name, paths, start, plan_time, expected in main_cases:
            print(f"self-check main '{name}':")
            got = runs(paths, start, plan_time)
            if got != expected:
                failed += 1
                print(f"self-check main '{name}': got {got}, expected {expected} -> MISMATCH")
        print("self-check main 'plan time not set':")
        if main(all_three, app_of, lambda p: late, None) and PLAN_COMMITTED is None:
            failed += 1
            print("self-check main 'plan time not set': matched, expected a mismatch -> MISMATCH")
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(0 if main(sys.argv[1:]) else 1)
