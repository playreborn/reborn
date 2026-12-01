"""Experiment 42 (docs/shim/meanings.md, loop iteration 23): `SteamInput006`
position 6, candidate `GetConnectedControllers`. Page:
https://partner.steamgames.com/doc/api/ISteamInput (48 functions; its
constants name `SteamInput007`, the games ask for `SteamInput006`).

Games (tools/shim/games.json), one log each, all three needed:
  Baldi's Basics Classic Remastered (1712830)  BB  position 6 once at start
  Chronigma (4051150)                          CH  position 6 every frame
  HoloCure - Save the Fans! (2420510)          HC  position 6 twice a frame

Needs one READS entry (crates/shim-observe, ADR 0043 and 0053), added on
the plan's branch: ("SteamInput006", 6, Read::OutputBytes("rdx")), the
first 16 bytes at the address `rdx` held, read after the return. For the
candidate they are controller handles (not account data); for the two
candidates without arguments the plan cannot rule out, `rdx` is the
game's own memory. The bytes stay in the local log; this script prints
only counts and yes or no about them, never a byte, an address or a
register value.

Assumptions (stated in the plan):
  A1  A bool, 8-, 16- or 32-bit argument (an enum included) arrives with
      the upper 32 bits of its 64-bit register zero (experiments 23, 24,
      31, 32).
  A2  Microsoft's x64 calling convention returns a struct that does not
      fit into a register through an address the caller passes in `rdx`
      (after the object in `rcx`) and gives that address back in `rax`
      (as recorded for `SteamUser` position 2). A struct returned in a
      register leaves the controller handle in `rdx`, which A3 covers.
  A3  A game passes as a handle of this page (`InputHandle_t`,
      `InputActionSetHandle_t`, `InputAnalogActionHandle_t`,
      `InputDigitalActionHandle_t`) only a value that a call of
      `SteamInput…` or `SteamController…` returned or wrote earlier in the
      same run, or `STEAM_INPUT_HANDLE_ALL_CONTROLLERS` (the page:
      UINT64_MAX). Confirmed `Init` (position 0, true or false),
      `RunFrame` (`SteamInput006` 3 and `SteamController008` 2, no result)
      give none.
  A4  A text a game passes as an action or action set name is non-empty
      and starts with a printable ASCII character; the action functions do
      not change it.
  A5  Functions that set the interface up or tear it down (`Init`,
      `Shutdown`, `EnableDeviceCallbacks`, `EnableActionEventCallbacks`,
      `SetInputActionManifestFilePath`) are not called again and again
      during play; a position called at least 20 times in a run with one
      `Init` is none of them.
  A6  One position is one function: positions 0 (`Init`) and 3
      (`RunFrame`) are confirmed (experiments 13 and 16), so 6 is neither.

Predictions, per log:
  P1  Position 6 has at least 1 logged call (BB) or at least 20 (CH, HC);
      every call has a result line.
  P2  Every call returns exactly 0 in the whole `rax`.
  P3  In every call `rdx` has non-zero upper 32 bits and is not UINT64_MAX.
  P4  The log calls no `SteamInput…` or `SteamController…` position other
      than `SteamInput006` 0, 3, 6 and `SteamController008` 2, and no
      `rdx` of position 6 equals a result an earlier call of those
      interfaces returned.
  P5  No call line of position 6 shows a text at `rdx`; every call has an
      `after rdx->[…]` note (readable memory) and its 16 bytes are not the
      start of a text (a printable ASCII byte first, then only printable
      bytes up to a NUL or to the end of the 16).

What all five rule out (with A1 to A6), of the page's 48 functions:
  P3/A1: the bool, int, uint32 or enum first arguments (BWaitForData,
      GetControllerForGamepadIndex, GetGlyphForActionOrigin_Legacy,
      GetGlyphForXboxOrigin, GetGlyphPNGForActionOrigin,
      GetGlyphSVGForActionOrigin, GetStringForActionOrigin,
      GetStringForXboxOrigin, TranslateActionOrigin).
  P2/A2: the struct results returned through `rdx` (GetAnalogActionData,
      GetDigitalActionData, GetMotionData).
  P3/P4/A3: every function whose first argument is a handle (24:
      ActivateActionSet, ActivateActionSetLayer,
      DeactivateActionSetLayer, DeactivateAllActionSetLayers,
      GetActiveActionSetLayers, GetAnalogActionOrigins,
      GetCurrentActionSet, GetDigitalActionOrigins,
      GetGamepadIndexForController, GetInputTypeForHandle,
      GetStringForAnalogActionName, GetStringForDigitalActionName,
      Legacy_TriggerHapticPulse, Legacy_TriggerRepeatedHapticPulse,
      SetDualSenseTriggerEffect, SetLEDColor, ShowBindingPanel,
      StopAnalogActionMomentum, TriggerSimpleHapticEvent,
      TriggerVibration, TriggerVibrationExtended,
      GetActionOriginFromXboxOrigin, GetDeviceBindingRevision,
      GetRemotePlaySessionID).
  P5/A4: the name lookups (GetActionSetHandle, GetAnalogActionHandle,
      GetDigitalActionHandle; SetInputActionManifestFilePath also takes a
      text).
  P1/A5: Shutdown, EnableDeviceCallbacks, EnableActionEventCallbacks,
      SetInputActionManifestFilePath.
  A6: Init, RunFrame.
9 + 3 + 24 + 3 + 4 + 2 = 45 functions ruled out. Left: GetConnectedControllers, BNewDataAvailable and
GetSessionInputConfigurationSettings. The two without arguments return
true or false and a bitmask; with no controller connected 0 fits both,
and `rdx` would be a leftover. So a match is recorded as **narrowed** to
these three, not confirmed. Separating them needs a run with a controller
connected (a later plan).

Recorded, not predicted (printed for the evidence, no verdict): how many
distinct `rdx` values, how many calls left 16 zero bytes.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, one log per game.
Freshness (LOOP.md step 4): a log whose start (observelog.start_of) is
earlier than PLAN_COMMITTED is rejected. PLAN_COMMITTED is the committer
time (local, as run.sh writes starts.log) of the commit on the plan
branch that holds the final plan text and this script; it is set in a
follow-up commit and is None until then (every log is then rejected).

Usage: python tools/shim/experiments/042_connected_controllers.py <log> <log> <log>
       python tools/shim/experiments/042_connected_controllers.py --self-check
"""
import contextlib
import io
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

INPUT = "SteamInput006"
POSITION = 6
ALLOWED = {("SteamInput006", 0), ("SteamInput006", 3), ("SteamInput006", 6),
           ("SteamController008", 2)}
GAMES = {
    1712830: ("Baldi's Basics Classic Remastered", "BB", 1),
    4051150: ("Chronigma", "CH", 20),
    2420510: ("HoloCure - Save the Fans!", "HC", 20),
}
ALL_ONES = (1 << 64) - 1
AFTER = re.compile(r"after rdx->(?:\[([0-9a-f ]+)\]|not readable)")
PLAN_COMMITTED = datetime(2026, 12, 1, 3, 10, 19)  # commit d52e0db on loop/plan-23-input-controllers (plan after review, local committer time)
NO_PLAN = "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"
DUPLICATE = "the same log file was named more than once -> MISMATCH"
USAGE = ("usage: python tools/shim/experiments/042_connected_controllers.py <log> <log> <log>\n"
         "       python tools/shim/experiments/042_connected_controllers.py --self-check")


def verdict(ok):
    return "match" if ok else "MISMATCH"


def after_bytes(call):
    """(noted, bytes or None): whether an `after rdx` note exists, and the
    16 bytes if the memory was readable."""
    for extra in call.extra:
        m = AFTER.search(extra)
        if m:
            return True, bytes.fromhex(m.group(1).replace(" ", "")) if m.group(1) else None
    return False, None


def printable(byte):
    return 0x20 <= byte <= 0x7E


def text_start(data):
    """Whether 16 bytes could be the start of a non-empty ASCII text."""
    if not data or not printable(data[0]):
        return False
    end = data.find(0)
    return all(printable(b) for b in (data if end < 0 else data[:end]))


def controller_family(interface):
    return interface.startswith("SteamInput") or interface.startswith("SteamController")


def check(calls, label, minimum):
    """P1 to P5 on the parsed calls of one log. Returns True if all match."""
    verdicts = []

    def say(point, ok, text):
        verdicts.append(ok)
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    own = [c for c in calls if c.interface == INPUT and c.position == POSITION]
    with_result = [c for c in own if c.rax is not None]
    say("P1", len(own) >= minimum and len(with_result) == len(own),
        f"{len(own)} calls of {INPUT} position {POSITION} (at least {minimum}), "
        f"{len(with_result)} with a result line")

    zero = [c for c in with_result if c.rax == 0]
    say("P2", bool(own) and len(zero) == len(own),
        f"{len(zero)} of {len(own)} calls return exactly 0")

    rdx = [c.reg("rdx") for c in own]
    wide = [v for v in rdx if v is not None and v >> 32 != 0 and v != ALL_ONES]
    say("P3", bool(own) and len(wide) == len(own),
        f"{len(wide)} of {len(own)} calls with a 64-bit address-like rdx "
        f"(upper 32 bits non-zero, not UINT64_MAX)")

    family = [c for c in calls if controller_family(c.interface)]
    others = sorted({f"{c.interface}#{c.position}" for c in family
                     if (c.interface, c.position) not in ALLOWED})
    reused = 0
    seen_results = set()
    for c in family:
        if c.interface == INPUT and c.position == POSITION and c.reg("rdx") in seen_results:
            reused += 1
        if c.rax is not None:
            seen_results.add(c.rax)
    say("P4", not others and reused == 0,
        f"other controller positions called: {others or 'none'}; "
        f"calls whose rdx an earlier result gave: {reused}")

    texts = sum(1 for c in own if "rdx" in c.texts)
    notes = [after_bytes(c) for c in own]
    readable = sum(1 for noted, data in notes if noted and data is not None and len(data) == 16)
    starts = sum(1 for _, data in notes if data is not None and text_start(data))
    say("P5", bool(own) and texts == 0 and readable == len(own) and starts == 0,
        f"rdx texts in call lines: {texts}; {readable} of {len(own)} calls with 16 readable "
        f"bytes after the return; text starts among them: {starts}")

    zeros = sum(1 for _, data in notes if data is not None and not any(data))
    print(f"{label} recorded: {len(set(rdx))} distinct rdx values, "
          f"{zeros} of {len(own)} calls left 16 zero bytes")
    ok = all(verdicts)
    print(f"{label}: {verdict(ok)}")
    return ok


def check_file(path, label, minimum):
    return check(observelog.calls(path), label, minimum)


def main(args):
    paths = list(args)
    if len(paths) != len(GAMES) or any(p.startswith("--") for p in paths):
        print(USAGE, file=sys.stderr)
        return 2
    ok, seen = True, set()
    if PLAN_COMMITTED is None:
        print(NO_PLAN)
        ok = False
    if len({Path(p).resolve() for p in paths}) != len(paths):
        print(DUPLICATE)
        ok = False
    for path in paths:
        name = Path(path).name
        if not Path(path).is_file():
            print(f"{name}: not a file -> MISMATCH")
            ok = False
            continue
        app = observelog.app_of(path)
        if app not in GAMES or app in seen:
            print(f"{name}: game {app} not one of the three or its game already has a log "
                  f"-> MISMATCH")
            ok = False
            continue
        game, _, minimum = GAMES[app]
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({game}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            ok = False
            continue
        seen.add(app)
        ok = check_file(path, f"{name} ({game})", minimum) and ok
    if set(GAMES) - seen:
        print("a named game has no accepted log -> MISMATCH")
        ok = False
    print("experiment 42:", "match (narrowed to GetConnectedControllers, BNewDataAvailable "
          "or GetSessionInputConfigurationSettings)" if ok else "MISMATCH")
    return 0 if ok else 1


def self_check():
    """Made-up logs through check(); reads no real log."""
    zero = "00000000 00000000 00000000 00000000"
    pointer_like = "309dcba8 e2010000 05000000 00000000"

    def log(n=25, rax=0, rdx=(0x1E2A8CB9D30,), after=zero, rdx_text=None, extra_lines=(),
            controller_rax=0x7FFCEA7D4DC0, no_result=False, no_after=False):
        out, number = [], {}

        def call(interface, pos, regs, result, notes=()):
            k = number[(interface, pos)] = number.get((interface, pos), 0) + 1
            p = f"{len(out) + 1} ms ThreadId(1) {interface}#{pos}"
            out.append(f"{p} call {k} (rcx held the stand-in, now the real object) "
                       f"rcx=0x1 {regs}")
            if result is not None:
                out.append(f"{p} return {k} rax=0x{result:x}")
            for note in notes:
                out.append(f"{p} return {k} {note}")

        call("SteamInput006", 0, "rdx=0x1 r8=0x10 r9=0x0", 1)
        for i in range(n):
            call("SteamInput006", 3, "rdx=0x0 r8=0x0 r9=0x1a", 0x7FFCEA7D4DC0)
            call("SteamController008", 2, "rdx=0x0 r8=0x0 r9=0x1a", controller_rax)
            text = f' rdx->"{rdx_text}"' if rdx_text else ""
            notes = () if no_after else (
                ("after rdx->not readable",) if after is None else (f"after rdx->[{after}]",))
            call("SteamInput006", 6, f"rdx=0x{rdx[i % len(rdx)]:x} r8=0x0 r9=0x12{text}",
                 None if no_result else rax, notes)
        for line in extra_lines:
            out.append(f"{len(out) + 1} ms ThreadId(1) {line}")
        return out

    def run(lines, minimum, quiet=True):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "observe-1.log"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                ok = check_file(path, "self-check", minimum)
            return ok, out.getvalue()

    passing = [
        ("BB, one call at start", log(n=1), 1),
        ("CH, every frame", log(n=25), 20),
        ("HC, two stack buffers, pointer-like bytes",
         log(n=30, rdx=(0x1F45AFD410, 0x1F45AFD5A0), after=pointer_like), 20),
        ("text-like byte, then not printable", log(n=20, after="41ff0000 00000000 00000000 00000000"),
         20),
    ]
    failing = [
        ("no call", log(n=0), 1),
        ("too few calls for CH", log(n=19), 20),
        ("a call without a result line", log(n=20, no_result=True), 20),
        ("result 1", log(n=20, rax=1), 20),
        ("result with upper bits", log(n=20, rax=1 << 32), 20),
        ("rdx a bool", log(n=20, rdx=(0x1,)), 20),
        ("rdx a 32-bit number", log(n=20, rdx=(0xFFFFFFFF,)), 20),
        ("rdx UINT64_MAX", log(n=20, rdx=(ALL_ONES,)), 20),
        ("another SteamInput006 position",
         log(n=20, extra_lines=("SteamInput006#9 call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x0",)), 20),
        ("another input version",
         log(n=20, extra_lines=("SteamInput001#2 call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x0",)), 20),
        ("rdx an earlier controller result", log(n=20, controller_rax=0x1E2A8CB9D30), 20),
        ("rdx text in the call line", log(n=20, rdx_text="Gameplay"), 20),
        ("bytes a short text", log(n=20, after="47616d65 706c6179 00000000 00000000"), 20),
        ("bytes a long text", log(n=20, after="47616d65 706c6179 436f6e74 726f6c73"), 20),
        ("bytes a one-letter text", log(n=20, after="41000000 00000000 00000000 00000000"), 20),
        ("not readable", log(n=20, after=None), 20),
        ("no after note", log(n=20, no_after=True), 20),
    ]
    failed = 0
    for name, lines, minimum in passing:
        ok, out = run(lines, minimum)
        if not ok:
            failed += 1
            print(f"self-check '{name}': expected match, got MISMATCH\n{out}")
    for name, lines, minimum in failing:
        ok, out = run(lines, minimum)
        if ok:
            failed += 1
            print(f"self-check '{name}': expected MISMATCH, got match\n{out}")
    # Privacy: no byte, address or register value of a call is printed.
    _, out = run(log(n=30, rdx=(0x1F45AFD410, 0x1F45AFD5A0), after=pointer_like), 20)
    leaks = [s for s in ("1f45afd410", "1f45afd5a0", "309dcba8", "e2010000", "0x")
             if s in out.lower()]
    if leaks:
        failed += 1
        print(f"self-check 'privacy': printed {leaks} -> MISMATCH")
    # The command line, against a made-up starts.log in a temporary folder
    # (observelog.log_dir and PLAN_COMMITTED patched, restored afterwards).
    global PLAN_COMMITTED
    saved_plan, saved_dir = PLAN_COMMITTED, observelog.log_dir
    try:
        with tempfile.TemporaryDirectory() as folder:
            observelog.log_dir = lambda: Path(folder)
            PLAN_COMMITTED = datetime(2026, 1, 1, 12, 0, 0)
            after_plan, before_plan = "2026-01-01 12:00:05", "2026-01-01 11:59:59"
            starts = []

            def recorded(name, app, at):
                path = Path(folder) / name
                path.write_text("\n".join(log(n=25)) + "\n", encoding="utf-8")
                starts.append(f"{at} start {app}")
                starts.append(f"{at} log {app} {name}")
                return str(path)

            bb = recorded("observe-11.log", 1712830, after_plan)
            ch = recorded("observe-12.log", 4051150, after_plan)
            hc = recorded("observe-13.log", 2420510, after_plan)
            wrong = recorded("observe-14.log", 999, after_plan)
            early = recorded("observe-15.log", 1712830, before_plan)
            (Path(folder) / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
            cases = [
                ("all three accepted", [bb, ch, hc], 0,
                 "experiment 42: match (narrowed to GetConnectedControllers, BNewDataAvailable "
                 "or GetSessionInputConfigurationSettings)"),
                ("a log named twice", [bb, bb, hc], 1, DUPLICATE),
                ("a game not of the three", [wrong, ch, hc], 1,
                 "observe-14.log: game 999 not one of the three or its game already has a log "
                 "-> MISMATCH"),
                ("started before the plan", [early, ch, hc], 1,
                 "observe-15.log (Baldi's Basics Classic Remastered): started 2026-01-01 "
                 "11:59:59, before the plan commit 2026-01-01 12:00:00 -> MISMATCH"),
            ]
            for name, paths, want_code, want_line in cases:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = main(paths)
                text = out.getvalue()
                lines = text.splitlines()
                unwanted = DUPLICATE in lines and want_line != DUPLICATE
                if code != want_code or want_line not in lines or unwanted:
                    failed += 1
                    print(f"self-check 'command line, {name}': exit {code}\n{text}")
            PLAN_COMMITTED = None
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([bb, ch, hc])
            text = out.getvalue()
            if code == 0 or NO_PLAN not in text.splitlines():
                failed += 1
                print(f"self-check 'command line, no plan time': exit {code}\n{text}")
    finally:
        PLAN_COMMITTED, observelog.log_dir = saved_plan, saved_dir
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(main(sys.argv[1:]))
