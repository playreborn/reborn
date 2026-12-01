"""Experiment 52 (docs/shim/meanings.md, "Experiment 52"): live shadow
validation (ADR 0046) of the proxy's shadow entries that have not matched
in three games under a plan.

Entries checked (crates/shim-observe/src/proxy.rs, SHADOWS):

  InputInit     SteamInput006 position 0 (Init, experiment 13): Reborn's
                answer is true (INPUT_INIT_ANSWER, 1), compared with the
                lowest byte of the official client's result. Games:
                Baldi's Basics Classic Remastered (1712830), Chronigma
                (4051150), HoloCure - Save the Fans! (2420510).
  GameLanguage  STEAMAPPS_INTERFACE_VERSION008 position 4
                (GetCurrentGameLanguage, experiment 41): Reborn's answer is
                the UserConfig language of the game's app manifest, read
                by the proxy itself (reborn_language; no rebornd), compared
                with the text the official client's result points to.
                Games: Fallout Shelter (588430), Linsips (4301370), the only
                two recorded callers.
  BatteryPower  SteamUtils010 position 14 (GetCurrentBatteryPower,
                experiment 10): Reborn's answer from GetSystemPowerStatus,
                compared with the lowest byte. All five games call it.

What the proxy logs for a logged call <n> of a shadowed position, after the
"return <n> rax=..." line, on the game's thread (proxy.rs, describe_shadow
and compare_language):

  "<ms> ms ThreadId(<t>) SteamInput006#0 return <n> shadow match: client <c>, Reborn <r>"
  "<ms> ms ThreadId(<t>) SteamInput006#0 return <n> shadow mismatch: client <c>, Reborn <r>"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow match"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow mismatch"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow mismatch: the client's result is no text"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow: no app ID given"
  "<ms> ms ThreadId(<t>) STEAMAPPS_INTERFACE_VERSION008#4 return <n> shadow: no Reborn answer, <why>"

Kinds of note (the script prints only the kind, never the rest of the
note): "match" (the note is "shadow match" or starts with "shadow
match:"), "mismatch" (starts with "shadow mismatch"), "no comparison"
(starts with "shadow:"), "other" (any other note starting with "shadow").

Predictions, per log, for the game's entry (InputInit or GameLanguage)
and for BatteryPower:

  A  the position is called at least once; every logged call has a result
     line; every logged call has exactly one shadow line, on the thread of
     its call line and after its result line; no shadow line of the
     position without a call line.
  B  every shadow note of the position is of kind "match" (at least one).
  S  (survey, no verdict) the shadow notes of every other position, by
     kind.

Reading (fixed in meanings.md before the runs): an entry has matched in a
game when A and B match in that game's log. InputInit matched in all three
games meets LOOP.md step 7's three-game condition; GameLanguage can reach
two of three games only; BatteryPower in five games meets it, for the AC
power case only if the computer is on AC power.

Exactly one log per game. A game without a log (skipped by the pre-run
check or stopped) is "not run": the script prints "<game>: no log given,
not run this round" and "experiment 52 (not run: <games>)" as the overall
line.

Log checks (LOOP.md step 4): each log a different file, recorded by run.sh
in starts.log (observelog.app_of) for one of the five games, at most one
per game, and started (observelog.start_of) not before PLAN_COMMITTED, the
committer time (local) of the commit with the final plan and this script,
set in a follow-up commit. While it is None every log is rejected, and a
rejected log means nothing is decided.

Never prints a note's values, a text, an address or a register value;
only counts, kinds and match/MISMATCH.

Usage: python tools/shim/experiments/052_shadow_validation.py <log> ... (five logs)
       python tools/shim/experiments/052_shadow_validation.py --self-check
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

INPUT, LANGUAGE, BATTERY = "InputInit", "GameLanguage", "BatteryPower"
ENTRIES = {
    INPUT: ("SteamInput006", 0),
    LANGUAGE: ("STEAMAPPS_INTERFACE_VERSION008", 4),
    BATTERY: ("SteamUtils010", 14),
}
BB, CH, HC, FS, LS = 1712830, 4051150, 2420510, 588430, 4301370
GAMES = {
    BB: ("Baldi's Basics Classic Remastered", INPUT),
    CH: ("Chronigma", INPUT),
    HC: ("HoloCure - Save the Fans!", INPUT),
    FS: ("Fallout Shelter", LANGUAGE),
    LS: ("Linsips", LANGUAGE),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 7, 8, 7)  # commit c4483ae on loop/plan-37-shadow-validation (plan after review, local committer time)
MATCH, MISMATCH = "match", "MISMATCH"
K_MATCH, K_MISMATCH, K_NONE, K_OTHER = "match", "mismatch", "no comparison", "other"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")


def verdict(ok):
    return MATCH if ok else MISMATCH


def name_of(app):
    return GAMES[app][0]


def entries_of(app):
    """The entries checked in a log of this game, in print order."""
    return [GAMES[app][1], BATTERY]


def games_of(entry):
    return [app for app in GAMES if entry in entries_of(app)]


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


def check_entry(lines, entry):
    """Counts for predictions A and B of one entry in one log."""
    interface, position = ENTRIES[entry]
    order, open_calls, orphans = [], {}, 0
    for at, thread, name, pos, kind, number, rest in lines:
        if name != interface or pos != position:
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
    a_ok = len(order) >= 1 and returned == len(order) and good == len(order) and orphans == 0
    b_ok = sum(kinds.values()) >= 1 and set(kinds) == {K_MATCH}
    return {"calls": len(order), "returned": returned, "good": good, "orphans": orphans,
            "kinds": kinds, "a": a_ok, "b": b_ok}


def survey(lines, app):
    """Shadow note kinds of every position not checked in this log."""
    checked = {ENTRIES[e] for e in entries_of(app)}
    seen = {}
    for _, _, name, pos, kind, _, rest in lines:
        if kind == "return" and rest.startswith("shadow") and (name, pos) not in checked:
            seen.setdefault(f"{name}#{pos}", Counter())[kind_of(rest)] += 1
    if not seen:
        return "none"
    return "; ".join(f"{key} {dict(sorted(seen[key].items()))}" for key in sorted(seen))


def check_log(path, app):
    """Prints A, B and S for one log; returns {entry: (a, b, kinds)}."""
    label = f"{Path(path).name} ({name_of(app)})"
    lines = lines_of(path)
    out = {}
    for entry in entries_of(app):
        r = check_entry(lines, entry)
        interface, position = ENTRIES[entry]
        print(f"{label} {entry} A: {r['calls']} logged calls of {interface} {position}, "
              f"{r['returned']} with a result line, {r['good']} with exactly one shadow line after "
              f"the result on the call's thread, {r['orphans']} shadow lines without a call "
              f"-> {verdict(r['a'])}")
        print(f"{label} {entry} B: shadow notes {dict(sorted(r['kinds'].items()))} "
              f"-> {verdict(r['b'])}")
        out[entry] = (r["a"], r["b"], r["kinds"])
    print(f"{label} S: other shadow notes: {survey(lines, app)}")
    return out


def main(paths):
    """Checks the logs; prints the verdicts and the reading per entry;
    returns True if experiment 52 matched in all five games."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    accepted, seen, unknown = {app: [] for app in GAMES}, set(), False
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
            rejected = unknown = True
            continue
        if accepted[app]:
            print(f"{name} ({name_of(app)}): more than one log of this game -> MISMATCH")
            rejected = True
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({name_of(app)}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            rejected = True
            continue
        accepted[app].append(path)

    not_run = [app for app in GAMES if not accepted[app]] if not rejected and not unknown else []
    for app in not_run:
        print(f"{name_of(app)}: no log given, not run this round")
    results = {}
    for app in GAMES:
        if accepted[app]:
            results[app] = check_log(accepted[app][0], app)
        elif app not in not_run:
            print(f"{name_of(app)}: no log accepted -> MISMATCH")

    for entry in ENTRIES:
        interface, position = ENTRIES[entry]
        apps = games_of(entry)
        if rejected:
            print(f"{entry} ({interface} {position}): not decided (a log was rejected)")
            continue
        ran = [app for app in apps if app in results]
        matched = [app for app in ran if results[app][entry][0] and results[app][entry][1]]
        differs = [app for app in ran if results[app][entry][2][K_MISMATCH]]
        failed = [app for app in ran if app not in matched and app not in differs]
        skipped = [app for app in apps if app not in ran]
        tail = f"; not run: {', '.join(name_of(a) for a in skipped)}" if skipped else ""
        print(f"{entry} ({interface} {position}): matched in {len(matched)} of {len(apps)} "
              f"games{tail} -> {verdict(bool(ran) and len(matched) == len(ran))}")
        for app in differs:
            print(f"{entry}: Reborn's answer differs from the official client's in "
                  f"{name_of(app)} (shadow mismatch)")
        for app in failed:
            print(f"{entry}: no valid comparison in {name_of(app)} (A or B failed without a "
                  "shadow mismatch)")
        if differs:
            print(f"{entry}: shadow mismatch; no answer mode")
        elif entry == LANGUAGE:
            print(f"{entry}: three-game condition not met ({len(matched)} games; only two "
                  "callers recorded)")
        elif len(matched) >= 3:
            print(f"{entry}: three-game condition met (LOOP.md step 7)")
        else:
            print(f"{entry}: three-game condition not met ({len(matched)} games)")

    ok = not rejected and all(app in results or app in not_run for app in GAMES) \
        and all(a and b for r in results.values() for a, b, _ in r.values())
    if not_run:
        names = ", ".join(name_of(app) for app in not_run)
        print(f"experiment 52 (not run: {names}):", verdict(ok and bool(results)))
        return False
    print("experiment 52:", verdict(ok))
    return ok


# --- self-check -------------------------------------------------------------

def call(entry, number, note="shadow match", ms=10, thread=1, note_thread=None,
         returned=True, notes=None, before=False, extra=()):
    """Lines of one made-up call of an entry's position (made-up small
    values, not recordings). `notes` replaces the single note (an empty
    list: no shadow line); `before` puts the shadow line before the result
    line; `extra` adds lines after the shadow line (a result text)."""
    interface, position = ENTRIES[entry]
    p = f"{ms} ms ThreadId({thread}) {interface}#{position}"
    q = f"{ms} ms ThreadId({note_thread or thread}) {interface}#{position}"
    notes = [note] if notes is None else notes
    out = [f"{p} call {number} rcx=0x1 rdx=0x2 r8=0x3 r9=0x4"]
    shadow = [f"{q} return {number} {n}" for n in notes]
    result = [f"{p} return {number} rax=0x1"] if returned else []
    out += shadow + result if before else result + shadow
    out += [f"{p} return {number} {e}" for e in extra]
    return out


INPUT_NOTE = "shadow match: client 1, Reborn 1"
BATTERY_NOTE = "shadow match: client 255, Reborn 255"
TEXT_LINE = 'result->"english"'
# Made-up values and note texts that must never be printed.
LEAKS = ("english", "client 0", "client 1", "client 2", "client 5", "client 9", "Reborn 1",
         "Reborn 2", "Reborn 5", "0x", "app ID given", "manifest has no", "answer, x")


def game_log(app, main_calls=None, battery_calls=None, other=()):
    """A made-up log of one game: its entry's calls, then BatteryPower's."""
    entry = GAMES[app][1]
    if main_calls is None:
        if entry == INPUT:
            main_calls = [call(INPUT, 1, INPUT_NOTE, ms=100)]
        else:
            main_calls = [call(LANGUAGE, 1, ms=300, extra=(TEXT_LINE,))]
    if battery_calls is None:
        battery_calls = [call(BATTERY, i, BATTERY_NOTE, ms=1000 + 16 * i) for i in (1, 2, 3)]
    out = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
    for lines in main_calls + battery_calls:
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
                leaked = [x for x in lines
                          if any(t in x for t in LEAKS)]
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
                        print(f"    value printed: {printed}")
                    for printed in lines:
                        print(f"    | {printed}")

            good = {app: record(app, game_log(app)) for app in GAMES}
            five = list(good.values())
            n = {app: Path(p).name for app, p in good.items()}
            inp, lang, bat = ("SteamInput006 0", "STEAMAPPS_INTERFACE_VERSION008 4",
                              "SteamUtils010 14")

            def a_line(app, entry, calls, returned, ok_calls, orphans, ok, log=None):
                interface, position = ENTRIES[entry]
                return (f"{log or n[app]} ({name_of(app)}) {entry} A: {calls} logged calls of "
                        f"{interface} {position}, {returned} with a result line, {ok_calls} with "
                        f"exactly one shadow line after the result on the call's thread, {orphans} "
                        f"shadow lines without a call -> {verdict(ok)}")

            def b_line(app, entry, kinds, ok, log=None):
                return f"{log or n[app]} ({name_of(app)}) {entry} B: shadow notes {kinds} -> {verdict(ok)}"

            not_decided = [f"{e} ({ENTRIES[e][0]} {ENTRIES[e][1]}): not decided (a log was rejected)"
                           for e in ENTRIES]

            PLAN_COMMITTED = None
            expect("plan time not set", five, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"]
                + [f"{n[app]} ({name_of(app)}): started 2030-01-01 10:0{i}:00, before the plan "
                   "commit None -> MISMATCH" for i, app in enumerate(GAMES, 1)]
                + [f"{name_of(app)}: no log accepted -> MISMATCH" for app in GAMES]
                + not_decided + ["experiment 52: MISMATCH"])

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all five fresh and matching", five, True, [
                a_line(BB, INPUT, 1, 1, 1, 0, True),
                b_line(BB, INPUT, "{'match': 1}", True),
                a_line(BB, BATTERY, 3, 3, 3, 0, True),
                b_line(BB, BATTERY, "{'match': 3}", True),
                f"{n[BB]} ({name_of(BB)}) S: other shadow notes: none",
                a_line(FS, LANGUAGE, 1, 1, 1, 0, True),
                b_line(FS, LANGUAGE, "{'match': 1}", True),
                f"InputInit ({inp}): matched in 3 of 3 games -> match",
                "InputInit: three-game condition met (LOOP.md step 7)",
                f"GameLanguage ({lang}): matched in 2 of 2 games -> match",
                "GameLanguage: three-game condition not met (2 games; only two callers recorded)",
                f"BatteryPower ({bat}): matched in 5 of 5 games -> match",
                "BatteryPower: three-game condition met (LOOP.md step 7)",
                "experiment 52: match"])

            # Log checks.
            expect("duplicate log", five + [good[BB]], False, [
                f"{n[BB]}: a log was given twice -> MISMATCH"] + not_decided
                + ["experiment 52: MISMATCH"])
            other = record(332950, game_log(BB))
            expect("wrong game", five + [str(other)], False, [
                f"{Path(other).name}: game 332950 not expected -> MISMATCH"] + not_decided
                + ["experiment 52: MISMATCH"])
            second = record(CH, game_log(CH))
            expect("two logs of one game", five + [second], False, [
                f"{Path(second).name} (Chronigma): more than one log of this game -> MISMATCH"]
                + not_decided + ["experiment 52: MISMATCH"])
            early = record(LS, game_log(LS), at="2029-12-31 09:00:00")
            expect("too early", [good[BB], good[CH], good[HC], good[FS], early], False, [
                f"{Path(early).name} (Linsips): started 2029-12-31 09:00:00, before the plan "
                "commit 2030-01-01 09:00:00 -> MISMATCH",
                "Linsips: no log accepted -> MISMATCH"] + not_decided
                + ["experiment 52: MISMATCH"])
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(game_log(LS)) + "\n", encoding="utf-8")
            expect("not in starts.log", [good[BB], good[CH], good[HC], good[FS], str(unlisted)],
                   False, ["observe-9999.log: game None not expected -> MISMATCH",
                           "Linsips: no log accepted -> MISMATCH"] + not_decided
                   + ["experiment 52: MISMATCH"])

            # Games not run (skipped by the pre-run check or stopped).
            expect("Linsips not run", [good[BB], good[CH], good[HC], good[FS]], False, [
                "Linsips: no log given, not run this round",
                f"InputInit ({inp}): matched in 3 of 3 games -> match",
                f"GameLanguage ({lang}): matched in 1 of 2 games; not run: Linsips -> match",
                "GameLanguage: three-game condition not met (1 games; only two callers recorded)",
                f"BatteryPower ({bat}): matched in 4 of 5 games; not run: Linsips -> match",
                "experiment 52 (not run: Linsips): match"])
            expect("Chronigma not run", [good[BB], good[HC], good[FS], good[LS]], False, [
                "Chronigma: no log given, not run this round",
                f"InputInit ({inp}): matched in 2 of 3 games; not run: Chronigma -> match",
                "InputInit: three-game condition not met (2 games)",
                "experiment 52 (not run: Chronigma): match"])
            expect("no game run", [], False, [
                f"{name_of(app)}: no log given, not run this round" for app in GAMES] + [
                f"InputInit ({inp}): matched in 0 of 3 games; not run: Baldi's Basics Classic "
                "Remastered, Chronigma, HoloCure - Save the Fans! -> MISMATCH",
                "experiment 52 (not run: Baldi's Basics Classic Remastered, Chronigma, HoloCure - "
                "Save the Fans!, Fallout Shelter, Linsips): MISMATCH",
                f"GameLanguage ({lang}): matched in 0 of 2 games; not run: Fallout Shelter, "
                "Linsips -> MISMATCH",
                f"BatteryPower ({bat}): matched in 0 of 5 games; not run: Baldi's Basics Classic "
                "Remastered, Chronigma, HoloCure - Save the Fans!, Fallout Shelter, Linsips "
                "-> MISMATCH"])

            # The predictions, each in one log; the other logs good.
            def variant(case, app, lines, final, exact):
                path = record(app, lines)
                paths = [path if a == app else good[a] for a in GAMES]
                log = Path(path).name
                expect(case, paths, final,
                       [line.replace("LOG", log) for line in exact]
                       + ["experiment 52: " + verdict(final)])
                return log

            def bad_input(case, calls, a, kinds, a_ok, b_ok, reading, app=HC):
                variant(case, app, game_log(app, main_calls=calls), False, [
                    a_line(app, INPUT, *a, a_ok, log="LOG"),
                    b_line(app, INPUT, kinds, b_ok, log="LOG"),
                    f"InputInit ({inp}): matched in 2 of 3 games -> MISMATCH"] + reading)

            no_valid = ["InputInit: no valid comparison in HoloCure - Save the Fans! (A or B "
                        "failed without a shadow mismatch)",
                        "InputInit: three-game condition not met (2 games)"]
            differs = ["InputInit: Reborn's answer differs from the official client's in "
                       "HoloCure - Save the Fans! (shadow mismatch)",
                       "InputInit: shadow mismatch; no answer mode"]

            bad_input("missing shadow line", [call(INPUT, 1, notes=[])],
                      (1, 1, 0, 0), "{}", False, False, no_valid)
            bad_input("mismatch note", [call(INPUT, 1, "shadow mismatch: client 0, Reborn 1")],
                      (1, 1, 1, 0), "{'mismatch': 1}", True, False, differs)
            bad_input("one match, one mismatch",
                      [call(INPUT, 1, INPUT_NOTE),
                       call(INPUT, 2, "shadow mismatch: client 0, Reborn 1", ms=20)],
                      (2, 2, 2, 0), "{'match': 1, 'mismatch': 1}", True, False, differs)
            bad_input("two shadow lines", [call(INPUT, 1, notes=[INPUT_NOTE, INPUT_NOTE])],
                      (1, 1, 0, 0), "{'match': 2}", False, True, no_valid)
            bad_input("shadow line on another thread", [call(INPUT, 1, INPUT_NOTE, note_thread=7)],
                      (1, 1, 0, 0), "{'match': 1}", False, True, no_valid)
            bad_input("shadow line before the result", [call(INPUT, 1, INPUT_NOTE, before=True)],
                      (1, 1, 0, 0), "{'match': 1}", False, True, no_valid)
            bad_input("call without a result line", [call(INPUT, 1, INPUT_NOTE, returned=False)],
                      (1, 0, 0, 0), "{'match': 1}", False, True, no_valid)
            bad_input("no call of the position", [],
                      (0, 0, 0, 0), "{}", False, False, no_valid)
            bad_input("shadow line without a call",
                      [call(INPUT, 1, INPUT_NOTE),
                       ["50 ms ThreadId(1) SteamInput006#0 return 9 " + INPUT_NOTE]],
                      (1, 1, 1, 1), "{'match': 1}", False, True, no_valid)
            bad_input("no comparison note", [call(INPUT, 1, "shadow: no app ID given")],
                      (1, 1, 1, 0), "{'no comparison': 1}", True, False, no_valid)
            bad_input("other note", [call(INPUT, 1, "shadow skipped")],
                      (1, 1, 1, 0), "{'other': 1}", True, False, no_valid)

            lang_differs = ["GameLanguage: Reborn's answer differs from the official client's "
                            "in Linsips (shadow mismatch)",
                            "GameLanguage: shadow mismatch; no answer mode"]
            variant("language mismatch", LS,
                    game_log(LS, main_calls=[call(LANGUAGE, 1, "shadow mismatch", extra=(TEXT_LINE,))]),
                    False, [a_line(LS, LANGUAGE, 1, 1, 1, 0, True, log="LOG"),
                            b_line(LS, LANGUAGE, "{'mismatch': 1}", False, log="LOG"),
                            f"GameLanguage ({lang}): matched in 1 of 2 games -> MISMATCH"]
                    + lang_differs)
            variant("language result no text", LS,
                    game_log(LS, main_calls=[call(LANGUAGE, 1, "shadow mismatch: the client's "
                                                  "result is no text")]),
                    False, [b_line(LS, LANGUAGE, "{'mismatch': 1}", False, log="LOG"),
                            f"GameLanguage ({lang}): matched in 1 of 2 games -> MISMATCH"]
                    + lang_differs)
            variant("language no Reborn answer", FS,
                    game_log(FS, main_calls=[call(LANGUAGE, 1, "shadow: no Reborn answer, the "
                                                  "manifest has no language")]),
                    False, [b_line(FS, LANGUAGE, "{'no comparison': 1}", False, log="LOG"),
                            f"GameLanguage ({lang}): matched in 1 of 2 games -> MISMATCH",
                            "GameLanguage: no valid comparison in Fallout Shelter (A or B failed "
                            "without a shadow mismatch)",
                            "GameLanguage: three-game condition not met (1 games; only two "
                            "callers recorded)"])
            variant("battery mismatch", CH,
                    game_log(CH, battery_calls=[call(BATTERY, 1, BATTERY_NOTE),
                                                call(BATTERY, 2, "shadow mismatch: client 99, "
                                                     "Reborn 255", ms=30)]),
                    False, [a_line(CH, BATTERY, 2, 2, 2, 0, True, log="LOG"),
                            b_line(CH, BATTERY, "{'match': 1, 'mismatch': 1}", False, log="LOG"),
                            f"InputInit ({inp}): matched in 3 of 3 games -> match",
                            f"BatteryPower ({bat}): matched in 4 of 5 games -> MISMATCH",
                            "BatteryPower: Reborn's answer differs from the official client's in "
                            "Chronigma (shadow mismatch)",
                            "BatteryPower: shadow mismatch; no answer mode"])
            variant("survey of other shadow notes", BB,
                    game_log(BB, other=[
                        "500 ms ThreadId(1) SteamUser020#2 call 1 rcx=0x1 rdx=0x2",
                        "500 ms ThreadId(1) SteamUser020#2 return 1 rax=0x2",
                        "500 ms ThreadId(9) SteamUser020#2 return 1 shadow: no Reborn answer, x",
                        "600 ms ThreadId(1) SteamUtils010#9 return 1 shadow match: client 5, "
                        "Reborn 5"]),
                    True, [f"LOG ({name_of(BB)}) S: other shadow notes: SteamUser020#2 "
                           "{'no comparison': 1}; SteamUtils010#9 {'match': 1}"])
            bad_ch = record(CH, game_log(CH, main_calls=[call(INPUT, 1, "shadow mismatch: client "
                                                              "0, Reborn 1")]))
            expect("Linsips not run, a mismatch in Chronigma",
                   [good[BB], bad_ch, good[HC], good[FS]], False, [
                       "Linsips: no log given, not run this round",
                       b_line(CH, INPUT, "{'mismatch': 1}", False, log=Path(bad_ch).name),
                       f"InputInit ({inp}): matched in 2 of 3 games -> MISMATCH",
                       "InputInit: shadow mismatch; no answer mode",
                       "experiment 52 (not run: Linsips): MISMATCH"])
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
