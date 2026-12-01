"""Experiment 48 (docs/shim/meanings.md, "Experiment 48"): experiment 38's
Steam ID shadow (ADR 0063) extended to SteamUser021 and SteamUser022
position 2, candidate GetSteamID (gaps.md). Experiment 38 confirmed
SteamUser020 and SteamUser023 position 2 as "GetSteamID (experiment 38,
under A1)" with the same proxy code; the proxy compares 021 and 022 too
(crates/shim-observe/src/proxy.rs, the Shadow::SteamId rows), but no game
on those versions was run with rebornd signed in.

Candidate from https://partner.steamgames.com/doc/api/ISteamUser (read
again 2026-12-01, one fetch): 32 functions; only "CSteamID GetSteamID();"
("Gets the Steam ID of the account currently logged into the Steam
client.") returns a class, 24 return a number, bool, enum or handle, 7
return nothing.

Games (tools/shim/games.json, docs/shim/coverage.md; the only recorded
games on these versions apart from Paper Lily, which never got a 0x44d):
  Baldi's Basics Classic Remastered (1712830)                SteamUser021
  HoloCure - Save the Fans! (2420510)                        SteamUser021
  The Thief, the Witch, the Toad, and the Mushroom. (2233770) SteamUser022

What the proxy writes is experiment 38's (038_steam_id_shadow.py): for a
logged call <n> of position 2 on thread <t>

  "<ms> ms ThreadId(<t>) SteamUser02x#2 call <n> ... rdx=0x... (r8, r9, xmm hidden: Steam ID)"
  "<ms> ms ThreadId(<t>) SteamUser02x#2 return <n> rax=0x... xmm0 hidden (Steam ID)"
  "<ms> ms ThreadId(<t>) SteamUser02x#2 return <n> <note>"           (shadow line)

and for a callback 0x44d delivered by Steam_BGetCallback call <n>

  "<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> wrote rdx->[...] ... payload: size 24 sha256 ... first [...]"
  "<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> callback 0x44d bytes 12..20 <note>"

Predictions, per game (experiment 38's, unchanged; V = the game's version):
S   (survey, no verdict) the SteamUser versions with calls of position 2,
    and their counts.
A1  At least one call of V position 2 with a result line.
R   Every call of position 2 (any of SteamUser020..023) with a result line
    returned the address rdx held at the call (rax == rdx).
B1  Every such call has exactly one shadow line after its result line, on
    the same thread; no shadow line of position 2 is without its call;
    every call line has a result line.
C1  Every such shadow line says exactly "shadow match".
A2  At least one 0x44d delivered with a payload of size 24.
B2  Every 0x44d has exactly one "bytes 12..20" line with the same thread
    and call number; none is without its 0x44d.
C2  Every "bytes 12..20" line says exactly "shadow match".
G   Bytes 4..8 of every 0x44d payload are zero.
Z   (survey, no verdict) bytes 20..24 per 0x44d: zero or not; with more
    than one 0x44d, whether all are equal.

"SteamUser part" is A1, R, B1 and C1; "0x44d part" is A2, B2, C2 and G.

Reading, fixed in the plan:
- A log check fails ("rejected": plan time unset, a log given twice, a log
  not recorded by run.sh for one of the three games, a game given twice,
  a log started before PLAN_COMMITTED): nothing is confirmed.
- Otherwise a version is confirmed, "SteamUser02x position 2: GetSteamID
  (experiment 48, under A1)", when every game of that version (021: Baldi's
  Basics and HoloCure; 022: The Thief, the Witch, the Toad, and the
  Mushroom.) has an accepted log and its SteamUser part matches. A version
  whose games are missing or mismatch stays "candidate GetSteamID".
- "experiment 48: match" needs the SteamUser part of all three games.
- SteamUser022 not run: the main session runs The Thief, the Witch, the
  Toad, and the Mushroom. only if its appmanifest says StateFlags 4 (plan,
  pre-run check). If no log of that game is given (and every log given
  belongs to a known game), the script prints "SteamUser022 position 2: not
  run (experiment 48), stays candidate GetSteamID" and decides SteamUser021
  alone from the two other games; the overall line is then "experiment 48
  (SteamUser022 not run): match" or "... MISMATCH".
- The 0x44d part does not decide GetSteamID. It is printed with its own
  verdict as further evidence for experiment 38's 0x44d reading (bytes
  12..20 the account's Steam ID, bytes 4..8 zero), in three more games.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, one log per game.
Freshness (LOOP.md step 4): a log whose start (observelog.start_of) is
earlier than PLAN_COMMITTED is rejected. PLAN_COMMITTED is the committer
time (local, as run.sh writes starts.log) of the commit that holds the
final plan text and this script; it is set in a follow-up commit. While it
is None, every log is rejected.

Never prints register values, payload bytes, digests or the reason text of
a note; only counts, versions, the kind of each note, zero / not zero /
equal, and match/MISMATCH.

Usage: python tools/shim/experiments/048_steam_id_021_022.py <log> <log> [<log>]
       python tools/shim/experiments/048_steam_id_021_022.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder, with LOCALAPPDATA pointed there, through every prediction and
through the log checks of main; no real log and no real starts.log is
read)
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

USER = ("SteamUser020", "SteamUser021", "SteamUser022", "SteamUser023")
STEAM_ID_LINE = "callback 0x44d bytes 12..20 "
BB, HC, TW = 1712830, 2420510, 2233770
# app ID: (name, the SteamUser version it is expected to call)
GAMES = {
    BB: ("Baldi's Basics Classic Remastered", "SteamUser021"),
    HC: ("HoloCure - Save the Fans!", "SteamUser021"),
    TW: ("The Thief, the Witch, the Toad, and the Mushroom.", "SteamUser022"),
}
VERSIONS = ("SteamUser021", "SteamUser022")
PLAN_COMMITTED = datetime(2026, 12, 1, 5, 25, 14)  # commit 98aa2fb on loop/plan-30-steam-id-021-022 (plan after review, local committer time)
MATCH, MISMATCH = "match", "MISMATCH"

METHOD = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
EXPORT = re.compile(r"^(\d+) ms ThreadId\((\d+)\) Steam_BGetCallback return (\d+) (.*)$")


def confirmed(version):
    return f"{version} position 2: GetSteamID (experiment 48, under A1)"


def candidate(version):
    return f"{version} position 2: stays candidate GetSteamID"


def not_run(version):
    return f"{version} position 2: not run (experiment 48), stays candidate GetSteamID"


def kind_of(note):
    """The kind of a shadow note, without any reason text."""
    if note == "shadow match":
        return "match"
    if note == "shadow mismatch":
        return "mismatch"
    if note.startswith("shadow mismatch ("):
        return "mismatch with reason"
    if note.startswith("shadow: no Reborn answer"):
        return "no Reborn answer"
    if note.startswith("shadow: skipped"):
        return "skipped"
    if note == "shadow: no app ID given":
        return "no app ID given"
    if note == "shadow: no worker thread":
        return "no worker thread"
    return "other"


def verdict(ok):
    return MATCH if ok else MISMATCH


def read(lines):
    """The calls of position 2 and the 0x44d callbacks of a log (as in
    experiment 38).

    calls: key (interface, number) -> {"thread", "rdx", "rax", "result",
           "shadows": [(thread, after_result, kind)]}
    callbacks: key (thread, number) -> {"size", "first", "shadows": [kind]}
    and the number of shadow lines without their call / callback."""
    calls, callbacks = {}, {}
    orphans_user = orphans_cb = 0
    for raw in lines:
        line = observelog.clean(raw)
        m = METHOD.match(line)
        if m:
            _, thread, interface, pos, what, number, rest = m.groups()
            if interface not in USER or int(pos) != 2:
                continue
            key = (interface, int(number))
            if what == "call":
                calls[key] = {"thread": int(thread), "rdx": observelog.register("rdx", rest),
                              "rax": None, "result": False, "shadows": []}
                continue
            call = calls.get(key)
            if rest.startswith("shadow"):
                if call is None:
                    orphans_user += 1
                else:
                    call["shadows"].append((int(thread), call["result"], kind_of(rest)))
            elif call is not None and rest.startswith("rax"):
                call["result"] = True
                call["rax"] = observelog.register("rax", rest)
            continue
        m = EXPORT.match(line)
        if not m:
            continue
        _, thread, number, rest = m.groups()
        key = (int(thread), int(number))
        if rest.startswith("wrote "):
            h = observelog.header(observelog.Export(0, int(thread), "Steam_BGetCallback",
                                                    "wrote", int(number), rest))
            if h is not None and h.u32(4) == 0x44d:
                callbacks[key] = {"size": h.payload_size, "first": h.payload_first, "shadows": []}
        elif rest.startswith(STEAM_ID_LINE):
            note = rest[len(STEAM_ID_LINE):]
            if key in callbacks:
                callbacks[key]["shadows"].append(kind_of(note))
            else:
                orphans_cb += 1
    return calls, callbacks, orphans_user, orphans_cb


def check(lines, label, expected):
    """Every prediction for one log; returns (SteamUser part, 0x44d part)
    as lists of verdicts."""
    calls, callbacks, orphans_user, orphans_cb = read(lines)
    print(f"{label} S: calls of position 2 {dict(sorted(Counter(k[0] for k in calls).items()))}")

    returned = {k: c for k, c in calls.items() if c["result"]}
    on_expected = sum(1 for k in returned if k[0] == expected)
    ok_a1 = on_expected >= 1
    print(f"{label} A1: {on_expected} calls of {expected} #2 with a result line -> {verdict(ok_a1)}")

    same = sum(1 for c in returned.values() if c["rax"] is not None and c["rax"] == c["rdx"])
    ok_r = bool(returned) and same == len(returned)
    print(f"{label} R: {same} of {len(returned)} calls returned the address rdx held -> {verdict(ok_r)}")

    unreturned = len(calls) - len(returned)
    good = sum(1 for c in returned.values()
               if len(c["shadows"]) == 1 and c["shadows"][0][0] == c["thread"] and c["shadows"][0][1])
    ok_b1 = bool(returned) and good == len(returned) and orphans_user == 0 and unreturned == 0
    print(f"{label} B1: {good} of {len(returned)} calls with exactly one shadow line after the result "
          f"on the same thread, {orphans_user} shadow lines without a call, "
          f"{unreturned} calls without a result line -> {verdict(ok_b1)}")

    kinds = Counter(kind for c in calls.values() for (_, _, kind) in c["shadows"])
    ok_c1 = ok_b1 and set(kinds) == {"match"}
    print(f"{label} C1: shadow notes {dict(sorted(kinds.items()))} -> {verdict(ok_c1)}")

    sized = [cb for cb in callbacks.values() if cb["size"] == 24]
    ok_a2 = len(sized) >= 1
    print(f"{label} A2: {len(callbacks)} callbacks 0x44d, {len(sized)} with payload size 24 -> {verdict(ok_a2)}")

    good_cb = sum(1 for cb in callbacks.values() if len(cb["shadows"]) == 1)
    ok_b2 = bool(callbacks) and good_cb == len(callbacks) and orphans_cb == 0
    print(f"{label} B2: {good_cb} of {len(callbacks)} callbacks with exactly one bytes 12..20 line, "
          f"{orphans_cb} lines without a callback -> {verdict(ok_b2)}")

    cb_kinds = Counter(kind for cb in callbacks.values() for kind in cb["shadows"])
    ok_c2 = ok_b2 and set(cb_kinds) == {"match"}
    print(f"{label} C2: bytes 12..20 notes {dict(sorted(cb_kinds.items()))} -> {verdict(ok_c2)}")

    firsts = [cb["first"] for cb in callbacks.values()]
    readable = [f for f in firsts if f is not None and len(f) >= 24]
    zero48 = sum(1 for f in readable if f[4:8] == bytes(4))
    ok_g = bool(callbacks) and len(readable) == len(firsts) and zero48 == len(readable)
    print(f"{label} G: bytes 4..8 zero in {zero48} of {len(firsts)} callbacks "
          f"({len(firsts) - len(readable)} without 24 logged bytes) -> {verdict(ok_g)}")

    tails = [f[20:24] for f in readable]
    shown = ["zero" if t == bytes(4) else "not zero" for t in tails]
    equal = "n/a (fewer than two)" if len(tails) < 2 else ("yes" if len(set(tails)) == 1 else "no")
    print(f"{label} Z: bytes 20..24 per callback {shown}; all equal: {equal}")

    return [ok_a1, ok_r, ok_b1, ok_c1], [ok_a2, ok_b2, ok_c2, ok_g]


def main(paths):
    """Checks the logs; prints the verdicts and the reading per version;
    returns True if experiment 48 matched (SteamUser part in every game that
    was expected to run, no log rejected). SteamUser022 counts as not run
    when no log of its game is given and every log given belongs to a known
    game (plan, pre-run check of StateFlags)."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    accepted, seen, given = {}, set(), set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        given.add(app)
        if app not in GAMES or app in accepted:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            rejected = True
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            rejected = True
            continue
        accepted[app] = path
    skipped = TW not in given and None not in given
    expected = {app for app in GAMES if not (skipped and app == TW)}
    if skipped:
        print(f"{GAMES[TW][0]}: no log given, SteamUser022 not run this round")
    if set(accepted) != expected:
        print(f"{len(accepted)} of {len(expected)} games with an accepted log -> MISMATCH")
    results = {}
    for app in GAMES:
        if app not in accepted:
            continue
        game, version = GAMES[app]
        label = f"{Path(accepted[app]).name} ({game})"
        with open(accepted[app], encoding="utf-8", errors="replace") as lines:
            user, callback = check(lines, label, version)
        results[app] = (all(user), all(callback))
        print(f"{label}: SteamUser part {verdict(all(user))}, 0x44d part {verdict(all(callback))}")
    complete = not rejected and set(results) == expected
    user_ok = complete and all(r[0] for r in results.values())
    print("SteamUser part:", verdict(user_ok))
    print("0x44d part:", verdict(complete and all(r[1] for r in results.values())))
    print("experiment 48 (SteamUser022 not run):" if skipped else "experiment 48:", verdict(user_ok))
    for version in VERSIONS:
        if skipped and version == GAMES[TW][1]:
            print(not_run(version))
            continue
        apps = [app for app, (_, v) in GAMES.items() if v == version]
        ok = not rejected and all(app in results and results[app][0] for app in apps)
        print(confirmed(version) if ok else candidate(version))
    return user_ok


# --- self-check -------------------------------------------------------------

def payload(rest48=b"\0\0\0\0", tail=b"\0\0\0\0"):
    """A made-up step-4d payload note of a 0x44d (app 1, EResult 1, made-up
    bytes 12..20)."""
    body = (1).to_bytes(4, "little") + rest48 + (1).to_bytes(4, "little") + b"\xee" * 8 + tail
    groups = " ".join(body[i:i + 4].hex() for i in range(0, 24, 4))
    return f"payload: size 24 sha256 {'0' * 64} first [{groups}]"


def callback_header():
    words = [1, 0x44d, 0x1000, 0, 24, 0]
    return "[" + " ".join(w.to_bytes(4, "little").hex() for w in words) + "]"


OK = "shadow match"


def made_up_log(version, user=None, callbacks=None, extra=()):
    """Lines of a made-up proxy log. `user`: per call of `version` position
    2 a tuple (same, note, shadow thread, returned): `same` whether rax is
    the rdx of the call, `note` the shadow line or None, the thread of the
    shadow line, and whether a result line is written. `callbacks`: per
    0x44d a tuple (payload note, bytes 12..20 note or None). Values are
    small made-up numbers, not recordings."""
    user = [(True, OK, 1, True)] if user is None else user
    callbacks = [(payload(), OK)] if callbacks is None else callbacks
    out = []
    for n, (same, note, thread, returned) in enumerate(user, 1):
        p = f"{n} ms ThreadId(1) {version}#2"
        out.append(f"{p} call {n} rcx=0x1 rdx=0x2000 (r8, r9, xmm hidden: Steam ID)")
        if returned:
            out.append(f"{p} return {n} rax=0x{0x2000 if same else 0x3000:x} xmm0 hidden (Steam ID)")
        if note:
            out.append(f"{n} ms ThreadId({thread}) {version}#2 return {n} {note}")
    for n, (body, note) in enumerate(callbacks, 1):
        p = f"{100 + n} ms ThreadId(1) Steam_BGetCallback return {n}"
        out.append(f"{p} wrote rdx->{callback_header()} r8->[00000000] {body}")
        out.append(f"{p} callback 0x44d shadow match")
        if note:
            out.append(f"{p} {STEAM_ID_LINE}{note}")
    out.extend(extra)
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

            def record(name, app, at, lines):
                """Writes a log and its start and log lines; returns its path."""
                (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
                starts.append(f"{at} start {app}")
                starts.append(f"{at[:-2]}{int(at[-2:]) + 30:02d} log {app} {name}")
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

            bb = record("observe-101.log", BB, "2030-01-01 10:00:00", made_up_log("SteamUser021"))
            hc = record("observe-102.log", HC, "2030-01-01 10:03:00", made_up_log("SteamUser021"))
            tw = record("observe-103.log", TW, "2030-01-01 10:06:00", made_up_log("SteamUser022"))
            early = record("observe-104.log", TW, "2029-12-31 09:00:00", made_up_log("SteamUser022"))
            other = record("observe-105.log", 332950, "2030-01-01 10:09:00", made_up_log("SteamUser020"))
            unlisted = folder / "observe-106.log"
            unlisted.write_text("\n".join(made_up_log("SteamUser022")) + "\n", encoding="utf-8")
            three = [bb, hc, tw]
            nothing = ["experiment 48: MISMATCH", "SteamUser part: MISMATCH", "0x44d part: MISMATCH",
                       candidate("SteamUser021"), candidate("SteamUser022")]
            everything = ["experiment 48: match", "SteamUser part: match", "0x44d part: match",
                          confirmed("SteamUser021"), confirmed("SteamUser022")]

            PLAN_COMMITTED = None
            expect("plan time not set", three, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH",
                "observe-101.log (Baldi's Basics Classic Remastered): started 2030-01-01 10:00:00, "
                "before the plan commit None -> MISMATCH",
                "observe-102.log (HoloCure - Save the Fans!): started 2030-01-01 10:03:00, "
                "before the plan commit None -> MISMATCH",
                "observe-103.log (The Thief, the Witch, the Toad, and the Mushroom.): started "
                "2030-01-01 10:06:00, before the plan commit None -> MISMATCH",
                "0 of 3 games with an accepted log -> MISMATCH"] + nothing)

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all three fresh and matching", three, True, [
                "observe-101.log (Baldi's Basics Classic Remastered) S: calls of position 2 {'SteamUser021': 1}",
                "observe-101.log (Baldi's Basics Classic Remastered) A1: 1 calls of SteamUser021 #2 "
                "with a result line -> match",
                "observe-103.log (The Thief, the Witch, the Toad, and the Mushroom.) A1: 1 calls of "
                "SteamUser022 #2 with a result line -> match",
                "observe-103.log (The Thief, the Witch, the Toad, and the Mushroom.) C1: shadow notes "
                "{'match': 1} -> match",
                "observe-102.log (HoloCure - Save the Fans!): SteamUser part match, 0x44d part match"]
                + everything)
            expect("duplicate log", three + [bb], False, ["a log was given twice -> MISMATCH",
                   "experiment 48: MISMATCH", "SteamUser part: MISMATCH", "0x44d part: MISMATCH",
                   candidate("SteamUser021"), candidate("SteamUser022")])
            expect("wrong game", three + [other], False, [
                "observe-105.log: game 332950 not expected or given twice -> MISMATCH"] + nothing)
            expect("game given twice", three + [early], False, [
                "observe-104.log: game 2233770 not expected or given twice -> MISMATCH"] + nothing)
            expect("too early", [bb, hc, early], False, [
                "observe-104.log (The Thief, the Witch, the Toad, and the Mushroom.): started "
                "2029-12-31 09:00:00, before the plan commit 2030-01-01 09:00:00 -> MISMATCH",
                "2 of 3 games with an accepted log -> MISMATCH"] + nothing)
            expect("not in starts.log", [bb, hc, str(unlisted)], False, [
                "observe-106.log: game None not expected or given twice -> MISMATCH",
                "2 of 3 games with an accepted log -> MISMATCH"] + nothing)
            skip = "The Thief, the Witch, the Toad, and the Mushroom.: no log given, SteamUser022 not run this round"
            expect("SteamUser022 not run, SteamUser021 matching", [bb, hc], True, [
                skip, "experiment 48 (SteamUser022 not run): match", "SteamUser part: match",
                "0x44d part: match", confirmed("SteamUser021"), not_run("SteamUser022")])
            hc_bad = record("observe-301.log", HC, "2030-01-03 10:00:00",
                            made_up_log("SteamUser021", user=[(True, "shadow mismatch", 1, True)]))
            expect("SteamUser022 not run, SteamUser021 mismatch", [bb, hc_bad], False, [
                skip, "observe-301.log (HoloCure - Save the Fans!) C1: shadow notes {'mismatch': 1} -> MISMATCH",
                "observe-301.log (HoloCure - Save the Fans!): SteamUser part MISMATCH, 0x44d part match",
                "experiment 48 (SteamUser022 not run): MISMATCH", "SteamUser part: MISMATCH",
                "0x44d part: match", candidate("SteamUser021"), not_run("SteamUser022")])
            expect("SteamUser022 not run, a SteamUser021 game missing", [bb], False, [
                skip, "1 of 2 games with an accepted log -> MISMATCH",
                "experiment 48 (SteamUser022 not run): MISMATCH", "SteamUser part: MISMATCH",
                "0x44d part: MISMATCH", candidate("SteamUser021"), not_run("SteamUser022")])
            expect("one SteamUser021 game missing", [bb, tw], False, [
                "2 of 3 games with an accepted log -> MISMATCH",
                "experiment 48: MISMATCH", "SteamUser part: MISMATCH", "0x44d part: MISMATCH",
                candidate("SteamUser021"), confirmed("SteamUser022")])

            # The predictions, each on a log of its own for one game (the
            # other two good). LOG stands for the label of that log.
            def variant(case, app, final, minute, exact, **kwargs):
                version = GAMES[app][1]
                path = record(f"observe-2{minute:02d}.log", app, f"2030-01-02 10:{minute:02d}:00",
                              made_up_log(kwargs.pop("version", version), **kwargs))
                label = f"{Path(path).name} ({GAMES[app][0]})"
                paths = {BB: bb, HC: hc, TW: tw}
                paths[app] = path
                expect(case, [paths[BB], paths[HC], paths[TW]], final,
                       [line.replace("LOG", label) for line in exact])

            user_miss_021 = ["experiment 48: MISMATCH", "SteamUser part: MISMATCH", "0x44d part: match",
                             candidate("SteamUser021"), confirmed("SteamUser022")]
            user_miss_022 = ["experiment 48: MISMATCH", "SteamUser part: MISMATCH", "0x44d part: match",
                             confirmed("SteamUser021"), candidate("SteamUser022")]
            cb_miss = ["experiment 48: match", "SteamUser part: match", "0x44d part: MISMATCH",
                       confirmed("SteamUser021"), confirmed("SteamUser022")]

            variant("two calls on SteamUser021", HC, True, 1, [
                "LOG S: calls of position 2 {'SteamUser021': 2}",
                "LOG R: 2 of 2 calls returned the address rdx held -> match"] + everything,
                user=[(True, OK, 1, True), (True, OK, 1, True)])
            variant("wrong version (021 instead of 022)", TW, False, 2, [
                "LOG S: calls of position 2 {'SteamUser021': 1}",
                "LOG A1: 0 calls of SteamUser022 #2 with a result line -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_022,
                version="SteamUser021")
            variant("result not rdx", BB, False, 3, [
                "LOG R: 0 of 1 calls returned the address rdx held -> MISMATCH",
                "LOG C1: shadow notes {'mismatch with reason': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                user=[(False, "shadow mismatch (result is not the address rdx held)", 1, True)])
            variant("Steam ID mismatch", TW, False, 4, [
                "LOG C1: shadow notes {'mismatch': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_022,
                user=[(True, "shadow mismatch", 1, True)])
            variant("older rebornd", HC, False, 5, [
                "LOG C1: shadow notes {'no Reborn answer': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                user=[(True, "shadow: no Reborn answer (rebornd speaks protocol 0.4, the comparison "
                       "needs 0.5)", 1, True)])
            variant("skipped, worker busy", HC, False, 6, [
                "LOG C1: shadow notes {'skipped': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                user=[(True, "shadow: skipped, worker busy", 1, True)])
            variant("no shadow line", BB, False, 7, [
                "LOG B1: 0 of 1 calls with exactly one shadow line after the result on the same thread, "
                "0 shadow lines without a call, 0 calls without a result line -> MISMATCH",
                "LOG C1: shadow notes {} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                user=[(True, None, 1, True)])
            variant("shadow line on another thread", TW, False, 8, [
                "LOG B1: 0 of 1 calls with exactly one shadow line after the result on the same thread, "
                "0 shadow lines without a call, 0 calls without a result line -> MISMATCH",
                "LOG C1: shadow notes {'match': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_022,
                user=[(True, OK, 2, True)])
            variant("call without a result line", HC, False, 9, [
                "LOG A1: 1 calls of SteamUser021 #2 with a result line -> match",
                "LOG B1: 1 of 1 calls with exactly one shadow line after the result on the same thread, "
                "0 shadow lines without a call, 1 calls without a result line -> MISMATCH",
                "LOG C1: shadow notes {'match': 2} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                user=[(True, OK, 1, True), (True, OK, 1, False)])
            variant("shadow line without its call", BB, False, 10, [
                "LOG B1: 1 of 1 calls with exactly one shadow line after the result on the same thread, "
                "1 shadow lines without a call, 0 calls without a result line -> MISMATCH",
                "LOG C1: shadow notes {'match': 1} -> MISMATCH",
                "LOG: SteamUser part MISMATCH, 0x44d part match"] + user_miss_021,
                extra=["900 ms ThreadId(1) SteamUser021#2 return 77 shadow match"])
            variant("bytes 12..20 mismatch", TW, True, 11, [
                "LOG C2: bytes 12..20 notes {'mismatch': 1} -> MISMATCH",
                "LOG: SteamUser part match, 0x44d part MISMATCH"] + cb_miss,
                callbacks=[(payload(), "shadow mismatch")])
            variant("0x44d without its line", BB, True, 12, [
                "LOG B2: 0 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a "
                "callback -> MISMATCH",
                "LOG C2: bytes 12..20 notes {} -> MISMATCH",
                "LOG: SteamUser part match, 0x44d part MISMATCH"] + cb_miss,
                callbacks=[(payload(), None)])
            variant("no 0x44d", HC, True, 13, [
                "LOG A2: 0 callbacks 0x44d, 0 with payload size 24 -> MISMATCH",
                "LOG B2: 0 of 0 callbacks with exactly one bytes 12..20 line, 0 lines without a "
                "callback -> MISMATCH",
                "LOG C2: bytes 12..20 notes {} -> MISMATCH",
                "LOG G: bytes 4..8 zero in 0 of 0 callbacks (0 without 24 logged bytes) -> MISMATCH",
                "LOG: SteamUser part match, 0x44d part MISMATCH"] + cb_miss,
                callbacks=[])
            variant("bytes 4..8 not zero", TW, True, 14, [
                "LOG G: bytes 4..8 zero in 0 of 1 callbacks (0 without 24 logged bytes) -> MISMATCH",
                "LOG: SteamUser part match, 0x44d part MISMATCH"] + cb_miss,
                callbacks=[(payload(rest48=b"\1\0\0\0"), OK)])
            variant("two 0x44d, bytes 20..24 differ", BB, True, 15, [
                "LOG Z: bytes 20..24 per callback ['zero', 'not zero']; all equal: no"] + everything,
                callbacks=[(payload(), OK), (payload(tail=b"\1\2\3\4"), OK)])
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
