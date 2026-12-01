"""Experiment 38 (docs/shim/meanings.md, "Experiment 38", loop iteration
19; ADR 0063): the Steam ID shadow.

- SteamUser part: SteamUser020..023 position 2, candidate GetSteamID. The
  proxy checks that the result is the address rdx held, reads the 8 bytes
  there, and rebornd says whether their SHA-256 is that of the account's
  own Steam ID.
- 0x44d part: callback 0x44d (UserStatsReceived_t, experiment 21). The
  proxy sends the SHA-256 of payload bytes 12..20 to rebornd the same way;
  bytes 4..8 and 20..24 are read here from the payload the proxy already
  logs locally (ADR 0050), and printed only as zero / not zero / equal.

Games: Dark Deception (332950, SteamUser020), Gravitas (1067310,
SteamUser020) and A Park Full of Cats (2610090, SteamUser023); each got
exactly one 0x44d per recorded run.

What the proxy writes (crates/shim-observe/src/proxy.rs, observe_method,
observe_return, answer_asks; daemon.rs, compare_steam_id), for a logged
call <n> on thread <t>:

  "<ms> ms ThreadId(<t>) SteamUser02x#2 call <n> ... rdx=0x... (r8, r9, xmm hidden: Steam ID)"
  "<ms> ms ThreadId(<t>) SteamUser02x#2 return <n> rax=0x... xmm0 hidden (Steam ID)"
  "<ms> ms ThreadId(<t>) SteamUser02x#2 return <n> <note>"           (shadow line)

and for a callback 0x44d delivered by Steam_BGetCallback call <n>:

  "<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> wrote rdx->[...] ... payload: size 24 sha256 ... first [...]"
  "<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> callback 0x44d <note>"              (stats shadow, experiment 30)
  "<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> callback 0x44d bytes 12..20 <note>" (this shadow)

where <note> is "shadow match", "shadow mismatch", "shadow mismatch
(<why>)", "shadow: no Reborn answer (<why>)", "shadow: skipped, <why>",
"shadow: no app ID given" or "shadow: no worker thread".

Predictions, per game:
S   (survey, no verdict) the SteamUser versions with calls of position 2,
    and their counts.
A1  At least one call of position 2 on the game's expected version with
    a result line.
R   Every call of position 2 (any of the four versions) with a result
    line returned the address rdx held at the call (rax == rdx).
B1  Every such call has exactly one shadow line after its result line, on
    the same thread; no shadow line of position 2 is without its call;
    every call line has a result line.
C1  Every such shadow line says exactly "shadow match".
A2  At least one 0x44d delivered with a payload of size 24.
B2  Every 0x44d has exactly one "bytes 12..20" shadow line with the same
    thread and call number after it; none is without its 0x44d.
C2  Every "bytes 12..20" shadow line says exactly "shadow match".
G   Bytes 4..8 of every 0x44d payload are zero (bytes 0..8 then read as
    one 64-bit number equal to the app ID in bytes 0..4).
Z   (survey, no verdict) bytes 20..24 per 0x44d: zero or not; with more
    than one 0x44d, whether all are equal.

"SteamUser part" is A1, R, B1 and C1; "0x44d part" is A2, B2, C2 and G.
Experiment 38 matches when all three games match both parts.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the three games, one log per game.
Freshness (LOOP.md step 4): a log whose start (observelog.start_of) is
earlier than PLAN_COMMITTED is rejected. PLAN_COMMITTED is the committer
time (local, as run.sh writes starts.log) of the commit that holds the
final plan text; it is set in a follow-up commit. While it is None, every
log is rejected.

Never prints file names other than the log's, register values, payload
bytes, digests or the reason text of a note; only counts, versions, the
kind of each note, zero / not zero / equal, and match/MISMATCH.

Usage: python tools/shim/experiments/038_steam_id_shadow.py <log> <log> <log>
       python tools/shim/experiments/038_steam_id_shadow.py --self-check
(the second runs made-up logs through the predictions, no file is read)
"""
import re
import sys
from collections import Counter
from datetime import datetime  # noqa: F401  (for PLAN_COMMITTED)
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

USER = ("SteamUser020", "SteamUser021", "SteamUser022", "SteamUser023")
STEAM_ID_LINE = "callback 0x44d bytes 12..20 "
# app ID: (name, the SteamUser version it is expected to call)
GAMES = {
    332950: ("Dark Deception", "SteamUser020"),
    1067310: ("Gravitas", "SteamUser020"),
    2610090: ("A Park Full of Cats", "SteamUser023"),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 2, 38, 39)  # commit a3d12e1 on loop/plan-19-getsteamid (account check fails closed; earlier runs had another account signed in), local committer time

METHOD = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
EXPORT = re.compile(r"^(\d+) ms ThreadId\((\d+)\) Steam_BGetCallback return (\d+) (.*)$")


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
    return "match" if ok else "MISMATCH"


def read(lines):
    """The calls of position 2 and the 0x44d callbacks of a log.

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
    """Every prediction for one log; returns (user part, 0x44d part) as
    lists of verdicts."""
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


def self_check():
    """Made-up logs through check(); prints nothing about real logs."""
    def payload(rest48=b"\0\0\0\0", tail=b"\0\0\0\0"):
        body = (1).to_bytes(4, "little") + rest48 + (1).to_bytes(4, "little") + b"\xee" * 8 + tail
        groups = " ".join(body[i:i + 4].hex() for i in range(0, 24, 4))
        return f"payload: size 24 sha256 {'0' * 64} first [{groups}]"

    def header():
        words = [1, 0x44d, 0x1000, 0, 24, 0]
        return "[" + " ".join(w.to_bytes(4, "little").hex() for w in words) + "]"

    def log(user, callbacks, version="SteamUser020"):
        out = []
        for n, (same, note) in enumerate(user, 1):
            p = f"{n} ms ThreadId(1) {version}#2"
            out.append(f"{p} call {n} rcx=0x1 rdx=0x2000 (r8, r9, xmm hidden: Steam ID)")
            out.append(f"{p} return {n} rax=0x{0x2000 if same else 0x3000:x} xmm0 hidden (Steam ID)")
            if note:
                out.append(f"{p} return {n} {note}")
        for n, (body, note) in enumerate(callbacks, 1):
            p = f"{100 + n} ms ThreadId(1) Steam_BGetCallback return {n}"
            out.append(f"{p} wrote rdx->{header()} r8->[00000000] {body}")
            out.append(f"{p} callback 0x44d shadow match")
            if note:
                out.append(f"{p} {STEAM_ID_LINE}{note}")
        return out

    ok = "shadow match"
    good_cb = [(payload(), ok)]
    cases = [
        ("all match", log([(True, ok), (True, ok)], good_cb), "SteamUser020",
         ([True] * 4, [True] * 4)),
        ("on 023", log([(True, ok)], good_cb, "SteamUser023"), "SteamUser023",
         ([True] * 4, [True] * 4)),
        ("wrong version", log([(True, ok)], good_cb, "SteamUser021"), "SteamUser020",
         ([False, True, True, True], [True] * 4)),
        ("result not rdx", log([(False, "shadow mismatch (result is not the address rdx held)")], good_cb),
         "SteamUser020", ([True, False, True, False], [True] * 4)),
        ("steam id mismatch", log([(True, "shadow mismatch")], good_cb), "SteamUser020",
         ([True, True, True, False], [True] * 4)),
        ("older rebornd", log([(True, "shadow: no Reborn answer (rebornd speaks protocol 0.4, the comparison needs 0.5)")],
                              good_cb), "SteamUser020", ([True, True, True, False], [True] * 4)),
        ("no shadow line", log([(True, None)], good_cb), "SteamUser020",
         ([True, True, False, False], [True] * 4)),
        ("callback mismatch", log([(True, ok)], [(payload(), "shadow mismatch")]), "SteamUser020",
         ([True] * 4, [True, True, False, True])),
        ("callback without line", log([(True, ok)], [(payload(), None)]), "SteamUser020",
         ([True] * 4, [True, False, False, True])),
        ("bytes 4..8 not zero", log([(True, ok)], [(payload(rest48=b"\1\0\0\0"), ok)]), "SteamUser020",
         ([True] * 4, [True, True, True, False])),
        ("no callback", log([(True, ok)], []), "SteamUser020",
         ([True] * 4, [False, False, False, False])),
        ("two callbacks, tails differ", log([(True, ok)], [(payload(), ok), (payload(tail=b"\1\2\3\4"), ok)]),
         "SteamUser020", ([True] * 4, [True] * 4)),
    ]
    failed = 0
    for name, lines, version, expected in cases:
        got = check(lines, f"self-check '{name}'", version)
        if (got[0], got[1]) != expected:
            failed += 1
            print(f"self-check '{name}': got {got}, expected {expected} -> MISMATCH")
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


def main(paths):
    verdicts, seen = [], set()
    parts = {"SteamUser": [], "0x44d": []}
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        verdicts.append(False)
    if len({Path(p).resolve() for p in paths}) != len(paths):
        print("a log was given twice -> MISMATCH")
        verdicts.append(False)
    for path in paths:
        name, app = Path(path).name, observelog.app_of(path)
        if app not in GAMES or app in seen:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            verdicts.append(False)
            continue
        game, version = GAMES[app]
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({game}): started {started}, before the plan commit {PLAN_COMMITTED} -> MISMATCH")
            verdicts.append(False)
            continue
        seen.add(app)
        label = f"{name} ({game})"
        with open(path, encoding="utf-8", errors="replace") as lines:
            user, callback = check(lines, label, version)
        print(f"{label}: SteamUser part {verdict(all(user))}, 0x44d part {verdict(all(callback))}")
        parts["SteamUser"].extend(user)
        parts["0x44d"].extend(callback)
    complete = seen == set(GAMES)
    if not complete:
        print(f"{len(set(GAMES) - seen)} of the three games have no accepted log -> MISMATCH")
    clean = complete and all(verdicts)
    for part, results in parts.items():
        print(f"{part} part:", verdict(clean and bool(results) and all(results)))
    print("experiment 38:", verdict(clean and all(parts["SteamUser"]) and all(parts["0x44d"])))


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    main(sys.argv[1:])
