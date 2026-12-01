"""Experiment 53 (docs/shim/meanings.md, "Experiment 53"): the first
answer-mode run (ADR 0046) of SteamUtils010 position 14
(GetCurrentBatteryPower, experiment 10), in answer mode since PR #93.

In these runs the proxy does not forward position 14 to the official
client; the game gets answer_battery_power (proxy.rs), which computes the
live value from GetSystemPowerStatus at each call. Answer mode needs no arm
flag: answer_for gives Reborn's function for every ANSWERS entry whenever
the session is not --read-only, and run.sh never passes --read-only. The
runs are compared with the game's experiment 52 log (the most recent log
before answer mode, recorded with the proxy at c4483ae, whose only
difference to this plan's proxy is the ANSWERS entry of PR #93).

What the proxy logs for a logged call <n> of an answered position
(proxy.rs, observe_method and observe_return):

  "<ms> ms ThreadId(<t>) SteamUtils010#14 call <n> (rcx held the stand-in, now the real object) <registers>"
  "<ms> ms ThreadId(<t>) SteamUtils010#14 call <n> answered by Reborn, not forwarded"
  "<ms> ms ThreadId(<t>) SteamUtils010#14 return <n> rax=0x<value> <xmm0>"

and no shadow line (shadow mode is off for an answered call). Only the
lowest byte of rax is the answer (a uint8); the rest of rax is left over.

Predictions, per game, for the answer-mode log (new) against the game's
experiment 52 log (reference):

  A  SteamUtils010 14 is called at least once; every logged call line of
     it has exactly one "answered by Reborn, not forwarded" line on its
     thread after it and before its result line, and a result line whose
     lowest byte is 255 (the runs are on AC power, checked before each
     run); no answered line without a call line, no shadow line and no
     other note of the position.
  B1 the set of other positions (every Interface#position except
     SteamUtils010 14) with a logged call line in the first WINDOW_MS ms
     is the same in both logs.
  B2 for each of those positions, the number of logged call lines with a
     call number of at most LOG_FIRST (the proxy logs the first 50 calls
     one by one, then every 10000th, which depends on the frame rate) in
     the first WINDOW_MS ms differs by at most max(2, 10 % of the larger).
  B3 the order in which the other positions are first called before the
     first callback is delivered (the first "Steam_BGetCallback return
     <n> rax=0x1" line; until then nothing depends on the server's
     timing) is the same: with k the shorter of the two lists, the first
     k entries are equal, and k is at least 1.
  C  the game closed normally: the last three logged method call lines
     are the same positions in the same order as in the reference (the
     close calls ReleaseUser, BReleaseSteamPipe, BShutdownIfAllPipesClosed
     of experiment 11), each with a result line, and the log ends with
     the result line of the last one.
  D  the game reached its normal first screen: the main session's line
     "<app id> first-screen yes" in the screens file (a screenshot about
     30 s after the [S_API] line, looked at and deleted; meanings.md). A
     line "no" is a mismatch; no line leaves the game not decided.
  P  (condition, no prediction) power was still on AC after the run: the
     line "<app id> power-after Online" in the screens file. Any other
     value, or no line, leaves the game not decided whatever else it
     shows (the on-battery branch was never compared).
  S  (survey, no verdict) positions called only in one of the two logs
     after the window.

The screens file (--screens <file>, written by the main session, outside
the repository) has one line per game and kind, nothing else:

  <app id> first-screen yes|no
  <app id> power-after <PowerLineStatus as PowerShell printed it>

A missing file, a line of another form, an app ID not among the five or a
second line of the same kind for a game rejects the file (nothing decided).

Tolerance calibrated before the plan on recorded logs (meanings.md): with
these rules every earlier normal log of the five games matched its
experiment 52 log (14 pairs). Largest difference seen in the 14 pairs, next
to each rule: B1 (same set, 10 s window) 0 positions, also at 5 and 30 s;
B2 (max(2, 10 %)) 0 calls per position with the cap at 50 (3 without the
cap), also at 5 and 30 s; B3 (order before the first callback) no
difference over 8 to 34 positions, while a strict order over the whole
window first differed at entry 36 in two Fallout Shelter pairs, which is
why B3 stops at the first delivered callback; C (last three calls) no
difference.

Reading (fixed in meanings.md before the runs): a game matched when A, B1,
B2, B3, C and D match and P holds. "experiment 53: match" needs at least
three games matched and no game with a mismatch: battery answer mode
stays. A mismatch in any accepted log: answer mode for SteamUtils010 14 is
switched off again in a follow-up pull request and the difference is
recorded. A log in which position 14 shows shadow lines and no answered
line ran without answer mode (a setup error): that game is not decided. A
reference log that is missing or was overwritten (its start in starts.log
is not the pinned one) leaves that game not decided, as does P not
holding or no D line. Fewer than three games matched without a mismatch:
not decided.

Log checks (LOOP.md step 4): each log a different file, not a reference
log, recorded by run.sh in starts.log (observelog.app_of) for one of the
five games, at most one per game, and started (observelog.start_of) not
before PLAN_COMMITTED, the committer time (local) of the commit with the
final plan and this script, set in a follow-up commit. While it is None
every log is rejected, and a rejected log means nothing is decided.

Never prints a register value, an address, a text or a battery value; only
counts, position labels (Interface#position) and match/MISMATCH.

Usage: python tools/shim/experiments/053_battery_answer_mode.py --screens <file> <log> ... (up to five logs)
       python tools/shim/experiments/053_battery_answer_mode.py --self-check
(the second runs made-up logs, made-up reference logs, made-up screens
files and a made-up starts.log in a temporary folder, with LOCALAPPDATA
pointed there, through every prediction and the log checks of main; no
real log, screens file or starts.log is read)
"""
import contextlib
import io
import math
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

ANSWERED = ("SteamUtils010", 14)
ANSWERED_LABEL = "SteamUtils010#14"
BB, CH, HC, FS, LS = 1712830, 4051150, 2420510, 588430, 4301370
GAMES = {
    BB: "Baldi's Basics Classic Remastered",
    CH: "Chronigma",
    HC: "HoloCure - Save the Fans!",
    FS: "Fallout Shelter",
    LS: "Linsips",
}
# The experiment 52 log of each game and its start as run.sh wrote it to
# starts.log (meanings.md, "Result of experiment 52"); a log of that name
# with another start was overwritten by a later run.
REFERENCES = {
    BB: ("observe-64112.log", datetime(2026, 12, 1, 7, 9, 33)),
    CH: ("observe-47744.log", datetime(2026, 12, 1, 7, 12, 24)),
    HC: ("observe-58236.log", datetime(2026, 12, 1, 7, 15, 15)),
    FS: ("observe-62324.log", datetime(2026, 12, 1, 7, 18, 1)),
    LS: ("observe-66708.log", datetime(2026, 12, 1, 7, 20, 52)),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 7, 58, 12)  # commit f156ed6 on loop/plan-38-battery-answer (plan after review, local committer time)
WINDOW_MS = 10_000
LOG_FIRST = 50
AC_BYTE = 0xFF
MIN_MATCHED = 3
MATCH, MISMATCH = "match", "MISMATCH"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
CALLBACK = re.compile(r"^(\d+) ms ThreadId\(\d+\) Steam_BGetCallback return \d+ rax=0x1(?:\s|$)")
RAX = re.compile(r"^rax=0x([0-9a-f]+)")
ANSWER_NOTE = "answered by Reborn, not forwarded"
SCREEN_LINE = re.compile(r"^(\d+) first-screen (yes|no)$")
POWER_LINE = re.compile(r"^(\d+) power-after ?(\S*)$")
AC_STATUS = "Online"


def verdict(ok):
    return MATCH if ok else MISMATCH


class Log:
    """The method lines of one log, in file order, and the time of the
    first delivered callback."""

    def __init__(self, path):
        self.lines, self.callback_ms = [], None
        with open(path, encoding="utf-8", errors="replace") as f:
            for at, raw in enumerate(f):
                raw = raw.rstrip("\n")
                m = LINE.match(raw)
                if m:
                    ms, thread, interface, pos, kind, number, rest = m.groups()
                    self.lines.append((at, int(ms), int(thread), f"{interface}#{pos}", kind,
                                       int(number), rest))
                    continue
                c = CALLBACK.match(raw)
                if c and self.callback_ms is None:
                    self.callback_ms = int(c.group(1))

    def calls(self):
        """(ms, label, number) of every logged call line (not the answered
        note), in order."""
        return [(ms, label, number) for _, ms, _, label, kind, number, rest in self.lines
                if kind == "call" and rest.startswith("(")]


# --- A: the answered position ----------------------------------------------

def check_answers(log):
    """Counts for prediction A."""
    order, open_calls = [], {}
    orphans = shadows = others = 0
    for at, _, thread, label, kind, number, rest in log.lines:
        if label != ANSWERED_LABEL:
            continue
        if kind == "call":
            if rest.startswith("("):
                call = {"at": at, "thread": thread, "answers": [], "result": None, "byte": None}
                open_calls[number] = call
                order.append(call)
            elif rest == ANSWER_NOTE:
                call = open_calls.get(number)
                if call is None or call["result"] is not None:
                    orphans += 1
                else:
                    call["answers"].append((at, thread))
            else:
                others += 1
            continue
        call = open_calls.get(number)
        m = RAX.match(rest)
        if m:
            if call is not None and call["result"] is None:
                call["result"] = at
                call["byte"] = int(m.group(1), 16) & 0xFF
            else:
                others += 1
        elif rest.startswith("shadow"):
            shadows += 1
        else:
            others += 1
    answered = sum(1 for c in order if len(c["answers"]) == 1
                   and c["answers"][0][1] == c["thread"])
    returned = sum(1 for c in order if c["result"] is not None)
    good = sum(1 for c in order
               if c["result"] is not None and len(c["answers"]) == 1
               and c["answers"][0][1] == c["thread"] and c["at"] < c["answers"][0][0] < c["result"])
    ac = sum(1 for c in order if c["byte"] == AC_BYTE)
    ok = (len(order) >= 1 and good == len(order) and ac == len(order) and orphans == 0
          and shadows == 0 and others == 0)
    no_answer_mode = sum(len(c["answers"]) for c in order) == 0 and orphans == 0 and shadows > 0
    return {"calls": len(order), "answered": answered, "returned": returned, "good": good,
            "ac": ac, "orphans": orphans, "shadows": shadows, "others": others, "ok": ok,
            "no_answer_mode": no_answer_mode}


# --- B: the other positions -------------------------------------------------

def window_counts(log):
    """{label: logged call lines with a number <= LOG_FIRST} in the window,
    without the answered position."""
    return Counter(label for ms, label, number in log.calls()
                   if ms < WINDOW_MS and number <= LOG_FIRST and label != ANSWERED_LABEL)


def window_set(log):
    return {label for ms, label, _ in log.calls() if ms < WINDOW_MS and label != ANSWERED_LABEL}


def first_order(log):
    """Other positions in the order of their first call before the first
    delivered callback (the whole window if none was delivered in it)."""
    cut = WINDOW_MS if log.callback_ms is None else min(log.callback_ms, WINDOW_MS)
    order = []
    for ms, label, _ in log.calls():
        if ms >= cut:
            break
        if label != ANSWERED_LABEL and label not in order:
            order.append(label)
    return order


def tolerance(a, b):
    return max(2, math.ceil(0.1 * max(a, b)))


def check_others(new, ref):
    """Results of B1, B2, B3 and the survey S."""
    new_set, ref_set = window_set(new), window_set(ref)
    only_new, only_ref = sorted(new_set - ref_set), sorted(ref_set - new_set)
    nc, rc = window_counts(new), window_counts(ref)
    common = sorted(new_set & ref_set)
    off = sorted(label for label in common
                 if abs(nc[label] - rc[label]) > tolerance(nc[label], rc[label]))
    no, ro = first_order(new), first_order(ref)
    k = min(len(no), len(ro))
    first_diff = next((i for i in range(k) if no[i] != ro[i]), None)
    late_new = {label for _, label, _ in new.calls() if label != ANSWERED_LABEL}
    late_ref = {label for _, label, _ in ref.calls() if label != ANSWERED_LABEL}
    return {
        "set": len(new_set), "ref_set": len(ref_set), "only_new": only_new,
        "only_ref": only_ref, "b1": not only_new and not only_ref,
        "common": len(common), "off": off, "b2": bool(common) and not off,
        "k": k, "first_diff": first_diff, "b3": k >= 1 and first_diff is None,
        "late_only_new": sorted(late_new - late_ref - new_set),
        "late_only_ref": sorted(late_ref - late_new - ref_set),
    }


# --- C: the close -------------------------------------------------------------

def close_of(log):
    """The labels of the last three call lines, how many of them have a
    result line, and whether the log ends with the last one's result."""
    calls = [(at, thread, label, number) for at, _, thread, label, kind, number, rest in log.lines
             if kind == "call" and rest.startswith("(")]
    last = calls[-3:]
    results = 0
    for at, thread, label, number in last:
        if any(a > at and t == thread and lb == label and k == "return" and n == number
               and r.startswith("rax=")
               for a, _, t, lb, k, n, r in log.lines):
            results += 1
    ends = False
    if last and log.lines:
        a, _, t, lb, k, n, r = log.lines[-1]
        ends = (lb, k, n, t) == (last[-1][2], "return", last[-1][3], last[-1][1]) \
            and r.startswith("rax=")
    return [label for _, _, label, _ in last], results, ends


def check_close(new, ref):
    labels, results, ends = close_of(new)
    ref_labels, _, _ = close_of(ref)
    ok = len(labels) == 3 and labels == ref_labels and results == 3 and ends
    return {"same": labels == ref_labels and len(labels) == 3, "results": results,
            "ends": ends, "ok": ok}


# --- D and P: the screens file ------------------------------------------------

def read_screens(path):
    """({app: "yes"|"no"}, {app: power status}) from the screens file, or
    None and why it is rejected."""
    if path is None:
        return None, "no screens file given (--screens)"
    if not Path(path).is_file():
        return None, "screens file missing"
    screens, power = {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, raw in enumerate(f, 1):
            text = raw.strip()
            if not text:
                continue
            s, p = SCREEN_LINE.match(text), POWER_LINE.match(text)
            m, target = (s, screens) if s else (p, power)
            if m is None:
                return None, f"screens file line {number} is not of the planned form"
            app = int(m.group(1))
            if app not in GAMES:
                return None, f"screens file line {number} names a game not in the plan"
            if app in target:
                return None, f"screens file line {number} repeats a line of that game"
            target[app] = m.group(2)
    return (screens, power), None


# --- per game and main --------------------------------------------------------

def reference_of(app):
    """The reference log's path, or why it cannot be used."""
    name, pinned = REFERENCES[app]
    path = observelog.log_dir() / name
    if not path.exists():
        return None, "reference log missing"
    if observelog.app_of(path) != app or observelog.start_of(path) != pinned:
        return None, "reference log overwritten or not tied to the game in starts.log"
    return path, None


def check_game(path, app, screen, power):
    """Prints A, B1, B2, B3, C, D, P and S for one game (`screen` and
    `power` from the screens file, None when it has no line); returns
    "match", "mismatch" or "not decided"."""
    label = f"{Path(path).name} ({GAMES[app]})"
    ref_path, why = reference_of(app)
    if ref_path is None:
        print(f"{label}: {why} -> not decided")
        return "not decided"
    new, ref = Log(path), Log(ref_path)
    a = check_answers(new)
    print(f"{label} A: {a['calls']} logged calls of SteamUtils010 14, {a['answered']} with one "
          f"answered line on the call's thread, {a['returned']} with a result line, {a['good']} "
          f"answered between call and result, {a['ac']} with the AC power result byte, "
          f"{a['orphans']} answered lines without a call, {a['shadows']} shadow lines, "
          f"{a['others']} other lines -> {verdict(a['ok'])}")
    if a["no_answer_mode"]:
        print(f"{label}: SteamUtils010 14 was not answered (shadow lines only): the run had no "
              "answer mode (setup error) -> not decided")
        return "not decided"
    b = check_others(new, ref)
    tail = ""
    if b["only_new"]:
        tail += f"; only in the answer-mode run: {', '.join(b['only_new'])}"
    if b["only_ref"]:
        tail += f"; only in the reference: {', '.join(b['only_ref'])}"
    print(f"{label} B1: {b['set']} other positions called in the first {WINDOW_MS} ms, "
          f"{b['ref_set']} in the reference{tail} -> {verdict(b['b1'])}")
    off = f"; outside: {', '.join(b['off'])}" if b["off"] else ""
    print(f"{label} B2: {b['common']} positions in both, {len(b['off'])} with a count outside "
          f"the tolerance{off} -> {verdict(b['b2'])}")
    where = "" if b["first_diff"] is None else f", first difference at entry {b['first_diff'] + 1}"
    print(f"{label} B3: first-call order before the first callback compared over {b['k']} "
          f"positions{where} -> {verdict(b['b3'])}")
    c = check_close(new, ref)
    print(f"{label} C: last three calls {'the same as' if c['same'] else 'not the same as'} the "
          f"reference's, {c['results']} of 3 with a result line, log "
          f"{'ends' if c['ends'] else 'does not end'} with the last result -> {verdict(c['ok'])}")
    if screen is None:
        print(f"{label} D: no first-screen line in the screens file -> not decided")
    else:
        print(f"{label} D: first screen reached: {screen} -> {verdict(screen == 'yes')}")
    on_ac = power == AC_STATUS
    if power is None:
        print(f"{label} P: no power-after line in the screens file -> not decided")
    elif on_ac:
        print(f"{label} P: power after the run on AC")
    else:
        print(f"{label} P: power after the run not on AC -> not decided")
    late = []
    if b["late_only_new"]:
        late.append(f"only in the answer-mode run: {', '.join(b['late_only_new'])}")
    if b["late_only_ref"]:
        late.append(f"only in the reference: {', '.join(b['late_only_ref'])}")
    print(f"{label} S: positions after the window {'; '.join(late) if late else 'the same'}")
    if not on_ac:
        print(f"{label}: not decided (power after the run)")
        return "not decided"
    differs = not (a["ok"] and b["b1"] and b["b2"] and b["b3"] and c["ok"]) or screen == "no"
    if not differs and screen is None:
        print(f"{label}: not decided (first screen)")
        return "not decided"
    print(f"{label}: {'did not match' if differs else 'matched'}")
    return "mismatch" if differs else "match"


def main(paths, screens_file=None):
    """Checks the logs and the screens file; prints the verdicts and the
    reading; returns True only for "experiment 53: match"."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    seen_by_eye, why = read_screens(screens_file)
    if seen_by_eye is None:
        print(f"{why} -> MISMATCH")
        rejected = True
    references = {name for name, _ in REFERENCES.values()}
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print(f"{name}: a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
        if name in references:
            print(f"{name}: a reference log was given -> MISMATCH")
            rejected = True
            continue
        app = observelog.app_of(path)
        if app not in GAMES:
            print(f"{name}: game {app} not expected -> MISMATCH")
            rejected = True
            continue
        if accepted[app]:
            print(f"{name} ({GAMES[app]}): more than one log of this game -> MISMATCH")
            rejected = True
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            rejected = True
            continue
        accepted[app].append(path)
    if rejected:
        print("experiment 53: not decided (a log was rejected) -> MISMATCH")
        return False

    outcome = {}
    screens, power = seen_by_eye
    for app in GAMES:
        if accepted[app]:
            outcome[app] = check_game(accepted[app][0], app, screens.get(app), power.get(app))
        else:
            print(f"{GAMES[app]}: no log given, not run this round")
    matched = [app for app in outcome if outcome[app] == "match"]
    differs = [app for app in outcome if outcome[app] == "mismatch"]
    undecided = [app for app in outcome if outcome[app] == "not decided"]
    not_run = [app for app in GAMES if app not in outcome]
    print(f"SteamUtils010 14 in answer mode: matched in {len(matched)} games, mismatch in "
          f"{len(differs)}, not decided in {len(undecided)}, not run in {len(not_run)}")
    if differs:
        names = ", ".join(GAMES[app] for app in differs)
        print(f"mismatch in {names}: answer mode for SteamUtils010 14 is switched off again "
              "(follow-up pull request)")
        print("experiment 53: MISMATCH")
        return False
    if len(matched) < MIN_MATCHED:
        print(f"experiment 53: not decided (fewer than {MIN_MATCHED} games matched) -> MISMATCH")
        return False
    print("battery answer mode stays (SteamUtils010 14)")
    missing = [GAMES[app] for app in GAMES if app not in matched]
    if missing:
        print(f"experiment 53 (not decided or not run: {', '.join(missing)}): match")
    else:
        print("experiment 53: match")
    return True


# --- self-check -------------------------------------------------------------

def method(ms, label, number, rax="0x1", thread=1, answered=False, notes=()):
    """Lines of one made-up method call (made-up values, not recordings)."""
    p = f"{ms} ms ThreadId({thread}) {label}"
    out = [f"{p} call {number} (rcx held the stand-in, now the real object) rcx=0x1 rdx=0x2"]
    if answered:
        out.append(f"{p} call {number} {ANSWER_NOTE}")
    if rax is not None:
        out.append(f"{p} return {number} rax={rax} xmm0=0x0")
    out += [f"{p} return {number} {n}" for n in notes]
    return out


STARTUP = ["SteamClient020#0", "SteamClient020#2", "SteamClient020#12", "SteamUtils010#9",
           "SteamClient020#5", "SteamUser021#2"]
AFTER_CALLBACK = ["STEAMUSERSTATS_INTERFACE_VERSION012#0", "SteamFriends017#3"]
CLOSE = ["SteamClient020#4", "SteamClient020#1", "SteamClient020#23"]
# Made-up values and texts that must never be printed.
LEAKS = ("0x", "255", "rax", "client 255", "Reborn 255", "xmm")


def game_log(answer=True, startup=None, after_callback=None, frames=60, battery=None,
             late=("STEAMUSERSTATS_INTERFACE_VERSION012#6",), close=None, extra_window=(),
             frame_label="SteamInput006#3", close_result=True, tail=()):
    """A made-up log: start-up calls, a delivered callback at 200 ms, more
    calls, per-frame calls of SteamInput006 3 and SteamUtils010 14 (the
    proxy logs the first 50 and every 10000th), late calls after the
    window, and the close calls. `answer` gives an answer-mode log (the
    answered line and a uint8 result), otherwise a reference (forwarded,
    with a shadow line). `battery(i)` replaces the lines of call i of
    position 14."""
    startup = STARTUP if startup is None else startup
    after_callback = AFTER_CALLBACK if after_callback is None else after_callback
    close = CLOSE if close is None else close
    out = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
    for i, label in enumerate(startup):
        out += method(10 + 10 * i, label, 1)
    out += ["200 ms ThreadId(1) Steam_BGetCallback call 1 rcx=0x1 rdx=0x2 r8=0x3 r9=0x24",
            "200 ms ThreadId(1) Steam_BGetCallback return 1 rax=0x1 xmm0=0x0"]
    for i, label in enumerate(after_callback):
        out += method(300 + 10 * i, label, 1)
    for ms, label, number in extra_window:
        out += method(ms, label, number)
    for i in range(1, frames + 1):
        number = i if i <= LOG_FIRST else 10_000 * (i - LOG_FIRST)
        ms = 1000 + 100 * i
        if ms >= WINDOW_MS and i <= LOG_FIRST:
            ms = WINDOW_MS - 100
        out += method(ms, frame_label, number)
        if battery is not None and battery(i) is not None:
            out += battery(i)
        elif answer:
            out += method(ms, ANSWERED_LABEL, number, rax="0x12ff", answered=True)
        else:
            out += method(ms, ANSWERED_LABEL, number, rax="0xffffffff",
                          notes=("shadow match: client 255, Reborn 255",))
    for i, label in enumerate(late):
        out += method(20_000 + 10 * i, label, 1)
    for i, label in enumerate(close):
        last = i == len(close) - 1
        out += method(40_000 + i, label, 1, rax="0x1" if close_result or not last else None)
    out += list(tail)
    return out


def self_check():
    """Runs made-up logs through main (log checks and every prediction) in a
    temporary folder (LOCALAPPDATA pointed there, restored after)."""
    global PLAN_COMMITTED
    saved_env, saved_plan = os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED
    failed = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LOCALAPPDATA"] = tmp
            folder = observelog.log_dir()
            folder.mkdir(parents=True)
            starts = []
            counter, screens_made = [0], [0]

            def record(app, lines, at=None, name=None):
                """Writes a log and its start and log lines; returns its path."""
                counter[0] += 1
                n = counter[0]
                name = name or f"observe-{1000 + n}.log"
                at = at or f"2030-01-01 {10 + n // 60:02d}:{n % 60:02d}:00"
                (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
                starts.append(f"{at} start {app}")
                starts.append(f"{at[:-2]}30 log {app} {name}")
                (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
                return str(folder / name)

            def write_references():
                for app, (name, pinned) in REFERENCES.items():
                    record(app, game_log(answer=False), at=pinned.strftime("%Y-%m-%d %H:%M:%S"),
                           name=name)

            def screens_file(screen=None, power=None, extra=(), drop=()):
                """A made-up screens file: every game "yes" and "Online",
                except `screen`/`power` ({app: value}); `drop` leaves out
                lines ((app, kind)); `extra` adds raw lines."""
                screens_made[0] += 1
                path = folder.parent / f"screens-{screens_made[0]}.txt"
                lines = []
                for app in GAMES:
                    if (app, "first-screen") not in drop:
                        lines.append(f"{app} first-screen {(screen or {}).get(app, 'yes')}")
                    if (app, "power-after") not in drop:
                        lines.append(f"{app} power-after {(power or {}).get(app, AC_STATUS)}")
                path.write_text("\n".join(lines + list(extra)) + "\n", encoding="utf-8")
                return str(path)

            default_screens = screens_file()

            def expect(case, paths, final, exact, absent=(), screens=default_screens):
                """main's result must be `final`; every line of `exact` must
                be printed, none of `absent`, and the MISMATCH lines printed
                must be exactly the MISMATCH lines of `exact`."""
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    got = main(paths, screens)
                lines = buffer.getvalue().splitlines()
                missing = [want for want in exact if want not in lines]
                unwanted = [x for x in lines if x in absent]
                extra = sorted({x for x in lines if x.endswith(MISMATCH)}
                               - {x for x in exact if x.endswith(MISMATCH)})
                leaked = [x for x in lines if any(t in x for t in LEAKS)]
                ok = got == final and not missing and not extra and not leaked and not unwanted
                print(f"self-check '{case}': experiment {verdict(got)}, expected {verdict(final)}"
                      f"{', lines exact' if ok else ''} -> {verdict(ok)}")
                if not ok:
                    failed.append(case)
                    for want in missing:
                        print(f"    missing: {want}")
                    for printed in extra:
                        print(f"    MISMATCH line not expected: {printed}")
                    for printed in unwanted:
                        print(f"    line not expected: {printed}")
                    for printed in leaked:
                        print(f"    value printed: {printed}")
                    for printed in lines:
                        print(f"    | {printed}")

            write_references()
            good = {app: record(app, game_log()) for app in GAMES}
            five = list(good.values())
            n = {app: Path(p).name for app, p in good.items()}

            def a_line(app, calls, answered, returned, good_calls, ac, orphans, shadows, others,
                       ok, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) A: {calls} logged calls of SteamUtils010 "
                        f"14, {answered} with one answered line on the call's thread, {returned} "
                        f"with a result line, {good_calls} answered between call and result, {ac} "
                        f"with the AC power result byte, {orphans} answered lines without a call, "
                        f"{shadows} shadow lines, {others} other lines -> {verdict(ok)}")

            def matched_line(app, ok, log=None):
                return f"{log or n[app]} ({GAMES[app]}): {'matched' if ok else 'did not match'}"

            def summary(m, d, u, r):
                return (f"SteamUtils010 14 in answer mode: matched in {m} games, mismatch in {d}, "
                        f"not decided in {u}, not run in {r}")

            other_positions = len(STARTUP) + len(AFTER_CALLBACK) + 1  # with SteamInput006 3
            b1_good = (f"{n[BB]} ({GAMES[BB]}) B1: {other_positions} other positions called in "
                       f"the first {WINDOW_MS} ms, {other_positions} in the reference -> match")
            rejected_line = "experiment 53: not decided (a log was rejected) -> MISMATCH"

            PLAN_COMMITTED = None
            expect("plan time not set", five, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"]
                + [f"{n[app]} ({GAMES[app]}): started 2030-01-01 10:{i + 5:02d}:00, before the "
                   "plan commit None -> MISMATCH" for i, app in enumerate(GAMES, 1)]
                + [rejected_line])

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all five fresh and matching", five, True, [
                a_line(BB, 60, 60, 60, 60, 60, 0, 0, 0, True),
                b1_good,
                f"{n[BB]} ({GAMES[BB]}) B2: {other_positions} positions in both, 0 with a count "
                "outside the tolerance -> match",
                f"{n[BB]} ({GAMES[BB]}) B3: first-call order before the first callback compared "
                f"over {len(STARTUP)} positions -> match",
                f"{n[BB]} ({GAMES[BB]}) C: last three calls the same as the reference's, 3 of 3 "
                "with a result line, log ends with the last result -> match",
                f"{n[BB]} ({GAMES[BB]}) D: first screen reached: yes -> match",
                f"{n[BB]} ({GAMES[BB]}) P: power after the run on AC",
                f"{n[BB]} ({GAMES[BB]}) S: positions after the window the same",
                matched_line(BB, True),
                summary(5, 0, 0, 0),
                "battery answer mode stays (SteamUtils010 14)",
                "experiment 53: match"])

            # Log checks.
            expect("duplicate log", five + [good[BB]], False, [
                f"{n[BB]}: a log was given twice -> MISMATCH", rejected_line])
            ref_bb = str(folder / REFERENCES[BB][0])
            expect("a reference log given", five[1:] + [ref_bb], False, [
                f"{REFERENCES[BB][0]}: a reference log was given -> MISMATCH", rejected_line])
            other = record(332950, game_log())
            expect("wrong game", five + [other], False, [
                f"{Path(other).name}: game 332950 not expected -> MISMATCH", rejected_line])
            second = record(CH, game_log())
            expect("two logs of one game", five + [second], False, [
                f"{Path(second).name} (Chronigma): more than one log of this game -> MISMATCH",
                rejected_line])
            early = record(LS, game_log(), at="2029-12-31 09:00:00")
            expect("too early", five[:4] + [early], False, [
                f"{Path(early).name} (Linsips): started 2029-12-31 09:00:00, before the plan "
                "commit 2030-01-01 09:00:00 -> MISMATCH", rejected_line])
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(game_log()) + "\n", encoding="utf-8")
            expect("not in starts.log", five[:4] + [str(unlisted)], False, [
                "observe-9999.log: game None not expected -> MISMATCH", rejected_line])

            # Games not run.
            expect("two games not run, three matched", [good[BB], good[CH], good[HC]], True, [
                "Fallout Shelter: no log given, not run this round",
                "Linsips: no log given, not run this round",
                summary(3, 0, 0, 2),
                "battery answer mode stays (SteamUtils010 14)",
                "experiment 53 (not decided or not run: Fallout Shelter, Linsips): match"])
            expect("only two games run", [good[BB], good[CH]], False, [
                summary(2, 0, 0, 3),
                "experiment 53: not decided (fewer than 3 games matched) -> MISMATCH"],
                absent=["battery answer mode stays (SteamUtils010 14)"])
            expect("no game run", [], False, [
                summary(0, 0, 0, 5),
                "experiment 53: not decided (fewer than 3 games matched) -> MISMATCH"])

            # Each prediction in one log; the other logs good.
            def variant(case, app, lines, final, exact, counts=None, absent=(),
                        screens=default_screens):
                path = record(app, lines)
                paths = [path if a == app else good[a] for a in GAMES]
                log = Path(path).name
                m, d, u = counts or ((5, 0, 0) if final else (4, 1, 0))
                if u:
                    tail = [f"experiment 53 (not decided or not run: {GAMES[app]}): match"]
                else:
                    tail = ["experiment 53: match"] if final else ["experiment 53: MISMATCH"]
                expect(case, paths, final,
                       [line.replace("LOG", log) for line in exact] + [summary(m, d, u, 0)] + tail,
                       absent=absent, screens=screens)

            off = ["mismatch in HoloCure - Save the Fans!: answer mode for SteamUtils010 14 is "
                   "switched off again (follow-up pull request)"]

            def bad_answer(case, battery, a, ok=False):
                variant(case, HC, game_log(battery=battery), ok,
                        [a_line(HC, *a, ok, log="LOG"), matched_line(HC, ok, log="LOG")]
                        + ([] if ok else off))

            bad_answer("one call forwarded",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0xffffffff")
                       if i == 3 else None,
                       (60, 59, 60, 59, 60, 0, 0, 0))
            bad_answer("answered line on another thread",
                       lambda i: [f"{1000 + 100 * i} ms ThreadId(1) {ANSWERED_LABEL} call {i} (rcx "
                                  "held the stand-in, now the real object) rcx=0x1",
                                  f"{1000 + 100 * i} ms ThreadId(7) {ANSWERED_LABEL} call {i} "
                                  f"{ANSWER_NOTE}",
                                  f"{1000 + 100 * i} ms ThreadId(1) {ANSWERED_LABEL} return {i} "
                                  "rax=0xff"] if i == 2 else None,
                       (60, 59, 60, 59, 60, 0, 0, 0))
            bad_answer("answered line after the result",
                       lambda i: [f"1200 ms ThreadId(1) {ANSWERED_LABEL} call {i} (rcx held the "
                                  "stand-in, now the real object) rcx=0x1",
                                  f"1200 ms ThreadId(1) {ANSWERED_LABEL} return {i} rax=0xff",
                                  f"1200 ms ThreadId(1) {ANSWERED_LABEL} call {i} {ANSWER_NOTE}"]
                       if i == 2 else None,
                       (60, 59, 60, 59, 60, 1, 0, 0))
            bad_answer("result byte not 255",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0x37",
                                        answered=True) if i == 4 else None,
                       (60, 60, 60, 60, 59, 0, 0, 0))
            bad_answer("a shadow line as well",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0xff",
                                        answered=True, notes=("shadow match: client 255, Reborn "
                                                              "255",)) if i == 5 else None,
                       (60, 60, 60, 60, 60, 0, 1, 0))
            bad_answer("an answered line without a call",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0xff",
                                        answered=True)
                       + [f"{1000 + 100 * i} ms ThreadId(1) {ANSWERED_LABEL} call 77 {ANSWER_NOTE}"]
                       if i == 6 else None,
                       (60, 60, 60, 60, 60, 1, 0, 0))
            bad_answer("a call without a result",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax=None, answered=True)
                       if i == 7 else None,
                       (60, 60, 59, 59, 59, 0, 0, 0))
            bad_answer("an other note of the position",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0xff",
                                        answered=True, notes=("after rdx->[00]",))
                       if i == 8 else None,
                       (60, 60, 60, 60, 60, 0, 0, 1))
            bad_answer("upper bits of rax left over",
                       lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i, rax="0x7ffd00ff",
                                        answered=True) if i == 9 else None,
                       (60, 60, 60, 60, 60, 0, 0, 0), ok=True)
            variant("no call of the position", HC, game_log(battery=lambda i: []), False,
                    [a_line(HC, 0, 0, 0, 0, 0, 0, 0, 0, False, log="LOG")] + off)
            variant("no answer mode (shadow lines only)", HC, game_log(answer=False), True,
                    [a_line(HC, 60, 0, 60, 0, 60, 0, 60, 0, False, log="LOG"),
                     "LOG (HoloCure - Save the Fans!): SteamUtils010 14 was not answered (shadow "
                     "lines only): the run had no answer mode (setup error) -> not decided"],
                    counts=(4, 0, 1), absent=[matched_line(HC, False, log="LOG")])

            # B1, B2, B3.
            variant("an extra position in the window", LS,
                    game_log(extra_window=[(500, "SteamApps008#4", 1)]), False,
                    [f"LOG (Linsips) B1: {other_positions + 1} other positions called in the "
                     f"first {WINDOW_MS} ms, {other_positions} in the reference; only in the "
                     "answer-mode run: SteamApps008#4 -> MISMATCH",
                     "mismatch in Linsips: answer mode for SteamUtils010 14 is switched off "
                     "again (follow-up pull request)"])
            variant("a position missing from the window", LS,
                    game_log(after_callback=["SteamFriends017#3"]), False,
                    [f"LOG (Linsips) B1: {other_positions - 1} other positions called in the "
                     f"first {WINDOW_MS} ms, {other_positions} in the reference; only in the "
                     "reference: STEAMUSERSTATS_INTERFACE_VERSION012#0 -> MISMATCH"])
            variant("a new position after the window only", LS,
                    game_log(late=("STEAMUSERSTATS_INTERFACE_VERSION012#6", "SteamApps008#4")),
                    True, ["LOG (Linsips) S: positions after the window only in the answer-mode "
                           "run: SteamApps008#4", "LOG (Linsips): matched"])
            variant("count within the tolerance", FS,
                    game_log(extra_window=[(600, "SteamFriends017#3", 2),
                                           (601, "SteamFriends017#3", 3)]), True,
                    [f"LOG (Fallout Shelter) B2: {other_positions} positions in both, 0 with a "
                     "count outside the tolerance -> match"])
            variant("count outside the tolerance", FS,
                    game_log(extra_window=[(600 + i, "SteamFriends017#3", i) for i in (2, 3, 4)]),
                    False,
                    [f"LOG (Fallout Shelter) B2: {other_positions} positions in both, 1 with a "
                     "count outside the tolerance; outside: SteamFriends017#3 -> MISMATCH"])
            variant("per-frame counts beyond 50 ignored", FS, game_log(frames=75), True,
                    [f"LOG (Fallout Shelter) B2: {other_positions} positions in both, 0 with a "
                     "count outside the tolerance -> match"])
            variant("per-frame position slower but saturated", FS,
                    game_log(frames=50), True, ["LOG (Fallout Shelter): matched"])
            swapped = STARTUP[:2] + [STARTUP[3], STARTUP[2]] + STARTUP[4:]
            variant("order swapped before the first callback", CH, game_log(startup=swapped),
                    False,
                    [f"LOG (Chronigma) B3: first-call order before the first callback compared "
                     f"over {len(STARTUP)} positions, first difference at entry 3 -> MISMATCH"])
            variant("order swapped after the first callback", CH,
                    game_log(after_callback=list(reversed(AFTER_CALLBACK))), True,
                    [f"LOG (Chronigma) B3: first-call order before the first callback compared "
                     f"over {len(STARTUP)} positions -> match"])

            # C.
            variant("no close calls", BB, game_log(close=[]), False,
                    ["LOG (Baldi's Basics Classic Remastered) C: last three calls not the same as "
                     "the reference's, 3 of 3 with a result line, log ends with the last result "
                     "-> MISMATCH"])
            variant("last close call without a result", BB, game_log(close_result=False), False,
                    ["LOG (Baldi's Basics Classic Remastered) C: last three calls the same as the "
                     "reference's, 2 of 3 with a result line, log does not end with the last "
                     "result -> MISMATCH"])
            variant("close calls in another order", BB,
                    game_log(close=[CLOSE[1], CLOSE[0], CLOSE[2]]), False,
                    ["LOG (Baldi's Basics Classic Remastered) C: last three calls not the same as "
                     "the reference's, 3 of 3 with a result line, log ends with the last result "
                     "-> MISMATCH"])
            variant("a call after the close", BB,
                    game_log(tail=method(41_000, "SteamUtils010#9", 9)), False,
                    ["LOG (Baldi's Basics Classic Remastered) C: last three calls not the same as "
                     "the reference's, 3 of 3 with a result line, log ends with the last result "
                     "-> MISMATCH"])

            # D and P: the screens file.
            hc = "LOG (HoloCure - Save the Fans!)"
            variant("first screen not reached", HC, game_log(), False,
                    [f"{hc} D: first screen reached: no -> MISMATCH", f"{hc}: did not match"]
                    + off, screens=screens_file(screen={HC: "no"}))
            variant("no first-screen line", HC, game_log(), True,
                    [f"{hc} D: no first-screen line in the screens file -> not decided",
                     f"{hc}: not decided (first screen)"], counts=(4, 0, 1),
                    absent=[f"{hc}: matched", f"{hc}: did not match"],
                    screens=screens_file(drop=[(HC, "first-screen")]))
            variant("no first-screen line and a mismatch", HC,
                    game_log(battery=lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i,
                                                      rax="0x37", answered=True)
                             if i == 4 else None), False,
                    [a_line(HC, 60, 60, 60, 60, 59, 0, 0, 0, False, log="LOG"),
                     f"{hc} D: no first-screen line in the screens file -> not decided",
                     f"{hc}: did not match"] + off,
                    screens=screens_file(drop=[(HC, "first-screen")]))
            variant("power not on AC after the run", HC, game_log(), True,
                    [f"{hc} P: power after the run not on AC -> not decided",
                     f"{hc}: not decided (power after the run)"], counts=(4, 0, 1),
                    absent=[f"{hc}: matched"], screens=screens_file(power={HC: "Offline"}))
            variant("no power-after line", HC, game_log(), True,
                    [f"{hc} P: no power-after line in the screens file -> not decided",
                     f"{hc}: not decided (power after the run)"], counts=(4, 0, 1),
                    screens=screens_file(drop=[(HC, "power-after")]))
            variant("power check printed nothing", HC, game_log(), True,
                    [f"{hc} P: power after the run not on AC -> not decided"], counts=(4, 0, 1),
                    screens=screens_file(drop=[(HC, "power-after")],
                                         extra=[f"{HC} power-after "]))
            variant("power not on AC and first screen not reached", HC, game_log(), True,
                    [f"{hc} D: first screen reached: no -> MISMATCH",
                     f"{hc}: not decided (power after the run)"], counts=(4, 0, 1),
                    absent=[f"{hc}: did not match"],
                    screens=screens_file(screen={HC: "no"}, power={HC: "Unknown"}))
            for case, screens, why in [
                ("no screens file given", None, "no screens file given (--screens)"),
                ("screens file missing", str(folder / "no-such-screens.txt"),
                 "screens file missing"),
                ("screens line of another form",
                 screens_file(extra=[f"{LS} first-screen maybe"]),
                 "screens file line 11 is not of the planned form"),
                ("screens line of a game not in the plan",
                 screens_file(extra=["332950 first-screen yes"]),
                 "screens file line 11 names a game not in the plan"),
                ("screens line repeated", screens_file(extra=[f"{CH} power-after Online"]),
                 "screens file line 11 repeats a line of that game"),
            ]:
                expect(case, five, False, [f"{why} -> MISMATCH", rejected_line], screens=screens)

            # References.
            name, pinned = REFERENCES[CH]
            ref_text = (folder / name).read_text(encoding="utf-8")
            (folder / name).unlink()
            undecided_ch = "experiment 53 (not decided or not run: Chronigma): match"
            expect("reference missing", five, True, [
                f"{n[CH]} (Chronigma): reference log missing -> not decided",
                summary(4, 0, 1, 0), undecided_ch], absent=["experiment 53: match"])
            expect("reference missing and two games not run", [good[BB], good[CH], good[HC]],
                   False, [f"{n[CH]} (Chronigma): reference log missing -> not decided",
                           summary(2, 0, 1, 2), "experiment 53: not decided (fewer than 3 games "
                           "matched) -> MISMATCH"],
                   absent=["battery answer mode stays (SteamUtils010 14)"])
            (folder / name).write_text(ref_text, encoding="utf-8")
            starts.append(f"2030-01-02 08:00:00 start {CH}")
            starts.append(f"2030-01-02 08:00:30 log {CH} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
            expect("reference overwritten by a later run", five, True, [
                f"{n[CH]} (Chronigma): reference log overwritten or not tied to the game in "
                "starts.log -> not decided", summary(4, 0, 1, 0), undecided_ch],
                absent=["experiment 53: match"])
            starts.append(f"{pinned.strftime('%Y-%m-%d %H:%M:%S')} start {CH}")
            starts.append(f"{pinned.strftime('%Y-%m-%d %H:%M')}:30 log {CH} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")

            # A mismatch with games not run is still a mismatch.
            bad = record(HC, game_log(battery=lambda i: method(1000 + 100 * i, ANSWERED_LABEL, i,
                                                               rax="0x37", answered=True)))
            expect("a mismatch with two games not run", [good[BB], good[CH], bad], False, [
                a_line(HC, 60, 60, 60, 60, 0, 0, 0, 0, False, log=Path(bad).name),
                summary(2, 1, 0, 2)] + off + ["experiment 53: MISMATCH"],
                absent=["battery answer mode stays (SteamUtils010 14)"])
            # Three matched and two not decided: still a match.
            expect("all good again after the reference is restored", five, True, [
                summary(5, 0, 0, 0), "experiment 53: match"])
    finally:
        PLAN_COMMITTED = saved_plan
        if saved_env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = saved_env
    parsed = [parse(["--screens", "s.txt", "a.log", "b.log"]),
              parse(["a.log", "--screens", "s.txt"]), parse(["a.log"]),
parse(["--screens", "s.txt", "--screens", "t.txt", "a.log"]),
              parse(["a.log", "--screens"])]
    want = [(["a.log", "b.log"], "s.txt"), (["a.log"], "s.txt"), (["a.log"], None),
            (["a.log"], None), (["a.log"], None)]
    print(f"self-check 'command line': -> {verdict(parsed == want)}")
    if parsed != want:
        failed.append("command line")
    print("self-check:", "all cases as expected" if not failed else f"FAILED: {failed}")
    return not failed


def parse(args):
    """(logs, screens file) from the command line; the screens file is the
    argument after --screens (None if --screens is not given once)."""
    logs, screens, given = [], None, 0
    rest = iter(args)
    for arg in rest:
        if arg == "--screens":
            given += 1
            screens = next(rest, None)
        else:
            logs.append(arg)
    return logs, screens if given == 1 else None


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if not sys.argv[1:]:
        sys.exit(__doc__.split("\n\n")[0])
    sys.exit(0 if main(*parse(sys.argv[1:])) else 1)
