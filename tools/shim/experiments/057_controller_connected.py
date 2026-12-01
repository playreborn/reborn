"""Experiment 57 (docs/shim/meanings.md, "Experiment 57"): SteamInput006
position 6 with a game controller connected.

Experiment 42 (PR #75) narrowed position 6 to GetConnectedControllers,
BNewDataAvailable or GetSessionInputConfigurationSettings: without a
controller every call returned 0 and left the 16 bytes at rdx zero. The
ISteamInput page (https://partner.steamgames.com/doc/api/ISteamInput, read
on 2026-12-01) says:

  GetConnectedControllers( InputHandle_t *handlesOut ) fills handlesOut
    (a STEAM_INPUT_MAX_COUNT = 16 sized array of uint64 handles) and
    returns "The number of handles written to handlesOut" (an int);
  BNewDataAvailable() takes no argument and returns a bool;
  GetSessionInputConfigurationSettings() takes no argument and returns a
    uint16 bitmask of ESteamInputConfigurationEnableType (None 0x0000,
    Playstation 0x0001, Xbox 0x0002, Generic 0x0004, Switch 0x0008).

With one controller connected (by the maintainer, a human action; the agent
sends no input), the runs of Chronigma (4051150) and HoloCure - Save the
Fans! (2420510) are recorded with the proxy of the run-only branch
loop/run-57-input-init-forwarded (draft PR #100):

  - SteamInput006 0 (Init) is forwarded to the official client (not in
    ANSWERS; still shadowed), so its input system initialises and can
    report the controller. --read-only cannot do this: it turns stand-ins
    off, and no SteamInput006 call would be logged at all.
  - READS for position 6 reads the 16 bytes at rdx before and after the
    call (ADR 0069). After a logged call <n> (call numbers 1 to 50 and
    every 10000th), after its result line:
      "<ms> ms ThreadId(<t>) SteamInput006#6 return <n> after rdx->[<16 bytes>] before [<16 bytes>]"
    (either side "not readable" instead of the bytes).
  - A call of position 6 that is not logged gets one line when the low 32
    bits of its result differ from the previous call's of the same
    stand-in position, or when the 16 bytes at rdx changed during it (at
    most 500 such lines per run):
      "<ms> ms ThreadId(<t>) SteamInput006#6 change <n> rax=0x<value> after rdx->[...] before [...]"

An observation is a logged call of position 6 (its result and its
after-and-before line) or a change line. Calls that are neither kept the
previous call's result (low 32 bits) and did not change the bytes.

Conditions (K, from the conditions file; any failing leaves the game not
decided, whatever the log shows):
  K1 a pre-run line (written by --pre-run, which first checks that
     reborn-observe says not armed and that Windows sees a controller, and
     writes nothing otherwise) with StateFlags 4 and at least one
     controller seen, written between PLAN_COMMITTED and the game's start
     in starts.log (both inclusive, to the second);
  K2 a post-run line (written by --post-run after run.sh ended) with at
     least one controller still seen, written not before the game's start;
  K3 the main session's line "<app id> dialog none" (no dialog of the
     official client was seen in the screenshots of the run; "closed", a
     dialog closed under ADR 0070, and "left", a dialog left open, both
     mean the run does not count).

Setup checks (any failing: not decided, a setup error):
  S1 SteamInput006 0 has at least one logged call, each with a result line,
     and no "answered by Reborn" line (Init forwarded);
  S2 every logged call of position 6 has exactly one after-and-before line,
     on the call's thread after its result line, and no plain
     "after rdx->[...]" line without "before" exists (the run branch's
     read);
  S3 position 6 has at least 20 logged calls (experiment 42's P1 for these
     games);
  S4 every change line is well formed, for a call number that is not
     logged (above 50 and not a multiple of 10000), and not a repeat.

P0 (reported): at least one observation has a non-zero result (low 32
bits). Otherwise the game is "not reported" and not decided. Possible
causes: the controller was not connected, not seen by the official client,
or Steam Input is not enabled for it; or position 6 is BNewDataAvailable,
which the page says reports new data only "since the last time action
data was accessed via GetDigitalActionData or GetAnalogActionData", so
with an untouched controller it may return 0 on every call.

Per candidate, over all observations of a reported game:
  GetConnectedControllers (G):
    G1 every result (low 32 bits) is a count from 0 to 16;
    G2 every observation with a result from 1 to 16 has readable bytes
       after the call whose first 8 (the first handle) are not zero;
    G3 at least one observation with a result of at least 1 wrote a
       handle: readable bytes before and after, the first 8 after not
       zero and different from the first 8 before.
  BNewDataAvailable (B):
    B1 every result has its lowest byte 0 or 1 (a bool);
    B2 every observation left the 16 bytes unchanged (before equals after,
       both readable or both not readable).
  GetSessionInputConfigurationSettings (C):
    C1 every result's low 16 bits use only the page's four bits (at most
       15);
    C2 as B2.
A candidate is consistent with a game when all its predictions hold; G and
the other two exclude each other (G3 needs a write, B2 and C2 forbid one).

Reading (fixed in meanings.md before the runs), over the decided games:
  - both games decided and exactly one candidate consistent with both:
    "confirmed <candidate>";
  - both decided and more than one consistent with both: "narrowed to
    ..." (with a PlayStation controller, bitmask 1, this is the best
    possible outcome for B and C; an Xbox controller, bitmask 2,
    separates them);
  - at least one decided game and no candidate consistent with all
    decided games: "no candidate fits" (recorded; position 6 goes back to
    the page);
  - otherwise "not decided".

Log checks (LOOP.md step 4): each log a different file, recorded by run.sh
in starts.log (observelog.app_of) for one of the two games, at most one per
game, started (observelog.start_of) not before PLAN_COMMITTED, the
committer time (local) of the commit with the final plan and this script,
set in a follow-up commit. While it is None every log is rejected, and a
rejected log means nothing is decided.

Never prints a register value, an address, a byte, a handle or a text;
results only as counts per class. --pre-run and --post-run print the
StateFlags number and the controller counts only.

Usage: python tools/shim/experiments/057_controller_connected.py --controllers
       python tools/shim/experiments/057_controller_connected.py --pre-run <app id> --conditions <file>
       python tools/shim/experiments/057_controller_connected.py --post-run <app id> --conditions <file>
       python tools/shim/experiments/057_controller_connected.py --conditions <file> <log> ... (up to two logs)
       python tools/shim/experiments/057_controller_connected.py --self-check
(--controllers prints how many controllers Windows sees, XInput slots and
present HID game controllers, and writes nothing; --self-check runs
made-up logs, conditions files, manifests, status outputs, controller
counts and a made-up starts.log in a temporary folder with LOCALAPPDATA
pointed there; no real log, conditions file, manifest or starts.log is
read, reborn-observe is not run and no controller is queried)
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

INIT = "SteamInput006#0"
POSITION_6 = "SteamInput006#6"
CH, HC = 4051150, 2420510
GAMES = {CH: "Chronigma", HC: "HoloCure - Save the Fans!"}
PLAN_COMMITTED = datetime(2026, 12, 1, 11, 28, 25)  # commit 53aa146 on loop/plan-42-controller (plan after review, local committer time)
MANIFEST_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps")
LOG_FIRST, LOG_EVERY = 50, 10_000
MIN_LOGGED_6 = 20
MAX_COUNT = 16  # STEAM_INPUT_MAX_COUNT (the page)
BITMASK = 0x000F  # the page's four ESteamInputConfigurationEnableType bits
CANDIDATES = ("GetConnectedControllers", "BNewDataAvailable",
              "GetSessionInputConfigurationSettings")
MATCH, MISMATCH = "match", "MISMATCH"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return|change) (\d+) (.*)$")
RAX = re.compile(r"^rax=0x([0-9a-f]+)(?:\s|$)")
RDX = re.compile(r"(?:^|\s)rdx=0x([0-9a-f]+)(?:\s|$)")
SIDE = r"(\[[0-9a-f]{8} [0-9a-f]{8} [0-9a-f]{8} [0-9a-f]{8}\]|not readable)"
AROUND = re.compile(r"^after rdx->" + SIDE + " before " + SIDE + "$")
PLAIN_AFTER = re.compile(r"^after rdx->(?!.* before )")
CHANGE = re.compile(r"^rax=0x([0-9a-f]+) after rdx->" + SIDE + " before " + SIDE + "$")
ANSWER_NOTE = "answered by Reborn, not forwarded"
TIME = r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"  # run.sh's `date '+%F %T'` in starts.log (local time)
PRE_LINE = re.compile(r"^(\d+) pre-run stateflags (\S+) xinput (\d+) hid (\d+) " + TIME + "$")
POST_LINE = re.compile(r"^(\d+) post-run xinput (\d+) hid (\d+) " + TIME + "$")
DIALOG_LINE = re.compile(r"^(\d+) dialog (none|closed|left)$")
OBSERVE = Path(__file__).resolve().parents[3] / "target" / "debug" / "reborn-observe.exe"
MANIFEST_STATE = re.compile(r'^\s*"StateFlags"\s+"(\d+)"\s*$')
READY = "4"
# HID game controllers by their usage (Generic Desktop page 1, joystick 4
# or game pad 5), independent of the language of the device name.
HID_QUERY = ("@(Get-PnpDevice -PresentOnly -Class HIDClass -ErrorAction SilentlyContinue | "
             "Where-Object { $_.HardwareID -match 'HID_DEVICE_UP:0001_U:000[45]' }).Count")


def verdict(ok):
    return MATCH if ok else MISMATCH


def side(text):
    """The 16 bytes of one side of an after-and-before note, or None."""
    return None if text == "not readable" else bytes.fromhex(text[1:-1].replace(" ", ""))


def logged(number):
    return number <= LOG_FIRST or number % LOG_EVERY == 0


# --- the log ------------------------------------------------------------------

class Log:
    """The method lines of one log, in file order: (line index, ms, thread,
    label, kind, number, rest)."""

    def __init__(self, path):
        self.lines = []
        with open(path, encoding="utf-8", errors="replace") as f:
            for at, raw in enumerate(f):
                m = LINE.match(raw.rstrip("\n"))
                if m:
                    ms, thread, interface, pos, kind, number, rest = m.groups()
                    self.lines.append((at, int(ms), int(thread), f"{interface}#{pos}", kind,
                                       int(number), rest))


def check_init(log):
    """S1: (logged calls, answered lines, calls with a result line, shadow
    match lines, other shadow lines, ok)."""
    calls, answered, results, matches, other_shadow = {}, 0, set(), 0, 0
    for _, _, _, label, kind, number, rest in log.lines:
        if label != INIT:
            continue
        if kind == "call" and rest.startswith("("):
            calls[number] = True
        elif kind == "call" and rest == ANSWER_NOTE:
            answered += 1
        elif kind == "return" and RAX.match(rest) and number in calls:
            results.add(number)
        elif kind == "return" and rest.startswith("shadow match"):
            matches += 1
        elif kind == "return" and rest.startswith("shadow"):
            other_shadow += 1
    ok = len(calls) >= 1 and answered == 0 and len(results) == len(calls)
    return len(calls), answered, len(results), matches, other_shadow, ok


def observations(log):
    """The observations of position 6 and the setup counts of S2 to S4.
    An observation: {"kind", "ms", "number", "result", "after", "before"}."""
    calls, order = {}, []
    plain = changes = bad_changes = 0
    seen_changes = set()
    for at, ms, thread, label, kind, number, rest in log.lines:
        if label != POSITION_6:
            continue
        if kind == "call":
            if rest.startswith("("):
                m = RDX.search(rest)
                call = {"kind": "logged", "ms": ms, "number": number, "thread": thread,
                        "rdx": int(m.group(1), 16) if m else None, "results": [],
                        "arounds": [], "at": at}
                calls[number] = call
                order.append(call)
            continue
        if kind == "change":
            changes += 1
            m = CHANGE.match(rest)
            if m is None or logged(number) or number in seen_changes:
                bad_changes += 1
                continue
            seen_changes.add(number)
            order.append({"kind": "change", "ms": ms, "number": number,
                          "result": int(m.group(1), 16), "after": side(m.group(2)),
                          "before": side(m.group(3))})
            continue
        call = calls.get(number)
        if PLAIN_AFTER.match(rest):
            plain += 1
            continue
        m = RAX.match(rest)
        if m and call is not None:
            call["results"].append((at, thread, int(m.group(1), 16)))
            continue
        a = AROUND.match(rest)
        if a and call is not None:
            call["arounds"].append((at, thread, side(a.group(1)), side(a.group(2))))
    good = 0
    for call in (c for c in order if c["kind"] == "logged"):
        ok = (len(call["results"]) == 1 and len(call["arounds"]) == 1
              and call["results"][0][1] == call["thread"]
              and call["arounds"][0][1] == call["thread"]
              and call["results"][0][0] < call["arounds"][0][0])
        if ok:
            good += 1
            call["result"] = call["results"][0][2]
            call["after"], call["before"] = call["arounds"][0][2], call["arounds"][0][3]
    logged_calls = [c for c in order if c["kind"] == "logged"]
    setup = {"logged": len(logged_calls), "good": good, "plain": plain, "changes": changes,
             "bad_changes": bad_changes, "cap": changes >= 500,
             "s2": good == len(logged_calls) and plain == 0,
             "s3": len(logged_calls) >= MIN_LOGGED_6, "s4": bad_changes == 0}
    usable = [c for c in order if "result" in c]
    return usable, setup, calls


def first8(data):
    return None if data is None else data[:8]


def judge_candidates(obs):
    """Counts and consistency per candidate over a reported game's
    observations."""
    low32 = [o["result"] & 0xFFFF_FFFF for o in obs]
    nonzero = [o for o, r in zip(obs, low32) if r != 0]
    counted = [o for o, r in zip(obs, low32) if 1 <= r <= MAX_COUNT]
    g1 = sum(1 for r in low32 if r <= MAX_COUNT)
    g2 = sum(1 for o in counted if o["after"] is not None and any(o["after"][:8]))
    g3 = sum(1 for o, r in zip(obs, low32)
             if r >= 1 and o["after"] is not None and o["before"] is not None
             and any(o["after"][:8]) and first8(o["after"]) != first8(o["before"]))
    b1 = sum(1 for o in obs if o["result"] & 0xFF in (0, 1))
    unchanged = sum(1 for o in obs if o["after"] == o["before"])
    c1 = sum(1 for o in obs if o["result"] & 0xFFFF <= BITMASK)
    out = {
        "observations": len(obs), "nonzero": len(nonzero), "counted": len(counted),
        "g1": g1, "g2": g2, "g3": g3, "b1": b1, "unchanged": unchanged, "c1": c1,
        "GetConnectedControllers": g1 == len(obs) and g2 == len(counted) and g3 >= 1,
        "BNewDataAvailable": b1 == len(obs) and unchanged == len(obs),
        "GetSessionInputConfigurationSettings": c1 == len(obs) and unchanged == len(obs),
    }
    out["classes"] = (sum(1 for r in low32 if r == 0), sum(1 for r in low32 if r == 1),
                      sum(1 for r in low32 if 2 <= r <= MAX_COUNT),
                      sum(1 for r in low32 if r > MAX_COUNT))
    out["first_ms"] = nonzero[0]["ms"] if nonzero else None
    return out


def handle_uses(log, obs):
    """Survey: other SteamInput or SteamController positions called (labels)
    and how many of their calls had rdx equal to a handle written at rdx by
    position 6."""
    handles = {int.from_bytes(o["after"][:8], "little") for o in obs
               if o["after"] is not None and any(o["after"][:8])
               and first8(o["after"]) != first8(o["before"])}
    others, uses = set(), 0
    for _, _, _, label, kind, _, rest in log.lines:
        if kind != "call" or not rest.startswith("("):
            continue
        if not (label.startswith("SteamInput") or label.startswith("SteamController")):
            continue
        if label in (INIT, "SteamInput006#3", POSITION_6):
            continue
        others.add(label)
        m = RDX.search(rest)
        if m and int(m.group(1), 16) in handles:
            uses += 1
    return sorted(others), uses


# --- conditions -----------------------------------------------------------------

def read_conditions(path):
    """{app: {"pre": (state, xinput, hid, time), "post": (xinput, hid,
    time), "dialog": text}} from the conditions file, or None and why it
    is rejected."""
    if path is None:
        return None, "no conditions file given (--conditions)"
    if not Path(path).is_file():
        return None, "conditions file missing"
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, raw in enumerate(f, 1):
            text = raw.strip()
            if not text:
                continue
            pre, post, dialog = PRE_LINE.match(text), POST_LINE.match(text), DIALOG_LINE.match(text)
            m = pre or post or dialog
            if m is None:
                return None, f"conditions file line {number} is not of the planned form"
            app = int(m.group(1))
            if app not in GAMES:
                return None, f"conditions file line {number} names a game not in the plan"
            kind = "pre" if pre else "post" if post else "dialog"
            game = out.setdefault(app, {})
            if kind in game:
                return None, f"conditions file line {number} repeats a line of that game"
            try:
                if pre:
                    game[kind] = (pre.group(2), int(pre.group(3)), int(pre.group(4)),
                                  datetime.strptime(pre.group(5), TIME_FORMAT))
                elif post:
                    game[kind] = (int(post.group(2)), int(post.group(3)),
                                  datetime.strptime(post.group(4), TIME_FORMAT))
                else:
                    game[kind] = dialog.group(2)
            except ValueError:
                return None, f"conditions file line {number} is not of the planned form"
    return out, None


def check_conditions(game, started):
    """K1 to K3 for one game: (holds, text)."""
    pre, post, dialog = game.get("pre"), game.get("post"), game.get("dialog")
    why = []
    if pre is None:
        why.append("no pre-run line")
    else:
        state, xinput, hid, at = pre
        if state != READY:
            why.append(f"StateFlags {state}")
        if xinput + hid < 1:
            why.append("no controller seen before the run")
        if PLAN_COMMITTED is None or at < PLAN_COMMITTED:
            why.append("pre-run check before the plan commit")
        if started is None or at > started:
            why.append("pre-run check after the game's start")
    if post is None:
        why.append("no post-run line")
    else:
        xinput, hid, at = post
        if xinput + hid < 1:
            why.append("no controller seen after the run")
        if started is None or at < started:
            why.append("post-run check before the game's start")
    if dialog is None:
        why.append("no dialog line")
    elif dialog != "none":
        why.append(f"dialog {dialog} (the run does not count)")
    if why:
        return False, "does not hold (" + "; ".join(why) + ")"
    return True, ("holds (StateFlags 4, a controller seen before and after the run, no dialog, "
                  "checked after the plan commit and not after the game's start)")


# --- one game ---------------------------------------------------------------------

def check_game(path, app, conditions, started):
    """Prints the lines of one game; returns ("decided", set of consistent
    candidates) or ("not decided", why)."""
    head = f"{Path(path).name} ({GAMES[app]})"
    k_ok, k_text = check_conditions(conditions, started)
    print(f"{head} K: {k_text}")
    log = Log(path)
    n_init, answered, returned, matches, other_shadow, s1 = check_init(log)
    print(f"{head} S1: {n_init} logged calls of SteamInput006 0, {answered} answered by Reborn, "
          f"{returned} with a result line -> {verdict(s1)}")
    obs, setup, _ = observations(log)
    print(f"{head} S2: {setup['logged']} logged calls of SteamInput006 6, {setup['good']} with one "
          f"after-and-before line after the result on the call's thread, {setup['plain']} plain "
          f"after lines -> {verdict(setup['s2'])}")
    print(f"{head} S3: {setup['logged']} logged calls of position 6 (at least {MIN_LOGGED_6}) -> "
          f"{verdict(setup['s3'])}")
    print(f"{head} S4: {setup['changes']} change lines, {setup['bad_changes']} malformed, repeated "
          f"or for a logged call number, cap of 500 reached: {'yes' if setup['cap'] else 'no'} -> "
          f"{verdict(setup['s4'])}")
    setup_ok = s1 and setup["s2"] and setup["s3"] and setup["s4"]
    counts = judge_candidates(obs)
    reported = counts["nonzero"] >= 1
    print(f"{head} P0: {counts['observations']} observations, {counts['nonzero']} with a non-zero "
          f"result -> {'reported' if reported else 'not reported'}")
    n = counts["observations"]
    print(f"{head} G: G1 {counts['g1']} of {n} results a count of 0 to {MAX_COUNT}; G2 "
          f"{counts['g2']} of {counts['counted']} results of 1 to {MAX_COUNT} with a non-zero first "
          f"handle after; G3 {counts['g3']} calls with a non-zero result that wrote a non-zero "
          f"first handle -> {'consistent' if counts[CANDIDATES[0]] else 'ruled out'}")
    print(f"{head} B: B1 {counts['b1']} of {n} results with the lowest byte 0 or 1; B2 "
          f"{counts['unchanged']} of {n} calls left the bytes unchanged -> "
          f"{'consistent' if counts[CANDIDATES[1]] else 'ruled out'}")
    print(f"{head} C: C1 {counts['c1']} of {n} results within the page's four bits; C2 "
          f"{counts['unchanged']} of {n} calls left the bytes unchanged -> "
          f"{'consistent' if counts[CANDIDATES[2]] else 'ruled out'}")
    others, uses = handle_uses(log, obs)
    zero, one, few, many = counts["classes"]
    first = "none" if counts["first_ms"] is None else f"{counts['first_ms']} ms"
    print(f"{head} survey: first non-zero result at {first}; results zero {zero}, one {one}, two "
          f"to {MAX_COUNT} {few}, above {MAX_COUNT} {many}; other SteamInput or SteamController "
          f"positions called: {', '.join(others) if others else 'none'}; their calls with rdx "
          f"equal to a written handle: {uses}; Init shadow lines: match {matches}, other "
          f"{other_shadow}")
    if not k_ok:
        print(f"{head}: not decided (conditions)")
        return "not decided", "conditions"
    if not setup_ok:
        print(f"{head}: not decided (setup error)")
        return "not decided", "setup"
    if not reported:
        print(f"{head}: not decided (the controller was not reported)")
        return "not decided", "not reported"
    fits = {c for c in CANDIDATES if counts[c]}
    print(f"{head}: consistent with {', '.join(c for c in CANDIDATES if c in fits) or 'none'}")
    return "decided", fits


# --- main --------------------------------------------------------------------------

def main(paths, conditions_file=None):
    """Checks the logs and the conditions file and prints the reading;
    returns True only when a reading other than "not decided" is reached."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    conditions, why = read_conditions(conditions_file)
    if conditions is None:
        print(f"{why} -> MISMATCH")
        rejected = True
    accepted, seen = {}, set()
    if len(paths) > len(GAMES):
        print(f"{len(paths)} logs given, at most {len(GAMES)} -> MISMATCH")
        rejected = True
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print(f"{name}: a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
        if not Path(path).is_file():
            print(f"{name}: no such log -> MISMATCH")
            rejected = True
            continue
        app = observelog.app_of(path)
        if app not in GAMES:
            print(f"{name}: game {app} not expected -> MISMATCH")
            rejected = True
            continue
        if app in accepted:
            print(f"{name} ({GAMES[app]}): more than one log of this game -> MISMATCH")
            rejected = True
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            rejected = True
            continue
        accepted[app] = path
    if rejected:
        print("experiment 57: not decided (a log or the conditions file was rejected)")
        return False
    outcome = {}
    for app in GAMES:
        if app in accepted:
            path = accepted[app]
            outcome[app] = check_game(path, app, conditions.get(app, {}),
                                      observelog.start_of(path))
        else:
            print(f"{GAMES[app]}: no log given, not run this round")
    decided = {app: fits for app, (state, fits) in outcome.items() if state == "decided"}
    undecided = [app for app, (state, _) in outcome.items() if state != "decided"]
    not_run = [app for app in GAMES if app not in outcome]
    print(f"SteamInput006 6 with a controller: decided in {len(decided)} games, not decided in "
          f"{len(undecided)}, not run in {len(not_run)}")
    if not decided:
        print("experiment 57: not decided (no game decided)")
        return False
    common = set(CANDIDATES)
    for fits in decided.values():
        common &= fits
    if not common:
        print("no candidate is consistent with every decided game")
        print("experiment 57: no candidate fits")
        return True
    names = ", ".join(c for c in CANDIDATES if c in common)
    if len(decided) < len(GAMES):
        print(f"consistent with the decided game only: {names}")
        print(f"experiment 57: not decided (fewer than {len(GAMES)} games decided)")
        return False
    if len(common) == 1:
        print(f"experiment 57: confirmed {names}")
        return True
    print(f"experiment 57: narrowed to {names}")
    return True


# --- pre-run, post-run, controllers -----------------------------------------------

def manifest_state(app):
    """The StateFlags value of the game's app manifest (only that line is
    read), or "none"."""
    try:
        with open(MANIFEST_DIR / f"appmanifest_{app}.acf", encoding="utf-8",
                  errors="replace") as f:
            for raw in f:
                m = MANIFEST_STATE.match(raw.rstrip("\n"))
                if m:
                    return m.group(1)
    except OSError:
        pass
    return "none"


def observe_status():
    """`reborn-observe.exe status` of this checkout, or None."""
    try:
        done = subprocess.run([str(OBSERVE), "status"], capture_output=True, text=True,
                              timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def says_not_armed(text):
    lines = [raw.strip() for raw in (text or "").splitlines()]
    return ("Not armed." in lines and not any(line.startswith("Armed") for line in lines)
            and "The value points to the proxy." not in lines)


def xinput_count():
    """How many of the four XInput slots report a connected controller
    (XInputGetState returns 0), or None. Only reads; the state buffer is
    cleared afterwards and nothing of it is kept."""
    try:
        import ctypes
        dll = ctypes.WinDLL("xinput1_4.dll")
    except (OSError, AttributeError, ImportError):
        return None
    state = ctypes.create_string_buffer(16)
    connected = sum(1 for user in range(4) if dll.XInputGetState(user, state) == 0)
    ctypes.memset(state, 0, 16)
    return connected


def hid_count():
    """How many present HID game controllers (joystick or game pad usage)
    Windows lists, or None."""
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-Command", HID_QUERY],
                              capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    text = done.stdout.strip()
    return int(text) if done.returncode == 0 and text.isdigit() else None


def controller_counts():
    xinput, hid = xinput_count(), hid_count()
    return None if xinput is None or hid is None else (xinput, hid)


def game_of(app_text, step):
    if not app_text or not app_text.isdigit() or int(app_text) not in GAMES:
        print(f"{step}: {app_text} is not a game of this plan -> do not run")
        return None
    return int(app_text)


def existing(path, app):
    """The kinds of line the conditions file already has for `app`."""
    kinds = set()
    if Path(path).exists():
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                parts = raw.split()
                if parts[:1] == [str(app)] and len(parts) > 1:
                    kinds.add(parts[1])
    return kinds


def pre_run(app_text, conditions_file, status=observe_status, controllers=controller_counts,
            now=datetime.now):
    """Checks not armed and a controller seen (writing nothing otherwise),
    then appends the pre-run line; True only for StateFlags 4."""
    app = game_of(app_text, "pre-run")
    if app is None:
        return False
    head = f"pre-run {app} ({GAMES[app]})"
    if conditions_file is None:
        print(f"{head}: no conditions file given (--conditions) -> do not run")
        return False
    if "pre-run" in existing(conditions_file, app):
        print(f"{head}: already checked this round, nothing written -> do not run")
        return False
    if not says_not_armed(status()):
        print(f"{head}: reborn-observe status does not say not armed (or could not be run), "
              "nothing written -> do not run")
        return False
    counts = controllers()
    if counts is None or sum(counts) < 1:
        seen = "could not be queried" if counts is None else "xinput 0, hid 0"
        print(f"{head}: no controller seen ({seen}), nothing written -> do not run; ask the "
              "maintainer to check that the controller is connected, then check again")
        return False
    state = manifest_state(app)
    with open(conditions_file, "a", encoding="utf-8") as f:
        f.write(f"{app} pre-run stateflags {state} xinput {counts[0]} hid {counts[1]} "
                f"{now().strftime(TIME_FORMAT)}\n")
    if state == READY:
        print(f"{head}: StateFlags {state}, controllers xinput {counts[0]}, hid {counts[1]} -> run")
        return True
    print(f"{head}: StateFlags {state} -> do not run: skip this game this round and start no "
          "update, download, installation or verification")
    return False


def post_run(app_text, conditions_file, controllers=controller_counts, now=datetime.now):
    """After run.sh ended: appends the post-run line with the controller
    counts; True when at least one controller is still seen."""
    app = game_of(app_text, "post-run")
    if app is None:
        return False
    head = f"post-run {app} ({GAMES[app]})"
    if conditions_file is None:
        print(f"{head}: no conditions file given (--conditions)")
        return False
    kinds = existing(conditions_file, app)
    if "pre-run" not in kinds:
        print(f"{head}: no pre-run line for this game, nothing written")
        return False
    if "post-run" in kinds:
        print(f"{head}: already checked, nothing written")
        return False
    counts = controllers()
    if counts is None:
        print(f"{head}: controllers could not be queried, nothing written; check again")
        return False
    with open(conditions_file, "a", encoding="utf-8") as f:
        f.write(f"{app} post-run xinput {counts[0]} hid {counts[1]} "
                f"{now().strftime(TIME_FORMAT)}\n")
    still = sum(counts) >= 1
    print(f"{head}: controllers xinput {counts[0]}, hid {counts[1]} -> "
          f"{'still seen' if still else 'NOT SEEN: the run does not count'}")
    return still


def show_controllers(controllers=controller_counts):
    counts = controllers()
    if counts is None:
        print("controllers: could not be queried")
        return False
    print(f"controllers: xinput {counts[0]}, hid {counts[1]} -> "
          f"{'seen' if sum(counts) >= 1 else 'none seen'}")
    return sum(counts) >= 1


# --- self-check ----------------------------------------------------------------------

ADDRESS = "0x7ff612340000"
ZERO = "[00000000 00000000 00000000 00000000]"
HANDLE = "[11223344 55667788 00000000 00000000]"
HANDLE2 = "[11223344 55667788 99aabbcc ddeeff10]"
# Made-up values and texts that must never be printed.
LEAKS = ("0x", "rax", "xmm", "11223344", "55667788", "7ff6", "client 1", "Reborn 1",
         "00000000")


def init_lines(answered=False, result=True, ms=100):
    p = f"{ms} ms ThreadId(1) {INIT}"
    out = [f"{p} call 1 (rcx held the stand-in, now the real object) rcx=0x1 rdx=0x1 r8=0x3 "
           "r9=0x4 xmm0=0x0"]
    if answered:
        out.append(f"{p} call 1 {ANSWER_NOTE}")
    if result:
        out.append(f"{p} return 1 rax=0x1 xmm0=0x0")
    if not answered:
        out.append(f"{p} return 1 shadow match: client 1, Reborn 1")
    return out


def six_lines(number, rax="0x0", after=ZERO, before=ZERO, ms=None, thread=1, plain=False,
              result=True, around=True, rdx=ADDRESS):
    ms = 1000 + number if ms is None else ms
    p = f"{ms} ms ThreadId({thread}) {POSITION_6}"
    out = [f"{p} call {number} (rcx held the stand-in, now the real object) rcx=0x1 rdx={rdx} "
           "r8=0x3 r9=0x4 xmm0=0x0"]
    if result:
        out.append(f"{p} return {number} rax={rax} xmm0=0x0")
    if plain:
        out.append(f"{p} return {number} after rdx->{after}")
    elif around:
        out.append(f"{p} return {number} after rdx->{after} before {before}")
    return out


def change_line(number, rax="0x1", after=HANDLE, before=ZERO, ms=None):
    ms = 5000 + number if ms is None else ms
    return f"{ms} ms ThreadId(1) {POSITION_6} change {number} rax={rax} after rdx->{after} before {before}"


def frame3(number):
    p = f"{1000 + number} ms ThreadId(1) SteamInput006#3"
    return [f"{p} call {number} (rcx held the stand-in, now the real object) rcx=0x1 rdx=0x0 "
            "r8=0x3 r9=0x4 xmm0=0x0", f"{p} return {number} rax=0xc0 xmm0=0x0"]


def game_log(init=None, six=None, frames=50, changes=(), extra=()):
    """A made-up log: CreateInterface, Init (forwarded, shadowed), per frame
    SteamInput006 3 and 6 (numbers 1..frames), then change lines and extra
    lines. `six(i)` gives the lines of call i of 6 (None: zero result,
    zero bytes)."""
    out = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
    out += init_lines() if init is None else init
    for i in range(1, frames + 1):
        out += frame3(i)
        lines = six(i) if six is not None else None
        out += six_lines(i) if lines is None else lines
    out += list(changes)
    out += list(extra)
    return out


def connected_controllers(i):
    """GetConnectedControllers: 0 for calls 1..10, then 1 with the handle
    written in call 11 and kept afterwards."""
    if i <= 10:
        return None
    return six_lines(i, rax="0x1", after=HANDLE, before=ZERO if i == 11 else HANDLE)


def new_data(i):
    """BNewDataAvailable: 0 and 1 alternating after call 10, nothing written."""
    if i <= 10:
        return None
    return six_lines(i, rax="0x1" if i % 2 else "0x0")


def bitmask(value):
    """GetSessionInputConfigurationSettings: `value` from call 5 on."""
    return lambda i: None if i < 5 else six_lines(i, rax=value)


def self_check():
    """Runs made-up logs through main and the pre-run, post-run and
    controller steps in a temporary folder (LOCALAPPDATA and the manifest
    folder pointed there, restored after)."""
    global PLAN_COMMITTED, MANIFEST_DIR
    saved = (os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED, MANIFEST_DIR)
    failed = []

    def judge(case, ok, lines):
        print(f"self-check '{case}': -> {verdict(ok)}")
        if not ok:
            failed.append(case)
            for printed in lines:
                print(f"    | {printed}")

    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LOCALAPPDATA"] = tmp
            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            MANIFEST_DIR = Path(tmp) / "manifests"
            MANIFEST_DIR.mkdir()
            folder = observelog.log_dir()
            folder.mkdir(parents=True)
            starts, counter, made = [], [0], [0]

            def record(app, lines, at=None, name=None):
                counter[0] += 1
                n = counter[0]
                name = name or f"observe-{1000 + n}.log"
                at = at or f"2030-01-01 {10 + n // 60:02d}:{n % 60:02d}:00"
                (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
                starts.append(f"{at} start {app}")
                starts.append(f"{at[:-2]}30 log {app} {name}")
                (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
                return str(folder / name)

            def conditions(apps=(CH, HC), state=None, pre=None, post=None, dialog=None,
                           checked=None, after=None, drop=(), extra=()):
                """A made-up conditions file: per game StateFlags 4 and one
                controller before (at 09:30) and after (at 23:00) the run
                and no dialog, except where given ({app: value})."""
                made[0] += 1
                path = Path(tmp) / f"conditions-{made[0]}.txt"
                lines = []
                for app in apps:
                    px, ph = (pre or {}).get(app, (1, 0))
                    qx, qh = (post or {}).get(app, (1, 0))
                    if (app, "pre") not in drop:
                        lines.append(f"{app} pre-run stateflags {(state or {}).get(app, READY)} "
                                     f"xinput {px} hid {ph} "
                                     f"{(checked or {}).get(app, '2030-01-01 09:30:00')}")
                    if (app, "post") not in drop:
                        lines.append(f"{app} post-run xinput {qx} hid {qh} "
                                     f"{(after or {}).get(app, '2030-01-01 23:00:00')}")
                    if (app, "dialog") not in drop:
                        lines.append(f"{app} dialog {(dialog or {}).get(app, 'none')}")
                path.write_text("\n".join(lines + list(extra)) + "\n", encoding="utf-8")
                return str(path)

            def run(paths, cond):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    result = main(paths, cond)
                return result, out.getvalue().splitlines()

            def case(name, ch=None, hc=None, cond=None, want=None, also=(), result=None,
                     paths=None):
                """`ch`/`hc` are log lines (None: the game is not given);
                `want` the last printed line; `also` lines that must be
                printed too."""
                if paths is None:
                    paths = []
                    if ch is not None:
                        paths.append(record(CH, ch))
                    if hc is not None:
                        paths.append(record(HC, hc))
                ok_result, lines = run(paths, conditions() if cond is None else cond)
                ok = bool(lines) and lines[-1] == want and all(
                    any(a in line for line in lines) for a in also)
                ok = ok and not any(leak in line for line in lines for leak in LEAKS)
                if result is not None:
                    ok = ok and ok_result is result
                judge(name, ok, lines)

            gcc = game_log(six=connected_controllers)
            # --- readings ---------------------------------------------------
            case("GetConnectedControllers in both", gcc, gcc,
                 want="experiment 57: confirmed GetConnectedControllers", result=True,
                 also=("G1 50 of 50 results a count of 0 to 16; G2 40 of 40 results of 1 to 16 "
                       "with a non-zero first handle after; G3 1 calls with a non-zero result "
                       "that wrote a non-zero first handle -> consistent",
                       "B: B1 50 of 50 results with the lowest byte 0 or 1; B2 49 of 50 calls "
                       "left the bytes unchanged -> ruled out",
                       ": consistent with GetConnectedControllers",
                       "survey: first non-zero result at 1011 ms; results zero 10, one 40, two "
                       "to 16 0, above 16 0; other SteamInput or SteamController positions "
                       "called: none; their calls with rdx equal to a written handle: 0; Init "
                       "shadow lines: match 1, other 0"))
            # the write happens in a call that is not logged: a change line
            late = game_log(changes=[change_line(70)])
            case("written in a change line only", late, late,
                 want="experiment 57: confirmed GetConnectedControllers",
                 also=("S4: 1 change lines, 0 malformed, repeated or for a logged call number, "
                       "cap of 500 reached: no -> match", "first non-zero result at 5070 ms"))
            # two controllers: count 2, both handles written
            two = game_log(six=lambda i: six_lines(i, rax="0x2", after=HANDLE2,
                                                   before=ZERO if i == 1 else HANDLE2))
            case("two controllers", two, two, want="experiment 57: confirmed GetConnectedControllers",
                 also=("results zero 0, one 0, two to 16 50, above 16 0",))
            # upper bits of rax left over: only the low 32 bits count
            upper = game_log(six=lambda i: six_lines(i, rax="0x7ff600000001", after=HANDLE,
                                                     before=ZERO if i == 1 else HANDLE))
            case("upper bits left over (count 1)", upper, upper,
                 want="experiment 57: confirmed GetConnectedControllers")
            nd = game_log(six=new_data)
            case("BNewDataAvailable and bitmask 1: narrowed", nd, nd,
                 want="experiment 57: narrowed to BNewDataAvailable, "
                      "GetSessionInputConfigurationSettings",
                 also=("G1 50 of 50 results a count of 0 to 16; G2 0 of 20 results of 1 to 16 "
                       "with a non-zero first handle after; G3 0 calls with a non-zero result "
                       "that wrote a non-zero first handle -> ruled out",))
            xbox = game_log(six=bitmask("0x2"))
            case("bitmask Xbox in both", xbox, xbox,
                 want="experiment 57: confirmed GetSessionInputConfigurationSettings",
                 also=("B: B1 4 of 50 results with the lowest byte 0 or 1; B2 50 of 50 calls "
                       "left the bytes unchanged -> ruled out",))
            case("bitmask Xbox and bool: GSICS in both", xbox, nd,
                 want="experiment 57: confirmed GetSessionInputConfigurationSettings")
            ps = game_log(six=bitmask("0x1"))
            case("bitmask PlayStation in both: narrowed", ps, ps,
                 want="experiment 57: narrowed to BNewDataAvailable, "
                      "GetSessionInputConfigurationSettings")
            mixed = game_log(six=lambda i: six_lines(i, rax="0x103") if i > 10 else None)
            case("bool with upper bits in byte 1 (0x103): neither bool nor bitmask, not a count "
                 "with a handle", mixed, mixed, want="experiment 57: no candidate fits",
                 result=True)
            bool_upper = game_log(six=lambda i: six_lines(i, rax="0x7ff600000001") if i > 10
                                  else None)
            case("bool true with upper leftovers: narrowed", bool_upper, bool_upper,
                 want="experiment 57: narrowed to BNewDataAvailable, "
                      "GetSessionInputConfigurationSettings")
            case("games disagree: no candidate fits", gcc, xbox,
                 want="experiment 57: no candidate fits",
                 also=("no candidate is consistent with every decided game",))
            big = game_log(six=lambda i: six_lines(i, rax="0x11", after=HANDLE,
                                                   before=ZERO if i == 1 else HANDLE))
            case("count above 16", big, big, want="experiment 57: no candidate fits")
            nohandle = game_log(six=lambda i: six_lines(i, rax="0x1") if i > 10 else None,
                                changes=[change_line(70, after=HANDLE, before=ZERO, rax="0x1")])
            case("a count of 1 with zero bytes after rules G out", nohandle, nohandle,
                 want="experiment 57: no candidate fits",
                 also=("G2 1 of 41 results of 1 to 16 with a non-zero first handle after; G3 1 "
                       "calls with a non-zero result that wrote a non-zero first handle -> "
                       "ruled out",))
            unread = game_log(six=lambda i: six_lines(i, rax="0x1", after="not readable",
                                                      before="not readable") if i > 10 else None)
            case("not readable both sides, result 1: narrowed (no write possible)", unread, unread,
                 want="experiment 57: narrowed to BNewDataAvailable, "
                      "GetSessionInputConfigurationSettings")
            prefilled = game_log(six=lambda i: six_lines(i, rax="0x1", after=HANDLE,
                                                         before=HANDLE) if i > 10 else None)
            case("handle already there, never written in a seen call: neither", prefilled,
                 prefilled, want="experiment 57: narrowed to BNewDataAvailable, "
                                 "GetSessionInputConfigurationSettings")
            stray = game_log(six=lambda i: six_lines(i, rax="0x0", after=HANDLE, before=ZERO)
                             if i == 20 else None)
            case("a write with result 0 only: not reported", stray, stray,
                 want="experiment 57: not decided (no game decided)")
            stray2 = game_log(six=lambda i: six_lines(i, rax="0x1", after=HANDLE, before=ZERO)
                              if i == 20 else (six_lines(i, rax="0x1", after=HANDLE,
                                                         before=HANDLE) if i > 20 else None))
            case("write then kept (call 20)", stray2, stray2,
                 want="experiment 57: confirmed GetConnectedControllers")
            # --- not decided ------------------------------------------------
            zero = game_log()
            case("not reported in both", zero, zero,
                 want="experiment 57: not decided (no game decided)",
                 also=(": not decided (the controller was not reported)",), result=False)
            case("one game reported only", gcc, zero,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("consistent with the decided game only: GetConnectedControllers",))
            case("one game not run", gcc, None,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("HoloCure - Save the Fans!: no log given, not run this round",))
            case("one game not run, the other none fits", big, None,
                 want="experiment 57: no candidate fits")
            answered = game_log(init=init_lines(answered=True), six=connected_controllers)
            case("Init answered (proxy from main): setup", answered, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("S1: 1 logged calls of SteamInput006 0, 1 answered by Reborn, 1 with a "
                       "result line -> MISMATCH", ": not decided (setup error)"))
            noinit = game_log(init=[], six=connected_controllers)
            case("no Init call: setup", noinit, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            noresult = game_log(init=init_lines(result=False), six=connected_controllers)
            case("Init without a result: setup", noresult, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            plain = game_log(six=lambda i: six_lines(i, rax="0x1", after=HANDLE, plain=True)
                             if i > 10 else None)
            case("plain after lines (no before): setup", plain, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("plain after lines -> MISMATCH",))
            plain_too = game_log(six=lambda i: (connected_controllers(i) or six_lines(i)) + [
                f"{1000 + i} ms ThreadId(1) {POSITION_6} return {i} after rdx->{ZERO}"]
                if i == 30 else connected_controllers(i))
            case("a plain after line as well: setup", plain_too, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("1 plain after lines -> MISMATCH",))
            missing = game_log(six=lambda i: six_lines(i, around=False)
                               if i == 3 else connected_controllers(i))
            case("an after line missing: setup", missing, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            doubled = game_log(six=lambda i: (six_lines(i) + six_lines(i)[2:])
                               if i == 3 else connected_controllers(i))
            case("an after line doubled: setup", doubled, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            thread = game_log(six=lambda i: (six_lines(i)[:2] + [six_lines(i, thread=2)[2]])
                              if i == 3 else connected_controllers(i))
            case("an after line on another thread: setup", thread, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            early = game_log(six=lambda i: ([six_lines(i)[0], six_lines(i)[2], six_lines(i)[1]])
                             if i == 3 else connected_controllers(i))
            case("an after line before the result: setup", early, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            noret = game_log(six=lambda i: six_lines(i, result=False)
                             if i == 3 else connected_controllers(i))
            case("a result line missing: setup", noret, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)")
            few = game_log(six=connected_controllers, frames=19)
            case("fewer than 20 logged calls: setup", few, gcc,
                 want="experiment 57: not decided (fewer than 2 games decided)",
                 also=("S3: 19 logged calls of position 6 (at least 20) -> MISMATCH",))
            for label, line in (("for a logged call number", change_line(50)),
                                ("for every 10000th call", change_line(20_000)),
                                ("malformed", f"9 ms ThreadId(1) {POSITION_6} change 70 rax=0x1"),
                                ("repeated", None)):
                lines = [line] if line else [change_line(70), change_line(70)]
                bad = game_log(six=connected_controllers, changes=lines)
                case(f"change line {label}: setup", bad, gcc,
                     want="experiment 57: not decided (fewer than 2 games decided)")
            capped = game_log(six=connected_controllers,
                              changes=[change_line(100 + i, rax="0x1", after=HANDLE,
                                                   before=HANDLE) for i in range(500)])
            case("cap reached (survey only)", capped, gcc,
                 want="experiment 57: confirmed GetConnectedControllers",
                 also=("cap of 500 reached: yes -> match",))
            other = game_log(six=connected_controllers, extra=[
                "9000 ms ThreadId(1) SteamInput006#20 call 1 (rcx held the stand-in, now the "
                "real object) rcx=0x1 rdx=0x8877665544332211 r8=0x0 r9=0x0 xmm0=0x0",
                "9000 ms ThreadId(1) SteamInput006#20 return 1 rax=0x2 xmm0=0x0",
                "9001 ms ThreadId(1) SteamController008#9 call 1 (rcx held the stand-in, now "
                "the real object) rcx=0x1 rdx=0x5 r8=0x0 r9=0x0 xmm0=0x0"])
            case("handle used by another position (survey)", other, gcc,
                 want="experiment 57: confirmed GetConnectedControllers",
                 also=("other SteamInput or SteamController positions called: "
                       "SteamController008#9, SteamInput006#20; their calls with rdx equal to a "
                       "written handle: 1",))
            # --- conditions -------------------------------------------------
            for label, cond in (
                    ("StateFlags not 4", conditions(state={CH: "6"})),
                    ("no controller before", conditions(pre={CH: (0, 0)})),
                    ("no controller after", conditions(post={CH: (0, 0)})),
                    ("dialog closed (ADR 0070)", conditions(dialog={CH: "closed"})),
                    ("dialog left open", conditions(dialog={CH: "left"})),
                    ("no pre-run line", conditions(drop=((CH, "pre"),))),
                    ("no post-run line", conditions(drop=((CH, "post"),))),
                    ("no dialog line", conditions(drop=((CH, "dialog"),))),
                    ("pre-run before the plan time",
                     conditions(checked={CH: "2030-01-01 08:59:59"})),
                    ("pre-run after the start", conditions(checked={CH: "2030-01-02 00:00:00"})),
                    ("post-run before the start", conditions(after={CH: "2030-01-01 09:59:59"}))):
                case(f"condition: {label}", gcc, gcc, cond=cond,
                     want="experiment 57: not decided (fewer than 2 games decided)",
                     also=(": not decided (conditions)",))
            case("condition: only hid seen (holds)", gcc, gcc,
                 cond=conditions(pre={CH: (0, 1)}, post={CH: (0, 2)}),
                 want="experiment 57: confirmed GetConnectedControllers")
            # pre-run exactly at the plan time and in the second of the start
            at_start = record(CH, gcc, at="2030-01-01 12:00:00")
            hc_ok = record(HC, gcc)
            case("pre-run at the plan time and at the start (holds)", cond=conditions(
                checked={CH: "2030-01-01 12:00:00", HC: "2030-01-01 09:00:00"}),
                 paths=[at_start, hc_ok], want="experiment 57: confirmed GetConnectedControllers")
            at_start = record(CH, gcc, at="2030-01-01 12:00:00")
            case("pre-run one second after the start", cond=conditions(
                checked={CH: "2030-01-01 12:00:01"}), paths=[at_start, record(HC, gcc)],
                 want="experiment 57: not decided (fewer than 2 games decided)")
            # --- rejections ---------------------------------------------------
            for label, cond in (
                    ("conditions file missing", str(Path(tmp) / "none.txt")),
                    ("conditions file not given", None),
                    ("a line of another form", conditions(extra=("4051150 first-screen yes",))),
                    ("a game not in the plan", conditions(extra=("1712830 dialog none",))),
                    ("a repeated line", conditions(extra=("4051150 dialog none",))),
                    ("an impossible time", conditions(checked={CH: "2030-13-01 09:30:00"}))):
                paths = [record(CH, gcc), record(HC, gcc)]
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    result = main(paths, cond)
                lines = out.getvalue().splitlines()
                judge(f"rejected: {label}", result is False and lines[-1] ==
                      "experiment 57: not decided (a log or the conditions file was rejected)",
                      lines)
            one = record(CH, gcc)
            for label, paths in (("a log given twice", [one, one]),
                                 ("two logs of a game", [record(CH, gcc), record(CH, gcc)]),
                                 ("three logs", [record(CH, gcc), record(HC, gcc),
                                                 record(HC, gcc)]),
                                 ("a game not in the plan", [record(1712830, gcc)]),
                                 ("a log not in starts.log", [str(folder / "observe-1.log")]),
                                 ("a log started before the plan",
                                  [record(CH, gcc, at="2030-01-01 08:59:59")])):
                if label == "a log not in starts.log":
                    (folder / "observe-1.log").write_text("\n".join(gcc) + "\n", encoding="utf-8")
                result, lines = run(paths, conditions())
                judge(f"rejected: {label}", result is False and lines[-1] ==
                      "experiment 57: not decided (a log or the conditions file was rejected)",
                      lines)
            PLAN_COMMITTED = None
            result, lines = run([record(CH, gcc), record(HC, gcc)], conditions())
            judge("rejected: plan time not set", result is False and
                  "plan time not set yet (PLAN_COMMITTED) -> MISMATCH" in lines, lines)
            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            # --- pre-run, post-run, controllers -------------------------------
            not_armed = "SteamClientDll64: made-up\nNot armed.\n"
            clock = lambda: datetime(2030, 1, 1, 9, 30, 0)  # noqa: E731

            def manifest(app, value):
                path = MANIFEST_DIR / f"appmanifest_{app}.acf"
                if value is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_text(f'"AppState"\n{{\n\t"appid"\t\t"{app}"\n\t"StateFlags"\t\t'
                                    f'"{value}"\n}}\n', encoding="utf-8")

            def step(fn, *args, **kwargs):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    result = fn(*args, **kwargs)
                return result, out.getvalue().splitlines()

            def fresh():
                made[0] += 1
                return str(Path(tmp) / f"pre-{made[0]}.txt")

            def content(path):
                return Path(path).read_text(encoding="utf-8") if Path(path).exists() else None

            manifest(CH, "4")
            manifest(HC, "6")
            cond = fresh()
            ok, lines = step(pre_run, str(CH), cond, status=lambda: not_armed,
                             controllers=lambda: (1, 0), now=clock)
            judge("pre-run: ready, a controller", ok is True and content(cond) ==
                  f"{CH} pre-run stateflags 4 xinput 1 hid 0 2030-01-01 09:30:00\n" and lines == [
                      f"pre-run {CH} (Chronigma): StateFlags 4, controllers xinput 1, hid 0 -> run"],
                  lines)
            ok, lines = step(pre_run, str(CH), cond, status=lambda: not_armed,
                             controllers=lambda: (1, 0), now=clock)
            judge("pre-run: checked twice", ok is False and content(cond).count("\n") == 1, lines)
            ok, lines = step(post_run, str(CH), cond, controllers=lambda: (0, 1),
                             now=lambda: datetime(2030, 1, 1, 9, 40, 0))
            judge("post-run: still seen", ok is True and content(cond).endswith(
                f"{CH} post-run xinput 0 hid 1 2030-01-01 09:40:00\n") and lines == [
                f"post-run {CH} (Chronigma): controllers xinput 0, hid 1 -> still seen"], lines)
            ok, lines = step(post_run, str(CH), cond, controllers=lambda: (1, 0), now=clock)
            judge("post-run: checked twice", ok is False and content(cond).count("\n") == 2, lines)
            parsed, why = read_conditions(cond)
            judge("pre-run and post-run lines read back", why is None and parsed == {CH: {
                "pre": ("4", 1, 0, datetime(2030, 1, 1, 9, 30)),
                "post": (0, 1, datetime(2030, 1, 1, 9, 40))}}, [repr(parsed), why])
            cond = fresh()
            ok, lines = step(pre_run, str(HC), cond, status=lambda: not_armed,
                             controllers=lambda: (0, 1), now=clock)
            judge("pre-run: StateFlags 6", ok is False and content(cond) ==
                  f"{HC} pre-run stateflags 6 xinput 0 hid 1 2030-01-01 09:30:00\n", lines)
            manifest(HC, None)
            cond = fresh()
            ok, lines = step(pre_run, str(HC), cond, status=lambda: not_armed,
                             controllers=lambda: (0, 1), now=clock)
            judge("pre-run: no manifest", ok is False and "stateflags none" in content(cond), lines)
            for label, status, counts in (
                    ("armed", "Armed; value before the session: made-up\n", (1, 0)),
                    ("points to the proxy", not_armed + "The value points to the proxy.\n",
                     (1, 0)),
                    ("status not run", None, (1, 0)),
                    ("no Not armed line", "SteamClientDll64: made-up\n", (1, 0)),
                    ("no controller", not_armed, (0, 0)),
                    ("controllers not queried", not_armed, None)):
                cond = fresh()
                ok, lines = step(pre_run, str(CH), cond, status=lambda s=status: s,
                                 controllers=lambda c=counts: c, now=clock)
                judge(f"pre-run refused: {label}", ok is False and content(cond) is None, lines)
            for label, app, cond in (("a game not in the plan", "1712830", fresh()),
                                     ("no app ID", "", fresh()), ("no conditions file", str(CH),
                                                                  None)):
                ok, lines = step(pre_run, app, cond, status=lambda: not_armed,
                                 controllers=lambda: (1, 0), now=clock)
                judge(f"pre-run refused: {label}", ok is False and (cond is None or
                                                                    content(cond) is None), lines)
            cond = fresh()
            ok, lines = step(post_run, str(CH), cond, controllers=lambda: (1, 0), now=clock)
            judge("post-run refused: no pre-run line", ok is False and content(cond) is None,
                  lines)
            cond = fresh()
            step(pre_run, str(CH), cond, status=lambda: not_armed, controllers=lambda: (1, 0),
                 now=clock)
            ok, lines = step(post_run, str(CH), cond, controllers=lambda: (0, 0), now=clock)
            judge("post-run: controller gone", ok is False and "post-run xinput 0 hid 0" in
                  content(cond) and lines[-1].endswith("NOT SEEN: the run does not count"), lines)
            cond = fresh()
            step(pre_run, str(CH), cond, status=lambda: not_armed, controllers=lambda: (1, 0),
                 now=clock)
            ok, lines = step(post_run, str(CH), cond, controllers=lambda: None, now=clock)
            judge("post-run: not queried", ok is False and "post-run" not in content(cond), lines)
            ok, lines = step(show_controllers, controllers=lambda: (2, 1))
            judge("controllers: seen", ok is True and lines == ["controllers: xinput 2, hid 1 -> seen"],
                  lines)
            ok, lines = step(show_controllers, controllers=lambda: (0, 0))
            judge("controllers: none", ok is False and lines == [
                "controllers: xinput 0, hid 0 -> none seen"], lines)
            # --- command line -------------------------------------------------
            parsed = [parse(a) for a in (
                ["--conditions", "c.txt", "a.log", "b.log"], ["--pre-run", "4051150",
                                                              "--conditions", "c.txt"],
                ["--post-run", "2420510", "--conditions", "c.txt"], ["a.log"],
                ["--conditions", "c.txt", "--conditions", "d.txt", "a.log"], ["--pre-run"])]
            want = [(["a.log", "b.log"], "c.txt", None, None),
                    ([], "c.txt", "4051150", None), ([], "c.txt", None, "2420510"),
                    (["a.log"], None, None, None), (["a.log"], None, None, None),
                    ([], None, "", None)]
            judge("command line", parsed == want, [repr(parsed)])
    finally:
        env, PLAN_COMMITTED, MANIFEST_DIR = saved
        if env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = env
    print("self-check:", "all cases as expected" if not failed else f"FAILED: {failed}")
    return not failed


def parse(args):
    """(logs, conditions file, pre-run app ID, post-run app ID); the
    conditions file is None unless --conditions is given exactly once."""
    logs, conditions, given, pre, post = [], None, 0, None, None
    rest = iter(args)
    for arg in rest:
        if arg == "--conditions":
            given += 1
            conditions = next(rest, None)
        elif arg == "--pre-run":
            pre = next(rest, "")
        elif arg == "--post-run":
            post = next(rest, "")
        else:
            logs.append(arg)
    return logs, conditions if given == 1 else None, pre, post


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if sys.argv[1:] == ["--controllers"]:
        sys.exit(0 if show_controllers() else 1)
    if not sys.argv[1:]:
        sys.exit(__doc__.split("\n\n")[0])
    logs, conditions, pre, post = parse(sys.argv[1:])
    if pre is not None or post is not None:
        if logs or (pre is not None and post is not None):
            sys.exit("--pre-run and --post-run take one app ID and no logs")
        if pre is not None:
            sys.exit(0 if pre_run(pre, conditions) else 1)
        sys.exit(0 if post_run(post, conditions) else 1)
    sys.exit(0 if main(logs, conditions) else 1)
