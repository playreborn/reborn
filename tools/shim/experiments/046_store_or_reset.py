"""Experiment 46 (docs/shim/meanings.md, "Experiment 46", loop iteration
28): is `STEAMUSERSTATS_INTERFACE_VERSION012` position 10 `ResetAllStats`?
(narrowed by experiment 13 to `StoreStats` or `ResetAllStats`; the plan
adds `GetTrophySpaceRequiredBeforeInstall`, which experiment 13 did not
rule out).

The experiment only reads what the games do on their own (red line 4):
nothing is set, stored or reset by Reborn or by the agent.

Games and runs: One's Own Exile (3086720) two consecutive runs (run A and
run B), An Arcade Full of Cats (2368470) and A Park Full of Cats
(2610090) one run each. The READS entry of experiment 43 for
`…VERSION012` position 6 (the 16 bytes at `r8` after the call) must be in
the proxy that records them.

Checks (P10 = the calls of `…VERSION012` position 10, P6 those of 6):

C0  (every log) every position of every STEAMUSERSTATS interface has fewer
    than 50 logged calls. For the two runs of One's Own Exile: their starts
    in starts.log differ and no other start of that game lies between them.
C1  (every log) P10 is called exactly once, at least 20 s after the proxy
    started, with no text at rdx, r8 or r9, and returns exactly 1; it is
    the last call of any STEAMUSERSTATS interface in the log; every
    STEAMUSERSTATS call of the log is of `…VERSION012` at one of the game's
    positions (AC, PK: 0 and 10; OE: 0, 6, 14, 15 and 10), so the game sets,
    clears or stores nothing through another position.
R   (every log) the call of P10 has an rdx whose lowest byte is neither 0
    nor 1, or whose upper 32 bits are not zero: "match" (no `bool`, so not
    `ResetAllStats`, under A1 and experiment 25's E); else "not decided".
K   (every log, survey, no verdict) logged `Steam_BGetCallback` calls after
    the call of P10, and 0x44e callbacks in the log.
D   (OE, runs A and B) linked names: a name X given to P6 in both runs and
    to no other logged call in either run, whose last call of P6 in run A
    and first call of P6 in run B return 1 with an "after r8" line whose
    byte 0 is 0 or 1. At least one linked name (else MISMATCH). Decisive
    names: linked names with byte 0 = 1 in run A. D decides only when run
    A's call of P10 has rdx lowest byte 1 and upper 32 bits zero (as
    `ResetAllStats` that would be bAchievementsToo = true) and there is at
    least one decisive name; then "match" if byte 0 is 1 in run B for every
    decisive name, "MISMATCH" if it is 0 for any; otherwise "not decided".

Reading (fixed in meanings.md before the runs):
- C0 or C1 fails, a log is rejected, or no linked name: MISMATCH, nothing
  changes ("setup").
- D MISMATCH, setup good, R not a match anywhere: an achievement read as
  unlocked before position 10 read as locked after it ("reset seen").
- D or R match, setup good, no D MISMATCH: `ResetAllStats` ruled out
  ("match"; position 10 narrowed to `StoreStats` or
  `GetTrophySpaceRequiredBeforeInstall`, not confirmed).
- D MISMATCH and R match together: "contradiction" (MISMATCH).
- otherwise: "not decided".

`--ready <log>`: the precondition of the runs, on one existing One's Own
Exile log (any age): how many calls of P6 returned 1 with byte 0 = 1 at
`r8`. "ready: yes" when at least one; then, under A7, run A can have a
decisive name. Exit code 0 for yes, 1 for no.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, as many logs per game as
named above. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text; while it is None, every log
is rejected.

Never prints a name, a byte, an address or a register value; only counts,
yes/no and match / not decided / MISMATCH.

Usage: python tools/shim/experiments/046_store_or_reset.py <log>...
       python tools/shim/experiments/046_store_or_reset.py --ready <log>
       python tools/shim/experiments/046_store_or_reset.py --self-check
(the last runs made-up logs and a made-up starts.log in a temporary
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
STATS = "STEAMUSERSTATS_INTERFACE_VERSION"
LOG_FIRST = 50  # crates/shim-observe/src/proxy.rs, LOG_FIRST
CLOSE_MS = 20_000  # position 10 comes at close (experiment 13: at least 20 s)
TARGET, FLAGS = 10, 6

OE, AC, PK = 3086720, 2368470, 2610090
# app ID: (name, runs, allowed positions of …VERSION012)
GAMES = {
    OE: ("One's Own Exile", 2, {0, 6, 14, 15, TARGET}),
    AC: ("An Arcade Full of Cats", 1, {0, TARGET}),
    PK: ("A Park Full of Cats", 1, {0, TARGET}),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 4, 51, 20)  # commit 7aedd2b on loop/plan-28-userstats012-10 (plan after review, local committer time)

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


def of(calls, position):
    return [c for c in calls if c.interface == V12 and c.position == position]


def as_bool_one(value):
    """rdx as a `bool` true: lowest byte 1, upper 32 bits zero (A1)."""
    return value is not None and value >> 32 == 0 and value & 0xFF == 1


def no_bool(value):
    """rdx that is no `bool` argument (A1, experiment 25's E)."""
    return value is not None and (value >> 32 != 0 or value & 0xFF not in (0, 1))


def callbacks_after(path):
    """Logged `Steam_BGetCallback` calls after the first call of P10 (line
    order), and 0x44e callbacks in the whole log."""
    seen, after = False, 0
    for raw in open(path, encoding="utf-8", errors="replace"):
        if f"{V12}#{TARGET} call " in raw:
            seen = True
        elif seen and re.search(r" Steam_BGetCallback call \d+ ", raw):
            after += 1
    stored = 0
    for export in observelog.exports(path):
        h = observelog.header(export) if export.kind == "wrote" else None
        if h is not None and h.u32(4) == 0x44E:
            stored += 1
    return after, stored


def check_run(path, calls, label, app):
    """The single-run checks of one log; returns {check: verdict}."""
    allowed = GAMES[app][2]
    out = {}
    stats = [c for c in calls if c.interface.startswith(STATS)]
    counts = Counter((c.interface, c.position) for c in stats)
    most = max(counts.values(), default=0)
    out["C0"] = verdict(most < LOG_FIRST)
    print(f"{label} C0: at most {most} logged calls of one STEAMUSERSTATS position -> {out['C0']}")

    target = of(calls, TARGET)
    one = target[0] if len(target) == 1 else None
    clean = one is not None and not one.texts and one.rax == 1
    late = one is not None and one.ms >= CLOSE_MS
    last = one is not None and stats and stats[-1] is one
    other = sum(1 for c in stats if c.interface != V12 or c.position not in allowed)
    out["C1"] = verdict(clean and late and bool(last) and other == 0)
    print(f"{label} C1: {len(target)} calls of 012 #{TARGET}; no text and result 1: "
          f"{'yes' if clean else 'no'}; at close: {'yes' if late else 'no'}; last STEAMUSERSTATS "
          f"call: {'yes' if last else 'no'}; {other} STEAMUSERSTATS calls of another position "
          f"-> {out['C1']}")

    rdx = one.reg("rdx") if one is not None else None
    out["R"] = MATCH if no_bool(rdx) else UNDECIDED
    if one is None:
        print(f"{label} R: no single call of 012 #{TARGET} -> {out['R']}")
    else:
        print(f"{label} R: rdx could be a bool (lowest byte 0 or 1, upper 32 bits zero): "
              f"{'no' if out['R'] == MATCH else 'yes'} -> {out['R']}")

    after, stored = callbacks_after(path)
    print(f"{label} K (survey): {after} logged Steam_BGetCallback calls after 012 #{TARGET}, "
          f"{stored} 0x44e callbacks in the log")
    return out


def check_flags(calls_a, calls_b, label):
    """D over runs A and B of One's Own Exile; returns its verdict and
    whether any name was linked (MISMATCH if none: a setup failure)."""
    target_a, target_b = of(calls_a, FLAGS), of(calls_b, FLAGS)
    wanted = set(id(c) for c in target_a + target_b)
    elsewhere = set(t for c in calls_a + calls_b if id(c) not in wanted for t in c.texts.values())
    last_a, first_b = {}, {}
    for c in target_a:
        last_a[c.texts.get("rdx")] = c
    for c in target_b:
        first_b.setdefault(c.texts.get("rdx"), c)
    linked = []
    for x in (last_a.keys() & first_b.keys()) - {None}:
        a, b = last_a[x], first_b[x]
        if x in elsewhere or a.rax != 1 or b.rax != 1:
            continue
        bytes_a, bytes_b = after_bytes(a), after_bytes(b)
        if bytes_a is None or bytes_b is None or bytes_a[0] not in (0, 1) or bytes_b[0] not in (0, 1):
            continue
        linked.append((bytes_a[0], bytes_b[0]))
    decisive = [(a, b) for a, b in linked if a == 1]
    kept = sum(1 for a, b in decisive if b == 1)
    target = of(calls_a, TARGET)
    armed = len(target) == 1 and as_bool_one(target[0].reg("rdx"))
    if not linked:
        result = MISMATCH
    elif not armed or not decisive:
        result = UNDECIDED
    else:
        result = MATCH if kept == len(decisive) else MISMATCH
    print(f"{label} D: {len(linked)} linked names, {len(decisive)} unlocked in run A, "
          f"{kept} of them unlocked in run B; run A's rdx at 012 #{TARGET} a bool true: "
          f"{'yes' if armed else 'no'} -> {result}")
    return result, verdict(bool(linked))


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
        calls.append(observelog.calls(path))
        results.append(check_run(path, calls[-1], f"{Path(path).name} ({name})", app))
    merged = {}
    for check in results[0]:
        values = [r[check] for r in results]
        if check == "R":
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
        merged["D"], merged["link"] = check_flags(calls[0], calls[1], label)
    return merged


def main(paths):
    """Checks the logs; prints and returns the experiment's result."""
    setup = True
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        setup = False
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            setup = False
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES or len(accepted[app]) >= GAMES[app][1]:
            print(f"{name}: game {app} not expected or given too often -> MISMATCH")
            setup = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            setup = False
            continue
        accepted[app].append(path)
    lacking = [app for app in GAMES if len(accepted[app]) != GAMES[app][1]]
    if lacking:
        print(f"{len(lacking)} of the three games lack accepted logs -> MISMATCH")
        setup = False
    per_game = {app: check_game(accepted[app], app) for app in GAMES if app not in lacking}
    if any(checks.get(c) == MISMATCH for checks in per_game.values() for c in ("C0", "C1")):
        setup = False
    if per_game.get(OE, {}).get("link") == MISMATCH:
        setup = False
    flags = per_game.get(OE, {}).get("D")
    r_match = any(checks.get("R") == MATCH for checks in per_game.values())
    if not setup:
        reading, final = "setup failed, nothing changes", MISMATCH
    elif flags == MISMATCH and r_match:
        reading, final = "contradiction (D MISMATCH and R match), nothing changes", MISMATCH
    elif flags == MISMATCH:
        reading, final = "an unlocked achievement read as locked after position 10 (reset seen)", MISMATCH
    elif flags == MATCH or r_match:
        reading, final = ("ResetAllStats ruled out; narrowed: StoreStats or "
                          "GetTrophySpaceRequiredBeforeInstall"), MATCH
    else:
        reading, final = "nothing decided, nothing changes", UNDECIDED
    print(f"reading: {reading}")
    print("experiment 46:", final)
    return final


def ready(path):
    """The precondition on one existing One's Own Exile log; returns True
    when at least one call of P6 returned 1 with byte 0 = 1 at r8."""
    app = observelog.app_of(path)
    if app != OE:
        print(f"{Path(path).name}: not a One's Own Exile log in starts.log -> ready: no")
        return False
    target = of(observelog.calls(path), FLAGS)
    flags = [after_bytes(c) for c in target if c.rax == 1]
    flags = [a for a in flags if a is not None]
    unlocked = sum(1 for a in flags if a[0] == 1)
    print(f"{Path(path).name}: {len(target)} calls of 012 #{FLAGS}, {len(flags)} returning 1 with "
          f"bytes after, {unlocked} of them with byte 0 = 1 -> ready: {'yes' if unlocked else 'no'}")
    return unlocked > 0


# --- self-check -------------------------------------------------------------

LEFTOVER_A = bytes.fromhex("e11f9c") + bytes.fromhex("01000000a032d9ed34020000")
LEFTOVER_B = bytes.fromhex("e71f0e") + bytes.fromhex("0100000040825403f3010000")
OE_NAMES = ["Adornments", "Collectable", "DrowningPast", "FireBranding"]


def line_pair(ms, interface, position, number, rdx, r8, r9, text=None, rax=1, after=None):
    """Made-up call and return lines in the proxy's format."""
    p = f"{ms} ms ThreadId(1) {interface}#{position}"
    texts = f' rdx->"{text}"' if text else ""
    out = [f"{p} call {number} rcx=0x1 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x{r9:x}{texts}",
           f"{p} return {number} rax=0x{rax:x}"]
    if after is not None:
        groups = " ".join(after[i:i + 4].hex() for i in range(0, 16, 4))
        out.append(f"{p} return {number} after r8->[{groups}]")
    return out


def close(ms=98541, rdx=0x1, rax=0x1, text=None, calls=1):
    """The call(s) of P10 at close, then the shutdown calls."""
    out = []
    for i in range(1, calls + 1):
        out += line_pair(ms, V12, TARGET, i, rdx, 0x7ffd88a58c70, 0x0, text, rax)
    out += line_pair(ms, "SteamClient021", 4, 1, 0x1, 0x1, 0x46)
    return out


def cats_log(rdx=0x1, ms=118033, extra=(), callbacks_after_close=0):
    """An Arcade / A Park Full of Cats-like log: 012 0, frames, then 10."""
    out = line_pair(63, V12, 0, 1, 0x1, 0x1c4189b7800, 0x18)
    for i in range(1, 4):
        out.append(f"{1000 + i} ms ThreadId(1) Steam_BGetCallback call {i} rcx=0x1 rdx=0x5148ffb000 "
                   f"r8=0x5148ffb068 r9=0x24")
        out.append(f"{1000 + i} ms ThreadId(1) Steam_BGetCallback return {i} rax=0x0")
    for i, (pos, number) in enumerate(extra):
        out += line_pair(2000 + i, V12, pos, number, 0x1, 0x0, 0x0)
    out += close(ms, rdx)
    for i in range(callbacks_after_close):
        out.append(f"{ms} ms ThreadId(1) Steam_BGetCallback call {10 + i} rcx=0x1 rdx=0x5148ffb000 "
                   f"r8=0x5148ffb068 r9=0x24")
    return out


def oe_log(flags, leftover, rdx=0x1, close_ms=98541, rax=0x1, text=None, calls=1, set_between=False):
    """A One's Own Exile-like log: 012 0, 14, 15 and 6 alternating, then 10."""
    out = line_pair(62, V12, 0, 1, 0x1, 0x1f71740b1c0, 0x18)
    out += line_pair(62, V12, 14, 1, 0x1, 0xee7c7fe590, 0xee7c7fe780, rax=len(flags))
    for i, (x, flag) in enumerate(zip(OE_NAMES, flags)):
        out += line_pair(63, V12, 15, i + 1, i, i, 0xee7c7fe750, rax=0x1f7e6e20122 + i)
        out += line_pair(63, V12, FLAGS, i + 1, 0x1f7e5472c10 + 0x30 * i, 0xee7c7fe3a0,
                         0x1f7e5472c08 + 0x30 * i, x, 1, bytes([flag]) + leftover)
    if set_between:
        out += line_pair(5000, V12, 7, 1, 0x1f7e5472c10, 0x0, 0x0, OE_NAMES[0])
    out += close(close_ms, rdx, rax, text, calls)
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

        def failing(printed):
            """A check line that is not a match."""
            return printed.endswith("-> MISMATCH") or printed.endswith("-> not decided")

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

        # The R lines that are "not decided" in every good log (rdx 1).
        def r_lines(day, keys=("oe_a", "oe_b", "ac", "pk")):
            names = {"oe_a": "One's Own Exile", "oe_b": "One's Own Exile",
                     "ac": "An Arcade Full of Cats", "pk": "A Park Full of Cats"}
            return tuple(f"observe-9{day:02d}{i}.log ({names[k]}) R: rdx could be a bool (lowest byte "
                         "0 or 1, upper 32 bits zero): yes -> not decided"
                         for i, k in enumerate(("oe_a", "oe_b", "ac", "pk")) if k in keys)

        slots = {"oe_a": (OE, "10:00"), "oe_b": (OE, "10:02"), "ac": (AC, "10:04"), "pk": (PK, "10:06")}
        good_lines = {
            "oe_a": oe_log([0, 1, 0, 1], LEFTOVER_A), "oe_b": oe_log([0, 1, 0, 1], LEFTOVER_B),
            "ac": cats_log(), "pk": cats_log(),
        }

        def logs_of(day, **logs):
            """Four new logs on a day of their own (so no other set's start
            lies between its runs A and B); the good lines except for the
            logs named."""
            paths = []
            for i, key in enumerate(("oe_a", "oe_b", "ac", "pk")):
                app, at = slots[key]
                paths.append(record(f"observe-9{day:02d}{i}.log", app, f"2030-02-{day:02d} {at}:00",
                                    logs.get(key, good_lines[key])))
            return paths

        oe_pair = "One's Own Exile runs A and B"
        good = logs_of(1)
        early = record("observe-801.log", OE, "2029-12-31 09:00:00", good_lines["oe_a"])
        other_game = record("observe-802.log", 999, "2030-02-01 11:00:00", cats_log())

        PLAN_COMMITTED = None
        expect("plan time not set", good, MISMATCH, "plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
        expect("good: an achievement unlocked before and after", good, MATCH,
               exact=r_lines(1) + (f"{oe_pair} D: 4 linked names, 2 unlocked in run A, 2 of them "
                                   "unlocked in run B; run A's rdx at 012 #10 a bool true: yes -> match",
                                   "reading: ResetAllStats ruled out; narrowed: StoreStats or "
                                   "GetTrophySpaceRequiredBeforeInstall"))
        expect("duplicate log", good + [good[2]], MISMATCH, "a log was given twice -> MISMATCH")
        expect("wrong game", good + [other_game], MISMATCH,
               "observe-802.log: game 999 not expected or given too often -> MISMATCH")
        expect("too early", [early] + good[1:], MISMATCH,
               "observe-801.log (One's Own Exile): started 2029-12-31 09:00:00, "
               "before the plan commit 2030-01-01 09:00:00 -> MISMATCH")
        expect("a game missing", good[:3], MISMATCH, "1 of the three games lack accepted logs -> MISMATCH")

        def variant(case, final, day, exact, **logs):
            expect(case, logs_of(day, **logs), final, exact=exact)

        variant("D not decided: nothing unlocked (today's account)", UNDECIDED, 2,
                r_lines(2) + (f"{oe_pair} D: 4 linked names, 0 unlocked in run A, 0 of them unlocked "
                              "in run B; run A's rdx at 012 #10 a bool true: yes -> not decided",
                              "reading: nothing decided, nothing changes"),
                oe_a=oe_log([0, 0, 0, 0], LEFTOVER_A), oe_b=oe_log([0, 0, 0, 0], LEFTOVER_B))
        variant("D MISMATCH: unlocked in run A, locked in run B (reset seen)", MISMATCH, 3,
                r_lines(3) + (f"{oe_pair} D: 4 linked names, 2 unlocked in run A, 1 of them unlocked "
                              "in run B; run A's rdx at 012 #10 a bool true: yes -> MISMATCH",
                              "reading: an unlocked achievement read as locked after position 10 "
                              "(reset seen)"),
                oe_b=oe_log([0, 1, 0, 0], LEFTOVER_B))
        variant("D not decided: run A's rdx is 0 (ResetAllStats(false) keeps achievements)", UNDECIDED, 4,
                r_lines(4, ("oe_b", "ac", "pk"))
                + ("observe-9040.log (One's Own Exile) R: rdx could be a bool (lowest byte 0 or 1, "
                   "upper 32 bits zero): yes -> not decided",
                   f"{oe_pair} D: 4 linked names, 2 unlocked in run A, 2 of them unlocked in run B; "
                   "run A's rdx at 012 #10 a bool true: no -> not decided"),
                oe_a=oe_log([0, 1, 0, 1], LEFTOVER_A, rdx=0x0))
        variant("R match: rdx no bool in one game", MATCH, 5,
                r_lines(5, ("oe_a", "oe_b", "pk"))
                + ("observe-9052.log (An Arcade Full of Cats) R: rdx could be a bool (lowest byte 0 or "
                   "1, upper 32 bits zero): no -> match",
                   f"{oe_pair} D: 4 linked names, 0 unlocked in run A, 0 of them unlocked in run B; "
                   "run A's rdx at 012 #10 a bool true: yes -> not decided",
                   "reading: ResetAllStats ruled out; narrowed: StoreStats or "
                   "GetTrophySpaceRequiredBeforeInstall"),
                oe_a=oe_log([0, 0, 0, 0], LEFTOVER_A), oe_b=oe_log([0, 0, 0, 0], LEFTOVER_B),
                ac=cats_log(rdx=0x7ffd516671c8))
        variant("contradiction: D MISMATCH and R match", MISMATCH, 6,
                r_lines(6, ("oe_a", "oe_b", "ac"))
                + ("observe-9063.log (A Park Full of Cats) R: rdx could be a bool (lowest byte 0 or 1, "
                   "upper 32 bits zero): no -> match",
                   f"{oe_pair} D: 4 linked names, 2 unlocked in run A, 0 of them unlocked in run B; "
                   "run A's rdx at 012 #10 a bool true: yes -> MISMATCH",
                   "reading: contradiction (D MISMATCH and R match), nothing changes"),
                oe_b=oe_log([0, 0, 0, 0], LEFTOVER_B), pk=cats_log(rdx=0x2a))
        variant("C1 mismatch: position 10 called twice", MISMATCH, 7,
                r_lines(7, ("oe_a", "ac", "pk"))
                + ("observe-9071.log (One's Own Exile) C1: 2 calls of 012 #10; no text and result 1: "
                   "no; at close: no; last STEAMUSERSTATS call: no; 0 STEAMUSERSTATS calls of another "
                   "position -> MISMATCH",
                   "observe-9071.log (One's Own Exile) R: no single call of 012 #10 -> not decided",
                   "reading: setup failed, nothing changes"),
                oe_b=oe_log([0, 1, 0, 1], LEFTOVER_B, calls=2))
        variant("C1 mismatch: position 10 too early", MISMATCH, 8,
                r_lines(8, ("oe_a", "oe_b", "pk"))
                + ("observe-9082.log (An Arcade Full of Cats) C1: 1 calls of 012 #10; no text and "
                   "result 1: yes; at close: no; last STEAMUSERSTATS call: yes; 0 STEAMUSERSTATS calls "
                   "of another position -> MISMATCH",
                   "observe-9082.log (An Arcade Full of Cats) R: rdx could be a bool (lowest byte 0 or "
                   "1, upper 32 bits zero): yes -> not decided",
                   "reading: setup failed, nothing changes"),
                ac=cats_log(ms=5000))
        variant("C1 mismatch: another position (a set) before position 10", MISMATCH, 9,
                r_lines(9) + ("observe-9091.log (One's Own Exile) C1: 1 calls of 012 #10; no text and "
                              "result 1: yes; at close: yes; last STEAMUSERSTATS call: yes; 1 "
                              "STEAMUSERSTATS calls of another position -> MISMATCH",
                              f"{oe_pair} D: 3 linked names, 2 unlocked in run A, 2 of them unlocked in "
                              "run B; run A's rdx at 012 #10 a bool true: yes -> match",
                              "reading: setup failed, nothing changes"),
                oe_b=oe_log([0, 1, 0, 1], LEFTOVER_B, set_between=True))
        variant("C1 mismatch: result 0 and a text", MISMATCH, 10,
                r_lines(10, ("oe_a", "oe_b", "ac"))
                + ("observe-9103.log (A Park Full of Cats) C1: 1 calls of 012 #10; no text and result "
                   "1: no; at close: yes; last STEAMUSERSTATS call: yes; 0 STEAMUSERSTATS calls of "
                   "another position -> MISMATCH",
                   "observe-9103.log (A Park Full of Cats) R: rdx could be a bool (lowest byte 0 or 1, "
                   "upper 32 bits zero): yes -> not decided",
                   "reading: setup failed, nothing changes"),
                pk=cats_log()[:-4] + close(118033, 0x1, 0x0, "name"))
        variant("C1 mismatch: a STEAMUSERSTATS call after position 10", MISMATCH, 11,
                r_lines(11, ("oe_a", "oe_b", "pk"))
                + ("observe-9112.log (An Arcade Full of Cats) C1: 1 calls of 012 #10; no text and "
                   "result 1: yes; at close: yes; last STEAMUSERSTATS call: no; 0 STEAMUSERSTATS calls "
                   "of another position -> MISMATCH",
                   "observe-9112.log (An Arcade Full of Cats) R: rdx could be a bool (lowest byte 0 or "
                   "1, upper 32 bits zero): yes -> not decided",
                   "reading: setup failed, nothing changes"),
                ac=cats_log() + line_pair(118034, V12, 0, 2, 0x1, 0x1, 0x18))
        variant("C0 mismatch: 50 logged calls of one position", MISMATCH, 12,
                r_lines(12, ("oe_a", "oe_b", "pk"))
                + ("observe-9122.log (An Arcade Full of Cats) C0: at most 50 logged calls of one "
                   "STEAMUSERSTATS position -> MISMATCH",
                   "observe-9122.log (An Arcade Full of Cats) R: rdx could be a bool (lowest byte 0 or "
                   "1, upper 32 bits zero): yes -> not decided",
                   "reading: setup failed, nothing changes"),
                ac=cats_log(extra=[(0, n) for n in range(2, 51)]))
        variant("D MISMATCH: no linked name", MISMATCH, 13,
                r_lines(13, ("oe_a", "ac", "pk"))
                + ("observe-9131.log (One's Own Exile) C1: 1 calls of 012 #10; no text and result 1: "
                   "yes; at close: yes; last STEAMUSERSTATS call: yes; 4 STEAMUSERSTATS calls of "
                   "another position -> MISMATCH",
                   "observe-9131.log (One's Own Exile) R: rdx could be a bool (lowest byte 0 or 1, "
                   "upper 32 bits zero): yes -> not decided",
                   f"{oe_pair} D: 0 linked names, 0 unlocked in run A, 0 of them unlocked in run B; "
                   "run A's rdx at 012 #10 a bool true: yes -> MISMATCH",
                   "reading: setup failed, nothing changes"),
                oe_b=oe_log([0, 1, 0, 1], LEFTOVER_B)[:-4] + sum(
                    (line_pair(3000 + i, V12, 4, i + 1, 0x1, 0x1, 0x2, x) for i, x in enumerate(OE_NAMES)),
                    []) + close())
        variant("K survey: callbacks after position 10 are counted, no verdict", MATCH, 14,
                r_lines(14) + ("observe-9142.log (An Arcade Full of Cats) K (survey): 2 logged "
                               "Steam_BGetCallback calls after 012 #10, 0 0x44e callbacks in the log",),
                ac=cats_log(callbacks_after_close=2))

        # Another start of the game between runs A and B.
        starts.append("2030-02-01 10:01:00 start 3086720")
        (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
        expect("C0 mismatch: another start between runs A and B", good, MISMATCH,
               f"{oe_pair} C0: starts differ: yes, other starts between: 1 -> MISMATCH")

        # --ready on made-up logs.
        for case, path, want in (
            ("ready: an unlocked achievement", good[0], True),
            ("ready: nothing unlocked", record("observe-803.log", OE, "2030-03-01 10:00:00",
                                               oe_log([0, 0, 0, 0], LEFTOVER_A)), False),
            ("ready: not a One's Own Exile log", good[2], False),
        ):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                got = ready(path)
            ok = got == want
            print(f"self-check '{case}': ready {got}, expected {want} -> {verdict(ok)}")
            if not ok:
                failed.append(case)
                for printed in buffer.getvalue().splitlines():
                    print(f"    | {printed}")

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
    if len(sys.argv) == 3 and sys.argv[1] == "--ready":
        sys.exit(0 if ready(sys.argv[2]) else 1)
    main(sys.argv[1:])
