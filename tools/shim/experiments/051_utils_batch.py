"""Experiment 51 (docs/shim/meanings.md, "Experiment 51"): six positions
of SteamUtils010 that one game each calls (gaps.md: 4, 10, 17, 18, 23, 26).

Candidates from https://partner.steamgames.com/doc/api/ISteamUtils (read
2026-12-01; 38 functions; the page names SteamUtils009, so every entry is
for the recorded version text SteamUtils010 only). Recorded shapes and the
full lists are in meanings.md; in short:

  4  Fallout Shelter (588430): 3 calls per run (start, start, exit), rdx
     0x18, result 64-bit (upper 32 bits not zero) -> a text result
     (GetIPCountry, GetSteamUILanguage) or a void call's leftover.
  23 One's Own Exile (3086720): 1 call at start, rdx 1, result 64-bit ->
     the same two texts or a void call.
  10 The Thief, the Witch, the Toad, and the Mushroom. (2233770): 1 call
     at start, rdx 1, result below 4 GiB (the game's addresses are) -> a
     text or a void setter.
  17 Fallout Shelter: 1 call at about 7 s, result 1 in all 7 recorded runs.
  18 The Thief...: about 50 calls 30 ms apart, results 1 and 0x100 (low
     byte 1 or 0), true at the first call, false for about 1.2 s, then
     true now and then -> BOverlayNeedsPresent.
  26 The Thief...: 1 call at start right before 34, rdx a module address,
     result 0.

New proxy reads (ADR 0053, crates/shim-observe/src/proxy.rs READS):
ResultText for 4, 10 and 23; Executable("rdx") for 26. What they log for
a call <n> (after the "return <n> rax=..." line):

  "<ms> ms ThreadId(<t>) SteamUtils010#4 return <n> result->\"...\""   or  "... result: no text"
  "<ms> ms ThreadId(<t>) SteamUtils010#26 return <n> after rdx: not executable"
  "<ms> ms ThreadId(<t>) SteamUtils010#26 return <n> after rdx: executable (outside steamclient64)"

Kinds of text (the script prints only the kind, never the text):
  "two letters"  exactly two ASCII letters (an ISO 3166-1 alpha-2 code)
  "word"         three or more lower-case letters a-z (a language name,
                 the form GetCurrentGameLanguage returned in experiment 41)
  "other text"   any other text
  "none"         result: no text

Assumptions: A1 (experiments 34 and 41) a bool, 8-, 16- or 32-bit result
leaves the upper 32 bits of rax zero. A2 IsOverlayEnabled does not turn
false again while the overlay keeps running (the page: false only "while
it loads"). A3 no client setting (overlay, Big Picture, VR, language)
changes during a run, so the page's state queries other than
BOverlayNeedsPresent give one value per run.

Predictions, per log (two logs per game):
Fallout Shelter
  F4a  Position 4 is called at least twice; every call has a result line
       whose rax has non-zero upper 32 bits (A1: 64-bit) and exactly one
       read note.
  F4b  Every note is of kind "two letters" or "word", all of one kind, and
       all texts are the same.
  F17  Position 17 is called at least once; every result is exactly 1.
One's Own Exile
  O23a Position 23 is called at least once; every call has a result line
       with non-zero upper 32 bits and exactly one read note.
  O23b As F4b.
The Thief, the Witch, the Toad, and the Mushroom.
  T10a Position 10 is called at least once; every call has a result line
       and exactly one read note.
  T10b Every note is "result: no text".
  T18a Position 18 is called at least 10 times, every call has a result
       line, every result has the upper 32 bits zero and a low byte of 0
       or 1.
  T18b The low bytes in call order fall (1 then 0) at least once and rise
       (0 then 1) at least once.
  T26a Position 26 is called at least once; every call has a result line,
       every result is 0, and every call has exactly one Executable note.
  S18, S26 (survey, no verdict): true/false counts and the median interval
       of 18; the Executable notes of 26.
Across logs
  R4, R23 In both logs of the game, the texts of the position are the same
       (compared here, not printed).
  X    Of 4 and 23, one is "two letters" and the other "word".

Reading, fixed in the plan (see meanings.md for the eliminations):
- 4 and 23: F4a, F4b, O23a, O23b (both logs each), R4, R23 and X match ->
  "two letters" is GetIPCountry, "word" is GetSteamUILanguage, confirmed
  (experiment 51, under A1). Otherwise not decided.
- 10: T10a and T10b in both logs -> narrowed to the void setters
  (SetOverlayNotificationPosition, SetGameLauncherMode,
  SetVRHeadsetStreamingEnabled, SetOverlayNotificationInset) and
  StartVRDashboard. Otherwise not decided.
- 18: T18a and T18b in both logs -> BOverlayNeedsPresent, confirmed
  (experiment 51, under A1 to A3). Otherwise not decided.
- 17: F17 in both logs -> narrowed (no separating experiment for the rest):
  InitFilterText, IsOverlayEnabled, GetConnectedUniverse,
  GetSteamHardwareDefaultConfig or a void call with a leftover 1, and
  BOverlayNeedsPresent unless 18 is confirmed here (one function, one
  position). Otherwise not decided.
- 26: T26a in both logs -> narrowed to the functions that give 0, false or
  nothing; SetWarningMessageHook ruled out if every Executable note says
  "not executable", left in otherwise. Otherwise not decided.
- "experiment 51: match" needs every prediction in all six logs. A game
  without any log given is "not run": each of its positions reads "not
  run" (R and X lines too), and the overall line is "experiment 51 (not
  run: <games>): ..."; a game with one log is a mismatch. The plan's
  pre-run check runs only games whose appmanifest says StateFlags 4, and
  an update, download or dialog at a game's launch stops that game; no log
  of a skipped or stopped game is given here.

Log checks (LOOP.md step 4): each log a different file, recorded by run.sh
in starts.log (observelog.app_of) for one of the three games, at most two
per game, and started (observelog.start_of) not before PLAN_COMMITTED, the
committer time (local) of the commit with the final plan and this script,
set in a follow-up commit. While it is None every log is rejected, and a
rejected log means nothing is confirmed.

Never prints a text, an address or a register value; only counts, kinds,
yes/no and match/MISMATCH.

Usage: python tools/shim/experiments/051_utils_batch.py <log> ... (six logs)
       python tools/shim/experiments/051_utils_batch.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder, with LOCALAPPDATA pointed there, through every prediction and the
log checks of main; no real log and no real starts.log is read)
"""
import contextlib
import io
import os
import re
import statistics
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

UTILS = "SteamUtils010"
FS, OE, TW = 588430, 3086720, 2233770
GAMES = {
    FS: "Fallout Shelter",
    OE: "One's Own Exile",
    TW: "The Thief, the Witch, the Toad, and the Mushroom.",
}
LOGS_PER_GAME = 2
PLAN_COMMITTED = datetime(2026, 12, 1, 6, 27, 23)  # commit 88ef8ee on loop/plan-35-utils-batch (plan after review, local committer time)
MATCH, MISMATCH = "match", "MISMATCH"
TWO, WORD, OTHER, NONE = "two letters", "word", "other text", "none"
MIXED = "mixed or missing"  # no single kind in a log
FUNCTION_OF_KIND = {TWO: "GetIPCountry", WORD: "GetSteamUILanguage"}
VOID_SETTERS = ("SetOverlayNotificationPosition, SetGameLauncherMode, "
                "SetVRHeadsetStreamingEnabled, SetOverlayNotificationInset or StartVRDashboard")
TRUE_ONE = ("InitFilterText, IsOverlayEnabled, GetConnectedUniverse, "
            "GetSteamHardwareDefaultConfig or a void call with a leftover 1")
TEXT_NOTE = re.compile(r'^result->"(.*)"$')


def verdict(ok):
    return MATCH if ok else MISMATCH


def kind_of(note):
    """The kind of a ResultText note, without the text."""
    if note == "result: no text":
        return NONE
    m = TEXT_NOTE.match(note)
    if not m:
        return OTHER
    text = m.group(1)
    if re.fullmatch(r"[A-Za-z]{2}", text):
        return TWO
    if re.fullmatch(r"[a-z]{3,}", text):
        return WORD
    return OTHER


def text_of(note):
    m = TEXT_NOTE.match(note)
    return m.group(1) if m else None


def upper(rax):
    return None if rax is None else rax >> 32


def position(calls, n):
    return [c for c in calls if c.interface == UTILS and c.position == n]


def text_notes(call):
    return [e for e in call.extra if e.startswith("result->") or e.startswith("result:")]


def executable_notes(call):
    return [e for e in call.extra if e.startswith("after rdx: ")]


def text_position(calls, n, label, name, at_least):
    """Predictions a and b of a text position (4 or 23). Returns
    (ok_a, ok_b, kind or None, the texts in call order)."""
    sel = position(calls, n)
    returned = [c for c in sel if c.rax is not None]
    wide = sum(1 for c in returned if upper(c.rax))
    one_note = sum(1 for c in sel if len(text_notes(c)) == 1)
    ok_a = len(sel) >= at_least and len(returned) == len(sel) and wide == len(sel) \
        and one_note == len(sel)
    print(f"{label} {name}a: {len(sel)} calls of {n}, {len(returned)} returned, {wide} with a 64-bit "
          f"result, {one_note} with exactly one read note -> {verdict(ok_a)}")
    notes = [text_notes(c)[0] for c in sel if len(text_notes(c)) == 1]
    kinds = Counter(kind_of(note) for note in notes)
    texts = [text_of(note) for note in notes]
    same = len(set(texts)) == 1 and texts[0] is not None
    kind = next(iter(kinds)) if len(kinds) == 1 else MIXED
    ok_b = ok_a and kind in (TWO, WORD) and same
    print(f"{label} {name}b: kinds {dict(sorted(kinds.items()))}, all texts the same: "
          f"{'yes' if same else 'no'} -> {verdict(ok_b)}")
    return ok_a, ok_b, kind, texts


def check_fs(calls, label):
    ok_a, ok_b, kind, texts = text_position(calls, 4, label, "F4", 2)
    sel = position(calls, 17)
    returned = [c for c in sel if c.rax is not None]
    ones = sum(1 for c in returned if c.rax == 1)
    ok_17 = len(sel) >= 1 and len(returned) == len(sel) and ones == len(sel)
    print(f"{label} F17: {len(sel)} calls of 17, {len(returned)} returned, {ones} results exactly 1 "
          f"-> {verdict(ok_17)}")
    return {"4": ok_a and ok_b, "17": ok_17, "kind4": kind, "texts4": texts}


def check_oe(calls, label):
    ok_a, ok_b, kind, texts = text_position(calls, 23, label, "O23", 1)
    return {"23": ok_a and ok_b, "kind23": kind, "texts23": texts}


def check_tw(calls, label):
    sel = position(calls, 10)
    returned = [c for c in sel if c.rax is not None]
    one_note = sum(1 for c in sel if len(text_notes(c)) == 1)
    ok_10a = len(sel) >= 1 and len(returned) == len(sel) and one_note == len(sel)
    print(f"{label} T10a: {len(sel)} calls of 10, {len(returned)} returned, {one_note} with exactly "
          f"one read note -> {verdict(ok_10a)}")
    kinds = Counter(kind_of(text_notes(c)[0]) for c in sel if len(text_notes(c)) == 1)
    ok_10b = ok_10a and set(kinds) == {NONE}
    print(f"{label} T10b: kinds {dict(sorted(kinds.items()))} -> {verdict(ok_10b)}")

    sel = position(calls, 18)
    returned = [c for c in sel if c.rax is not None]
    boolean = [c for c in returned if upper(c.rax) == 0 and c.rax & 0xFF in (0, 1)]
    ok_18a = len(sel) >= 10 and len(returned) == len(sel) and len(boolean) == len(sel)
    print(f"{label} T18a: {len(sel)} calls of 18, {len(returned)} returned, {len(boolean)} with the "
          f"upper 32 bits zero and a low byte of 0 or 1 -> {verdict(ok_18a)}")
    lows = [c.rax & 0xFF for c in returned]
    falls = sum(1 for a, b in zip(lows, lows[1:]) if (a, b) == (1, 0))
    rises = sum(1 for a, b in zip(lows, lows[1:]) if (a, b) == (0, 1))
    ok_18b = ok_18a and falls >= 1 and rises >= 1
    print(f"{label} T18b: {falls} falls, {rises} rises -> {verdict(ok_18b)}")
    gaps = [b.ms - a.ms for a, b in zip(sel, sel[1:])]
    median = f"{statistics.median(gaps):g} ms" if gaps else "n/a"
    print(f"{label} S18: {lows.count(1)} true, {lows.count(0)} false, first "
          f"{'true' if lows[:1] == [1] else 'false' if lows[:1] == [0] else 'n/a'}, "
          f"median interval {median}")

    sel = position(calls, 26)
    returned = [c for c in sel if c.rax is not None]
    zero = sum(1 for c in returned if c.rax == 0)
    one_note = sum(1 for c in sel if len(executable_notes(c)) == 1)
    ok_26 = len(sel) >= 1 and len(returned) == len(sel) and zero == len(sel) and one_note == len(sel)
    print(f"{label} T26a: {len(sel)} calls of 26, {len(returned)} returned, {zero} results 0, "
          f"{one_note} with exactly one Executable note -> {verdict(ok_26)}")
    notes = Counter(executable_notes(c)[0][len("after rdx: "):] for c in sel
                    if len(executable_notes(c)) == 1)
    print(f"{label} S26: Executable notes {dict(sorted(notes.items()))}")
    executable = any(note.startswith("executable") for note in notes)
    return {"10": ok_10a and ok_10b, "18": ok_18a and ok_18b, "26": ok_26,
            "26 executable": executable}


CHECKS = {FS: check_fs, OE: check_oe, TW: check_tw}


def main(paths):
    """Checks the logs; prints the verdicts and the reading per position;
    returns True if experiment 51 matched in all three games."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    accepted, seen, unknown = {app: [] for app in GAMES}, set(), False
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES:
            print(f"{name}: game {app} not expected -> MISMATCH")
            rejected = unknown = True
            continue
        if len(accepted[app]) == LOGS_PER_GAME:
            print(f"{name} ({GAMES[app]}): more than {LOGS_PER_GAME} logs of this game -> MISMATCH")
            rejected = True
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            rejected = True
            continue
        accepted[app].append(path)

    not_run = [app for app in GAMES if not accepted[app]] if not rejected and not unknown else []
    for app in not_run:
        print(f"{GAMES[app]}: no log given, not run this round")
    results, complete = {}, {}
    for app in GAMES:
        results[app] = []
        for path in accepted[app]:
            label = f"{Path(path).name} ({GAMES[app]})"
            results[app].append(CHECKS[app](observelog.calls(path), label))
        complete[app] = not rejected and len(results[app]) == LOGS_PER_GAME
        if app not in not_run and len(results[app]) != LOGS_PER_GAME:
            print(f"{GAMES[app]}: {len(results[app])} of {LOGS_PER_GAME} logs accepted -> MISMATCH")

    def both(app, key):
        return complete[app] and all(r[key] for r in results[app])

    verdicts = []

    def across(name, app, key, texts):
        if app in not_run:
            print(f"{name}: not run ({GAMES[app]})")
            return False
        if not complete[app]:
            print(f"{name}: not decided ({GAMES[app]} without two accepted logs)")
            return False
        a, b = (r[texts] for r in results[app])
        ok = bool(a) and bool(b) and set(a) == set(b) and len(set(a)) == 1 and None not in a
        print(f"{name}: the texts of position {key} are the same in both logs: "
              f"{'yes' if ok else 'no'} -> {verdict(ok)}")
        verdicts.append(ok)
        return ok

    ok_r4 = across("R4", FS, "4", "texts4")
    ok_r23 = across("R23", OE, "23", "texts23")
    if complete[FS] and complete[OE]:
        kinds = {r["kind4"] for r in results[FS]} | {r["kind23"] for r in results[OE]}
        k4 = {r["kind4"] for r in results[FS]}
        k23 = {r["kind23"] for r in results[OE]}
        ok_x = len(k4) == 1 and len(k23) == 1 and k4 != k23 and kinds == {TWO, WORD}
        print(f"X: position 4 {sorted(k4)}, position 23 {sorted(k23)} -> {verdict(ok_x)}")
        verdicts.append(ok_x)
    elif FS in not_run or OE in not_run:
        ok_x = False
        print(f"X: not run ({', '.join(GAMES[a] for a in (FS, OE) if a in not_run)})")
    else:
        ok_x = False
        print("X: not decided (Fallout Shelter or One's Own Exile without two accepted logs)")

    for app in GAMES:
        for r in results[app]:
            verdicts.extend(v for k, v in r.items() if isinstance(v, bool) and k != "26 executable")

    # Readings. The positions of a game without any log given read "not run".
    def undecided(app):
        return "not run" if app in not_run else "not decided"

    texts_ok = both(FS, "4") and both(OE, "23") and ok_r4 and ok_r23 and ok_x
    if texts_ok:
        k4, k23 = results[FS][0]["kind4"], results[OE][0]["kind23"]
        print(f"{UTILS} position 4: {FUNCTION_OF_KIND[k4]} (experiment 51, under A1)")
        print(f"{UTILS} position 23: {FUNCTION_OF_KIND[k23]} (experiment 51, under A1)")
    else:
        print(f"{UTILS} position 4: {undecided(FS)}")
        print(f"{UTILS} position 23: {undecided(OE)}")
    if both(TW, "10"):
        print(f"{UTILS} position 10: narrowed: {VOID_SETTERS} (experiment 51)")
    else:
        print(f"{UTILS} position 10: {undecided(TW)}")
    overlay = both(TW, "18")
    if overlay:
        print(f"{UTILS} position 18: BOverlayNeedsPresent (experiment 51, under A1 to A3)")
    else:
        print(f"{UTILS} position 18: {undecided(TW)}")
    if both(FS, "17"):
        rest = TRUE_ONE if overlay else "BOverlayNeedsPresent, " + TRUE_ONE
        print(f"{UTILS} position 17: narrowed: {rest} (experiment 51, no separating experiment)")
    else:
        print(f"{UTILS} position 17: {undecided(FS)}")
    if both(TW, "26"):
        hook = any(r["26 executable"] for r in results[TW])
        print(f"{UTILS} position 26: narrowed: a function giving 0, false or nothing; "
              f"SetWarningMessageHook {'left in' if hook else 'ruled out'} (experiment 51)")
    else:
        print(f"{UTILS} position 26: {undecided(TW)}")

    all_run = not not_run
    ok = not rejected and all(complete[app] or app in not_run for app in GAMES) \
        and any(complete.values()) and all(verdicts)
    if all_run:
        print("experiment 51:", verdict(ok))
        return ok
    names = ", ".join(GAMES[app] for app in not_run)
    print(f"experiment 51 (not run: {names}):", verdict(ok))
    return False


# --- self-check -------------------------------------------------------------

def call_lines(n, number, rax, notes=(), ms=10, rdx="0x18"):
    """Lines of one made-up call of SteamUtils010 position n (made-up small
    values, not recordings)."""
    p = f"{ms} ms ThreadId(1) {UTILS}#{n}"
    out = [f"{p} call {number} rcx=0x1 rdx={rdx} r8=0x2 r9=0x2"]
    if rax is not None:
        out.append(f"{p} return {number} rax=0x{rax:x}")
    out.extend(f"{p} return {number} {note}" for note in notes)
    return out


def text(t):
    return f'result->"{t}"'


def fs_log(texts=("XY", "XY", "XY"), rax=0x1_0000_0302, ones=(1,), notes_per_call=1):
    out = []
    for i, t in enumerate(texts, 1):
        note = text(t) if t is not None else "result: no text"
        out += call_lines(4, i, rax, [note] * notes_per_call, ms=100 * i)
    for i, r in enumerate(ones, 1):
        out += call_lines(17, i, r, ms=7000 + i)
    return out


def oe_log(texts=("english",), rax=0x1_0000_0182):
    out = []
    for i, t in enumerate(texts, 1):
        note = text(t) if t is not None else "result: no text"
        out += call_lines(23, i, rax, [note], ms=60 + i)
    return out


GOOD18 = [1] + [0] * 10 + [1, 0, 1, 0]


def tw_log(notes10=("result: no text",), seq18=None, rax18_high=0x100, rax26=0,
           exec26=("after rdx: not executable",), returned10=True):
    seq18 = GOOD18 if seq18 is None else seq18
    out = []
    for i, note in enumerate(notes10, 1):
        out += call_lines(10, i, 0x3c00000 if returned10 else None, [note], ms=72)
    out += call_lines(26, 1, rax26, list(exec26), ms=72)
    for i, low in enumerate(seq18, 1):
        rax = low if low == 1 else (rax18_high if rax18_high is not None else 0)
        out += call_lines(18, i, rax, ms=1000 + 30 * i)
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
            counter = [0]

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

            def expect(case, paths, final, exact):
                """main's result must be `final`; every line of `exact` must
                be printed, and the MISMATCH lines printed must be exactly
                the MISMATCH lines of `exact`."""
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    got = main(paths)
                lines = buffer.getvalue().splitlines()
                missing = [want for want in exact if want not in lines]
                extra = sorted({x for x in lines if x.endswith(MISMATCH)}
                               - {x for x in exact if x.endswith(MISMATCH)})
                leaked = [x for x in lines if any(t in x for t in ("XY", "english", "0x"))]
                ok = got == final and not missing and not extra and not leaked
                print(f"self-check '{case}': experiment {verdict(got)}, expected {verdict(final)}"
                      f"{', lines exact' if ok else ''} -> {verdict(ok)}")
                if not ok:
                    failed.append(case)
                    for want in missing:
                        print(f"    missing: {want}")
                    for printed in extra:
                        print(f"    MISMATCH line not expected: {printed}")
                    for printed in leaked:
                        print(f"    text or value printed: {printed}")
                    for printed in lines:
                        print(f"    | {printed}")

            fs1, fs2 = record(FS, fs_log()), record(FS, fs_log())
            oe1, oe2 = record(OE, oe_log()), record(OE, oe_log())
            tw1, tw2 = record(TW, tw_log()), record(TW, tw_log())
            six = [fs1, fs2, oe1, oe2, tw1, tw2]
            u = UTILS
            confirmed_all = [
                f"{u} position 4: GetIPCountry (experiment 51, under A1)",
                f"{u} position 23: GetSteamUILanguage (experiment 51, under A1)",
                f"{u} position 10: narrowed: {VOID_SETTERS} (experiment 51)",
                f"{u} position 18: BOverlayNeedsPresent (experiment 51, under A1 to A3)",
                f"{u} position 17: narrowed: {TRUE_ONE} (experiment 51, no separating experiment)",
                f"{u} position 26: narrowed: a function giving 0, false or nothing; "
                "SetWarningMessageHook ruled out (experiment 51)"]
            undecided = [f"{u} position {p}: not decided" for p in (4, 23, 10, 18, 17, 26)]

            PLAN_COMMITTED = None
            expect("plan time not set", six, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH",
                f"{Path(fs1).name} (Fallout Shelter): started 2030-01-01 10:01:00, before the plan "
                "commit None -> MISMATCH",
                "Fallout Shelter: 0 of 2 logs accepted -> MISMATCH",
                "One's Own Exile: 0 of 2 logs accepted -> MISMATCH",
                "The Thief, the Witch, the Toad, and the Mushroom.: 0 of 2 logs accepted -> MISMATCH",
                "experiment 51: MISMATCH"] + undecided
                + [f"{Path(p).name} ({GAMES[a]}): started 2030-01-01 10:0{i}:00, before the plan "
                   "commit None -> MISMATCH"
                   for i, (p, a) in enumerate(zip(six, [FS, FS, OE, OE, TW, TW]), 1)])

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all six fresh and matching", six, True, [
                f"{Path(fs1).name} (Fallout Shelter) F4a: 3 calls of 4, 3 returned, 3 with a 64-bit "
                "result, 3 with exactly one read note -> match",
                f"{Path(fs1).name} (Fallout Shelter) F4b: kinds {{'two letters': 3}}, all texts the "
                "same: yes -> match",
                f"{Path(fs2).name} (Fallout Shelter) F17: 1 calls of 17, 1 returned, 1 results exactly "
                "1 -> match",
                f"{Path(oe1).name} (One's Own Exile) O23b: kinds {{'word': 1}}, all texts the same: "
                "yes -> match",
                f"{Path(tw1).name} (The Thief, the Witch, the Toad, and the Mushroom.) T10b: kinds "
                "{'none': 1} -> match",
                f"{Path(tw1).name} (The Thief, the Witch, the Toad, and the Mushroom.) T18b: 3 falls, "
                "2 rises -> match",
                f"{Path(tw2).name} (The Thief, the Witch, the Toad, and the Mushroom.) S18: 3 true, "
                "12 false, first true, median interval 30 ms",
                f"{Path(tw2).name} (The Thief, the Witch, the Toad, and the Mushroom.) S26: "
                "Executable notes {'not executable': 1}",
                "R4: the texts of position 4 are the same in both logs: yes -> match",
                "R23: the texts of position 23 are the same in both logs: yes -> match",
                "X: position 4 ['two letters'], position 23 ['word'] -> match",
                "experiment 51: match"] + confirmed_all)

            # Swapped kinds: 4 a word, 23 two letters.
            fs_w = [record(FS, fs_log(texts=("german",) * 3)) for _ in range(2)]
            oe_t = [record(OE, oe_log(texts=("ab",))) for _ in range(2)]
            expect("swapped kinds", fs_w + oe_t + [tw1, tw2], True, [
                "X: position 4 ['word'], position 23 ['two letters'] -> match",
                f"{u} position 4: GetSteamUILanguage (experiment 51, under A1)",
                f"{u} position 23: GetIPCountry (experiment 51, under A1)", "experiment 51: match"])

            expect("duplicate log", six + [fs1], False, [
                "a log was given twice -> MISMATCH", "experiment 51: MISMATCH"] + undecided)
            other = record(332950, fs_log())
            expect("wrong game", six + [other], False, [
                f"{Path(other).name}: game 332950 not expected -> MISMATCH",
                "experiment 51: MISMATCH"] + undecided)
            fs3 = record(FS, fs_log())
            expect("three logs of one game", six + [fs3], False, [
                f"{Path(fs3).name} (Fallout Shelter): more than 2 logs of this game -> MISMATCH",
                "experiment 51: MISMATCH"] + undecided)
            early = record(TW, tw_log(), at="2029-12-31 09:00:00")
            expect("too early", [fs1, fs2, oe1, oe2, tw1, early], False, [
                f"{Path(early).name} (The Thief, the Witch, the Toad, and the Mushroom.): started "
                "2029-12-31 09:00:00, before the plan commit 2030-01-01 09:00:00 -> MISMATCH",
                "The Thief, the Witch, the Toad, and the Mushroom.: 1 of 2 logs accepted -> MISMATCH",
                "experiment 51: MISMATCH"] + undecided)
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(tw_log()) + "\n", encoding="utf-8")
            expect("not in starts.log", [fs1, fs2, oe1, oe2, tw1, str(unlisted)], False, [
                "observe-9999.log: game None not expected -> MISMATCH",
                "The Thief, the Witch, the Toad, and the Mushroom.: 1 of 2 logs accepted -> MISMATCH",
                "experiment 51: MISMATCH"] + undecided)
            expect("one log of a game", [fs1, fs2, oe1, oe2, tw1], False, [
                "The Thief, the Witch, the Toad, and the Mushroom.: 1 of 2 logs accepted -> MISMATCH",
                "experiment 51: MISMATCH",
                f"{u} position 4: GetIPCountry (experiment 51, under A1)",
                f"{u} position 10: not decided", f"{u} position 18: not decided",
                f"{u} position 17: narrowed: BOverlayNeedsPresent, {TRUE_ONE} (experiment 51, "
                "no separating experiment)", f"{u} position 26: not decided"])
            # A game skipped by the pre-run check (StateFlags not 4) or stopped
            # at its launch: no log of it is given; its positions read
            # "not run", not a one-log mismatch.
            tw_name = GAMES[TW]
            expect("The Thief not run", [fs1, fs2, oe1, oe2], False, [
                f"{tw_name}: no log given, not run this round",
                "R4: the texts of position 4 are the same in both logs: yes -> match",
                "R23: the texts of position 23 are the same in both logs: yes -> match",
                "X: position 4 ['two letters'], position 23 ['word'] -> match",
                f"{u} position 4: GetIPCountry (experiment 51, under A1)",
                f"{u} position 23: GetSteamUILanguage (experiment 51, under A1)",
                f"{u} position 10: not run", f"{u} position 18: not run",
                f"{u} position 17: narrowed: BOverlayNeedsPresent, {TRUE_ONE} (experiment 51, "
                "no separating experiment)",
                f"{u} position 26: not run",
                f"experiment 51 (not run: {tw_name}): match"])
            expect("Fallout Shelter not run", [oe1, oe2, tw1, tw2], False, [
                "Fallout Shelter: no log given, not run this round",
                "R4: not run (Fallout Shelter)",
                "R23: the texts of position 23 are the same in both logs: yes -> match",
                "X: not run (Fallout Shelter)",
                f"{u} position 4: not run", f"{u} position 23: not decided",
                f"{u} position 10: narrowed: {VOID_SETTERS} (experiment 51)",
                f"{u} position 18: BOverlayNeedsPresent (experiment 51, under A1 to A3)",
                f"{u} position 17: not run",
                f"{u} position 26: narrowed: a function giving 0, false or nothing; "
                "SetWarningMessageHook ruled out (experiment 51)",
                "experiment 51 (not run: Fallout Shelter): match"])
            expect("One's Own Exile not run", [fs1, fs2, tw1, tw2], False, [
                "One's Own Exile: no log given, not run this round",
                "R4: the texts of position 4 are the same in both logs: yes -> match",
                "R23: not run (One's Own Exile)",
                "X: not run (One's Own Exile)",
                f"{u} position 4: not decided", f"{u} position 23: not run",
                f"{u} position 17: narrowed: {TRUE_ONE} (experiment 51, no separating experiment)",
                "experiment 51 (not run: One's Own Exile): match"])
            expect("two games not run", [fs1, fs2], False, [
                "One's Own Exile: no log given, not run this round",
                f"{tw_name}: no log given, not run this round",
                "R23: not run (One's Own Exile)", "X: not run (One's Own Exile)",
                f"{u} position 4: not decided", f"{u} position 23: not run",
                f"{u} position 10: not run", f"{u} position 18: not run",
                f"{u} position 26: not run",
                f"experiment 51 (not run: One's Own Exile, {tw_name}): match"])
            expect("no game run", [], False, [
                "Fallout Shelter: no log given, not run this round",
                "One's Own Exile: no log given, not run this round",
                f"{tw_name}: no log given, not run this round",
                "R4: not run (Fallout Shelter)", "R23: not run (One's Own Exile)",
                "X: not run (Fallout Shelter, One's Own Exile)",
                f"{u} position 4: not run", f"{u} position 23: not run",
                f"{u} position 10: not run", f"{u} position 18: not run",
                f"{u} position 17: not run", f"{u} position 26: not run",
                f"experiment 51 (not run: Fallout Shelter, One's Own Exile, {tw_name}): MISMATCH"])
            fs_bad = record(FS, fs_log(ones=(2,)))
            expect("The Thief not run, a mismatch elsewhere", [fs1, fs_bad, oe1, oe2], False, [
                f"{Path(fs_bad).name} (Fallout Shelter) F17: 1 calls of 17, 1 returned, 0 results "
                "exactly 1 -> MISMATCH",
                f"{u} position 17: not decided", f"{u} position 10: not run",
                f"experiment 51 (not run: {tw_name}): MISMATCH"])

            # The predictions, each in one log; the other logs good.
            def variant(case, app, lines, final, exact, which=0):
                path = record(app, lines)
                paths = {FS: [fs1, fs2], OE: [oe1, oe2], TW: [tw1, tw2]}
                paths[app][which] = path
                label = f"{Path(path).name} ({GAMES[app]})"
                expect(case, paths[FS] + paths[OE] + paths[TW], final,
                       [line.replace("LOG", label) for line in exact] + ["experiment 51: " + verdict(final)])

            variant("4 called once", FS, fs_log(texts=("XY",)), False, [
                "LOG F4a: 1 calls of 4, 1 returned, 1 with a 64-bit result, 1 with exactly one read "
                "note -> MISMATCH",
                "LOG F4b: kinds {'two letters': 1}, all texts the same: yes -> MISMATCH",
                f"{u} position 4: not decided", f"{u} position 23: not decided"])
            variant("4 result 32-bit", FS, fs_log(rax=0x302), False, [
                "LOG F4a: 3 calls of 4, 3 returned, 0 with a 64-bit result, 3 with exactly one read "
                "note -> MISMATCH",
                "LOG F4b: kinds {'two letters': 3}, all texts the same: yes -> MISMATCH",
                f"{u} position 4: not decided"])
            variant("4 two notes per call", FS, fs_log(notes_per_call=2), False, [
                "LOG F4a: 3 calls of 4, 3 returned, 3 with a 64-bit result, 0 with exactly one read "
                "note -> MISMATCH",
                "LOG F4b: kinds {}, all texts the same: no -> MISMATCH",
                "R4: the texts of position 4 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['mixed or missing', 'two letters'], position 23 ['word'] -> MISMATCH",
                f"{u} position 4: not decided"])
            variant("4 no text", FS, fs_log(texts=(None, None, None)), False, [
                "LOG F4b: kinds {'none': 3}, all texts the same: no -> MISMATCH",
                "R4: the texts of position 4 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['none', 'two letters'], position 23 ['word'] -> MISMATCH",
                f"{u} position 4: not decided", f"{u} position 23: not decided"])
            variant("4 texts differ in a log", FS, fs_log(texts=("XY", "XY", "ZW")), False, [
                "LOG F4b: kinds {'two letters': 3}, all texts the same: no -> MISMATCH",
                "R4: the texts of position 4 are the same in both logs: no -> MISMATCH",
                f"{u} position 4: not decided"])
            variant("4 other text", FS, fs_log(texts=("ACH_WIN",) * 3), False, [
                "LOG F4b: kinds {'other text': 3}, all texts the same: yes -> MISMATCH",
                "R4: the texts of position 4 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['other text', 'two letters'], position 23 ['word'] -> MISMATCH",
                f"{u} position 4: not decided"])
            variant("4 texts differ between logs", FS, fs_log(texts=("ZW",) * 3), False, [
                "LOG F4b: kinds {'two letters': 3}, all texts the same: yes -> match",
                "R4: the texts of position 4 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['two letters'], position 23 ['word'] -> match",
                f"{u} position 4: not decided", f"{u} position 23: not decided"])
            variant("17 result 2", FS, fs_log(ones=(2,)), False, [
                "LOG F17: 1 calls of 17, 1 returned, 0 results exactly 1 -> MISMATCH",
                f"{u} position 17: not decided",
                f"{u} position 4: GetIPCountry (experiment 51, under A1)"])
            variant("17 not called", FS, fs_log(ones=()), False, [
                "LOG F17: 0 calls of 17, 0 returned, 0 results exactly 1 -> MISMATCH",
                f"{u} position 17: not decided"])
            variant("17 with upper bits", FS, fs_log(ones=(0x1_0000_0001,)), False, [
                "LOG F17: 1 calls of 17, 1 returned, 0 results exactly 1 -> MISMATCH"])
            variant("23 not called", OE, oe_log(texts=()), False, [
                "LOG O23a: 0 calls of 23, 0 returned, 0 with a 64-bit result, 0 with exactly one read "
                "note -> MISMATCH",
                "LOG O23b: kinds {}, all texts the same: no -> MISMATCH",
                "R23: the texts of position 23 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['two letters'], position 23 ['mixed or missing', 'word'] -> MISMATCH",
                f"{u} position 23: not decided", f"{u} position 4: not decided"])
            variant("both texts two letters", OE, oe_log(texts=("ab",)), False, [
                "LOG O23b: kinds {'two letters': 1}, all texts the same: yes -> match",
                "R23: the texts of position 23 are the same in both logs: no -> MISMATCH",
                "X: position 4 ['two letters'], position 23 ['two letters', 'word'] -> MISMATCH",
                f"{u} position 4: not decided"])
            oe_tt = [record(OE, oe_log(texts=("ab",))) for _ in range(2)]
            expect("X: both two letters, consistent", [fs1, fs2] + oe_tt + [tw1, tw2], False, [
                "R23: the texts of position 23 are the same in both logs: yes -> match",
                "X: position 4 ['two letters'], position 23 ['two letters'] -> MISMATCH",
                "experiment 51: MISMATCH", f"{u} position 4: not decided",
                f"{u} position 23: not decided"])
            variant("10 with a text", TW, tw_log(notes10=(text("english"),)), False, [
                "LOG T10b: kinds {'word': 1} -> MISMATCH", f"{u} position 10: not decided"])
            variant("10 without a note", TW, tw_log(notes10=()) + call_lines(10, 1, 0x3c00000, ms=72),
                    False, [
                        "LOG T10a: 1 calls of 10, 1 returned, 0 with exactly one read note -> MISMATCH",
                        "LOG T10b: kinds {} -> MISMATCH"])
            variant("10 without a result", TW, tw_log(returned10=False), False, [
                "LOG T10a: 1 calls of 10, 0 returned, 1 with exactly one read note -> MISMATCH",
                "LOG T10b: kinds {'none': 1} -> MISMATCH"])
            variant("18 too few calls", TW, tw_log(seq18=[1, 0, 1, 0]), False, [
                "LOG T18a: 4 calls of 18, 4 returned, 4 with the upper 32 bits zero and a low byte of 0 "
                "or 1 -> MISMATCH", "LOG T18b: 2 falls, 1 rises -> MISMATCH",
                f"{u} position 18: not decided",
                f"{u} position 17: narrowed: BOverlayNeedsPresent, {TRUE_ONE} (experiment 51, "
                "no separating experiment)"])
            variant("18 a counter", TW, tw_log(seq18=GOOD18, rax18_high=0x102), False, [
                "LOG T18a: 15 calls of 18, 15 returned, 3 with the upper 32 bits zero and a low byte of "
                "0 or 1 -> MISMATCH", "LOG T18b: 0 falls, 0 rises -> MISMATCH"])
            variant("18 never rises (IsOverlayEnabled under A2? no: falls only)", TW,
                    tw_log(seq18=[1] + [0] * 14), False, [
                        "LOG T18b: 1 falls, 0 rises -> MISMATCH", f"{u} position 18: not decided"])
            variant("18 only rises (overlay loading)", TW, tw_log(seq18=[0] * 5 + [1] * 10), False, [
                "LOG T18b: 0 falls, 1 rises -> MISMATCH"])
            variant("18 constant", TW, tw_log(seq18=[0] * 15), False, [
                "LOG T18b: 0 falls, 0 rises -> MISMATCH",
                "LOG S18: 0 true, 15 false, first false, median interval 30 ms"])
            variant("18 with upper bits", TW, tw_log(rax18_high=0x1_0000_0000), False, [
                "LOG T18a: 15 calls of 18, 15 returned, 3 with the upper 32 bits zero and a low byte of "
                "0 or 1 -> MISMATCH", "LOG T18b: 3 falls, 2 rises -> MISMATCH"])
            variant("26 result 1", TW, tw_log(rax26=1), False, [
                "LOG T26a: 1 calls of 26, 1 returned, 0 results 0, 1 with exactly one Executable note "
                "-> MISMATCH", f"{u} position 26: not decided"])
            variant("26 without a note", TW, tw_log(exec26=()), False, [
                "LOG T26a: 1 calls of 26, 1 returned, 1 results 0, 0 with exactly one Executable note "
                "-> MISMATCH", "LOG S26: Executable notes {}"])
            variant("26 executable", TW, tw_log(exec26=("after rdx: executable (outside steamclient64)",)),
                    True, [
                        "LOG S26: Executable notes {'executable (outside steamclient64)': 1}",
                        f"{u} position 26: narrowed: a function giving 0, false or nothing; "
                        "SetWarningMessageHook left in (experiment 51)"])
            for kind_case, t, want in (("one upper-case letter", "X", OTHER),
                                       ("three letters with upper case", "Eng", OTHER),
                                       ("lower-case two letters", "xy", TWO),
                                       ("language word", "schinese", WORD),
                                       ("word with digit", "abc1", OTHER)):
                got = kind_of(text(t))
                ok = got == want
                print(f"self-check 'kind: {kind_case}': {got} -> {verdict(ok)}")
                if not ok:
                    failed.append(kind_case)
            for note, want in (("result: no text", NONE), ("result->\"\"", OTHER)):
                ok = kind_of(note) == want
                print(f"self-check 'kind: {want}': -> {verdict(ok)}")
                if not ok:
                    failed.append(note)
    finally:
        PLAN_COMMITTED = saved_plan
        if saved_env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = saved_env
    print("self-check:", MATCH if not failed else f"{MISMATCH} ({len(failed)} cases: {', '.join(failed)})")
    return not failed


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if not sys.argv[1:]:
        sys.exit(__doc__.split("\n\n")[0])
    sys.exit(0 if main(sys.argv[1:]) else 1)
