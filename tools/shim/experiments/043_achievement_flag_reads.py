"""Experiment 43 (docs/shim/meanings.md, "Experiment 43", loop iteration
24): what `STEAMUSERSTATS_INTERFACE_VERSION013` position 5 and
`STEAMUSERSTATS_INTERFACE_VERSION012` position 6 write at the address in
`r8` (candidate `GetAchievement`).

The proxy logs, for both positions (READS, ADR 0043 and 0053), the first
16 bytes at the address `r8` held, after the call returns:

  "<ms> ms ThreadId(<t>) <interface>#<p> return <n> after r8->[aabbccdd eeff0011 ...]"

Games and runs: Cartapli : Fold Quest (4314560, 013 position 5) and One's
Own Exile (3086720, 012 position 6) two consecutive runs each (run A and
run B), Fallout Shelter (588430, 012 position 6) one run.

Checks, P being the game's position, "a call returning 1" a call of P
whose result line says rax=0x1:

C0  (every log) every position of every STEAMUSERSTATS interface has fewer
    than 50 logged calls (the proxy logs the first 50 calls of a position
    one by one). For the two runs of a game: their starts in starts.log
    differ and no other start of that game lies between them.
C1  (CA, OE) P is called; every call has a text at rdx and an rdx with
    non-zero upper 32 bits, no text at r8, an r8 of at least 0x10000 with
    non-zero upper 32 bits, and returns 0 or 1; every call returning 1
    has an "after r8" line with 16 bytes.
    (FS) P is called; at least one call has a text at rdx; every call has
    no text at r8, an r8 of at least 0x10000 with non-zero upper 32 bits,
    and returns 0 or 1.
C2  (CA, OE) before the first call of P, every logged call of a
    STEAMUSERSTATS interface is one of the game's allowed positions
    (CA: 013 15; OE: 012 0, 14 and 15), and at least one call of P
    returns 1.
C3  (CA, OE) byte 0 after every call returning 1 is 0 or 1.
C5  (CA, OE; both runs) linked names: a name X given to P in both runs,
    given to no other logged call in either run, whose first call of P
    returns 1 in both runs with an "after r8" line. At least one linked
    name; byte 0 for every linked name equal in both runs (else
    MISMATCH); decided ("match") when for at least one linked name bytes
    1..3 differ between the runs, else "not decided".
C6  (CA, OE; either run) at one address in r8, a call returning 1 with
    byte 0 = 0 and a later call returning 1 with byte 0 = 1, and no call
    of another position or interface between them that got that address
    in rdx, r8 or r9: "match"; else "not decided".
C7  (CA, FS) at least one call of P with 0 < r9 < 0x10000.

Reading (fixed in meanings.md before the runs): an interface matches when
every check of its games matches; it is "not decided" when only C5 or C6
(or both) are "not decided" and nothing is a MISMATCH.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, as many logs per game as
named above. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text; it is set in a follow-up
commit. While it is None, every log is rejected.

Never prints a name, a byte, an address or a register value; only
counts, yes/no and match / not decided / MISMATCH.

Usage: python tools/shim/experiments/043_achievement_flag_reads.py <log>...
       python tools/shim/experiments/043_achievement_flag_reads.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder through every check and through the log checks of main)
"""
import contextlib
import io
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

V12 = "STEAMUSERSTATS_INTERFACE_VERSION012"
V13 = "STEAMUSERSTATS_INTERFACE_VERSION013"
STATS = "STEAMUSERSTATS_INTERFACE_VERSION"
LOG_FIRST = 50  # crates/shim-observe/src/proxy.rs, LOG_FIRST

CA, OE, FS = 4314560, 3086720, 588430
# app ID: (name, interface, position, runs, checks)
GAMES = {
    CA: ("Cartapli : Fold Quest", V13, 5, 2, ("C1", "C2", "C3", "C5", "C6", "C7")),
    OE: ("One's Own Exile", V12, 6, 2, ("C1", "C2", "C3", "C5", "C6")),
    FS: ("Fallout Shelter", V12, 6, 1, ("C1 shape", "C7")),
}
ALLOWED_BEFORE = {
    CA: {(V13, 15)},
    OE: {(V12, 0), (V12, 14), (V12, 15)},
}
PLAN_COMMITTED = datetime(2026, 12, 1, 3, 45, 13)  # commit b6a34c1 on loop/plan-24-userstats-reads (plan after review, local committer time)

AFTER = re.compile(r"after r8->\[([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8})\]")
MATCH, UNDECIDED, MISMATCH = "match", "not decided", "MISMATCH"


def verdict(ok):
    return MATCH if ok else MISMATCH


def after_bytes(call):
    """The 16 bytes of the call's "after r8" line, or None."""
    for extra in call.extra:
        m = AFTER.fullmatch(extra)
        if m:
            return bytes.fromhex("".join(m.groups()))
    return None


def pointer(value):
    """An address a game passes for a function to write through (A3),
    with non-zero upper 32 bits (no 8- to 32-bit value, A1)."""
    return value is not None and value >= 0x10000 and value >> 32 != 0


def targets(calls, app):
    _, interface, position, _, _ = GAMES[app]
    return [c for c in calls if c.interface == interface and c.position == position]


def check_run(calls, label, app):
    """The single-run checks of one log; returns {check: verdict}."""
    _, interface, position, _, checks = GAMES[app]
    out = {}
    target = targets(calls, app)
    counts = Counter((c.interface, c.position) for c in calls if c.interface.startswith(STATS))
    most = max(counts.values(), default=0)
    out["C0"] = verdict(most < LOG_FIRST)
    print(f"{label} C0: at most {most} logged calls of one STEAMUSERSTATS position -> {out['C0']}")

    returned_one = [c for c in target if c.rax == 1]
    if "C1" in checks:
        good = sum(1 for c in target
                   if "rdx" in c.texts and pointer(c.reg("rdx")) and "r8" not in c.texts
                   and pointer(c.reg("r8")) and c.rax in (0, 1))
        with_after = sum(1 for c in returned_one if after_bytes(c) is not None)
        out["C1"] = verdict(bool(target) and good == len(target) and with_after == len(returned_one))
        print(f"{label} C1: {good} of {len(target)} calls of {interface[-3:]} #{position} with a name, "
              f"an output address and result 0 or 1; {with_after} of {len(returned_one)} returning 1 "
              f"with 16 bytes after -> {out['C1']}")
    if "C1 shape" in checks:
        named = sum(1 for c in target if "rdx" in c.texts)
        good = sum(1 for c in target if "r8" not in c.texts and pointer(c.reg("r8")) and c.rax in (0, 1))
        out["C1"] = verdict(bool(target) and named >= 1 and good == len(target))
        print(f"{label} C1: {len(target)} calls of {interface[-3:]} #{position}, {named} with a name, "
              f"{good} with an output address and result 0 or 1 -> {out['C1']}")
    if "C2" in checks:
        wanted = set(id(c) for c in target)
        first = next((i for i, c in enumerate(calls) if id(c) in wanted), None)
        before = [] if first is None else [c for c in calls[:first] if c.interface.startswith(STATS)]
        other = sum(1 for c in before if (c.interface, c.position) not in ALLOWED_BEFORE[app])
        out["C2"] = verdict(first is not None and other == 0 and bool(returned_one))
        print(f"{label} C2: {len(before)} STEAMUSERSTATS calls before the first, {other} of another "
              f"position; {len(returned_one)} calls returning 1 -> {out['C2']}")
    if "C3" in checks:
        flags = [after_bytes(c) for c in returned_one]
        flags = [a for a in flags if a is not None]
        ok = sum(1 for a in flags if a[0] in (0, 1))
        out["C3"] = verdict(bool(flags) and ok == len(flags))
        print(f"{label} C3: byte 0 is 0 or 1 after {ok} of {len(flags)} calls returning 1 -> {out['C3']}")
    if "C6" in checks:
        out["C6"] = MATCH if zero_then_one(calls, target) else UNDECIDED
        print(f"{label} C6 (this run): a 0 and later a 1 at the same address: "
              f"{'yes' if out['C6'] == MATCH else 'no'}")
    if "C7" in checks:
        small = sum(1 for c in target if c.reg("r9") is not None and 0 < c.reg("r9") < 0x10000)
        out["C7"] = verdict(small >= 1)
        print(f"{label} C7: {small} calls with a small non-zero r9 (no pointer) -> {out['C7']}")
    return out


def zero_then_one(calls, target):
    """A call returning 1 with byte 0 = 0 and a later one with byte 0 = 1 at
    the same r8, with no other call between that got that address."""
    wanted = set(id(c) for c in target)
    zero_at = set()
    for c in calls:
        if id(c) not in wanted:
            for register in ("rdx", "r8", "r9"):
                zero_at.discard(c.reg(register))
            continue
        after = after_bytes(c)
        if c.rax != 1 or after is None:
            continue
        address = c.reg("r8")
        if after[0] == 0:
            zero_at.add(address)
        elif after[0] == 1 and address in zero_at:
            return True
    return False


def first_by_name(target):
    out = {}
    for c in target:
        out.setdefault(c.texts.get("rdx"), c)
    out.pop(None, None)
    return out


def check_pair(calls_a, calls_b, label, app):
    """C5 over runs A and B of one game; returns its verdict."""
    target_a, target_b = targets(calls_a, app), targets(calls_b, app)
    wanted = set(id(c) for c in target_a + target_b)
    elsewhere = set(t for c in calls_a + calls_b if id(c) not in wanted for t in c.texts.values())
    first_a, first_b = first_by_name(target_a), first_by_name(target_b)
    linked = []
    for x in first_a.keys() & first_b.keys():
        a, b = first_a[x], first_b[x]
        if x in elsewhere or a.rax != 1 or b.rax != 1:
            continue
        bytes_a, bytes_b = after_bytes(a), after_bytes(b)
        if bytes_a is not None and bytes_b is not None:
            linked.append((bytes_a, bytes_b))
    flipped = sum(1 for a, b in linked if a[0] != b[0])
    differ = sum(1 for a, b in linked if a[0] == b[0] and a[1:4] != b[1:4])
    if not linked or flipped:
        result = MISMATCH
    else:
        result = MATCH if differ else UNDECIDED
    print(f"{label} C5: {len(linked)} linked names, byte 0 differs between the runs for {flipped}, "
          f"bytes 1..3 differ (byte 0 equal) for {differ} -> {result}")
    return result


def starts_between(app, earlier, later):
    """Starts of `app` in starts.log strictly between two start times."""
    try:
        lines = open(observelog.log_dir() / "starts.log", encoding="utf-8").read().splitlines()
    except OSError:
        return None
    found = 0
    for line in lines:
        p = line.split()
        if len(p) == 4 and p[2] == "start" and p[3] == str(app):
            at = datetime.strptime(p[0] + " " + p[1], "%Y-%m-%d %H:%M:%S")
            if earlier < at < later:
                found += 1
    return found


def check_game(paths, app):
    """Every check of one game's accepted logs; returns {check: verdict}."""
    name = GAMES[app][0]
    runs = sorted(paths, key=lambda p: observelog.start_of(p))
    results, calls = [], []
    for path in runs:
        label = f"{Path(path).name} ({name})"
        calls.append(observelog.calls(path))
        results.append(check_run(calls[-1], label, app))
    merged = {}
    for check in results[0]:
        values = [r[check] for r in results]
        if check == "C6":
            merged[check] = MATCH if MATCH in values else UNDECIDED
        else:
            merged[check] = MATCH if all(v == MATCH for v in values) else MISMATCH
    if len(runs) == 2:
        label = f"{name} runs A and B"
        t_a, t_b = observelog.start_of(runs[0]), observelog.start_of(runs[1])
        between = starts_between(app, t_a, t_b)
        ok = t_a < t_b and between == 0
        print(f"{label} C0: starts differ: {'yes' if t_a < t_b else 'no'}, "
              f"other starts between: {between} -> {verdict(ok)}")
        if not ok:
            merged["C0"] = MISMATCH
        merged["C5"] = check_pair(calls[0], calls[1], label, app)
        print(f"{label} C6: {merged['C6']}")
    return merged


def interface_result(per_game):
    """match, not decided or MISMATCH over the games of one interface."""
    values = [v for checks in per_game for v in checks.values()]
    if not values or MISMATCH in values:
        return MISMATCH
    return UNDECIDED if UNDECIDED in values else MATCH


def main(paths):
    """Checks the logs; prints and returns the experiment's result."""
    clean = True
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        clean = False
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            clean = False
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES or len(accepted[app]) >= GAMES[app][3]:
            print(f"{name}: game {app} not expected or given too often -> MISMATCH")
            clean = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            clean = False
            continue
        accepted[app].append(path)
    lacking = [app for app in GAMES if len(accepted[app]) != GAMES[app][3]]
    if lacking:
        print(f"{len(lacking)} of the three games lack accepted logs -> MISMATCH")
        clean = False
    per_game = {app: check_game(accepted[app], app) for app in GAMES if len(accepted[app]) == GAMES[app][3]}
    results = {}
    for interface, position, apps in ((V13, 5, (CA,)), (V12, 6, (OE, FS))):
        got = [per_game[app] for app in apps if app in per_game]
        result = interface_result(got) if clean and len(got) == len(apps) else MISMATCH
        results[interface] = result
        print(f"{interface} position {position}: {result}")
    if all(r == MATCH for r in results.values()):
        final = MATCH
    elif MISMATCH in results.values():
        final = MISMATCH
    else:
        final = UNDECIDED
    print("experiment 43:", final)
    return final


# --- self-check -------------------------------------------------------------

LEFTOVER_A = bytes.fromhex("a5ddca") + bytes.fromhex("f4010000e4f96bfafc7f0000")
LEFTOVER_B = bytes.fromhex("31c2a9") + bytes.fromhex("0b020000a07c11fbfc7f0000")


def line_pair(ms, interface, position, number, rdx, r8, r9, text=None, rax=1, after=None, r8_text=None):
    """Made-up call and return lines in the proxy's format."""
    p = f"{ms} ms ThreadId(1) {interface}#{position}"
    texts = (f' rdx->"{text}"' if text else "") + (f' r8->"{r8_text}"' if r8_text else "")
    out = [f"{p} call {number} rcx=0x1 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x{r9:x}{texts}",
           f"{p} return {number} rax=0x{rax:x}"]
    if after is not None:
        groups = " ".join(after[i:i + 4].hex() for i in range(0, 16, 4))
        out.append(f"{p} return {number} after r8->[{groups}]")
    return out


CA_NAMES = ["CLEAR_TUTORIAL_X", "DECKED_X", "TEARABLE_X", "INTO_X", "PAPER_X"]
OE_NAMES = ["Adornments", "Collectable", "DrowningPast", "FireBranding"]


def ca_log(flags, leftover, results=None, before=(), r9_small=True, r8_text=None, extra_between=False,
           flag_byte=None):
    """A Cartapli-like log: 013 15, then the calls of 013 5."""
    results = results or [1] * len(flags)
    out = line_pair(90, V13, 15, 1, 0x1100001265f92ab, 0x2a44cca5f40, 0x18, rax=0x307ae0ade012dc69)
    for i, (pos, number) in enumerate(before):
        out += line_pair(100 + i, V13, pos, number, 0x1, 0x0, 0x0, rax=0x1f289cd8e08651b2)
    r8 = 0xeffd6ee3e0
    for i, (x, flag, rax) in enumerate(zip(CA_NAMES, flags, results), 1):
        if extra_between and i == len(flags):
            out += line_pair(1200, "SteamUtils010", 13, 1, 0x1, r8, 0x10)
        r9 = len(x) + 1 if r9_small else 0x7ffdaa42de40
        first = flag if flag_byte is None else flag_byte
        after = bytes([first]) + leftover if rax == 1 else None
        out += line_pair(1300 + i, V13, 5, i, 0x2a694dfe6a0 + 0x40 * i, r8, r9, x, rax, after, r8_text)
    return out


def oe_log(flags, leftover):
    """A One's Own Exile-like log: 012 0, 14, then 15 and 6 alternating."""
    out = line_pair(62, V12, 0, 1, 0x1, 0x1f71740b1c0, 0x18)
    out += line_pair(62, V12, 14, 1, 0x1, 0xee7c7fe590, 0xee7c7fe780, rax=len(flags))
    for i, (x, flag) in enumerate(zip(OE_NAMES, flags)):
        out += line_pair(63, V12, 15, i + 1, i, i, 0xee7c7fe750, rax=0x1f7e6e20122 + i)
        out += line_pair(63, V12, 6, i + 1, 0x1f7e5472c10 + 0x30 * i, 0xee7c7fe3a0,
                         0x1f7e5472c08 + 0x30 * i, x, 1, bytes([flag]) + leftover)
    return out


def fs_log(r9_small=True, calls=3):
    """A Fallout Shelter-like log: 012 0, 23, then 6 (result 0) and 2."""
    out = line_pair(95, V12, 0, 1, 0x18, 0x17978e9c870, 0x2)
    out += line_pair(96, V12, 23, 1, 0x1796163c6d0, 0x6c, 0x6c, "Rooms", rax=0xad91a3eb3ed0d62a)
    for i in range(1, calls + 1):
        name = f"TotalThing{i}"
        r9 = len(name) + 1 if r9_small else 0x7ffdaa42ddd4
        out += line_pair(377 + i, V12, 6, i, 0x1797823c910 + i, 0x10ad15dfa0, r9, name, 0,
                         bytes(16))
        out += line_pair(377 + i, V12, 2, i, 0x179780279a0 + i, 0x10ad15e0c8, r9, name, 1)
    return out


def self_check():
    """Runs made-up logs through every check and through main's log checks
    in a temporary folder (LOCALAPPDATA pointed there, restored after)."""
    global PLAN_COMMITTED
    saved_env, saved_plan = os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LOCALAPPDATA"] = tmp
        folder = observelog.log_dir()
        folder.mkdir(parents=True)
        starts = []

        def record(name, app, at, lines):
            """Writes a log and its start and log lines; returns its path."""
            (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
            starts.append(f"{at} start {app}")
            starts.append(f"{at[:-2]}{int(at[-2:]) + 30:02d} log {app} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
            return str(folder / name)

        def run(paths):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                final = main(paths)
            return final, buffer.getvalue().splitlines()

        # Good logs: a 0 and later a 1 at one address, leftovers differing
        # between the runs.
        good = {
            "ca_a": record("observe-101.log", CA, "2030-01-01 10:00:00", ca_log([0, 1, 0, 1, 0], LEFTOVER_A)),
            "oe_a": record("observe-102.log", OE, "2030-01-01 10:02:00", oe_log([0, 0, 1, 0], LEFTOVER_A)),
            "fs": record("observe-103.log", FS, "2030-01-01 10:04:00", fs_log()),
            "ca_b": record("observe-104.log", CA, "2030-01-01 10:06:00", ca_log([0, 1, 0, 1, 0], LEFTOVER_B)),
            "oe_b": record("observe-105.log", OE, "2030-01-01 10:08:00", oe_log([0, 0, 1, 0], LEFTOVER_B)),
        }
        early = record("observe-106.log", CA, "2029-12-31 09:00:00", ca_log([0, 1, 0, 1, 0], LEFTOVER_A))
        other_game = record("observe-107.log", 999, "2030-01-01 10:10:00", fs_log())
        all_good = [good[k] for k in ("ca_a", "ca_b", "oe_a", "oe_b", "fs")]

        def failing(printed):
            """A check line that is not a match: '-> MISMATCH', '-> not
            decided' or a game's C6 summary 'not decided'."""
            return (printed.endswith("-> MISMATCH") or printed.endswith("-> not decided")
                    or printed.endswith(" C6: not decided"))

        def expect(case, paths, final, line=None, exact=None):
            """main's result must be `final` and `line` must be printed;
            with `exact`, every line of it must be printed and the failing
            check lines must be exactly the failing lines of it."""
            got, lines = run(paths)
            ok = got == final and (line is None or line in lines)
            if exact is not None:
                missing = [want for want in exact if want not in lines]
                extra = sorted(set(filter(failing, lines)) - set(filter(failing, exact)))
                ok = ok and not missing and not extra
                for want in missing:
                    print(f"    missing: {want}")
                for printed in extra:
                    print(f"    failing line not expected: {printed}")
            print(f"self-check '{case}': experiment {got}, expected {final}"
                  + (f", line {'found' if line in lines else 'missing'}" if line else "")
                  + (", lines exact" if exact is not None and ok else "")
                  + f" -> {verdict(ok)}")
            if not ok:
                failed.append(case)
                for printed in lines:
                    print(f"    | {printed}")

        PLAN_COMMITTED = None
        expect("plan time not set", all_good, MISMATCH, "plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
        expect("all good", all_good, MATCH, exact=())
        expect("duplicate log", all_good + [good["ca_a"]], MISMATCH, "a log was given twice -> MISMATCH")
        expect("wrong game", all_good + [other_game], MISMATCH,
               "observe-107.log: game 999 not expected or given too often -> MISMATCH")
        expect("too early", [early] + all_good[1:], MISMATCH,
               "observe-106.log (Cartapli : Fold Quest): started 2029-12-31 09:00:00, "
               "before the plan commit 2030-01-01 09:00:00 -> MISMATCH")
        expect("a game missing", all_good[:4], MISMATCH, "1 of the three games lack accepted logs -> MISMATCH")

        slots = {"ca_a": (CA, "10:00"), "oe_a": (OE, "10:02"), "fs": (FS, "10:04"),
                 "ca_b": (CA, "10:06"), "oe_b": (OE, "10:08")}
        good_lines = {
            "ca_a": ca_log([0, 1, 0, 1, 0], LEFTOVER_A), "ca_b": ca_log([0, 1, 0, 1, 0], LEFTOVER_B),
            "oe_a": oe_log([0, 0, 1, 0], LEFTOVER_A), "oe_b": oe_log([0, 0, 1, 0], LEFTOVER_B),
            "fs": fs_log(),
        }

        def variant(case, final, day, exact, **logs):
            """main over five new logs on a day of their own (so no other
            variant's start lies between its runs A and B); the good lines
            except for the logs named. `exact`: the lines that must be
            printed, among them every failing check line (see expect)."""
            paths = []
            for i, key in enumerate(("ca_a", "ca_b", "oe_a", "oe_b", "fs")):
                app, at = slots[key]
                paths.append(record(f"observe-9{day:02d}{i}.log", app, f"2030-02-{day:02d} {at}:00",
                                    logs.get(key, good_lines[key])))
            expect(case, paths, final, exact=exact)

        ca_pair, oe_pair = "Cartapli : Fold Quest runs A and B", "One's Own Exile runs A and B"
        variant("C5 not decided: the same leftovers in both runs", UNDECIDED, 1,
                (f"{ca_pair} C5: 5 linked names, byte 0 differs between the runs for 0, "
                 "bytes 1..3 differ (byte 0 equal) for 0 -> not decided",),
                ca_b=ca_log([0, 1, 0, 1, 0], LEFTOVER_A))
        variant("C6 not decided: no 1 after a 0", UNDECIDED, 2,
                (f"{ca_pair} C6: not decided",),
                ca_a=ca_log([1, 0, 0, 0, 0], LEFTOVER_A), ca_b=ca_log([1, 0, 0, 0, 0], LEFTOVER_B))
        variant("C6 not decided: the address went to another call between", UNDECIDED, 3,
                (f"{ca_pair} C6: not decided",),
                ca_a=ca_log([0, 0, 0, 0, 1], LEFTOVER_A, extra_between=True),
                ca_b=ca_log([0, 0, 0, 0, 1], LEFTOVER_B, extra_between=True))
        variant("C6 match in one run only", MATCH, 4,
                ("observe-9040.log (Cartapli : Fold Quest) C6 (this run): "
                 "a 0 and later a 1 at the same address: no",
                 "observe-9041.log (Cartapli : Fold Quest) C6 (this run): "
                 "a 0 and later a 1 at the same address: yes",
                 f"{ca_pair} C6: match"),
                ca_a=ca_log([0, 0, 0, 0, 1], LEFTOVER_A, extra_between=True),
                ca_b=ca_log([0, 0, 0, 0, 1], LEFTOVER_B))
        variant("C5 mismatch: byte 0 flips between the runs", MISMATCH, 5,
                (f"{ca_pair} C5: 5 linked names, byte 0 differs between the runs for 1, "
                 "bytes 1..3 differ (byte 0 equal) for 4 -> MISMATCH",),
                ca_b=ca_log([0, 1, 1, 1, 0], LEFTOVER_B))
        variant("C3 mismatch: byte 0 is 2", MISMATCH, 6,
                ("observe-9062.log (One's Own Exile) C3: byte 0 is 0 or 1 after 3 of 4 calls "
                 "returning 1 -> MISMATCH",
                 "observe-9063.log (One's Own Exile) C3: byte 0 is 0 or 1 after 3 of 4 calls "
                 "returning 1 -> MISMATCH",
                 f"{oe_pair} C6: not decided"),
                oe_a=oe_log([0, 0, 2, 0], LEFTOVER_A), oe_b=oe_log([0, 0, 2, 0], LEFTOVER_B))
        variant("C2 mismatch: another position before the first call", MISMATCH, 7,
                ("observe-9071.log (Cartapli : Fold Quest) C2: 2 STEAMUSERSTATS calls before the "
                 "first, 1 of another position; 5 calls returning 1 -> MISMATCH",),
                ca_b=ca_log([0, 1, 0, 1, 0], LEFTOVER_B, before=[(37, 1)]))
        variant("C7 mismatch: r9 never small (Cartapli)", MISMATCH, 8,
                ("observe-9080.log (Cartapli : Fold Quest) C7: 0 calls with a small non-zero r9 "
                 "(no pointer) -> MISMATCH",),
                ca_a=ca_log([0, 1, 0, 1, 0], LEFTOVER_A, r9_small=False))
        variant("C7 mismatch: r9 never small (Fallout Shelter)", MISMATCH, 9,
                ("observe-9094.log (Fallout Shelter) C7: 0 calls with a small non-zero r9 "
                 "(no pointer) -> MISMATCH",),
                fs=fs_log(r9_small=False))
        variant("C1 mismatch: a text at r8", MISMATCH, 10,
                ("observe-9100.log (Cartapli : Fold Quest) C1: 0 of 5 calls of 013 #5 with a name, "
                 "an output address and result 0 or 1; 5 of 5 returning 1 with 16 bytes after "
                 "-> MISMATCH",),
                ca_a=ca_log([0, 1, 0, 1, 0], LEFTOVER_A, r8_text="name"))
        variant("C1 mismatch: a call returning 1 without bytes after", MISMATCH, 11,
                ("observe-9112.log (One's Own Exile) C1: 4 of 4 calls of 012 #6 with a name, "
                 "an output address and result 0 or 1; 3 of 4 returning 1 with 16 bytes after "
                 "-> MISMATCH",),
                oe_a=[line for line in oe_log([0, 0, 1, 0], LEFTOVER_A) if "#6 return 2 after" not in line])
        variant("C0 mismatch: 50 logged calls of one position", MISMATCH, 12,
                ("observe-9124.log (Fallout Shelter) C0: at most 50 logged calls of one "
                 "STEAMUSERSTATS position -> MISMATCH",),
                fs=fs_log(calls=50))
        variant("C5: a name another call also got is not linked", MATCH, 13,
                (f"{ca_pair} C5: 4 linked names, byte 0 differs between the runs for 0, "
                 "bytes 1..3 differ (byte 0 equal) for 4 -> match",),
                ca_b=ca_log([1, 1, 0, 1, 0], LEFTOVER_B) + line_pair(2000, V13, 3, 1, 0x1, 0x1, 0x2, CA_NAMES[0]))
        variant("C5 mismatch: no linked name", MISMATCH, 14,
                (f"{oe_pair} C5: 0 linked names, byte 0 differs between the runs for 0, "
                 "bytes 1..3 differ (byte 0 equal) for 0 -> MISMATCH",),
                oe_b=oe_log([0, 0, 1, 0], LEFTOVER_B) + sum(
                    (line_pair(3000 + i, V12, 4, i + 1, 0x1, 0x1, 0x2, x) for i, x in enumerate(OE_NAMES)), []))

        # Another start of the game between runs A and B.
        starts.append("2030-01-01 10:07:00 start 3086720")
        (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
        expect("C0 mismatch: another start between runs A and B", all_good, MISMATCH,
               "One's Own Exile runs A and B C0: starts differ: yes, other starts between: 1 -> MISMATCH")

    if saved_env is None:
        os.environ.pop("LOCALAPPDATA", None)
    else:
        os.environ["LOCALAPPDATA"] = saved_env
    PLAN_COMMITTED = saved_plan
    print("self-check:", MATCH if not failed else f"MISMATCH ({len(failed)} cases)")
    return not failed


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    main(sys.argv[1:])
