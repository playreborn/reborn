"""Experiment 55 (docs/shim/meanings.md, "Experiment 55"): a repeat of
experiment 54, the first answer-mode run (ADR 0046) of SteamInput006
position 0 (Init, experiment 13; shadow mode matched in 3 of 3 games in
experiment 52), with one change fixed before the runs: D is judged from two
screenshots per game instead of one (below). Everything else is experiment
54's script (054_input_init_answer_mode.py), unchanged.

The change was made after experiment 54's result, whose only mismatch was
D in HoloCure: its single screenshot showed a black window (most likely a
fade between intro pictures; a later screenshot, not part of the result,
showed the intro). The criterion for a screenshot is the same; only the
sampling is widened, both screenshots are recorded, and experiment 54's
result stands as recorded.

In these runs the proxy, built from the run-only branch
loop/run-55-input-init-answer, does not forward position 0 to the official
client; the game gets answer_input_init (proxy.rs), which returns true (1).
The official client's input system is then never initialised, while the
game keeps calling SteamInput006 positions 3 (RunFrame) and 6 (narrowed by
experiment 42, PR #75) on the official client. Answer mode needs no arm
flag: answer_for gives Reborn's function for every ANSWERS entry whenever
the session is not --read-only, and run.sh never passes --read-only. The
same branch adds experiment 42's READS entry for position 6, so the proxy
logs the 16 bytes at rdx after each logged call of 6. The runs are compared
with the game's experiment 52 log (reference).

What the proxy logs for a logged call <n> of position 0 in answer mode
(proxy.rs, observe_method and observe_return):

  "<ms> ms ThreadId(<t>) SteamInput006#0 call <n> (rcx held the stand-in, now the real object) <registers>"
  "<ms> ms ThreadId(<t>) SteamInput006#0 call <n> answered by Reborn, not forwarded"
  "<ms> ms ThreadId(<t>) SteamInput006#0 return <n> rax=0x<value> <xmm0>"

and no shadow line. Only the lowest byte of rax is the answer (a bool).
After a logged call <n> of position 6 (READS entry):

  "<ms> ms ThreadId(<t>) SteamInput006#6 return <n> after rdx->[<16 bytes as 4 groups>]"

(or "after rdx->not readable"), after its result line.

Predictions, per game, for the answer-mode log (new) against the game's
experiment 52 log (reference):

  A  SteamInput006 0 is called as many times as in the reference (at least
     once); every logged call line of it has exactly one "answered by
     Reborn, not forwarded" line on its thread after it and before its
     result line, and a result line whose lowest byte is 1 (true); no
     answered line without a call line, no shadow line and no other note of
     the position.
  B1 the set of other positions (every Interface#position except
     SteamInput006 0) with a logged call line in the first WINDOW_MS ms is
     the same in both logs.
  B2 for each of those positions, the number of logged call lines with a
     call number of at most LOG_FIRST in the first WINDOW_MS ms differs by
     at most max(2, 10 % of the larger).
  B3 the order in which the other positions are first called before the
     first delivered callback is the same: with k the shorter of the two
     lists, the first k entries are equal, and k is at least 1.
  E  positions 3 and 6 of SteamInput006, over the whole log:
     E1 each is called in the new log exactly when it is called in the
        reference, and its logged call lines numbered at most LOG_FIRST
        differ by at most max(2, 10 % of the larger);
     E2 every logged call of 3 and 6 has exactly one result line on its
        thread, and every result of 6 is exactly 0 (as in every call of the
        three references);
     E3 the kinds of rdx of each position (zero, one, address-like: upper
        32 bits non-zero and not all ones, other) are the same set as in
        the reference;
     E4 every logged call of 6 has exactly one "after rdx->" line on its
        thread after its result line, and every one shows 16 readable
        bytes, all zero (the kind experiment 42 recorded in all 117 calls
        with the official Init); no other note of 3 or 6.
  C  the last three logged method call lines are the same positions in the
     same order as in the reference, each with a result line, and the log
     ends with the result line of the last one.
  D  the main session's lines "<app id> first-screen-1 yes|no" and
     "<app id> first-screen-2 yes|no" in the screens file (screenshots about
     30 s and about 38 s after the time of the [S_API] line, both before
     run.sh's close request, each compared on its own with the game's first
     screen recorded in experiment 53's result, looked at and deleted).
     D matches when at least one of the two lines says yes and is a
     mismatch when both say no; when either line is missing the game is
     not decided (unless another prediction fails), whatever the other
     line says.
  G  (normal close, from run.sh) the run.sh output of the game's run
     (--runlog <file>: run.sh's output saved to a file; its line
     "log observe-<pid>.log" ties it to the log) has no line "game already
     gone before close request". Such a line is a mismatch (the game ended
     before run.sh asked it to close); no run.sh output for an accepted log
     leaves the game not decided unless another prediction fails.
  R  (condition, no prediction) the pre-run check of this script
     (--pre-run) wrote "<app id> stateflags-before 4 <local time>" into the
     screens file, and that time lies between PLAN_COMMITTED and the game's
     start in starts.log (observelog.start_of of its log; both inclusive,
     to the second, as run.sh writes it). Any other value, no line, or a
     check before the plan commit or after the game's start (a late
     --pre-run) leaves the game not decided whatever else it shows
     (experiment 53 missed this check; here it is a step of the script,
     and its line is required).
  S  (survey, no verdict) positions called only in one of the two logs
     after the window.

The screens file (--screens <file>, outside the repository) has only these
lines, at most one of each kind per game, app IDs of the three games only:

  <app id> stateflags-before <value> <YYYY-MM-DD HH:MM:SS>   (--pre-run only)
  <app id> first-screen-1 yes|no                             (the main session)
  <app id> first-screen-2 yes|no                             (the main session)

A missing file, a line of another form (also a stateflags-before line
without its time and experiment 54's single "first-screen yes|no" line), an
app ID not among the three or a second line of the same kind for a game
rejects the file (nothing decided).

Each --runlog file is the saved output of one run.sh run. It must exist,
be given once and have exactly one line "log observe-<pid>.log", naming a
log given on the command line that no other --runlog file names;
anything else rejects the run (nothing decided).

Tolerance as calibrated for experiment 53 (meanings.md); E1 and E3 were
tried on the earlier normal logs of the three games against their
experiment 52 reference before experiment 54 (meanings.md, "Experiment
54"); experiment 55 keeps them unchanged.

Reading (fixed in meanings.md before the runs): a game matched when A, B1,
B2, B3, E1 to E4, C, G and D match and R holds. "experiment 55: match"
needs all three games matched: InputInit answer mode may then be merged (a
follow-up pull request with a review pass). The match covers runs without
a controller connected only (as all runs of this plan are); with a
controller the game may use the input system Init would have set up,
which these runs do not test. A mismatch in any accepted log:
InputInit stays shadow-only (the run branch's ANSWERS entry is dropped) and
the difference is recorded. A log in which position 0 shows a shadow line
and no answered line ran without answer mode, and a log with calls of 6
and no "after rdx" line ran without the READS entry (setup errors): that
game is not decided, as is a missing or overwritten reference, R not
holding, a missing first-screen-1 or first-screen-2 line or no run.sh
output (without another mismatch). Fewer
than three games matched without a mismatch: not decided.

Log checks (LOOP.md step 4): each log a different file, not a reference
log, recorded by run.sh in starts.log (observelog.app_of) for one of the
three games, at most one per game, and started (observelog.start_of) not
before PLAN_COMMITTED, the committer time (local) of the commit with the
final plan and this script, set in a follow-up commit. While it is None
every log is rejected, and a rejected log means nothing is decided.

Never prints a register value, an address, a byte, a text or a result
value; only counts, kinds, position labels (Interface#position) and
match/MISMATCH. --pre-run prints only the StateFlags number.

Usage: python tools/shim/experiments/055_input_init_answer_repeat.py --pre-run <app id> --screens <file>
       python tools/shim/experiments/055_input_init_answer_repeat.py --screens <file> --runlog <file> ... <log> ... (up to three logs)
       python tools/shim/experiments/055_input_init_answer_repeat.py --self-check
(--pre-run first runs target/debug/reborn-observe.exe status of the
checkout this script lives in and refuses, writing nothing, unless it
exits 0 and says "Not armed." without "Armed" or "points to the proxy";
then it reads only the "StateFlags" line of the game's app manifest,
appends "<app id> stateflags-before <value> <local time>" to the screens
file and exits 0 only for 4; --self-check runs made-up logs, made-up
reference logs, made-up screens files, made-up run.sh outputs, made-up
manifests, a made-up status output and a made-up starts.log in a
temporary folder, with LOCALAPPDATA pointed there, through every
prediction and the log checks of main; no real log, screens file, run.sh
output, manifest or starts.log is read and reborn-observe is not run)
"""
import contextlib
import io
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

ANSWERED_LABEL = "SteamInput006#0"
RUN_FRAME = "SteamInput006#3"
POSITION_6 = "SteamInput006#6"
WATCHED = (RUN_FRAME, POSITION_6)
BB, CH, HC = 1712830, 4051150, 2420510
GAMES = {
    BB: "Baldi's Basics Classic Remastered",
    CH: "Chronigma",
    HC: "HoloCure - Save the Fans!",
}
# The experiment 52 log of each game and its start as run.sh wrote it to
# starts.log (meanings.md, "Result of experiment 52"); a log of that name
# with another start was overwritten by a later run.
REFERENCES = {
    BB: ("observe-64112.log", datetime(2026, 12, 1, 7, 9, 33)),
    CH: ("observe-47744.log", datetime(2026, 12, 1, 7, 12, 24)),
    HC: ("observe-58236.log", datetime(2026, 12, 1, 7, 15, 15)),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 9, 21, 53)  # commit dd5cd5e on loop/plan-40-input-init-repeat (plan after review, local committer time)
# Where --pre-run reads the app manifests (the official client's default
# library, as in experiments 52 and 53).
MANIFEST_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps")
WINDOW_MS = 10_000
LOG_FIRST = 50
INIT_TRUE = 1
MIN_MATCHED = 3
MATCH, MISMATCH = "match", "MISMATCH"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
CALLBACK = re.compile(r"^(\d+) ms ThreadId\(\d+\) Steam_BGetCallback return \d+ rax=0x1(?:\s|$)")
RAX = re.compile(r"^rax=0x([0-9a-f]+)")
RDX = re.compile(r"(?:^|\s)rdx=0x([0-9a-f]+)(?:\s|$)")
AFTER = re.compile(r"^after rdx->(.*)$")
BYTES = re.compile(r"^\[([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8})\]$")
ANSWER_NOTE = "answered by Reborn, not forwarded"
# The two screenshots of D (about 30 s and about 38 s after the [S_API]
# line); experiment 54's single "first-screen yes|no" line is not of this form.
SCREEN_LINE = re.compile(r"^(\d+) (first-screen-[12]) (yes|no)$")
SHOTS = ("first-screen-1", "first-screen-2")
STATE_LINE = re.compile(
    r"^(\d+) stateflags-before (\S+) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})$")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"  # run.sh's `date '+%F %T'` in starts.log (local time)
RUNLOG_LOG = re.compile(r"^log (observe-\d+\.log)$")
GONE = "game already gone before close request"
# reborn-observe of the checkout this script lives in (its repository root).
OBSERVE = Path(__file__).resolve().parents[3] / "target" / "debug" / "reborn-observe.exe"
MANIFEST_STATE = re.compile(r'^\s*"StateFlags"\s+"(\d+)"\s*$')
READY = "4"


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

def check_answers(log, reference_calls):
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
    true = sum(1 for c in order if c["byte"] == INIT_TRUE)
    ok = (len(order) >= 1 and len(order) == reference_calls and good == len(order)
          and true == len(order) and orphans == 0 and shadows == 0 and others == 0)
    no_answer_mode = sum(len(c["answers"]) for c in order) == 0 and orphans == 0 and shadows > 0
    return {"calls": len(order), "ref_calls": reference_calls, "answered": answered,
            "returned": returned, "good": good, "true": true, "orphans": orphans,
            "shadows": shadows, "others": others, "ok": ok, "no_answer_mode": no_answer_mode}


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


# --- E: positions 3 and 6 ----------------------------------------------------

def rdx_kind(rest):
    """The kind of rdx in a call line: zero, one, address-like or other."""
    m = RDX.search(rest)
    if m is None:
        return "missing"
    value = int(m.group(1), 16)
    if value == 0:
        return "zero"
    if value == 1:
        return "one"
    if value >> 32 and value != 0xFFFF_FFFF_FFFF_FFFF:
        return "address-like"
    return "other"


def bytes_kind(text):
    """The kind of the 16 bytes of an "after rdx->" line: zero, non-zero or
    not readable (anything that is not 16 bytes)."""
    m = BYTES.match(text)
    if m is None:
        return "not readable"
    return "zero" if all(int(group, 16) == 0 for group in m.groups()) else "non-zero"


def watched_calls(log, label):
    """The logged calls of `label` with their result lines and after-lines,
    and the number of other lines of the position."""
    order, open_calls, others = [], {}, 0
    for at, _, thread, lb, kind, number, rest in log.lines:
        if lb != label:
            continue
        if kind == "call":
            if rest.startswith("("):
                call = {"at": at, "thread": thread, "number": number, "rdx": rdx_kind(rest),
                        "results": [], "afters": []}
                open_calls[number] = call
                order.append(call)
            else:
                others += 1
            continue
        call = open_calls.get(number)
        m, a = RAX.match(rest), AFTER.match(rest)
        if call is None:
            others += 1
        elif m:
            call["results"].append((at, thread, int(m.group(1), 16)))
        elif a and label == POSITION_6:
            call["afters"].append((at, thread, bytes_kind(a.group(1))))
        else:
            others += 1
    return order, others


def check_watched(new, ref):
    """Results of E1 to E4."""
    out = {}
    for label in WATCHED:
        calls, others = watched_calls(new, label)
        ref_calls, _ = watched_calls(ref, label)
        counted = sum(1 for c in calls if c["number"] <= LOG_FIRST)
        ref_counted = sum(1 for c in ref_calls if c["number"] <= LOG_FIRST)
        e1 = (bool(calls) == bool(ref_calls)
              and abs(counted - ref_counted) <= tolerance(counted, ref_counted))
        one_result = sum(1 for c in calls if len(c["results"]) == 1
                         and c["results"][0][1] == c["thread"])
        zero = sum(1 for c in calls if len(c["results"]) == 1 and c["results"][0][2] == 0)
        e2 = one_result == len(calls) and (label != POSITION_6 or zero == len(calls))
        kinds, ref_kinds = {c["rdx"] for c in calls}, {c["rdx"] for c in ref_calls}
        out[label] = {"calls": len(calls), "counted": counted, "ref_counted": ref_counted,
                      "called": bool(calls), "ref_called": bool(ref_calls), "e1": e1,
                      "one_result": one_result, "zero": zero, "e2": e2,
                      "kinds": sorted(kinds), "ref_kinds": sorted(ref_kinds),
                      "e3": kinds == ref_kinds, "others": others, "list": calls}
    six = out[POSITION_6]["list"]
    placed = sum(1 for c in six if len(c["afters"]) == 1 and len(c["results"]) == 1
                 and c["afters"][0][1] == c["thread"] and c["afters"][0][0] > c["results"][0][0])
    byte_kinds = Counter(after[2] for c in six for after in c["afters"])
    others = out[RUN_FRAME]["others"] + out[POSITION_6]["others"]
    e4 = (placed == len(six) and byte_kinds["zero"] == len(six)
          and sum(byte_kinds.values()) == len(six) and others == 0)
    no_reads = bool(six) and not byte_kinds
    out["e4"] = {"calls": len(six), "placed": placed, "zero": byte_kinds["zero"],
                 "non_zero": byte_kinds["non-zero"], "unreadable": byte_kinds["not readable"],
                 "others": others, "ok": e4, "no_reads": no_reads}
    return out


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


# --- D and R: the screens file ------------------------------------------------

def read_screens(path):
    """({app: {"first-screen-1"|"first-screen-2": "yes"|"no"}}, {app:
    (StateFlags value, time of the check)}) from the screens file, or None
    and why it is rejected."""
    if path is None:
        return None, "no screens file given (--screens)"
    if not Path(path).is_file():
        return None, "screens file missing"
    screens, states = {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, raw in enumerate(f, 1):
            text = raw.strip()
            if not text:
                continue
            s, p = SCREEN_LINE.match(text), STATE_LINE.match(text)
            m = s or p
            if m is None:
                return None, f"screens file line {number} is not of the planned form"
            app = int(m.group(1))
            if app not in GAMES:
                return None, f"screens file line {number} names a game not in the plan"
            if s:
                shots = screens.setdefault(app, {})
                if m.group(2) in shots:
                    return None, f"screens file line {number} repeats a line of that game"
                shots[m.group(2)] = m.group(3)
                continue
            if app in states:
                return None, f"screens file line {number} repeats a line of that game"
            try:
                at = datetime.strptime(m.group(3), TIME_FORMAT)
            except ValueError:
                return None, f"screens file line {number} is not of the planned form"
            states[app] = (m.group(2), at)
    return (screens, states), None


def read_runlogs(paths):
    """({log name: True when run.sh said the game was already gone before
    the close request}, None) from the saved run.sh outputs, or None and
    why they are rejected. Only the "log observe-<pid>.log" lines and the
    "game already gone" line are read."""
    gone, seen = {}, set()
    for number, path in enumerate(paths, 1):
        if not path or not Path(path).is_file():
            return None, f"run.sh output {number} missing"
        resolved = Path(path).resolve()
        if resolved in seen:
            return None, f"run.sh output {number} was given twice"
        seen.add(resolved)
        names, said_gone = [], False
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                text = raw.strip()
                m = RUNLOG_LOG.match(text)
                if m:
                    names.append(m.group(1))
                elif text == GONE:
                    said_gone = True
        if len(names) != 1:
            return None, f"run.sh output {number} names no log or more than one"
        if names[0] in gone:
            return None, f"run.sh output {number} names a log another run.sh output names"
        gone[names[0]] = said_gone
    return gone, None


def manifest_state(app):
    """The StateFlags value of the game's app manifest (only that line is
    read), or "none" when there is no manifest or no such line."""
    path = MANIFEST_DIR / f"appmanifest_{app}.acf"
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                m = MANIFEST_STATE.match(raw.rstrip("\n"))
                if m:
                    return m.group(1)
    except OSError:
        pass
    return "none"


def observe_status():
    """The output of `reborn-observe.exe status` of this checkout, or None
    when it cannot be run or does not exit 0."""
    try:
        done = subprocess.run([str(OBSERVE), "status"], capture_output=True, text=True,
                              timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def says_not_armed(text):
    """True when the status output says "Not armed." and nothing about a
    session or the proxy (crates/shim-observe/src/main.rs, Command::Status)."""
    lines = [raw.strip() for raw in (text or "").splitlines()]
    return ("Not armed." in lines and not any(line.startswith("Armed") for line in lines)
            and "The value points to the proxy." not in lines)


def pre_run(app_text, screens_file, status=observe_status, now=datetime.now):
    """The pre-run step: checks that reborn-observe says not armed, reads
    the game's StateFlags and appends "<app id> stateflags-before <value>
    <local time>" to the screens file. True only when it is 4 and the line
    was written: then the game may be run. `status` and `now` are replaced
    in the self-check only."""
    if not app_text or not app_text.isdigit() or int(app_text) not in GAMES:
        print(f"pre-run: {app_text} is not a game of this plan -> do not run")
        return False
    app = int(app_text)
    if screens_file is None:
        print(f"pre-run {app} ({GAMES[app]}): no screens file given (--screens) -> do not run")
        return False
    path = Path(screens_file)
    if path.exists():
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                if raw.split()[:2] == [str(app), "stateflags-before"]:
                    print(f"pre-run {app} ({GAMES[app]}): already checked this round, nothing "
                          "written -> do not run (a game is not started twice in a round)")
                    return False
    if not says_not_armed(status()):
        print(f"pre-run {app} ({GAMES[app]}): reborn-observe status does not say not armed (or "
              "could not be run), nothing written -> do not run (build reborn-observe in this "
              "checkout, or find out why a session is armed, then check again)")
        return False
    state = manifest_state(app)
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{app} stateflags-before {state} {now().strftime(TIME_FORMAT)}\n")
    if state == READY:
        print(f"pre-run {app} ({GAMES[app]}): StateFlags {state} -> run")
        return True
    print(f"pre-run {app} ({GAMES[app]}): StateFlags {state} -> do not run: skip this game this "
          "round, start no update, download, installation or verification, and add a request to "
          "let the official client update it under \"Waiting for the maintainer\" in digest.md")
    return False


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


def check_game(path, app, screen, state, started, gone):
    """Prints A, B1, B2, B3, E1 to E4, C, G, D, R and S for one game
    (`screen` the game's first-screen-1 and first-screen-2 lines, {} or
    None when it has neither, and `state` its stateflags-before line, None
    when it has none, from the screens file;
    `started` the log's start in starts.log; `gone` from its run.sh output,
    None when none was given); returns "match", "mismatch" or "not
    decided"."""
    label = f"{Path(path).name} ({GAMES[app]})"
    ref_path, why = reference_of(app)
    if ref_path is None:
        print(f"{label}: {why} -> not decided")
        return "not decided"
    new, ref = Log(path), Log(ref_path)
    ref_init = sum(1 for _, lb, _ in ref.calls() if lb == ANSWERED_LABEL)
    a = check_answers(new, ref_init)
    print(f"{label} A: {a['calls']} logged calls of SteamInput006 0, {a['ref_calls']} in the "
          f"reference, {a['answered']} with one answered line on the call's thread, "
          f"{a['returned']} with a result line, {a['good']} answered between call and result, "
          f"{a['true']} with the result true, {a['orphans']} answered lines without a call, "
          f"{a['shadows']} shadow lines, {a['others']} other lines -> {verdict(a['ok'])}")
    if a["no_answer_mode"]:
        print(f"{label}: SteamInput006 0 was not answered (shadow lines only): the run had no "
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
    e = check_watched(new, ref)
    e1 = all(e[w]["e1"] for w in WATCHED)
    print(f"{label} E1: " + "; ".join(
        f"{w} {'called' if e[w]['called'] else 'not called'} with {e[w]['counted']} logged "
        f"calls up to {LOG_FIRST}, {'called' if e[w]['ref_called'] else 'not called'} with "
        f"{e[w]['ref_counted']} in the reference" for w in WATCHED) + f" -> {verdict(e1)}")
    e2 = all(e[w]["e2"] for w in WATCHED)
    print(f"{label} E2: {RUN_FRAME} {e[RUN_FRAME]['one_result']} of {e[RUN_FRAME]['calls']} "
          f"calls with one result line; {POSITION_6} {e[POSITION_6]['one_result']} of "
          f"{e[POSITION_6]['calls']} calls with one result line, {e[POSITION_6]['zero']} with the "
          f"result exactly 0 -> {verdict(e2)}")
    e3 = all(e[w]["e3"] for w in WATCHED)
    print(f"{label} E3: " + "; ".join(
        f"{w} rdx kinds {', '.join(e[w]['kinds']) or 'none'}, in the reference "
        f"{', '.join(e[w]['ref_kinds']) or 'none'}" for w in WATCHED) + f" -> {verdict(e3)}")
    e4 = e["e4"]
    print(f"{label} E4: {e4['calls']} logged calls of {POSITION_6}, {e4['placed']} with one "
          f"after-rdx line on the call's thread after the result, {e4['zero']} with 16 zero "
          f"bytes, {e4['non_zero']} with non-zero bytes, {e4['unreadable']} not readable, "
          f"{e4['others']} other lines of positions 3 and 6 -> {verdict(e4['ok'])}")
    if e4["no_reads"]:
        print(f"{label}: no after-rdx line of {POSITION_6}: the proxy had no READS entry for it "
              "(setup error) -> not decided")
        return "not decided"
    c = check_close(new, ref)
    print(f"{label} C: last three calls {'the same as' if c['same'] else 'not the same as'} the "
          f"reference's, {c['results']} of 3 with a result line, log "
          f"{'ends' if c['ends'] else 'does not end'} with the last result -> {verdict(c['ok'])}")
    if gone is None:
        print(f"{label} G: no run.sh output given for this log (--runlog) -> not decided")
    else:
        print(f"{label} G: run.sh output {'says' if gone else 'does not say'} the game was "
              f"already gone before the close request -> {verdict(not gone)}")
    shots = screen or {}
    seen = ", ".join(f"{shot} {shots.get(shot, 'missing')}" for shot in SHOTS)
    both = all(shot in shots for shot in SHOTS)
    # D: yes when at least one of the two screenshots says yes, no when both
    # say no; a missing line leaves D open whatever the other one says.
    reached = both and any(shots[shot] == "yes" for shot in SHOTS)
    if both:
        print(f"{label} D: {seen}; first screen reached: {'yes' if reached else 'no'} "
              f"-> {verdict(reached)}")
    else:
        print(f"{label} D: {seen} in the screens file (both lines are needed) -> not decided")
    ready = False
    if state is None:
        print(f"{label} R: no stateflags-before line in the screens file (pre-run check not "
              "done) -> not decided")
    elif state[0] != READY:
        print(f"{label} R: StateFlags not 4 before the run -> not decided")
    elif state[1] < PLAN_COMMITTED:
        print(f"{label} R: StateFlags 4, but checked before the plan commit -> not decided")
    elif state[1] > started:
        print(f"{label} R: StateFlags 4, but checked after the game's start in starts.log "
              "(a late pre-run check) -> not decided")
    else:
        ready = True
        print(f"{label} R: StateFlags 4, checked after the plan commit and not after the game's "
              "start")
    late = []
    if b["late_only_new"]:
        late.append(f"only in the answer-mode run: {', '.join(b['late_only_new'])}")
    if b["late_only_ref"]:
        late.append(f"only in the reference: {', '.join(b['late_only_ref'])}")
    print(f"{label} S: positions after the window {'; '.join(late) if late else 'the same'}")
    if not ready:
        print(f"{label}: not decided (pre-run check)")
        return "not decided"
    differs = not (a["ok"] and b["b1"] and b["b2"] and b["b3"] and e1 and e2 and e3
                   and e4["ok"] and c["ok"]) or (both and not reached) or gone is True
    if not differs and not both:
        print(f"{label}: not decided (first screen)")
        return "not decided"
    if not differs and gone is None:
        print(f"{label}: not decided (run.sh output)")
        return "not decided"
    print(f"{label}: {'did not match' if differs else 'matched'}")
    return "mismatch" if differs else "match"


def main(paths, screens_file=None, runlogs=()):
    """Checks the logs, the screens file and the run.sh outputs; prints the
    verdicts and the reading; returns True only for "experiment 55:
    match"."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    seen_by_eye, why = read_screens(screens_file)
    if seen_by_eye is None:
        print(f"{why} -> MISMATCH")
        rejected = True
    gone_of, why = read_runlogs(runlogs)
    if gone_of is None:
        print(f"{why} -> MISMATCH")
        rejected = True
    else:
        given = {Path(path).name for path in paths}
        for name in sorted(set(gone_of) - given):
            print(f"a run.sh output names {name}, a log not given -> MISMATCH")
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
        print("experiment 55: not decided (a log was rejected) -> MISMATCH")
        return False

    outcome = {}
    screens, states = seen_by_eye
    for app in GAMES:
        if accepted[app]:
            path = accepted[app][0]
            outcome[app] = check_game(path, app, screens.get(app), states.get(app),
                                      observelog.start_of(path), gone_of.get(Path(path).name))
        else:
            print(f"{GAMES[app]}: no log given, not run this round")
    matched = [app for app in outcome if outcome[app] == "match"]
    differs = [app for app in outcome if outcome[app] == "mismatch"]
    undecided = [app for app in outcome if outcome[app] == "not decided"]
    not_run = [app for app in GAMES if app not in outcome]
    print(f"SteamInput006 0 in answer mode: matched in {len(matched)} games, mismatch in "
          f"{len(differs)}, not decided in {len(undecided)}, not run in {len(not_run)}")
    if differs:
        names = ", ".join(GAMES[app] for app in differs)
        print(f"mismatch in {names}: InputInit stays shadow-only (the run branch's ANSWERS entry "
              "is dropped; the difference is recorded)")
        print("experiment 55: MISMATCH")
        return False
    if len(matched) < MIN_MATCHED:
        print(f"experiment 55: not decided (fewer than {MIN_MATCHED} games matched) -> MISMATCH")
        return False
    print("InputInit answer mode may be merged (SteamInput006 0; follow-up pull request with a "
          "review pass)")
    print("experiment 55: match")
    return True


# --- self-check -------------------------------------------------------------

ADDRESS = "0x7ff612340000"
CHECKED = "2030-01-01 09:30:00"  # made-up pre-run time: after the plan time, before the starts
ZERO_BYTES = "[00000000 00000000 00000000 00000000]"


def method(ms, label, number, rax="0x1", thread=1, answered=False, notes=(), rdx="0x2"):
    """Lines of one made-up method call (made-up values, not recordings)."""
    p = f"{ms} ms ThreadId({thread}) {label}"
    out = [f"{p} call {number} (rcx held the stand-in, now the real object) rcx=0x1 rdx={rdx} "
           "r8=0x3 r9=0x4 xmm0=0x0"]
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
LEAKS = ("0x", "rax", "xmm", "00000000", "7ff6", "client 1", "Reborn 1", "1234")


def frame_three(ms, number, rdx="0x0"):
    return method(ms, RUN_FRAME, number, rax="0xc0", rdx=rdx)


def frame_six(ms, number, reads=True, data=ZERO_BYTES, rax="0x0", rdx=ADDRESS):
    return method(ms, POSITION_6, number, rax=rax, rdx=rdx,
                  notes=(f"after rdx->{data}",) if reads else ())


def game_log(answer=True, startup=None, after_callback=None, frames=60, init=None,
             late=("STEAMUSERSTATS_INTERFACE_VERSION012#6",), close=None, extra_window=(),
             close_result=True, tail=(), three=None, six=None, reads=None, init_calls=1):
    """A made-up log: start-up calls, Init (answered in an answer-mode log,
    forwarded with a shadow line in a reference), a delivered callback at
    200 ms, more calls, per-frame calls of SteamInput006 3 and 6 (the proxy
    logs the first 50 and every 10000th; 6 with an after-rdx line unless
    `reads` is False, which a reference has), late calls after the window,
    and the close calls. `init(n)`, `three(i)` and `six(i)` replace the
    lines of that call (None keeps them)."""
    startup = STARTUP if startup is None else startup
    after_callback = AFTER_CALLBACK if after_callback is None else after_callback
    close = CLOSE if close is None else close
    reads = answer if reads is None else reads
    out = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
    for i, label in enumerate(startup):
        out += method(10 + 10 * i, label, 1)
    for n in range(1, init_calls + 1):
        ms = 100 + n
        if init is not None and init(n) is not None:
            out += init(n)
        elif answer:
            out += method(ms, ANSWERED_LABEL, n, rax="0x7ff601", answered=True, rdx="0x1")
        else:
            out += method(ms, ANSWERED_LABEL, n, rax="0x1", rdx="0x1",
                          notes=("shadow match: client 1, Reborn 1",))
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
        lines = three(i) if three is not None else None
        out += frame_three(ms, number) if lines is None else lines
        lines = six(i) if six is not None else None
        out += frame_six(ms, number, reads=reads) if lines is None else lines
    for i, label in enumerate(late):
        out += method(20_000 + 10 * i, label, 1)
    for i, label in enumerate(close):
        last = i == len(close) - 1
        out += method(40_000 + i, label, 1, rax="0x1" if close_result or not last else None)
    out += list(tail)
    return out


def self_check():
    """Runs made-up logs through main (log checks and every prediction) and
    the pre-run step in a temporary folder (LOCALAPPDATA and the manifest
    folder pointed there, restored after)."""
    global PLAN_COMMITTED, MANIFEST_DIR
    saved_env, saved_plan, saved_manifests = (os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED,
                                              MANIFEST_DIR)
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

            def screens_file(screen=None, state=None, extra=(), drop=(), checked=None):
                """A made-up screens file: every game "4" checked at
                CHECKED and "yes" for both screenshots, except
                `state`/`checked` ({app: value}) and `screen` ({app:
                (first-screen-1, first-screen-2)}); `drop` leaves out lines
                ((app, kind)); `extra` adds raw lines."""
                screens_made[0] += 1
                path = folder.parent / f"screens-{screens_made[0]}.txt"
                lines = []
                for app in GAMES:
                    if (app, "stateflags-before") not in drop:
                        lines.append(f"{app} stateflags-before {(state or {}).get(app, READY)} "
                                     f"{(checked or {}).get(app, CHECKED)}")
                    for shot, said in zip(SHOTS, (screen or {}).get(app, ("yes", "yes"))):
                        if (app, shot) not in drop:
                            lines.append(f"{app} {shot} {said}")
                path.write_text("\n".join(lines + list(extra)) + "\n", encoding="utf-8")
                return str(path)

            default_screens = screens_file()
            runlogs_made = {}

            def runlog(path, gone=False, names=None):
                """A made-up run.sh output for the log at `path` (its "log"
                line; `names` replaces it with these log names), with the
                "game already gone" line when `gone`."""
                names = [Path(path).name] if names is None else names
                key = (Path(path).name, gone, tuple(names))
                if key not in runlogs_made:
                    out = folder.parent / f"run-{len(runlogs_made) + 1}.txt"
                    lines = ["SteamClientDll64 made-up", "launched made-up",
                             "[S_API] made-up 0x1234 pid 1234"]
                    if gone:
                        lines.append(GONE)
                    lines.append("exited after ~5s")
                    lines += [f"log {name}" for name in names]
                    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    runlogs_made[key] = str(out)
                return runlogs_made[key]

            def normal_runlogs(paths):
                """One normal run.sh output per log name given."""
                return [runlog(p) for p in {Path(p).name: p for p in paths}.values()]

            def judge(case, ok, lines):
                print(f"self-check '{case}': -> {verdict(ok)}")
                if not ok:
                    failed.append(case)
                    for printed in lines:
                        print(f"    | {printed}")

            def expect(case, paths, final, exact, absent=(), screens=default_screens,
                       runlogs=None):
                """main's result must be `final`; every line of `exact` must
                be printed, none of `absent`, and the MISMATCH lines printed
                must be exactly the MISMATCH lines of `exact`. `runlogs`
                None gives a normal run.sh output for every log."""
                runlogs = normal_runlogs(paths) if runlogs is None else runlogs
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    got = main(paths, screens, runlogs)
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
            three_games = list(good.values())
            n = {app: Path(p).name for app, p in good.items()}

            def a_line(app, calls, ref_calls, answered, returned, good_calls, true, orphans,
                       shadows, others, ok, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) A: {calls} logged calls of SteamInput006 "
                        f"0, {ref_calls} in the reference, {answered} with one answered line on "
                        f"the call's thread, {returned} with a result line, {good_calls} answered "
                        f"between call and result, {true} with the result true, {orphans} "
                        f"answered lines without a call, {shadows} shadow lines, {others} other "
                        f"lines -> {verdict(ok)}")

            def e1_line(app, three_n=50, six_n=50, ok=True, log=None, three_ref=50, six_ref=50,
                        six_called=True):
                six_text = "called" if six_called else "not called"
                return (f"{log or n[app]} ({GAMES[app]}) E1: {RUN_FRAME} called with {three_n} "
                        f"logged calls up to {LOG_FIRST}, called with {three_ref} in the "
                        f"reference; {POSITION_6} {six_text} with {six_n} logged calls up to "
                        f"{LOG_FIRST}, called with {six_ref} in the reference -> {verdict(ok)}")

            def e2_line(app, three_one=60, three_calls=60, six_one=60, six_calls=60, zero=60,
                        ok=True, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) E2: {RUN_FRAME} {three_one} of "
                        f"{three_calls} calls with one result line; {POSITION_6} {six_one} of "
                        f"{six_calls} calls with one result line, {zero} with the result exactly "
                        f"0 -> {verdict(ok)}")

            def e3_line(app, three="zero", six="address-like", ok=True, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) E3: {RUN_FRAME} rdx kinds {three}, in "
                        f"the reference zero; {POSITION_6} rdx kinds {six}, in the reference "
                        f"address-like -> {verdict(ok)}")

            def e4_line(app, calls=60, placed=60, zero=60, non_zero=0, unreadable=0, others=0,
                        ok=True, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) E4: {calls} logged calls of "
                        f"{POSITION_6}, {placed} with one after-rdx line on the call's thread "
                        f"after the result, {zero} with 16 zero bytes, {non_zero} with non-zero "
                        f"bytes, {unreadable} not readable, {others} other lines of positions 3 "
                        f"and 6 -> {verdict(ok)}")

            def matched_line(app, ok, log=None):
                return f"{log or n[app]} ({GAMES[app]}): {'matched' if ok else 'did not match'}"

            def summary(m, d, u, r):
                return (f"SteamInput006 0 in answer mode: matched in {m} games, mismatch in {d}, "
                        f"not decided in {u}, not run in {r}")

            other_positions = len(STARTUP) + len(AFTER_CALLBACK) + 2  # with SteamInput006 3, 6
            rejected_line = "experiment 55: not decided (a log was rejected) -> MISMATCH"
            merge_line = ("InputInit answer mode may be merged (SteamInput006 0; follow-up pull "
                          "request with a review pass)")

            PLAN_COMMITTED = None
            expect("plan time not set", three_games, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"]
                + [f"{n[app]} ({GAMES[app]}): started 2030-01-01 10:{i + 3:02d}:00, before the "
                   "plan commit None -> MISMATCH" for i, app in enumerate(GAMES, 1)]
                + [rejected_line])

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all three fresh and matching", three_games, True, [
                a_line(BB, 1, 1, 1, 1, 1, 1, 0, 0, 0, True),
                f"{n[BB]} ({GAMES[BB]}) B1: {other_positions} other positions called in the "
                f"first {WINDOW_MS} ms, {other_positions} in the reference -> match",
                f"{n[BB]} ({GAMES[BB]}) B2: {other_positions} positions in both, 0 with a count "
                "outside the tolerance -> match",
                f"{n[BB]} ({GAMES[BB]}) B3: first-call order before the first callback compared "
                f"over {len(STARTUP)} positions -> match",
                e1_line(BB), e2_line(BB), e3_line(BB), e4_line(BB),
                f"{n[BB]} ({GAMES[BB]}) C: last three calls the same as the reference's, 3 of 3 "
                "with a result line, log ends with the last result -> match",
                f"{n[BB]} ({GAMES[BB]}) G: run.sh output does not say the game was already gone "
                "before the close request -> match",
                f"{n[BB]} ({GAMES[BB]}) D: first-screen-1 yes, first-screen-2 yes; first screen "
                "reached: yes -> match",
                f"{n[BB]} ({GAMES[BB]}) R: StateFlags 4, checked after the plan commit and not "
                "after the game's start",
                f"{n[BB]} ({GAMES[BB]}) S: positions after the window the same",
                matched_line(BB, True), matched_line(CH, True), matched_line(HC, True),
                summary(3, 0, 0, 0), merge_line, "experiment 55: match"])

            # Log checks.
            expect("duplicate log", three_games + [good[BB]], False, [
                f"{n[BB]}: a log was given twice -> MISMATCH", rejected_line])
            ref_bb = str(folder / REFERENCES[BB][0])
            expect("a reference log given", three_games[1:] + [ref_bb], False, [
                f"{REFERENCES[BB][0]}: a reference log was given -> MISMATCH", rejected_line])
            other = record(588430, game_log())
            expect("wrong game", three_games + [other], False, [
                f"{Path(other).name}: game 588430 not expected -> MISMATCH", rejected_line])
            second = record(CH, game_log())
            expect("two logs of one game", three_games + [second], False, [
                f"{Path(second).name} (Chronigma): more than one log of this game -> MISMATCH",
                rejected_line])
            early = record(HC, game_log(), at="2029-12-31 09:00:00")
            expect("too early", three_games[:2] + [early], False, [
                f"{Path(early).name} (HoloCure - Save the Fans!): started 2029-12-31 09:00:00, "
                "before the plan commit 2030-01-01 09:00:00 -> MISMATCH", rejected_line])
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(game_log()) + "\n", encoding="utf-8")
            expect("not in starts.log", three_games[:2] + [str(unlisted)], False, [
                "observe-9999.log: game None not expected -> MISMATCH", rejected_line])

            # Games not run.
            expect("one game not run", [good[BB], good[CH]], False, [
                "HoloCure - Save the Fans!: no log given, not run this round",
                summary(2, 0, 0, 1),
                "experiment 55: not decided (fewer than 3 games matched) -> MISMATCH"],
                absent=[merge_line])
            expect("no game run", [], False, [
                summary(0, 0, 0, 3),
                "experiment 55: not decided (fewer than 3 games matched) -> MISMATCH"])

            # Each prediction in one log; the other logs good.
            def variant(case, app, lines, final, exact, counts=None, absent=(),
                        screens=default_screens, gone=False, no_runlog=False):
                path = record(app, lines)
                paths = [path if a == app else good[a] for a in GAMES]
                runlogs = [runlog(p, gone=gone and p == path) for p in paths
                           if not (no_runlog and p == path)]
                log = Path(path).name
                m, d, u = counts or ((3, 0, 0) if final else (2, 1, 0))
                if u:
                    tail = ["experiment 55: not decided (fewer than 3 games matched) -> MISMATCH"]
                else:
                    tail = ["experiment 55: match"] if final else ["experiment 55: MISMATCH"]
                expect(case, paths, final and not u,
                       [line.replace("LOG", log) for line in exact] + [summary(m, d, u, 0)] + tail,
                       absent=[line.replace("LOG", log) for line in absent], screens=screens,
                       runlogs=runlogs)

            def off(app):
                return [f"mismatch in {GAMES[app]}: InputInit stays shadow-only (the run branch's "
                        "ANSWERS entry is dropped; the difference is recorded)"]

            def bad_init(case, init, a, ok=False, init_calls=1):
                variant(case, HC, game_log(init=init, init_calls=init_calls), ok,
                        [a_line(HC, *a, ok, log="LOG"), matched_line(HC, ok, log="LOG")]
                        + ([] if ok else off(HC)))

            bad_init("Init forwarded",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0x1", rdx="0x1"),
                     (1, 1, 0, 1, 0, 1, 0, 0, 0))
            bad_init("answered line on another thread",
                     lambda i: [f"101 ms ThreadId(1) {ANSWERED_LABEL} call {i} (rcx held the "
                                "stand-in, now the real object) rcx=0x1 rdx=0x1",
                                f"101 ms ThreadId(7) {ANSWERED_LABEL} call {i} {ANSWER_NOTE}",
                                f"101 ms ThreadId(1) {ANSWERED_LABEL} return {i} rax=0x1"],
                     (1, 1, 0, 1, 0, 1, 0, 0, 0))
            bad_init("answered line after the result",
                     lambda i: [f"101 ms ThreadId(1) {ANSWERED_LABEL} call {i} (rcx held the "
                                "stand-in, now the real object) rcx=0x1 rdx=0x1",
                                f"101 ms ThreadId(1) {ANSWERED_LABEL} return {i} rax=0x1",
                                f"101 ms ThreadId(1) {ANSWERED_LABEL} call {i} {ANSWER_NOTE}"],
                     (1, 1, 0, 1, 0, 1, 1, 0, 0))
            bad_init("result false",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0x7ff600", answered=True),
                     (1, 1, 1, 1, 1, 0, 0, 0, 0))
            bad_init("upper bits of rax left over",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0xabcdef01", answered=True),
                     (1, 1, 1, 1, 1, 1, 0, 0, 0), ok=True)
            bad_init("a shadow line as well",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0x1", answered=True,
                                      notes=("shadow match: client 1, Reborn 1",)),
                     (1, 1, 1, 1, 1, 1, 0, 1, 0))
            bad_init("an answered line without a call",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0x1", answered=True)
                     + [f"101 ms ThreadId(1) {ANSWERED_LABEL} call 77 {ANSWER_NOTE}"],
                     (1, 1, 1, 1, 1, 1, 1, 0, 0))
            bad_init("a call without a result",
                     lambda i: method(101, ANSWERED_LABEL, i, rax=None, answered=True),
                     (1, 1, 1, 0, 0, 0, 0, 0, 0))
            bad_init("an other note of the position",
                     lambda i: method(101, ANSWERED_LABEL, i, rax="0x1", answered=True,
                                      notes=("after rdx->[00000000]",)),
                     (1, 1, 1, 1, 1, 1, 0, 0, 1))
            bad_init("Init called twice", None, (2, 1, 2, 2, 2, 2, 0, 0, 0), init_calls=2)
            variant("no call of Init", HC, game_log(init_calls=0), False,
                    [a_line(HC, 0, 1, 0, 0, 0, 0, 0, 0, 0, False, log="LOG")] + off(HC))
            variant("no answer mode (shadow lines only)", HC, game_log(answer=False, reads=True),
                    True,
                    [a_line(HC, 1, 1, 0, 1, 0, 1, 0, 1, 0, False, log="LOG"),
                     "LOG (HoloCure - Save the Fans!): SteamInput006 0 was not answered (shadow "
                     "lines only): the run had no answer mode (setup error) -> not decided"],
                    counts=(2, 0, 1), absent=[matched_line(HC, False, log="LOG")])

            # B1, B2, B3.
            variant("an extra position in the window", CH,
                    game_log(extra_window=[(500, "SteamApps008#4", 1)]), False,
                    [f"LOG (Chronigma) B1: {other_positions + 1} other positions called in the "
                     f"first {WINDOW_MS} ms, {other_positions} in the reference; only in the "
                     "answer-mode run: SteamApps008#4 -> MISMATCH"] + off(CH))
            variant("a position missing from the window", CH,
                    game_log(after_callback=["SteamFriends017#3"]), False,
                    [f"LOG (Chronigma) B1: {other_positions - 1} other positions called in the "
                     f"first {WINDOW_MS} ms, {other_positions} in the reference; only in the "
                     "reference: STEAMUSERSTATS_INTERFACE_VERSION012#0 -> MISMATCH"])
            variant("a new position after the window only", CH,
                    game_log(late=("STEAMUSERSTATS_INTERFACE_VERSION012#6", "SteamApps008#4")),
                    True, ["LOG (Chronigma) S: positions after the window only in the answer-mode "
                           "run: SteamApps008#4", "LOG (Chronigma): matched"])
            variant("count within the tolerance", CH,
                    game_log(extra_window=[(600, "SteamFriends017#3", 2),
                                           (601, "SteamFriends017#3", 3)]), True,
                    [f"LOG (Chronigma) B2: {other_positions} positions in both, 0 with a count "
                     "outside the tolerance -> match"])
            variant("count outside the tolerance", CH,
                    game_log(extra_window=[(600 + i, "SteamFriends017#3", i) for i in (2, 3, 4)]),
                    False,
                    [f"LOG (Chronigma) B2: {other_positions} positions in both, 1 with a count "
                     "outside the tolerance; outside: SteamFriends017#3 -> MISMATCH"])
            variant("per-frame counts beyond 50 ignored", CH, game_log(frames=75), True,
                    [f"LOG (Chronigma) B2: {other_positions} positions in both, 0 with a count "
                     "outside the tolerance -> match",
                     e1_line(CH, log="LOG"),
                     e2_line(CH, 75, 75, 75, 75, 75, log="LOG"),
                     e4_line(CH, 75, 75, 75, log="LOG")])
            swapped = STARTUP[:2] + [STARTUP[3], STARTUP[2]] + STARTUP[4:]
            variant("order swapped before the first callback", BB, game_log(startup=swapped),
                    False,
                    [f"LOG (Baldi's Basics Classic Remastered) B3: first-call order before the "
                     f"first callback compared over {len(STARTUP)} positions, first difference "
                     "at entry 3 -> MISMATCH"])
            variant("order swapped after the first callback", BB,
                    game_log(after_callback=list(reversed(AFTER_CALLBACK))), True,
                    [f"LOG (Baldi's Basics Classic Remastered) B3: first-call order before the "
                     f"first callback compared over {len(STARTUP)} positions -> match"])

            # E1: positions 3 and 6 called, counts.
            variant("position 6 never called", BB, game_log(six=lambda i: []), False,
                    [e1_line(BB, six_n=0, six_called=False, ok=False, log="LOG"),
                     e2_line(BB, six_one=0, six_calls=0, zero=0, log="LOG"),
                     e3_line(BB, six="none", ok=False, log="LOG"),
                     e4_line(BB, 0, 0, 0, log="LOG"),
                     f"LOG (Baldi's Basics Classic Remastered) B1: {other_positions - 1} other "
                     f"positions called in the first {WINDOW_MS} ms, {other_positions} in the "
                     f"reference; only in the reference: {POSITION_6} -> MISMATCH"] + off(BB))
            variant("position 6 called less often", BB,
                    game_log(six=lambda i: [] if 40 < i <= 50 else None), False,
                    [e1_line(BB, six_n=40, ok=False, log="LOG"),
                     e2_line(BB, six_one=50, six_calls=50, zero=50, log="LOG"),
                     e4_line(BB, 50, 50, 50, log="LOG"),
                     f"LOG (Baldi's Basics Classic Remastered) B2: {other_positions} positions in "
                     f"both, 1 with a count outside the tolerance; outside: {POSITION_6} "
                     "-> MISMATCH"])
            variant("position 6 within the tolerance", BB,
                    game_log(six=lambda i: [] if 45 < i <= 50 else None), True,
                    [e1_line(BB, six_n=45, log="LOG"),
                     "LOG (Baldi's Basics Classic Remastered): matched"])
            variant("position 3 only with call numbers above 50", BB,
                    game_log(three=lambda i: [] if i <= 50 else None), False,
                    [e1_line(BB, three_n=0, ok=False, log="LOG"),
                     e2_line(BB, three_one=10, three_calls=10, log="LOG"),
                     f"LOG (Baldi's Basics Classic Remastered) B2: {other_positions} positions in "
                     f"both, 1 with a count outside the tolerance; outside: {RUN_FRAME} "
                     "-> MISMATCH"])

            # E2: results.
            variant("a result of 6 not 0", HC,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x1")
                             if i == 7 else None), False,
                    [e2_line(HC, zero=59, ok=False, log="LOG")] + off(HC))
            variant("a result of 6 with upper bits", HC,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x100000000")
                             if i == 7 else None), False,
                    [e2_line(HC, zero=59, ok=False, log="LOG")])
            variant("a call of 3 without a result", HC,
                    game_log(three=lambda i: method(1000 + 100 * i, RUN_FRAME, i, rax=None,
                                                    rdx="0x0") if i == 8 else None), False,
                    [e2_line(HC, three_one=59, ok=False, log="LOG")])
            variant("a result of 3 on another thread", HC,
                    game_log(three=lambda i: [
                        f"{1000 + 100 * i} ms ThreadId(1) {RUN_FRAME} call {i} (rcx held the "
                        "stand-in, now the real object) rcx=0x1 rdx=0x0",
                        f"{1000 + 100 * i} ms ThreadId(5) {RUN_FRAME} return {i} rax=0xc0"]
                        if i == 9 else None), False,
                    [e2_line(HC, three_one=59, ok=False, log="LOG")])

            # E3: argument kinds.
            variant("rdx of 6 zero once", CH,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rdx="0x0")
                             if i == 3 else None), False,
                    [e3_line(CH, six="address-like, zero", ok=False, log="LOG")] + off(CH))
            variant("rdx of 3 one once", CH,
                    game_log(three=lambda i: frame_three(1000 + 100 * i, i, rdx="0x1")
                             if i == 3 else None), False,
                    [e3_line(CH, three="one, zero", ok=False, log="LOG")])
            variant("rdx of 6 small once", CH,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rdx="0x5000")
                             if i == 3 else None), False,
                    [e3_line(CH, six="address-like, other", ok=False, log="LOG")])

            # E4: the 16 bytes at rdx.
            variant("non-zero bytes once", BB,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i,
                                                     data="[01000000 00000000 00000000 00000000]")
                             if i == 4 else None), False,
                    [e4_line(BB, zero=59, non_zero=1, ok=False, log="LOG")] + off(BB))
            variant("bytes not readable once", BB,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, data="not readable")
                             if i == 4 else None), False,
                    [e4_line(BB, zero=59, unreadable=1, ok=False, log="LOG")])
            variant("an after-rdx line missing once", BB,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, reads=False)
                             if i == 4 else None), False,
                    [e4_line(BB, placed=59, zero=59, ok=False, log="LOG")])
            variant("an after-rdx line on another thread", BB,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, reads=False)
                             + [f"{1000 + 100 * i} ms ThreadId(4) {POSITION_6} return {i} after "
                                f"rdx->{ZERO_BYTES}"] if i == 4 else None), False,
                    [e4_line(BB, placed=59, ok=False, log="LOG")])
            variant("an after-rdx line before the result", BB,
                    game_log(six=lambda i: [
                        f"{1000 + 100 * i} ms ThreadId(1) {POSITION_6} call {i} (rcx held the "
                        f"stand-in, now the real object) rcx=0x1 rdx={ADDRESS}",
                        f"{1000 + 100 * i} ms ThreadId(1) {POSITION_6} return {i} after "
                        f"rdx->{ZERO_BYTES}",
                        f"{1000 + 100 * i} ms ThreadId(1) {POSITION_6} return {i} rax=0x0"]
                        if i == 4 else None), False,
                    [e4_line(BB, placed=59, ok=False, log="LOG")])
            variant("two after-rdx lines", BB,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i)
                             + [f"{1000 + 100 * i} ms ThreadId(1) {POSITION_6} return {i} after "
                                f"rdx->{ZERO_BYTES}"] if i == 4 else None), False,
                    [e4_line(BB, placed=59, zero=61, ok=False, log="LOG")])
            variant("another note of position 3", BB,
                    game_log(three=lambda i: method(1000 + 100 * i, RUN_FRAME, i, rax="0xc0",
                                                    rdx="0x0", notes=("shadow match",))
                             if i == 4 else None), False,
                    [e4_line(BB, others=1, ok=False, log="LOG")])
            variant("no READS entry (no after-rdx line)", BB, game_log(reads=False), True,
                    [e4_line(BB, placed=0, zero=0, ok=False, log="LOG"),
                     f"LOG (Baldi's Basics Classic Remastered): no after-rdx line of {POSITION_6}: "
                     "the proxy had no READS entry for it (setup error) -> not decided"],
                    counts=(2, 0, 1),
                    absent=[matched_line(BB, False, log="LOG")])

            # C.
            variant("no close calls", CH, game_log(close=[]), False,
                    ["LOG (Chronigma) C: last three calls not the same as the reference's, 3 of 3 "
                     "with a result line, log ends with the last result -> MISMATCH"])
            variant("last close call without a result", CH, game_log(close_result=False), False,
                    ["LOG (Chronigma) C: last three calls the same as the reference's, 2 of 3 with "
                     "a result line, log does not end with the last result -> MISMATCH"])
            variant("close calls in another order", CH,
                    game_log(close=[CLOSE[1], CLOSE[0], CLOSE[2]]), False,
                    ["LOG (Chronigma) C: last three calls not the same as the reference's, 3 of 3 "
                     "with a result line, log ends with the last result -> MISMATCH"])
            variant("a call after the close", CH,
                    game_log(tail=method(41_000, "SteamUtils010#9", 9)), False,
                    ["LOG (Chronigma) C: last three calls not the same as the reference's, 3 of 3 "
                     "with a result line, log ends with the last result -> MISMATCH"])

            # D and R: the screens file.
            hc = "LOG (HoloCure - Save the Fans!)"
            def d_line(first, second, reached=None):
                """The D line of the HoloCure log (LOG); `reached` None: a
                line is missing."""
                seen = f"first-screen-1 {first}, first-screen-2 {second}"
                if reached is None:
                    return (f"{hc} D: {seen} in the screens file (both lines are needed) -> not "
                            "decided")
                return (f"{hc} D: {seen}; first screen reached: {'yes' if reached else 'no'} "
                        f"-> {verdict(reached)}")

            for first, second in [("yes", "no"), ("no", "yes")]:
                variant(f"one screenshot of two showing the first screen ({first}, {second})",
                        HC, game_log(), True,
                        [d_line(first, second, True), f"{hc}: matched"],
                        screens=screens_file(screen={HC: (first, second)}))
            variant("first screen not reached in either screenshot", HC, game_log(), False,
                    [d_line("no", "no", False), f"{hc}: did not match"]
                    + off(HC), screens=screens_file(screen={HC: ("no", "no")}))
            for kept, said in [(1, "yes"), (1, "no"), (2, "yes"), (2, "no")]:
                shown = (said, "missing") if kept == 1 else ("missing", said)
                variant(f"only {SHOTS[kept - 1]} ({said})", HC, game_log(), True,
                        [d_line(*shown), f"{hc}: not decided (first screen)"], counts=(2, 0, 1),
                        absent=[f"{hc}: matched", f"{hc}: did not match"],
                        screens=screens_file(screen={HC: (said, said)},
                                             drop=[(HC, SHOTS[2 - kept])]))
            variant("no first-screen line", HC, game_log(), True,
                    [d_line("missing", "missing"), f"{hc}: not decided (first screen)"],
                    counts=(2, 0, 1), absent=[f"{hc}: matched", f"{hc}: did not match"],
                    screens=screens_file(drop=[(HC, SHOTS[0]), (HC, SHOTS[1])]))
            variant("one first-screen line and a mismatch", HC,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x1")
                             if i == 7 else None), False,
                    [e2_line(HC, zero=59, ok=False, log="LOG"),
                     d_line("yes", "missing"), f"{hc}: did not match"] + off(HC),
                    screens=screens_file(drop=[(HC, SHOTS[1])]))
            variant("both screenshots yes and a mismatch", HC,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x1")
                             if i == 7 else None), False,
                    [e2_line(HC, zero=59, ok=False, log="LOG"),
                     d_line("yes", "yes", True), f"{hc}: did not match"] + off(HC))
            variant("pre-run check not done", HC, game_log(), True,
                    [f"{hc} R: no stateflags-before line in the screens file (pre-run check not "
                     "done) -> not decided", f"{hc}: not decided (pre-run check)"],
                    counts=(2, 0, 1), absent=[f"{hc}: matched"],
                    screens=screens_file(drop=[(HC, "stateflags-before")]))
            variant("StateFlags not 4", HC, game_log(), True,
                    [f"{hc} R: StateFlags not 4 before the run -> not decided",
                     f"{hc}: not decided (pre-run check)"], counts=(2, 0, 1),
                    screens=screens_file(state={HC: "6"}))
            variant("no manifest at the pre-run check", HC, game_log(), True,
                    [f"{hc} R: StateFlags not 4 before the run -> not decided"],
                    counts=(2, 0, 1), screens=screens_file(state={HC: "none"}))
            variant("StateFlags not 4 and first screen not reached", HC, game_log(), True,
                    [d_line("no", "no", False),
                     f"{hc}: not decided (pre-run check)"], counts=(2, 0, 1),
                    absent=[f"{hc}: did not match"],
                    screens=screens_file(screen={HC: ("no", "no")}, state={HC: "1026"}))
            variant("pre-run check before the plan time", HC, game_log(), True,
                    [f"{hc} R: StateFlags 4, but checked before the plan commit -> not decided",
                     f"{hc}: not decided (pre-run check)"], counts=(2, 0, 1),
                    absent=[f"{hc}: matched"],
                    screens=screens_file(checked={HC: "2030-01-01 08:59:59"}))
            variant("pre-run check after the game's start (late)", HC, game_log(), True,
                    [f"{hc} R: StateFlags 4, but checked after the game's start in starts.log (a "
                     "late pre-run check) -> not decided", f"{hc}: not decided (pre-run check)"],
                    counts=(2, 0, 1), absent=[f"{hc}: matched"],
                    screens=screens_file(checked={HC: "2030-01-01 23:59:59"}))
            variant("pre-run check exactly at the plan time", HC, game_log(), True,
                    [f"{hc} R: StateFlags 4, checked after the plan commit and not after the "
                     "game's start", f"{hc}: matched"],
                    screens=screens_file(checked={HC: "2030-01-01 09:00:00"}))
            def next_start(second):
                """The start record() gives the next log (whole seconds,
                as run.sh writes them), with `second` as its seconds."""
                k = counter[0] + 1
                return f"2030-01-01 {10 + k // 60:02d}:{k % 60:02d}:{second:02d}"

            variant("pre-run check in the second of the game's start", HC, game_log(), True,
                    [f"{hc} R: StateFlags 4, checked after the plan commit and not after the "
                     "game's start", f"{hc}: matched"],
                    screens=screens_file(checked={HC: next_start(0)}))
            variant("pre-run check one second after the game's start", HC, game_log(), True,
                    [f"{hc} R: StateFlags 4, but checked after the game's start in starts.log (a "
                     "late pre-run check) -> not decided"], counts=(2, 0, 1),
                    screens=screens_file(checked={HC: next_start(1)}))

            # G: the run.sh output.
            variant("game already gone before the close request", HC, game_log(), False,
                    [f"{hc} G: run.sh output says the game was already gone before the close "
                     "request -> MISMATCH", f"{hc}: did not match"] + off(HC), gone=True)
            variant("game gone and StateFlags not 4", HC, game_log(), True,
                    [f"{hc} G: run.sh output says the game was already gone before the close "
                     "request -> MISMATCH", f"{hc}: not decided (pre-run check)"],
                    counts=(2, 0, 1), gone=True, screens=screens_file(state={HC: "6"}))
            variant("no run.sh output for a log", HC, game_log(), True,
                    [f"{hc} G: no run.sh output given for this log (--runlog) -> not decided",
                     f"{hc}: not decided (run.sh output)"], counts=(2, 0, 1),
                    absent=[f"{hc}: matched", f"{hc}: did not match"], no_runlog=True)
            variant("no run.sh output and a mismatch", HC,
                    game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x1")
                             if i == 7 else None), False,
                    [e2_line(HC, zero=59, ok=False, log="LOG"),
                     f"{hc} G: no run.sh output given for this log (--runlog) -> not decided",
                     f"{hc}: did not match"] + off(HC), no_runlog=True)
            for case, runlogs, why in [
                ("run.sh output missing", [str(folder / "no-such-run.txt")],
                 "run.sh output 1 missing"),
                ("--runlog without a file", [""], "run.sh output 1 missing"),
                ("run.sh output given twice", [runlog(good[BB]), runlog(good[BB])],
                 "run.sh output 2 was given twice"),
                ("run.sh output naming no log", [runlog(good[BB], names=[])],
                 "run.sh output 1 names no log or more than one"),
                ("run.sh output naming two logs",
                 [runlog(good[BB], names=[n[BB], n[CH]])],
                 "run.sh output 1 names no log or more than one"),
                ("two run.sh outputs naming one log",
                 [runlog(good[BB]), runlog(good[BB], gone=True)],
                 "run.sh output 2 names a log another run.sh output names"),
            ]:
                expect(case, three_games, False, [f"{why} -> MISMATCH", rejected_line],
                       runlogs=runlogs)
            stray = record(CH, game_log())
            expect("run.sh output of a log not given", three_games,
                   False, [f"a run.sh output names {Path(stray).name}, a log not given -> MISMATCH",
                           rejected_line], runlogs=normal_runlogs(three_games) + [runlog(stray)])
            for case, screens, why in [
                ("no screens file given", None, "no screens file given (--screens)"),
                ("screens file missing", str(folder / "no-such-screens.txt"),
                 "screens file missing"),
                ("screens line of another form",
                 screens_file(extra=[f"{CH} first-screen-1 maybe"]),
                 "screens file line 10 is not of the planned form"),
                ("experiment 54's single first-screen line",
                 screens_file(drop=[(CH, SHOTS[0]), (CH, SHOTS[1])],
                              extra=[f"{CH} first-screen yes"]),
                 "screens file line 8 is not of the planned form"),
                ("a third screenshot",
                 screens_file(extra=[f"{CH} first-screen-3 yes"]),
                 "screens file line 10 is not of the planned form"),
                ("a power line (experiment 53's form)",
                 screens_file(extra=[f"{CH} power-after Online"]),
                 "screens file line 10 is not of the planned form"),
                ("screens line of a game not in the plan",
                 screens_file(extra=["588430 first-screen-1 yes"]),
                 "screens file line 10 names a game not in the plan"),
                ("screens line repeated",
                 screens_file(extra=[f"{BB} stateflags-before 4 {CHECKED}"]),
                 "screens file line 10 repeats a line of that game"),
                ("a screenshot line repeated",
                 screens_file(extra=[f"{HC} first-screen-2 no"]),
                 "screens file line 10 repeats a line of that game"),
                ("a stateflags line without its time (the earlier form)",
                 screens_file(drop=[(BB, "stateflags-before")],
                              extra=[f"{BB} stateflags-before 4"]),
                 "screens file line 9 is not of the planned form"),
                ("a stateflags line with an impossible time",
                 screens_file(drop=[(BB, "stateflags-before")],
                              extra=[f"{BB} stateflags-before 4 2030-13-01 09:30:00"]),
                 "screens file line 9 is not of the planned form"),
            ]:
                expect(case, three_games, False, [f"{why} -> MISMATCH", rejected_line],
                       screens=screens)

            # References.
            name, pinned = REFERENCES[CH]
            ref_text = (folder / name).read_text(encoding="utf-8")
            (folder / name).unlink()
            expect("reference missing", three_games, False, [
                f"{n[CH]} (Chronigma): reference log missing -> not decided",
                summary(2, 0, 1, 0),
                "experiment 55: not decided (fewer than 3 games matched) -> MISMATCH"],
                absent=["experiment 55: match", merge_line])
            (folder / name).write_text(ref_text, encoding="utf-8")
            starts.append(f"2030-01-02 08:00:00 start {CH}")
            starts.append(f"2030-01-02 08:00:30 log {CH} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
            expect("reference overwritten by a later run", three_games, False, [
                f"{n[CH]} (Chronigma): reference log overwritten or not tied to the game in "
                "starts.log -> not decided", summary(2, 0, 1, 0),
                "experiment 55: not decided (fewer than 3 games matched) -> MISMATCH"],
                absent=["experiment 55: match", merge_line])
            starts.append(f"{pinned.strftime('%Y-%m-%d %H:%M:%S')} start {CH}")
            starts.append(f"{pinned.strftime('%Y-%m-%d %H:%M')}:30 log {CH} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")

            # A mismatch with a game not run is still a mismatch.
            bad = record(HC, game_log(six=lambda i: frame_six(1000 + 100 * i, i, rax="0x1")))
            expect("a mismatch with one game not run", [good[BB], bad], False, [
                e2_line(HC, zero=0, ok=False, log=Path(bad).name),
                summary(1, 1, 0, 1)] + off(HC) + ["experiment 55: MISMATCH"],
                absent=[merge_line])
            expect("all good again after the reference is restored", three_games, True, [
                summary(3, 0, 0, 0), "experiment 55: match"])

            # The pre-run step (made-up manifests).
            MANIFEST_DIR = Path(tmp) / "steamapps"
            MANIFEST_DIR.mkdir()
            manifest = '"AppState"\n{\n\t"appid"\t\t"{app}"\n\t"StateFlags"\t\t"{state}"\n' \
                '\t"name"\t\t"made-up"\n}\n'
            (MANIFEST_DIR / f"appmanifest_{BB}.acf").write_text(
                manifest.replace("{app}", str(BB)).replace("{state}", "4"), encoding="utf-8")
            (MANIFEST_DIR / f"appmanifest_{CH}.acf").write_text(
                manifest.replace("{app}", str(CH)).replace("{state}", "6"), encoding="utf-8")
            pre = folder.parent / "pre-screens.txt"
            # Made-up outputs of `reborn-observe status` (main.rs, Command::Status).
            not_armed = "SteamClientDll64: C:\\made-up\\steamclient64.dll\nNot armed.\n"
            armed = ("SteamClientDll64: C:\\made-up\\proxy.dll\nArmed; value before the session: "
                     "C:\\made-up\\steamclient64.dll\nThe value points to the proxy.\n")
            ticks = iter(range(10, 60))

            def clock():
                return datetime(2030, 1, 1, 9, next(ticks), 0)

            def expect_pre(case, args, final, want_line, want_file, status=lambda: not_armed):
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    got = pre_run(*args, status=status, now=clock)
                lines = buffer.getvalue().splitlines()
                content = pre.read_text(encoding="utf-8") if pre.exists() else ""
                ok = (got == final and lines == [want_line] and content == want_file
                      and not any("made-up" in x for x in lines))
                judge(f"pre-run: {case}", ok, lines + [f"file: {content!r}"])

            skip = ("-> do not run: skip this game this round, start no update, download, "
                    "installation or verification, and add a request to let the official client "
                    "update it under \"Waiting for the maintainer\" in digest.md")
            refused = ("reborn-observe status does not say not armed (or could not be run), "
                       "nothing written -> do not run (build reborn-observe in this checkout, or "
                       "find out why a session is armed, then check again)")
            expect_pre("armed", (str(BB), str(pre)), False,
                       f"pre-run {BB} ({GAMES[BB]}): {refused}", "", status=lambda: armed)
            expect_pre("status could not be run", (str(BB), str(pre)), False,
                       f"pre-run {BB} ({GAMES[BB]}): {refused}", "", status=lambda: None)
            expect_pre("not armed but pointing to the proxy", (str(BB), str(pre)), False,
                       f"pre-run {BB} ({GAMES[BB]}): {refused}", "",
                       status=lambda: "Not armed.\nThe value points to the proxy.\n")
            expect_pre("status without a not-armed line", (str(BB), str(pre)), False,
                       f"pre-run {BB} ({GAMES[BB]}): {refused}", "",
                       status=lambda: "SteamClientDll64: (not set)\n")
            expect_pre("StateFlags 4", (str(BB), str(pre)), True,
                       f"pre-run {BB} ({GAMES[BB]}): StateFlags 4 -> run",
                       f"{BB} stateflags-before 4 2030-01-01 09:10:00\n")
            expect_pre("StateFlags 6", (str(CH), str(pre)), False,
                       f"pre-run {CH} ({GAMES[CH]}): StateFlags 6 {skip}",
                       f"{BB} stateflags-before 4 2030-01-01 09:10:00\n"
                       f"{CH} stateflags-before 6 2030-01-01 09:11:00\n")
            full = (f"{BB} stateflags-before 4 2030-01-01 09:10:00\n"
                    f"{CH} stateflags-before 6 2030-01-01 09:11:00\n"
                    f"{HC} stateflags-before none 2030-01-01 09:12:00\n")
            expect_pre("no manifest", (str(HC), str(pre)), False,
                       f"pre-run {HC} ({GAMES[HC]}): StateFlags none {skip}", full)
            expect_pre("checked twice", (str(BB), str(pre)), False,
                       f"pre-run {BB} ({GAMES[BB]}): already checked this round, nothing written "
                       "-> do not run (a game is not started twice in a round)", full)
            expect_pre("a game not in the plan", ("588430", str(pre)), False,
                       "pre-run: 588430 is not a game of this plan -> do not run", full)
            expect_pre("no app ID", (None, str(pre)), False,
                       "pre-run: None is not a game of this plan -> do not run", full)
            expect_pre("no screens file", (str(BB), None), False,
                       f"pre-run {BB} ({GAMES[BB]}): no screens file given (--screens) -> do not "
                       "run", full)
            # The pre-run lines and first-screen lines together are a valid
            # screens file: only the game at 4 can be decided.
            with open(pre, "a", encoding="utf-8") as f:
                f.write(f"{BB} first-screen-1 no\n{BB} first-screen-2 yes\n")
            read, why = read_screens(str(pre))
            judge("pre-run lines read back", read == (
                {BB: {"first-screen-1": "no", "first-screen-2": "yes"}},
                {BB: ("4", datetime(2030, 1, 1, 9, 10)),
                 CH: ("6", datetime(2030, 1, 1, 9, 11)),
                 HC: ("none", datetime(2030, 1, 1, 9, 12))})
                  and why is None, [repr(read), repr(why)])
            judge("status texts", says_not_armed(not_armed) and not says_not_armed(armed)
                  and not says_not_armed(None) and not says_not_armed(""), [])
    finally:
        PLAN_COMMITTED, MANIFEST_DIR = saved_plan, saved_manifests
        if saved_env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = saved_env
    parsed = [parse(["--screens", "s.txt", "a.log", "b.log"]),
              parse(["a.log", "--screens", "s.txt"]), parse(["a.log"]),
              parse(["--screens", "s.txt", "--screens", "t.txt", "a.log"]),
              parse(["a.log", "--screens"]),
              parse(["--pre-run", "1712830", "--screens", "s.txt"]),
              parse(["--screens", "s.txt", "--pre-run", "1712830"]),
              parse(["--pre-run", "1712830", "--screens", "s.txt", "a.log"]),
              parse(["--pre-run"]),
              parse(["--screens", "s.txt", "--runlog", "r1.txt", "a.log", "--runlog", "r2.txt"]),
              parse(["a.log", "--runlog"])]
    want = [(["a.log", "b.log"], "s.txt", None, []), (["a.log"], "s.txt", None, []),
            (["a.log"], None, None, []), (["a.log"], None, None, []), (["a.log"], None, None, []),
            ([], "s.txt", "1712830", []), ([], "s.txt", "1712830", []),
            (["a.log"], "s.txt", "1712830", []), ([], None, "", []),
            (["a.log"], "s.txt", None, ["r1.txt", "r2.txt"]), (["a.log"], None, None, [""])]
    judge("command line", parsed == want, [repr(parsed)])
    print("self-check:", "all cases as expected" if not failed else f"FAILED: {failed}")
    return not failed


def parse(args):
    """(logs, screens file, pre-run app ID, run.sh outputs) from the
    command line; the screens file is the argument after --screens (None
    if --screens is not given once), the app ID the argument after
    --pre-run (None without --pre-run, "" when it has no argument), each
    run.sh output the argument after a --runlog ("" when it has none)."""
    logs, screens, given, app, runlogs = [], None, 0, None, []
    rest = iter(args)
    for arg in rest:
        if arg == "--screens":
            given += 1
            screens = next(rest, None)
        elif arg == "--pre-run":
            app = next(rest, "")
        elif arg == "--runlog":
            runlogs.append(next(rest, ""))
        else:
            logs.append(arg)
    return logs, screens if given == 1 else None, app, runlogs


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if not sys.argv[1:]:
        sys.exit(__doc__.split("\n\n")[0])
    logs, screens, app, runlogs = parse(sys.argv[1:])
    if app is not None:
        if logs or runlogs:
            sys.exit("--pre-run takes no logs and no run.sh output")
        sys.exit(0 if pre_run(app, screens) else 1)
    sys.exit(0 if main(logs, screens, runlogs) else 1)
