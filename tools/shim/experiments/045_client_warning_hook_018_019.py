"""Experiment 45 (docs/shim/meanings.md): experiment 40 extended to the
ISteamClient positions SteamClient018 34 and SteamClient019 34, candidate
SetWarningMessageHook, and what that means for position 7 of both
versions (experiment 24: "narrowed: SetLocalIPBinding or
SetWarningMessageHook with a null pointer"). Candidate from
https://partner.steamgames.com/doc/api/ISteamClient (read again
2026-12-01): "void SetWarningMessageHook( SteamAPIWarningMessageHook_t
pFunction )", "Passing NULL will unhook."; "void SetLocalIPBinding( uint32
unIP, uint16 usPort )", "This must be set before calling CreateLocalUser!".

Games (tools/shim/games.json, docs/shim/coverage.md):
  Gravitas (1067310)        SteamClient018, position 34
  Dark Deception (332950)   SteamClient019, position 34

Needs READS (crates/shim-observe, ADR 0053 and 0058), added on the plan's
branch: (version, 34, Read::Executable("rdx")) for both versions. After
each such call the proxy logs `after rdx: executable (in steamclient64)`,
`after rdx: executable (outside steamclient64)` or `after rdx: not
executable`; only the page protection is asked for, no byte at the address
is read. Without the entries W2 mismatches.

Assumptions (stated in the plan, as in experiments 31 and 40):
  A1  A bool, 8-, 16- or 32-bit argument (a handle, an enum, a uint16
      port included) arrives with the upper 32 bits of its 64-bit register
      zero (an assumption about the compiled code, not from the page).
  A2  A register the game did not set for the call does not point into
      executable memory outside steamclient64 at the first call of every
      run.
  A3  (only for the reading of position 7) Each function of the page
      holds at most one position of a version (an assumption about the
      compiled interface, not from the page).
  A4  (only for the reading of position 7; the result assumption of
      experiment 24, docs/shim/meanings.md, row GetIPCCallCount of the
      SteamClient018/019 table) A function with a uint32 result writes it
      to eax, which clears the upper 32 bits of rax (x64 zero-extends
      32-bit register writes; an assumption about the compiled code, not
      from the page). With A3 and 34 confirmed, both SetLocalIPBinding and
      GetIPCCallCount (no arguments, uint32 result, no other position of
      018 or 019) still fit 7 by its arguments; only A4 with a wide rax at
      7 rules out GetIPCCallCount.

The elimination holds only against the functions on the public page. The
page names no interface versions, and 018 and 019 contain functions that
are not on it (position 38 takes SteamInput001 and returns an object,
experiment 24); a function missing from the page is not ruled out.

Predictions, per game (V = the game's SteamClient version):
W0  The game asked for V (the first SteamClient version other than 017,
    observelog.first_steam_client).
W1  V position 34 is called at least once. The first call's rdx has
    non-zero upper 32 bits; every call's rdx is 0 or has non-zero upper
    32 bits; no call has a text at rdx, r8 or r9. (Every earlier run of
    both games made exactly one call, never with rdx 0; the count is
    printed, not predicted.)
W2  The first call, and every call with a non-zero rdx, logged exactly
    `after rdx: executable (outside steamclient64)`; every call with rdx 0
    logged exactly `after rdx: not executable`.
W3  At least one call of 34 has non-zero upper 32 bits in r8.
W4  Every call of 34 returned (a rax line). The value is not predicted.
W5  (only for the reading of position 7, not for 34) V position 7 is
    called exactly once, with rdx present and 0 and r8 present and at most
    0xffff, returned with a rax that has non-zero upper 32 bits (wide, for
    A4), and on a log line before the first call of V position 3.

Reading, fixed in the plan:
  W0 to W4 match in both games (and every log check passes): "experiment
  45: match"; SteamClient018 34 and SteamClient019 34 are confirmed as
  "SetWarningMessageHook (experiment 45, under A1 and A2)". Otherwise
  "experiment 45: MISMATCH" and 34 stays a candidate.
  Position 7 (printed as its own line): with experiment 45 a match and W5
  a match in both games, "SetLocalIPBinding (experiments 24 and 45, under
  A1, A2, A3 and A4)"; in every other case it stays "narrowed:
  SetLocalIPBinding or SetWarningMessageHook(null) (experiment 24)".
  Without A3 nothing here separates the two for 7: both return nothing,
  and a null pointer in rdx fits SetWarningMessageHook too. Without A4
  GetIPCCallCount fits 7 as well.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, one log per game, both
needed. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text and this script; it is set
in a follow-up commit. While it is None, every log is rejected.

Prints only positions, counts, yes/no and match/MISMATCH; no addresses, no
register values, no texts, no account data.

Usage: python tools/shim/experiments/045_client_warning_hook_018_019.py <log> <log>
       python tools/shim/experiments/045_client_warning_hook_018_019.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder, with LOCALAPPDATA pointed there, through every check and through
the log checks of main; no real log and no real starts.log is read)
"""
import contextlib
import io
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

GR, DD = 1067310, 332950
GAMES = {
    GR: ("Gravitas", "SteamClient018"),
    DD: ("Dark Deception", "SteamClient019"),
}
HOOK, IP_BINDING, LOCAL_USER = 34, 7, 3
PLAN_COMMITTED = datetime(2026, 12, 1, 4, 20, 21)  # commit fdad68c on loop/plan-26-hook-018-019 (plan after review, local committer time)
EXECUTABLE = "after rdx: executable (outside steamclient64)"
NOT_EXECUTABLE = "after rdx: not executable"
NARROWED = "position 7: stays narrowed: SetLocalIPBinding or SetWarningMessageHook(null) (experiment 24)"
RESOLVED = "position 7: SetLocalIPBinding (experiments 24 and 45, under A1, A2, A3 and A4)"
MATCH, MISMATCH = "match", "MISMATCH"


def verdict(ok):
    return MATCH if ok else MISMATCH


def wide(value):
    """A value with non-zero upper 32 bits (not a 32-bit value under A1)."""
    return value is not None and value >> 32 != 0


def check(path, version, label):
    """W0 to W5 for one log; returns (W0 to W4 all match, W5 matches)."""
    verdicts = []

    def say(point, ok, text):
        print(f"{label} {point}: {text} -> {verdict(ok)}")
        return ok

    asked = observelog.first_steam_client(path)
    verdicts.append(say("W0", asked == version, f"asked for {asked}, expected {version}"))

    calls = observelog.calls(path)
    mine = [c for c in calls if c.interface == version]
    hooks = [c for c in mine if c.position == HOOK]
    first = hooks[0] if hooks else None
    first_wide = first is not None and wide(first.reg("rdx"))
    bad_rdx = [c for c in hooks if c.reg("rdx") is None or (c.reg("rdx") != 0 and not wide(c.reg("rdx")))]
    texts = [c for c in hooks if c.texts]
    nulls = [c for c in hooks if c.reg("rdx") == 0]
    verdicts.append(say(
        "W1", bool(hooks) and first_wide and not bad_rdx and not texts,
        f"{len(hooks)} calls of position {HOOK} ({len(nulls)} with rdx 0), first rdx wide: "
        f"{'yes' if first_wide else 'no'}, {len(bad_rdx)} with a missing or 32-bit non-zero rdx, "
        f"{len(texts)} with a text"))

    def after_ok(c):
        expected = NOT_EXECUTABLE if c.reg("rdx") == 0 else EXECUTABLE
        return expected in c.extra

    bad_after = [c for c in hooks if not after_ok(c)]
    first_exec = first is not None and EXECUTABLE in first.extra
    verdicts.append(say(
        "W2", bool(hooks) and first_exec and not bad_after,
        f"first call executable outside steamclient64: {'yes' if first_exec else 'no'}, "
        f"{len(bad_after)} calls without the expected 'after rdx' line"))

    wide_r8 = [c for c in hooks if wide(c.reg("r8"))]
    verdicts.append(say("W3", bool(wide_r8), f"{len(wide_r8)} calls with a wide r8"))

    unreturned = [c for c in hooks if c.rax is None]
    verdicts.append(say("W4", bool(hooks) and not unreturned, f"{len(unreturned)} calls without a result line"))

    bindings = [c for c in mine if c.position == IP_BINDING]
    local_users = [c for c in mine if c.position == LOCAL_USER]
    shape = (len(bindings) == 1 and bindings[0].reg("rdx") == 0
             and bindings[0].reg("r8") is not None and bindings[0].reg("r8") <= 0xFFFF)
    rax_wide = len(bindings) == 1 and wide(bindings[0].rax)
    before = (len(bindings) == 1 and bool(local_users)
              and calls.index(bindings[0]) < calls.index(local_users[0]))
    w5 = say("W5", shape and rax_wide and before,
             f"{len(bindings)} calls of position {IP_BINDING}, rdx 0 and r8 at most 0xffff: "
             f"{'yes' if shape else 'no'}, rax wide: {'yes' if rax_wide else 'no'}, "
             f"before the first call of position {LOCAL_USER}: {'yes' if before else 'no'}")

    ok = all(verdicts)
    print(f"{label} W0 to W4: {verdict(ok)}")
    return ok, w5


def main(paths):
    """Checks the logs; prints the result and the reading of position 7;
    returns True if experiment 45 matched."""
    clean = True
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        clean = False
    accepted, seen = {}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            clean = False
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES or app in accepted:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            clean = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            clean = False
            continue
        accepted[app] = path
    if set(accepted) != set(GAMES):
        print(f"{len(accepted)} of {len(GAMES)} games with an accepted log -> MISMATCH")
        clean = False
    results = {}
    for app, path in accepted.items():
        game, version = GAMES[app]
        results[app] = check(path, version, f"{Path(path).name} ({game})")
    ok = clean and len(results) == len(GAMES) and all(r[0] for r in results.values())
    print("experiment 45:", verdict(ok))
    print(RESOLVED if ok and all(r[1] for r in results.values()) else NARROWED)
    return ok


# --- self-check -------------------------------------------------------------

HOOK_ADDR, HEAP, SMALL = 0x7FF0_0000_1000, 0x1F0_0000_2000, 0x15_0000


def made_up_log(version, hooks, binding=(0, 0x1E62), binding_first=True, asked=None, binding_rax=HOOK_ADDR):
    """Lines of a made-up proxy log: CreateInterface for SteamClient017 and
    `asked` (default `version`), the calls of 0, 9 and 34 (each hook call
    as (rdx, r8, after line or None, returned)), then 7 (`binding` as
    (rdx, r8), or None for no call, returning `binding_rax`) and 3, with 7
    after 3 unless `binding_first`. Values are small made-up numbers, not recordings."""
    lines = [
        '0 ms ThreadId(1) CreateInterface call 1 rcx=0x10 rdx=0x0 r8=0x0 r9=0x1 rcx->"SteamClient017"',
        '1 ms ThreadId(1) CreateInterface return 1 rax=0x20',
        f'2 ms ThreadId(1) CreateInterface call 2 rcx=0x10 rdx=0x0 r8=0x0 r9=0x1 rcx->"{asked or version}"',
        '3 ms ThreadId(1) CreateInterface return 2 rax=0x20',
        f'4 ms ThreadId(1) {version}#0 call 1 rcx=0x20 rdx=0x0 r8=0x0 r9=0x0',
        f'5 ms ThreadId(1) {version}#0 return 1 rax=0x1',
        f'6 ms ThreadId(1) {version}#9 call 1 rcx=0x20 rdx=0x1 r8=0x30 r9=0x5 r8->"SteamUtils009"',
        f'7 ms ThreadId(1) {version}#9 return 1 rax=0x40',
    ]
    for n, (rdx, r8, after, returned) in enumerate(hooks, 1):
        p = f"{10 + n} ms ThreadId(1) {version}#{HOOK}"
        lines.append(f"{p} call {n} rcx=0x20 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x5")
        if returned:
            lines.append(f"{p} return {n} rax=0x0")
            if after:
                lines.append(f"{p} return {n} {after}")
    seven = []
    if binding is not None:
        p = f"30 ms ThreadId(1) {version}#{IP_BINDING}"
        seven = [f"{p} call 1 rcx=0x20 rdx=0x{binding[0]:x} r8=0x{binding[1]:x} r9=0x50",
                 f"{p} return 1 rax=0x{binding_rax:x}"]
    three = [f"31 ms ThreadId(1) {version}#{LOCAL_USER} call 1 rcx=0x20 rdx=0x70 r8=0x3 r9=0x1c",
             f"32 ms ThreadId(1) {version}#{LOCAL_USER} return 1 rax=0x1"]
    lines += seven + three if binding_first else three + seven
    return lines


def self_check():
    """Runs made-up logs through check() and through main's log checks in a
    temporary folder (LOCALAPPDATA pointed there, restored after)."""
    global PLAN_COMMITTED
    saved_env, saved_plan = os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED
    failed = []
    one = [(HOOK_ADDR, HEAP, EXECUTABLE, True)]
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
                got = main(paths)
            return got, buffer.getvalue().splitlines()

        def expect(case, paths, final, exact):
            """main's result must be `final`; every line of `exact` must be
            printed, and the MISMATCH lines printed must be exactly the
            MISMATCH lines of `exact`."""
            got, lines = run(paths)
            missing = [want for want in exact if want not in lines]
            extra = sorted({x for x in lines if x.endswith(MISMATCH)} - {x for x in exact if x.endswith(MISMATCH)})
            ok = got == final and not missing and not extra
            print(f"self-check '{case}': experiment {verdict(got)}, expected {verdict(final)}"
                  f"{', lines exact' if ok else ''} -> {verdict(ok)}")
            if not ok:
                failed.append(case)
                for want in missing:
                    print(f"    missing: {want}")
                for printed in extra:
                    print(f"    MISMATCH line not expected: {printed}")
                for printed in lines:
                    print(f"    | {printed}")

        gr = record("observe-101.log", GR, "2030-01-01 10:00:00", made_up_log("SteamClient018", one))
        dd = record("observe-102.log", DD, "2030-01-01 10:02:00", made_up_log("SteamClient019", one))
        early = record("observe-103.log", GR, "2029-12-31 09:00:00", made_up_log("SteamClient018", one))
        other = record("observe-104.log", 999, "2030-01-01 10:04:00", made_up_log("SteamClient020", one))
        unlisted = folder / "observe-105.log"
        unlisted.write_text("\n".join(made_up_log("SteamClient019", one)) + "\n", encoding="utf-8")
        both = [gr, dd]

        PLAN_COMMITTED = None
        expect("plan time not set", both, False,
               ["plan time not set yet (PLAN_COMMITTED) -> MISMATCH",
                "observe-101.log (Gravitas): started 2030-01-01 10:00:00, before the plan commit None -> MISMATCH",
                "observe-102.log (Dark Deception): started 2030-01-01 10:02:00, before the plan commit None "
                "-> MISMATCH",
                "0 of 2 games with an accepted log -> MISMATCH", "experiment 45: MISMATCH", NARROWED])
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
        expect("both fresh, one call each", both, True,
               ["observe-101.log (Gravitas) W1: 1 calls of position 34 (0 with rdx 0), first rdx wide: yes, "
                "0 with a missing or 32-bit non-zero rdx, 0 with a text -> match",
                "observe-102.log (Dark Deception) W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: yes, "
                "rax wide: yes, before the first call of position 3: yes -> match",
                "experiment 45: match", RESOLVED])
        expect("duplicate log", both + [gr], False,
               ["a log was given twice -> MISMATCH", "experiment 45: MISMATCH", NARROWED])
        expect("wrong game", both + [other], False,
               ["observe-104.log: game 999 not expected or given twice -> MISMATCH",
                "experiment 45: MISMATCH", NARROWED])
        expect("game given twice", both + [early], False,
               ["observe-103.log: game 1067310 not expected or given twice -> MISMATCH",
                "experiment 45: MISMATCH", NARROWED])
        expect("too early", [early, dd], False,
               ["observe-103.log (Gravitas): started 2029-12-31 09:00:00, before the plan commit "
                "2030-01-01 09:00:00 -> MISMATCH",
                "1 of 2 games with an accepted log -> MISMATCH", "experiment 45: MISMATCH", NARROWED])
        expect("not in starts.log", [gr, str(unlisted)], False,
               ["observe-105.log: game None not expected or given twice -> MISMATCH",
                "1 of 2 games with an accepted log -> MISMATCH", "experiment 45: MISMATCH", NARROWED])
        expect("one game only", [dd], False,
               ["1 of 2 games with an accepted log -> MISMATCH", "experiment 45: MISMATCH", NARROWED])

        # The predictions, each on a Dark Deception log of its own (Gravitas good).
        def variant(case, final, minute, exact, **kwargs):
            hooks = kwargs.pop("hooks", one)
            path = record(f"observe-2{minute:02d}.log", DD, f"2030-01-02 10:{minute:02d}:00",
                          made_up_log("SteamClient019", hooks, **kwargs))
            name = Path(path).name
            expect(case, [gr, path], final,
                   [line.replace("LOG", f"{name} (Dark Deception)") for line in exact])

        variant("hook then NULL", True, 1,
                ["LOG W1: 2 calls of position 34 (1 with rdx 0), first rdx wide: yes, 0 with a missing or "
                 "32-bit non-zero rdx, 0 with a text -> match", "experiment 45: match", RESOLVED],
                hooks=one + [(0, 1, NOT_EXECUTABLE, True)])
        variant("W0 other version", False, 2,
                ["LOG W0: asked for SteamClient020, expected SteamClient019 -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                asked="SteamClient020")
        variant("W1 no call", False, 3,
                ["LOG W1: 0 calls of position 34 (0 with rdx 0), first rdx wide: no, 0 with a missing or "
                 "32-bit non-zero rdx, 0 with a text -> MISMATCH",
                 "LOG W2: first call executable outside steamclient64: no, 0 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W3: 0 calls with a wide r8 -> MISMATCH",
                 "LOG W4: 0 calls without a result line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[])
        variant("W1 first call NULL", False, 4,
                ["LOG W1: 2 calls of position 34 (1 with rdx 0), first rdx wide: no, 0 with a missing or "
                 "32-bit non-zero rdx, 0 with a text -> MISMATCH",
                 "LOG W2: first call executable outside steamclient64: no, 0 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(0, HEAP, NOT_EXECUTABLE, True)] + one)
        variant("W1 a 32-bit rdx", False, 5,
                ["LOG W1: 2 calls of position 34 (0 with rdx 0), first rdx wide: yes, 1 with a missing or "
                 "32-bit non-zero rdx, 0 with a text -> MISMATCH",
                 "LOG W2: first call executable outside steamclient64: yes, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=one + [(0x1, HEAP, NOT_EXECUTABLE, True)])
        variant("W2 not executable", False, 6,
                ["LOG W2: first call executable outside steamclient64: no, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(HOOK_ADDR, HEAP, NOT_EXECUTABLE, True)])
        variant("W2 executable inside steamclient64", False, 7,
                ["LOG W2: first call executable outside steamclient64: no, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(HOOK_ADDR, HEAP, "after rdx: executable (in steamclient64)", True)])
        variant("W2 no after line (no READS entry)", False, 8,
                ["LOG W2: first call executable outside steamclient64: no, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(HOOK_ADDR, HEAP, None, True)])
        variant("W2 NULL logged as executable", False, 9,
                ["LOG W2: first call executable outside steamclient64: yes, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=one + [(0, 1, EXECUTABLE, True)])
        variant("W3 no wide r8", False, 10,
                ["LOG W3: 0 calls with a wide r8 -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(HOOK_ADDR, SMALL, EXECUTABLE, True)])
        variant("W4 did not return", False, 11,
                ["LOG W2: first call executable outside steamclient64: no, 1 calls without the expected "
                 "'after rdx' line -> MISMATCH",
                 "LOG W4: 1 calls without a result line -> MISMATCH",
                 "LOG W0 to W4: MISMATCH", "experiment 45: MISMATCH", NARROWED],
                hooks=[(HOOK_ADDR, HEAP, EXECUTABLE, False)])
        variant("W5 position 7 after 3", True, 12,
                ["LOG W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: yes, rax wide: yes, before "
                 "the first call of position 3: no -> MISMATCH", "experiment 45: match", NARROWED],
                binding_first=False)
        variant("W5 no call of 7", True, 13,
                ["LOG W5: 0 calls of position 7, rdx 0 and r8 at most 0xffff: no, rax wide: no, before "
                 "the first call of position 3: no -> MISMATCH", "experiment 45: match", NARROWED],
                binding=None)
        variant("W5 r8 wider than 16 bits", True, 14,
                ["LOG W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: no, rax wide: yes, before "
                 "the first call of position 3: yes -> MISMATCH", "experiment 45: match", NARROWED],
                binding=(0, 0x10000))
        variant("W5 rdx not 0", True, 15,
                ["LOG W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: no, rax wide: yes, before "
                 "the first call of position 3: yes -> MISMATCH", "experiment 45: match", NARROWED],
                binding=(HOOK_ADDR, 0x1E62))
        variant("W5 narrow rax at 7 (A4 gives nothing)", True, 16,
                ["LOG W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: yes, rax wide: no, before "
                 "the first call of position 3: yes -> MISMATCH", "experiment 45: match", NARROWED],
                binding_rax=0x60)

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
    sys.exit(0 if main(sys.argv[1:]) else 1)
