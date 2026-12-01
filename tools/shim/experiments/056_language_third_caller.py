"""Experiment 56 (docs/shim/meanings.md, "Experiment 56"): a third caller of
STEAMAPPS_INTERFACE_VERSION008 position 4 (GetCurrentGameLanguage,
experiment 41) for the proxy's GameLanguage shadow entry (ADR 0046).

Experiment 52 matched the GameLanguage shadow in its only two recorded
callers, Fallout Shelter (588430) and Linsips (4301370). LOOP.md step 7
needs three games before answer mode. This plan records up to five games
that are not in tools/shim/games.json (free games added under ADR 0044 and
0052; recordings of games outside the M4 list, ADR 0056 decision 3), each
once, with the GameLanguage shadow active (run.sh arms with --app):

  2398450  Classic Marathon
  599390   Battle for Wesnoth
  1902490  Aperture Desk Job
  1653970  Jigsaw Puzzle Dreams
  2093940  vivid/stasis (installed and run last, after the other four)

Whether a game calls position 4 at all is a survey (no verdict). For every
game that does, the predictions of experiment 52 hold. What the proxy logs
for a logged call <n> of position 4, after "return <n> rax=...", on the
game's thread (proxy.rs, describe_shadow and compare_language):

  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow match"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow mismatch"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow mismatch: the client's result is no text"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow: no app ID given"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow: no Reborn answer, <why>"

Kinds of note (only the kind is printed): "match", "mismatch", "no
comparison" (starts with "shadow:"), "other" (any other "shadow..." note).

Per log:

  R  (recorded, survey) the number of interface method lines
     (Interface#n call/return); 0 means the game loaded the proxy but made
     no interface method call: no recording, not a caller, not added to
     games.json.
  S0 (survey, no verdict) the calls per position of every
     STEAMAPPS_INTERFACE_VERSION... interface; whether the game calls
     STEAMAPPS_INTERFACE_VERSION008 4 (a caller) or not.
  A  (callers only) every logged call of 008 4 has a result line; every
     logged call has exactly one shadow line, on the thread of its call
     line and after its result line; no shadow line of 008 4 without a
     call line. A non-caller with a shadow line of 008 4 fails A too.
  B  (callers only) every shadow note of 008 4 is of kind match (at least
     one); zero mismatch, zero no comparison, zero other.
  S  (survey, no verdict) the kinds of the shadow notes of every other
     position.

A caller has matched when A and B match in its log.

Reading (fixed in meanings.md before the runs):
  - at least one new caller matched and every new caller matched:
    GameLanguage has matched in 2 + m games (Fallout Shelter and Linsips in
    experiment 52), the three-game condition of LOOP.md step 7 is met;
    answer mode may follow as a separate reviewed pull request and an
    answer-mode run experiment (as 53 and 55) -> "experiment 56: match";
  - a shadow mismatch in any new caller: stays shadow-only -> MISMATCH;
  - a caller without a valid comparison (A or B failed without a
    mismatch): a proxy fault to fix first; the condition is not judged ->
    MISMATCH;
  - no new caller among the games run: the condition is not met (two
    games) -> "experiment 56: no third caller".

Games without a log (dropped as 32-bit, stopped at a dialog, did not
start) are "not run" and listed; they do not change the reading.

Log checks (LOOP.md step 4): each log a different file, recorded by run.sh
in starts.log (observelog.app_of) for one of the five games, at most one
per game, and started (observelog.start_of) not before PLAN_COMMITTED, the
committer time (local) of the commit with the final plan and this script,
set in a follow-up commit. While it is None every log is rejected, and a
rejected log means nothing is decided.

Never prints a note's values, a text, an address or a register value;
only counts, kinds, interface names, positions and match/MISMATCH.

Usage: python tools/shim/experiments/056_language_third_caller.py <log> ... (up to five logs)
       python tools/shim/experiments/056_language_third_caller.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder, with LOCALAPPDATA pointed there, through every prediction and the
log checks of main; no real log and no real starts.log is read)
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

INTERFACE, POSITION = "STEAMAPPS_INTERFACE_VERSION008", 4
APPS_PREFIX = "STEAMAPPS_INTERFACE_VERSION"
EARLIER = 2  # Fallout Shelter and Linsips, matched in experiment 52
MA, BW, AD, JD, VS = 2398450, 599390, 1902490, 1653970, 2093940
GAMES = {  # table order of meanings.md, which is also the run order
    MA: "Classic Marathon",
    BW: "Battle for Wesnoth",
    AD: "Aperture Desk Job",
    JD: "Jigsaw Puzzle Dreams",
    VS: "vivid/stasis",
}
PLAN_COMMITTED = datetime(2026, 12, 1, 9, 56, 49)  # commit e4bcc0b on loop/plan-41-language-third-caller (plan after review, local committer time)
MATCH, MISMATCH = "match", "MISMATCH"
K_MATCH, K_MISMATCH, K_NONE, K_OTHER = "match", "mismatch", "no comparison", "other"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
# Per-game outcomes.
NOT_RUN, NO_CALLS, NOT_CALLER, MATCHED, DIFFERS, NO_VALID = (
    "not run", "no interface method calls", "not a caller", "matched", "shadow mismatch",
    "no valid comparison")


def verdict(ok):
    return MATCH if ok else MISMATCH


def kind_of(note):
    """The kind of a shadow note; nothing else of it is kept."""
    if note == "shadow match" or note.startswith("shadow match:"):
        return K_MATCH
    if note.startswith("shadow mismatch"):
        return K_MISMATCH
    if note.startswith("shadow:"):
        return K_NONE
    return K_OTHER


def lines_of(path):
    """(line index, thread, interface, position, call|return, number, rest)
    for every interface method line of the log, in file order."""
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for at, raw in enumerate(f):
            m = LINE.match(raw.rstrip("\n"))
            if m:
                _, thread, interface, pos, kind, number, rest = m.groups()
                out.append((at, int(thread), interface, int(pos), kind, int(number), rest))
    return out


def apps_survey(lines):
    """Calls per position of every STEAMAPPS_INTERFACE_VERSION... interface."""
    seen = Counter(f"{name}#{pos}" for _, _, name, pos, kind, _, _ in lines
                   if kind == "call" and name.startswith(APPS_PREFIX))
    return dict(sorted(seen.items()))


def check_language(lines):
    """Counts for predictions A and B of 008 4 in one log."""
    order, open_calls, orphans = [], {}, 0
    for at, thread, name, pos, kind, number, rest in lines:
        if name != INTERFACE or pos != POSITION:
            continue
        if kind == "call":
            call = {"thread": thread, "result": None, "shadows": []}
            open_calls[number] = call
            order.append(call)
            continue
        call = open_calls.get(number)
        if rest.startswith("rax="):
            if call is not None and call["result"] is None:
                call["result"] = at
        elif rest.startswith("shadow"):
            if call is None:
                orphans += 1
            else:
                call["shadows"].append((at, thread, kind_of(rest)))
    returned = sum(1 for c in order if c["result"] is not None)
    good = sum(1 for c in order
               if c["result"] is not None and len(c["shadows"]) == 1
               and c["shadows"][0][1] == c["thread"] and c["shadows"][0][0] > c["result"])
    kinds = Counter(k for c in order for _, _, k in c["shadows"])
    a_ok = returned == len(order) and good == len(order) and orphans == 0
    b_ok = sum(kinds.values()) >= 1 and set(kinds) == {K_MATCH}
    return {"calls": len(order), "returned": returned, "good": good, "orphans": orphans,
            "kinds": kinds, "a": a_ok, "b": b_ok}


def other_shadows(lines):
    """Shadow note kinds of every position other than 008 4."""
    seen = {}
    for _, _, name, pos, kind, _, rest in lines:
        if kind == "return" and rest.startswith("shadow") and (name, pos) != (INTERFACE, POSITION):
            seen.setdefault(f"{name}#{pos}", Counter())[kind_of(rest)] += 1
    if not seen:
        return "none"
    return "; ".join(f"{key} {dict(sorted(seen[key].items()))}" for key in sorted(seen))


def check_log(path, app):
    """Prints R, S0, A, B and S for one log; returns the game's outcome."""
    label = f"{Path(path).name} ({GAMES[app]})"
    lines = lines_of(path)
    print(f"{label} R: {len(lines)} interface method lines")
    r = check_language(lines)
    caller = r["calls"] >= 1
    print(f"{label} S0: Apps calls {apps_survey(lines)}; "
          f"{'calls' if caller else 'does not call'} {INTERFACE} {POSITION}")
    if not lines:
        outcome = NO_CALLS
    elif not caller and r["orphans"] == 0:
        outcome = NOT_CALLER
    else:
        print(f"{label} A: {r['calls']} logged calls of {INTERFACE} {POSITION}, "
              f"{r['returned']} with a result line, {r['good']} with exactly one shadow line after "
              f"the result on the call's thread, {r['orphans']} shadow lines without a call "
              f"-> {verdict(r['a'])}")
        print(f"{label} B: shadow notes {dict(sorted(r['kinds'].items()))} "
              f"-> {verdict(r['b'])}")
        if r["a"] and r["b"]:
            outcome = MATCHED
        elif r["kinds"][K_MISMATCH]:
            outcome = DIFFERS
        else:
            outcome = NO_VALID
    print(f"{label} S: other shadow notes: {other_shadows(lines)}")
    print(f"{label}: {outcome}")
    return outcome


def main(paths):
    """Checks the logs; prints the verdicts and the reading; returns True if
    experiment 56 matched (a third caller matched, none failed)."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print(f"{name}: a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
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
        print(f"GameLanguage ({INTERFACE} {POSITION}): not decided (a log was rejected)")
        print("experiment 56: MISMATCH")
        return False

    outcome = {}
    for app in GAMES:
        if accepted[app]:
            outcome[app] = check_log(accepted[app][0], app)
        else:
            outcome[app] = NOT_RUN
            print(f"{GAMES[app]}: no log given, not run this round")

    def having(kind):
        return [app for app in GAMES if outcome[app] == kind]

    def names(apps):
        return ", ".join(GAMES[a] for a in apps) or "none"

    matched, differs, broken = having(MATCHED), having(DIFFERS), having(NO_VALID)
    callers = matched + differs + broken
    recorded = [app for app in GAMES if outcome[app] not in (NOT_RUN, NO_CALLS)]
    print(f"survey: run {len(GAMES) - len(having(NOT_RUN))} of {len(GAMES)} games; "
          f"callers of {INTERFACE} {POSITION}: {names(callers)}; "
          f"not callers: {names(having(NOT_CALLER))}; "
          f"no interface method calls: {names(having(NO_CALLS))}; not run: {names(having(NOT_RUN))}")
    print(f"recorded (extra entries for games.json after the evaluation): {names(recorded)}")
    print(f"GameLanguage ({INTERFACE} {POSITION}): {len(callers)} new callers, matched in "
          f"{len(matched)}, shadow mismatch in {len(differs)}, no valid comparison in "
          f"{len(broken)}; with experiment 52 matched in {EARLIER + len(matched)} games")
    if differs:
        print(f"GameLanguage: Reborn's answer differs from the official client's in "
              f"{names(differs)} (shadow mismatch); stays shadow-only, no answer mode")
    if broken:
        print(f"GameLanguage: no valid comparison in {names(broken)} (A or B failed without a "
              "shadow mismatch); proxy fault to fix first, three-game condition not judged")
    if differs or broken:
        result = MISMATCH
    elif matched:
        print(f"GameLanguage: three-game condition met (LOOP.md step 7; "
              f"{EARLIER + len(matched)} games)")
        result = MATCH
    else:
        print(f"GameLanguage: no third caller this round; three-game condition not met "
              f"({EARLIER} games)")
        result = "no third caller"
    print(f"experiment 56: {result}")
    return result == MATCH


# --- self-check -------------------------------------------------------------

def call(number, note="shadow match", ms=10, thread=1, note_thread=None, returned=True,
         notes=None, before=False, extra=(), interface=INTERFACE, position=POSITION):
    """Lines of one made-up call (made-up small values, not recordings).
    `notes` replaces the single note (an empty list: no shadow line);
    `before` puts the shadow line before the result line; `extra` adds
    lines after the shadow line (a result text)."""
    p = f"{ms} ms ThreadId({thread}) {interface}#{position}"
    q = f"{ms} ms ThreadId({note_thread or thread}) {interface}#{position}"
    notes = [note] if notes is None else notes
    out = [f"{p} call {number} rcx=0x1 rdx=0x2 r8=0x3 r9=0x4"]
    shadow = [f"{q} return {number} {n}" for n in notes]
    result = [f"{p} return {number} rax=0x1"] if returned else []
    out += shadow + result if before else result + shadow
    out += [f"{p} return {number} {e}" for e in extra]
    return out


TEXT_LINE = 'result->"english"'
BATTERY_NOTE = "shadow match: client 255, Reborn 255"
# Made-up values and note texts that must never be printed.
LEAKS = ("english", "client 0", "client 2", "client 9", "client 255", "Reborn 1", "Reborn 255",
         "0x", "app ID given", "manifest has no", "answer, x", "no text")


def game_log(language_calls=None, other=(), apps_other=True):
    """A made-up log of one game: a SteamUtils010 14 call, one
    STEAMAPPS_INTERFACE_VERSION008 0 call, then the calls of 008 4."""
    if language_calls is None:
        language_calls = [call(1, ms=300, extra=(TEXT_LINE,))]
    out = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
    out += call(1, BATTERY_NOTE, ms=100, interface="SteamUtils010", position=14)
    if apps_other:
        out += call(1, notes=[], ms=200, interface=INTERFACE, position=0)
    for lines in language_calls:
        out += lines
    out += list(other)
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

            def expect(case, paths, final, exact, absent=()):
                """main's result must be `final`; every line of `exact` must
                be printed, no line of `absent`, and the MISMATCH lines
                printed must be exactly the MISMATCH lines of `exact`."""
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    got = main(paths)
                lines = buffer.getvalue().splitlines()
                missing = [want for want in exact if want not in lines]
                present = [x for x in absent if x in lines]
                extra = sorted({x for x in lines if x.endswith(MISMATCH)}
                               - {x for x in exact if x.endswith(MISMATCH)})
                leaked = [x for x in lines if any(t in x for t in LEAKS)]
                ok = got == final and not missing and not present and not extra and not leaked
                print(f"self-check '{case}': experiment {verdict(got)}, expected {verdict(final)}"
                      f"{', lines exact' if ok else ''} -> {verdict(ok)}")
                if not ok:
                    failed.append(case)
                    for want in missing:
                        print(f"    missing: {want}")
                    for printed in present:
                        print(f"    line not expected: {printed}")
                    for printed in extra:
                        print(f"    MISMATCH line not expected: {printed}")
                    for printed in leaked:
                        print(f"    value printed: {printed}")
                    for printed in lines:
                        print(f"    | {printed}")

            lang = f"{INTERFACE} {POSITION}"
            apps_calls = f"{{'{INTERFACE}#0': 1, '{INTERFACE}#4': 1}}"
            good = {app: record(app, game_log()) for app in GAMES}
            five = list(good.values())
            n = {app: Path(p).name for app, p in good.items()}

            def a_line(app, calls, returned, ok_calls, orphans, ok, log=None):
                return (f"{log or n[app]} ({GAMES[app]}) A: {calls} logged calls of {lang}, "
                        f"{returned} with a result line, {ok_calls} with exactly one shadow line "
                        f"after the result on the call's thread, {orphans} shadow lines without a "
                        f"call -> {verdict(ok)}")

            def b_line(app, kinds, ok, log=None):
                return f"{log or n[app]} ({GAMES[app]}) B: shadow notes {kinds} -> {verdict(ok)}"

            rejected_tail = [f"GameLanguage ({lang}): not decided (a log was rejected)",
                             "experiment 56: MISMATCH"]
            all_names = ", ".join(GAMES.values())

            PLAN_COMMITTED = None
            expect("plan time not set", five, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"]
                + [f"{n[app]} ({GAMES[app]}): started 2030-01-01 10:0{i}:00, before the plan "
                   "commit None -> MISMATCH" for i, app in enumerate(GAMES, 1)]
                + rejected_tail)

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all five callers matching", five, True, [
                f"{n[AD]} ({GAMES[AD]}) R: 9 interface method lines",
                f"{n[AD]} ({GAMES[AD]}) S0: Apps calls {apps_calls}; calls {lang}",
                a_line(AD, 1, 1, 1, 0, True),
                b_line(AD, "{'match': 1}", True),
                f"{n[AD]} ({GAMES[AD]}) S: other shadow notes: SteamUtils010#14 {{'match': 1}}",
                f"{n[AD]} ({GAMES[AD]}): matched",
                f"survey: run 5 of 5 games; callers of {lang}: {all_names}; not callers: none; "
                "no interface method calls: none; not run: none",
                f"recorded (extra entries for games.json after the evaluation): {all_names}",
                f"GameLanguage ({lang}): 5 new callers, matched in 5, shadow mismatch in 0, no "
                "valid comparison in 0; with experiment 52 matched in 7 games",
                "GameLanguage: three-game condition met (LOOP.md step 7; 7 games)",
                "experiment 56: match"])

            # Log checks.
            expect("duplicate log", five + [good[AD]], False, [
                f"{n[AD]}: a log was given twice -> MISMATCH"] + rejected_tail)
            linsips = record(4301370, game_log())
            expect("a game of experiment 52", [good[AD], linsips], False, [
                f"{Path(linsips).name}: game 4301370 not expected -> MISMATCH"] + rejected_tail)
            second = record(BW, game_log())
            expect("two logs of one game", five + [second], False, [
                f"{Path(second).name} (Battle for Wesnoth): more than one log of this game "
                "-> MISMATCH"] + rejected_tail)
            early = record(MA, game_log(), at="2029-12-31 09:00:00")
            expect("too early", [good[AD], early], False, [
                f"{Path(early).name} (Classic Marathon): started 2029-12-31 09:00:00, before the "
                "plan commit 2030-01-01 09:00:00 -> MISMATCH"] + rejected_tail)
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(game_log()) + "\n", encoding="utf-8")
            expect("not in starts.log", [good[AD], str(unlisted)], False, [
                "observe-9999.log: game None not expected -> MISMATCH"] + rejected_tail)

            # Survey outcomes.
            non = {app: record(app, game_log(language_calls=[])) for app in GAMES}
            empty = record(JD, ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0"])
            expect("one caller, three non-callers, one without method calls",
                   [good[VS], non[AD], non[BW], non[MA], empty], True, [
                       f"{Path(non[AD]).name} ({GAMES[AD]}) S0: Apps calls "
                       f"{{'{INTERFACE}#0': 1}}; does not call {lang}",
                       f"{Path(non[AD]).name} ({GAMES[AD]}): not a caller",
                       f"{Path(empty).name} ({GAMES[JD]}) R: 0 interface method lines",
                       f"{Path(empty).name} ({GAMES[JD]}) S0: Apps calls {{}}; does not call {lang}",
                       f"{Path(empty).name} ({GAMES[JD]}): no interface method calls",
                       f"{n[VS]} ({GAMES[VS]}): matched",
                       f"survey: run 5 of 5 games; callers of {lang}: vivid/stasis; not callers: "
                       "Classic Marathon, Battle for Wesnoth, Aperture Desk Job; no interface "
                       "method calls: Jigsaw Puzzle Dreams; not run: none",
                       "recorded (extra entries for games.json after the evaluation): Classic "
                       "Marathon, Battle for Wesnoth, Aperture Desk Job, vivid/stasis",
                       f"GameLanguage ({lang}): 1 new callers, matched in 1, shadow mismatch in "
                       "0, no valid comparison in 0; with experiment 52 matched in 3 games",
                       "GameLanguage: three-game condition met (LOOP.md step 7; 3 games)",
                       "experiment 56: match"],
                   absent=[f"{Path(non[AD]).name} ({GAMES[AD]}) A: 0 logged calls of {lang}, 0 "
                           "with a result line, 0 with exactly one shadow line after the result "
                           "on the call's thread, 0 shadow lines without a call -> MISMATCH"])
            expect("no caller", list(non.values()), False, [
                f"survey: run 5 of 5 games; callers of {lang}: none; not callers: {all_names}; "
                "no interface method calls: none; not run: none",
                f"GameLanguage ({lang}): 0 new callers, matched in 0, shadow mismatch in 0, no "
                "valid comparison in 0; with experiment 52 matched in 2 games",
                "GameLanguage: no third caller this round; three-game condition not met (2 games)",
                "experiment 56: no third caller"])
            expect("a different Apps version is not a caller",
                   [record(BW, game_log(language_calls=[call(1, notes=[], interface=f"{APPS_PREFIX}006")]))],
                   False, [
                       f"observe-{1000 + counter[0]}.log (Battle for Wesnoth) S0: Apps calls "
                       f"{{'{APPS_PREFIX}006#4': 1, '{INTERFACE}#0': 1}}; does not call {lang}",
                       "experiment 56: no third caller"])
            expect("no game run", [], False, [
                f"{name}: no log given, not run this round" for name in GAMES.values()] + [
                f"survey: run 0 of 5 games; callers of {lang}: none; not callers: none; no "
                f"interface method calls: none; not run: {all_names}",
                "recorded (extra entries for games.json after the evaluation): none",
                "experiment 56: no third caller"])
            expect("two not run, one caller matched", [good[AD], non[BW], non[JD]], True, [
                "Classic Marathon: no log given, not run this round",
                "vivid/stasis: no log given, not run this round",
                f"survey: run 3 of 5 games; callers of {lang}: Aperture Desk Job; not callers: "
                "Battle for Wesnoth, Jigsaw Puzzle Dreams; no interface method calls: none; not "
                "run: Classic Marathon, vivid/stasis",
                "GameLanguage: three-game condition met (LOOP.md step 7; 3 games)",
                "experiment 56: match"])

            # The predictions, each in one caller's log; one other caller good.
            def variant(case, lines, a, kinds, a_ok, b_ok, outcome, reading, app=MA):
                path = record(app, lines)
                log = Path(path).name
                exact = [a_line(app, *a, a_ok, log=log), b_line(app, kinds, b_ok, log=log),
                         f"{log} ({GAMES[app]}): {outcome}"]
                expect(case, [good[AD], path], False,
                       exact + [line.replace("LOG", log) for line in reading]
                       + ["experiment 56: MISMATCH"])

            differs = [f"GameLanguage: Reborn's answer differs from the official client's in "
                       "Classic Marathon (shadow mismatch); stays shadow-only, no answer mode"]
            no_valid = ["GameLanguage: no valid comparison in Classic Marathon (A or B failed "
                        "without a shadow mismatch); proxy fault to fix first, three-game "
                        "condition not judged"]

            def bad(case, calls, a, kinds, a_ok, b_ok, kind):
                outcome = DIFFERS if kind is differs else NO_VALID
                counts = (f"GameLanguage ({lang}): 2 new callers, matched in 1, shadow mismatch "
                          f"in {1 if kind is differs else 0}, no valid comparison in "
                          f"{0 if kind is differs else 1}; with experiment 52 matched in 3 games")
                variant(case, game_log(language_calls=calls), a, kinds, a_ok, b_ok, outcome,
                        [counts] + kind)

            bad("mismatch note", [call(1, "shadow mismatch", extra=(TEXT_LINE,))],
                (1, 1, 1, 0), "{'mismatch': 1}", True, False, differs)
            bad("result is no text", [call(1, "shadow mismatch: the client's result is no text")],
                (1, 1, 1, 0), "{'mismatch': 1}", True, False, differs)
            bad("one match, one mismatch",
                [call(1), call(2, "shadow mismatch", ms=20)],
                (2, 2, 2, 0), "{'match': 1, 'mismatch': 1}", True, False, differs)
            bad("missing shadow line", [call(1, notes=[])],
                (1, 1, 0, 0), "{}", False, False, no_valid)
            bad("two shadow lines", [call(1, notes=["shadow match", "shadow match"])],
                (1, 1, 0, 0), "{'match': 2}", False, True, no_valid)
            bad("shadow line on another thread", [call(1, note_thread=7)],
                (1, 1, 0, 0), "{'match': 1}", False, True, no_valid)
            bad("shadow line before the result", [call(1, before=True)],
                (1, 1, 0, 0), "{'match': 1}", False, True, no_valid)
            bad("call without a result line", [call(1, returned=False)],
                (1, 0, 0, 0), "{'match': 1}", False, True, no_valid)
            bad("shadow line without a call",
                [call(1), [f"50 ms ThreadId(1) {INTERFACE}#{POSITION} return 9 shadow match"]],
                (1, 1, 1, 1), "{'match': 1}", False, True, no_valid)
            bad("only an orphan shadow line, no call",
                [[f"50 ms ThreadId(1) {INTERFACE}#{POSITION} return 9 shadow match"]],
                (0, 0, 0, 1), "{}", False, False, no_valid)
            bad("no app ID given", [call(1, "shadow: no app ID given")],
                (1, 1, 1, 0), "{'no comparison': 1}", True, False, no_valid)
            bad("no Reborn answer", [call(1, "shadow: no Reborn answer, the manifest has no x")],
                (1, 1, 1, 0), "{'no comparison': 1}", True, False, no_valid)
            bad("other note", [call(1, "shadow skipped")],
                (1, 1, 1, 0), "{'other': 1}", True, False, no_valid)

            mixed_bw = record(BW, game_log(language_calls=[call(1, "shadow mismatch")]))
            mixed_vs = record(VS, game_log(language_calls=[call(1, notes=[])]))
            expect("a mismatch and a broken caller beside a match",
                   [good[AD], mixed_bw, mixed_vs], False, [
                       b_line(BW, "{'mismatch': 1}", False, log=Path(mixed_bw).name),
                       a_line(VS, 1, 1, 0, 0, False, log=Path(mixed_vs).name),
                       b_line(VS, "{}", False, log=Path(mixed_vs).name),
                       "GameLanguage: no valid comparison in vivid/stasis (A or B failed "
                       "without a shadow mismatch); proxy fault to fix first, three-game "
                       "condition not judged",
                       f"GameLanguage ({lang}): 3 new callers, matched in 1, shadow mismatch in "
                       "1, no valid comparison in 1; with experiment 52 matched in 3 games",
                       "GameLanguage: Reborn's answer differs from the official client's in "
                       "Battle for Wesnoth (shadow mismatch); stays shadow-only, no answer mode",
                       "experiment 56: MISMATCH"],
                   absent=["GameLanguage: three-game condition met (LOOP.md step 7; 3 games)"])
            surveyed = record(JD, game_log(other=[
                "500 ms ThreadId(1) SteamUser020#2 call 1 rcx=0x1 rdx=0x2",
                "500 ms ThreadId(1) SteamUser020#2 return 1 rax=0x2",
                "500 ms ThreadId(9) SteamUser020#2 return 1 shadow: no Reborn answer, x",
                "600 ms ThreadId(1) SteamUtils010#9 return 1 shadow match: client 2, Reborn 1"]))
            expect("survey of other shadow notes", [surveyed], True, [
                f"{Path(surveyed).name} (Jigsaw Puzzle Dreams) S: other shadow notes: "
                "SteamUser020#2 {'no comparison': 1}; SteamUtils010#14 {'match': 1}; "
                "SteamUtils010#9 {'match': 1}",
                "experiment 56: match"])
    finally:
        PLAN_COMMITTED = saved_plan
        if saved_env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = saved_env
    print("self-check:", "all cases as expected" if not failed else f"FAILED: {failed}")
    return not failed


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if not sys.argv[1:]:
        sys.exit(__doc__.split("\n\n")[0])
    sys.exit(0 if main(sys.argv[1:]) else 1)
