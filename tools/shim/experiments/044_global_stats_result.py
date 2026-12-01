"""Experiment 44 (docs/shim/meanings.md, "Experiment 44", loop iteration
27): STEAMUSERSTATS_INTERFACE_VERSION013 position 37, narrowed to
RequestGlobalStats, RequestGlobalAchievementPercentages or
AttachLeaderboardUGC (https://partner.steamgames.com/doc/api/ISteamUserStats,
read 2026-12-01).

Two reads on the plan's branch (crates/shim-observe, ADR 0053 and ADR 0056
decision 1):

  R1  after a logged Steam_GetAPICallResult whose size (low 32 bits of r9)
      is 16 and whose result's lowest byte is 1, the first 16 bytes of the
      call result the official client wrote at r8:
        "<ms> ms ThreadId(<t>) Steam_GetAPICallResult return <n> after r8->[aabbccdd ...]"
  R2  after each logged call of 013 position 39, the first 16 bytes at the
      address r8 held ("... VERSION013#39 return <n> after r8->[...]").

Games and runs (tools/shim/games.json): Coin Maker Simulator Demo
(5191630) two consecutive runs (A and B), Bongo Cat (3419430) one run. No
input.

Checks (P = 013 position 37; "a result" of a call of P with handle h: the
SteamAPICallCompleted_t callback 703 (0x2bf, experiment 22) whose payload
starts with h, and the Steam_GetAPICallResult call with rdx = h):

C0  (every log) every STEAMUSERSTATS position has fewer than 50 logged
    calls and Steam_GetAPICallResult fewer than 50 (the proxy logs the
    first 50 one by one). For the two Coin Maker runs: their starts in
    starts.log differ and no other start of the game lies between them.
C1  (every log) P is called; every call returns a value with non-zero
    upper 32 bits (a call handle, A1) and has no register text. Every call
    of P except at most the last of the log has a complete result: exactly
    one callback 703 for h with payload size 16, a callback number N and a
    size 16 in its first bytes, and a Steam_GetAPICallResult with rdx = h,
    size 16, result 1 and an R1 line. At least one complete result; one N
    in the log.
C2  (every log) bytes 0..8 of every R1 result, as a little-endian number,
    are the log's app ID (the game ID; experiment 21 found the app ID there
    in UserStatsReceived_t), and bytes 8..12 a non-zero value below
    0x10000 (a result code).
C3  (every log) no STEAMUSERSTATS call before the first call of P has a
    register text (FindLeaderboard, position 22, and
    FindOrCreateLeaderboard take a name; the page makes one of them a
    prerequisite of AttachLeaderboardUGC).
C4  (every log) rdx of every call of P is at most 60 (RequestGlobalStats
    takes nHistoryDays, "The limit is 60").
B1  (Coin Maker, each run) every STEAMUSERSTATS call is one of 013
    positions 22, 37 and 39. Position 39 is called at least 3 times; every
    call has a text at rdx (the same text in every call of the run), no
    text at r8, an r8 of at least 0x10000 with non-zero upper 32 bits, r9
    = 0, result 1 and an R2 line; between the start of the log or the
    previous call of 39 and each call of 39 lies an R1 line of a complete
    result of P.
B2  (Coin Maker; either run) at least one call of 39 whose R2 byte 0 is
    neither 0 nor 1 and whose bytes 0..4, read as a little-endian float32,
    are neither 0 nor in [1e-7, 100] (no achievement flag, no percentage
    of players): "match"; else "not decided".
B3  (Coin Maker; either run) at one address in r8, two calls of 39 whose
    R2 bytes 0..4 differ, with no logged call (method or entry point)
    between them that got that address in rdx, r8 or r9: "match"; else
    "not decided".
Across logs: the callback number N is the same in all three logs.

Reading (fixed in meanings.md before the runs): C0 to C4 match in every
log with one N: AttachLeaderboardUGC is ruled out. B1 must match in both
Coin Maker runs (else MISMATCH). C0 to C4 and B1 to B3 match:
RequestGlobalStats is confirmed (position 39 returning 1 is then
GetGlobalStat, which the page lets return true only after
RequestGlobalStats returned successfully, and 37 and 22 are the only
calls before it that return a call handle). Only B2 or B3 (or both) not
decided: the row stays narrowed to RequestGlobalStats or
RequestGlobalAchievementPercentages.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, as many logs per game as
named above. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text; it is set in a follow-up
commit. While it is None, every log is rejected.

Never prints a name, a byte, an address, a handle or a register value;
only counts, yes/no and match / not decided / MISMATCH.

Usage: python tools/shim/experiments/044_global_stats_result.py <log>...
       python tools/shim/experiments/044_global_stats_result.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder through every check and through the log checks of main)
"""
import contextlib
import io
import math
import os
import re
import struct
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

V13 = "STEAMUSERSTATS_INTERFACE_VERSION013"
STATS = "STEAMUSERSTATS_INTERFACE_VERSION"
GAR = "Steam_GetAPICallResult"
COMPLETED = 0x2BF  # SteamAPICallCompleted_t, experiment 22
LOG_FIRST = 50  # crates/shim-observe/src/proxy.rs, LOG_FIRST
P, GETTER, FIND = 37, 39, 22

CM, BC = 5191630, 3419430
# app ID: (name, runs)
GAMES = {
    CM: ("Coin Maker Simulator Demo", 2),
    BC: ("Bongo Cat", 1),
}
# commit ab00d3b on loop/plan-27-userstats-37 (plan after review, local committer time)
PLAN_COMMITTED = datetime(2026, 12, 1, 4, 40, 24)

AFTER = re.compile(r"after r8->\[([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8})\]")
MATCH, UNDECIDED, MISMATCH = "match", "not decided", "MISMATCH"


def verdict(ok):
    return MATCH if ok else MISMATCH


def after_bytes(texts):
    """The 16 bytes of an "after r8" line among `texts`, or None."""
    for text in texts:
        m = AFTER.fullmatch(text)
        if m:
            return bytes.fromhex("".join(m.groups()))
    return None


def pointer(value):
    """An address a game passes for a function to write through, with
    non-zero upper 32 bits (no 8- to 32-bit value, A1)."""
    return value is not None and value >= 0x10000 and value >> 32 != 0


class Log:
    """The calls, entry point lines and results of one log, in line order."""

    def __init__(self, path):
        self.calls = observelog.calls(path)
        self.exports = observelog.exports(path)
        call_at, export_at = [], []
        for at, raw in enumerate(open(path, encoding="utf-8", errors="replace")):
            line = observelog.clean(raw)
            m = observelog.LINE.match(line)
            if m and m.group(4) == "call" and "answered by Reborn" not in m.group(6):
                call_at.append(at)
            if observelog.EXPORT.match(line):
                export_at.append(at)
        for c, at in zip(self.calls, call_at):
            c.at = at
        for e, at in zip(self.exports, export_at):
            e.at = at
        # Steam_GetAPICallResult calls by number: call line, result, R1 bytes.
        self.gar = {}
        for e in self.exports:
            if e.name != GAR:
                continue
            g = self.gar.setdefault(e.number, {"call": None, "rax": None, "bytes": None, "after_at": None})
            if e.kind == "call":
                g["call"] = e
            elif e.rest.startswith("rax="):
                g["rax"] = e.reg("rax")
            elif e.rest.startswith("after r8"):
                g["bytes"] = after_bytes([e.rest])
                g["after_at"] = e.at
        # Payloads of callback 703: (handle, number, size, payload size).
        self.completed = []
        for e in self.exports:
            h = observelog.header(e) if e.kind == "wrote" else None
            if h is None or h.u32(4) != COMPLETED:
                continue
            first = h.payload_first or b""
            if len(first) >= 16:
                handle, number, size = struct.unpack("<QII", first[:16])
                self.completed.append((handle, number, size, h.payload_size))

    def of(self, position):
        return [c for c in self.calls if c.interface == V13 and c.position == position]

    def result(self, handle):
        """The complete result of a call handle: (N, R1 bytes, R1 line), or
        None."""
        found = [x for x in self.completed if x[0] == handle]
        if len(found) != 1 or found[0][2] != 16 or found[0][3] != 16:
            return None
        for g in self.gar.values():
            call = g["call"]
            if (call is not None and call.reg("rdx") == handle
                    and (call.reg("r9") or 0) & 0xFFFFFFFF == 16
                    and g["rax"] is not None and g["rax"] & 0xFF == 1 and g["bytes"] is not None):
                return found[0][1], g["bytes"], g["after_at"]
        return None


def check_log(log, label, app):
    """C0 to C4 (and B1 to B3 for Coin Maker) of one log; returns
    ({check: verdict}, set of N)."""
    out = {}
    counts = Counter((c.interface, c.position) for c in log.calls if c.interface.startswith(STATS))
    most = max(counts.values(), default=0)
    gar_calls = sum(1 for g in log.gar.values() if g["call"] is not None)
    out["C0"] = verdict(most < LOG_FIRST and gar_calls < LOG_FIRST)
    print(f"{label} C0: at most {most} logged calls of one STEAMUSERSTATS position, "
          f"{gar_calls} of {GAR} -> {out['C0']}")

    targets = log.of(P)
    handles = sum(1 for c in targets if c.rax is not None and c.rax >> 32 != 0 and not c.texts)
    results = [log.result(c.rax) if c.rax is not None else None for c in targets]
    complete = [r for r in results if r is not None]
    missing = sum(1 for r in results[:-1] if r is None)
    numbers = set(r[0] for r in complete)
    out["C1"] = verdict(bool(targets) and handles == len(targets) and bool(complete)
                        and missing == 0 and len(numbers) == 1)
    print(f"{label} C1: {len(targets)} calls of {P}, {handles} with a 64-bit result and no text, "
          f"{len(complete)} complete results, {missing} missing before the last call, "
          f"{len(numbers)} callback numbers -> {out['C1']}")

    game_id = sum(1 for r in complete if int.from_bytes(r[1][0:8], "little") == app)
    code = sum(1 for r in complete if 0 < int.from_bytes(r[1][8:12], "little") < 0x10000)
    out["C2"] = verdict(bool(complete) and game_id == len(complete) and code == len(complete))
    print(f"{label} C2: {game_id} of {len(complete)} results start with the app ID, "
          f"{code} with a small non-zero result code after it -> {out['C2']}")

    first = targets[0].at if targets else None
    before = [] if first is None else [c for c in log.calls if c.at < first and c.interface.startswith(STATS)]
    named = sum(1 for c in before if c.texts)
    out["C3"] = verdict(first is not None and named == 0)
    print(f"{label} C3: {len(before)} STEAMUSERSTATS calls before the first call of {P}, "
          f"{named} with a text -> {out['C3']}")

    small = sum(1 for c in targets if c.reg("rdx") is not None and c.reg("rdx") <= 60)
    out["C4"] = verdict(bool(targets) and small == len(targets))
    print(f"{label} C4: {small} of {len(targets)} calls of {P} with rdx at most 60 -> {out['C4']}")

    if app == CM:
        out.update(check_getter(log, label, [r[2] for r in complete]))
    return out, numbers


def is_percentage(raw4):
    """Bytes 0..4 read as a float32 that is 0 or in [1e-7, 100]."""
    value = struct.unpack("<f", raw4)[0]
    return not math.isnan(value) and (value == 0.0 or 1e-7 <= value <= 100.0)


def check_getter(log, label, result_lines):
    """B1 to B3 of one Coin Maker run."""
    out = {}
    stats = [c for c in log.calls if c.interface.startswith(STATS)]
    other = sum(1 for c in stats if c.interface != V13 or c.position not in (FIND, P, GETTER))
    getters = log.of(GETTER)
    reads = [after_bytes(c.extra) for c in getters]
    shaped = sum(1 for c, b in zip(getters, reads)
                 if "rdx" in c.texts and "r8" not in c.texts and pointer(c.reg("r8"))
                 and c.reg("r9") == 0 and c.rax == 1 and b is not None)
    names = set(c.texts.get("rdx") for c in getters)
    following, previous = 0, -1
    for c in getters:
        if any(previous < at < c.at for at in result_lines):
            following += 1
        previous = c.at
    out["B1"] = verdict(other == 0 and len(getters) >= 3 and shaped == len(getters)
                        and len(names) == 1 and following == len(getters))
    print(f"{label} B1: {other} STEAMUSERSTATS calls of another position, {len(getters)} calls of "
          f"{GETTER}, {shaped} with a name, an output address, r9 0, result 1 and bytes after, "
          f"one name: {len(names) == 1}, {following} after a new result of {P} -> {out['B1']}")

    plain = sum(1 for b in reads if b is not None and b[0] not in (0, 1) and not is_percentage(b[0:4]))
    out["B2"] = MATCH if plain else UNDECIDED
    print(f"{label} B2 (this run): {plain} calls of {GETTER} with no flag and no percentage -> "
          f"{'yes' if plain else 'no'}")

    out["B3"] = MATCH if changed_value(log, getters) else UNDECIDED
    print(f"{label} B3 (this run): a changed value at the same address: "
          f"{'yes' if out['B3'] == MATCH else 'no'}")
    return out


def changed_value(log, getters):
    """Two calls of 39 at one r8 whose bytes 0..4 differ, with no other
    logged call between them that got that address."""
    wanted = set(id(c) for c in getters)
    events = [(c.at, c) for c in log.calls] + [(e.at, e) for e in log.exports if e.kind == "call"]
    seen = {}
    for _, item in sorted(events, key=lambda pair: pair[0]):
        if id(item) not in wanted:
            for register in ("rdx", "r8", "r9"):
                seen.pop(item.reg(register), None)
            continue
        value = after_bytes(item.extra)
        if item.rax != 1 or value is None:
            continue
        address = item.reg("r8")
        if address in seen and seen[address] != value[0:4]:
            return True
        seen[address] = value[0:4]
    return False


def starts_between(app, earlier, later):
    """Starts of `app` in starts.log strictly between two start times."""
    try:
        lines = open(observelog.log_dir() / "starts.log", encoding="utf-8").read().splitlines()
    except OSError:
        return None
    found = 0
    for line in lines:
        p = line.split()
        if len(p) == 4 and p[2] == "start" and p[3] == str(app):
            at = datetime.strptime(p[0] + " " + p[1], "%Y-%m-%d %H:%M:%S")
            if earlier < at < later:
                found += 1
    return found


def check_game(paths, app):
    """Every check of one game's accepted logs; returns ({check: verdict},
    set of N)."""
    name = GAMES[app][0]
    runs = sorted(paths, key=lambda p: observelog.start_of(p))
    results, numbers = [], set()
    for path in runs:
        got, found = check_log(Log(path), f"{Path(path).name} ({name})", app)
        results.append(got)
        numbers |= found
    merged = {}
    for check in results[0]:
        values = [r[check] for r in results]
        if check in ("B2", "B3"):
            merged[check] = MATCH if MATCH in values else UNDECIDED
            print(f"{name} {check}: {merged[check]}")
        else:
            merged[check] = MATCH if all(v == MATCH for v in values) else MISMATCH
    if len(runs) == 2:
        t_a, t_b = observelog.start_of(runs[0]), observelog.start_of(runs[1])
        between = starts_between(app, t_a, t_b)
        ok = t_a < t_b and between == 0
        print(f"{name} runs A and B C0: starts differ: {'yes' if t_a < t_b else 'no'}, "
              f"other starts between: {between} -> {verdict(ok)}")
        if not ok:
            merged["C0"] = MISMATCH
    return merged, numbers


def main(paths):
    """Checks the logs; prints and returns the experiment's result."""
    clean = True
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        clean = False
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            clean = False
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES or len(accepted[app]) >= GAMES[app][1]:
            print(f"{name}: game {app} not expected or given too often -> MISMATCH")
            clean = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            clean = False
            continue
        accepted[app].append(path)
    lacking = [app for app in GAMES if len(accepted[app]) != GAMES[app][1]]
    if lacking:
        print(f"{len(lacking)} of the two games lack accepted logs -> MISMATCH")
        clean = False
    per_game, numbers = {}, set()
    for app in GAMES:
        if len(accepted[app]) == GAMES[app][1]:
            per_game[app], found = check_game(accepted[app], app)
            numbers |= found
    one = len(numbers) == 1
    print(f"callback number: {len(numbers)} distinct in all logs -> {verdict(one)}")
    values = [v for checks in per_game.values() for v in checks.values()]
    leaderboard = [v for checks in per_game.values() for k, v in checks.items() if k.startswith("C")]
    ruled_out = clean and len(per_game) == len(GAMES) and one and all(v == MATCH for v in leaderboard)
    print(f"AttachLeaderboardUGC ruled out: {'yes' if ruled_out else 'no'}")
    if not clean or len(per_game) != len(GAMES) or not one or MISMATCH in values:
        final = MISMATCH
    elif UNDECIDED in values:
        final = UNDECIDED
        print("reading: narrowed to RequestGlobalStats or RequestGlobalAchievementPercentages")
    else:
        final = MATCH
        print("reading: RequestGlobalStats confirmed")
    print("experiment 44:", final)
    return final


# --- self-check -------------------------------------------------------------

DIGEST = "ab" * 32


def line_pair(ms, position, number, rdx, r8, r9, text=None, rax=1, after=None, interface=V13,
              r8_text=None):
    """Made-up call and return lines of a method in the proxy's format."""
    p = f"{ms} ms ThreadId(1) {interface}#{position}"
    texts = (f' rdx->"{text}"' if text else "") + (f' r8->"{r8_text}"' if r8_text else "")
    out = [f"{p} call {number} rcx=0x1 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x{r9:x}{texts}",
           f"{p} return {number} rax=0x{rax:x}"]
    if after is not None:
        out.append(f"{p} return {number} after r8->[{groups(after)}]")
    return out


def groups(raw):
    return " ".join(raw[i:i + 4].hex() for i in range(0, 16, 4))


def completed(ms, number, handle, callback=1112, size=16, payload=16):
    """A made-up callback 703 line for `handle`."""
    first = struct.pack("<QII", handle, callback, size)
    return [f"{ms} ms ThreadId(1) Steam_BGetCallback return {number} wrote "
            f"rdx->[01000000 bf020000 e004110d 41020000 10000000 00000000] "
            f"r8->[01000000 00000000 01000000 00000000] payload: size {payload} sha256 {DIGEST} "
            f"first [{groups(first)}]"]


def gar(ms, number, handle, raw, rax=1, size=16, with_after=True):
    """A made-up Steam_GetAPICallResult call with its result and R1 line
    (the proxy's "not read" line when the result's lowest byte is not 1)."""
    p = f"{ms} ms ThreadId(1) {GAR}"
    out = [f"{p} call {number} rcx=0x1 rdx=0x{handle:x} r8=0x241534b7fb0 r9=0x{size:x}",
           f"{p} return {number} rax=0x{rax:x}"]
    if with_after and rax & 0xFF == 1:
        out.append(f"{p} return {number} after r8->[{groups(raw)}]")
    elif with_after:
        out.append(f"{p} return {number} after r8: not read, result not 1")
    return out


def global_result(app, code=1):
    return struct.pack("<QII", app, code, 0)


def ugc_result(handle, code=1):
    return struct.pack("<IIQ", code, 0, handle)


BC_HANDLE = 0xFD66692F28F84F72


def bc_log(rdx=1, raw=None, name_first=False, missing=False, callback=1112, gar_rax=1,
           more_stores=0, more_gar=0):
    """A Bongo Cat-like log: 15, then 37 and its result, then 1, 3 and 9
    (and `more_stores` further calls of 9, `more_gar` further
    Steam_GetAPICallResult calls for another handle)."""
    out = []
    if name_first:
        out += line_pair(700, FIND, 1, 0x26482bcbdf0, 0x0, 0x0, "SomeBoard", rax=0x72113da23f0b1169)
    out += line_pair(704, 15, 1, 0x1100001265f92ab, 0x2620dbb4a40, 0x18, rax=0x1f289cd8e08651b2)
    out += line_pair(947, P, 1, rdx, 0x0, 0x1100001, rax=BC_HANDLE)
    if not missing:
        out += completed(1192, 811, BC_HANDLE, callback=callback)
        out += gar(1192, 5, BC_HANDLE, raw if raw is not None else global_result(BC), rax=gar_rax)
    out += line_pair(1209, 1, 1, 0x264a9d7d090, 0xfb3b17dd10, 0x7ffd53f5de25, "BongoTap",
                     after=bytes(16))
    out += line_pair(1210, 3, 1, 0x264a9d7d090, 0x54b, 0x0, "BongoTap")
    out += line_pair(1300, 9, 1, 0x1, 0x0, 0x0)
    for i in range(more_stores):
        out += line_pair(1301 + i, 9, 2 + i, 0x1, 0x0, 0x0)
    for i in range(more_gar):
        out += gar(1400 + i, 6 + i, 0x72113da23f0b1169, global_result(BC))
    # A second 37 call whose result has not arrived when the game closes.
    return out


CM_HANDLES = [0xC469C9B98C22B789, 0xA535A392A402426B, 0x974E5D2B26C3D1DC, 0x1F544B79C3022C68]
CM_STACK = 0xD984BBE898


def cm_log(values, rdx=0, extra_position=None, double_getter=False, open_last=False,
           steal_address=False, raws=None, missing_after=None, getter_r9=None, getter_r8_text=None):
    """A Coin Maker-like log: 37, 22 and their results, then 39; then one
    37, its result and one 39 per cycle. `values`: the 8 bytes position
    39 writes per cycle. `getter_r9` and `getter_r8_text` change the
    second call of 39 only."""
    out, number, gar_number = [], 0, 2
    for i, value in enumerate(values):
        ms = 718 + 15000 * i
        handle = CM_HANDLES[i]
        out += line_pair(ms, P, i + 1, rdx, 0x23ee5b11500 if i == 0 else 0, 0xd984bbecc0, rax=handle)
        if i == 0:
            out += line_pair(ms + 1, FIND, 1, 0x24152e382c0, 0x4, 0x0, "coins_stamped_total",
                             rax=0x72113da23f0b1169)
        number += 1
        raw = raws[i] if raws is not None else global_result(CM)
        out += completed(ms + 263, number, handle)
        gar_number += 1
        out += gar(ms + 263, gar_number, handle, raw, with_after=missing_after != i)
        if i == 0:
            gar_number += 1
            out += gar(ms + 265, gar_number, 0x72113da23f0b1169,
                       struct.pack("<QII", 0x1234, 1, 0))
        if steal_address and i == len(values) - 1:
            out += line_pair(ms + 266, 13, 1, 0x1, CM_STACK, 0x10, interface="SteamUtils010")
        if extra_position is not None and i == 1:
            out += line_pair(ms + 266, extra_position, 1, 0x241534b7d50, 0x5, 0x0, "coins")
        written = value + bytes(8)
        out += line_pair(ms + 265, GETTER, i + 1, 0x241534b7d50 + i, CM_STACK,
                         getter_r9 if getter_r9 is not None and i == 1 else 0x0,
                         "community_coins_stamped", 1, written,
                         r8_text=getter_r8_text if i == 1 else None)
        if double_getter and i == 1:
            out += line_pair(ms + 266, GETTER, 50 + i, 0x241534b7d50, CM_STACK, 0x0,
                             "community_coins_stamped", 1, written)
    if open_last:
        out += line_pair(718 + 15000 * len(values), P, len(values) + 1, rdx, 0, 0xd984bbecc0,
                         rax=0x5555aaaa5555aaaa)
    return out


def counts(*numbers):
    return [struct.pack("<Q", n) for n in numbers]


GOOD_A = counts(81234, 81240, 81240, 81302)
GOOD_B = counts(81302, 81302, 81355, 81355)
SAME = counts(81302, 81302, 81302, 81302)


def self_check():
    """Runs made-up logs through every check and through main's log checks
    in a temporary folder (LOCALAPPDATA pointed there, restored after)."""
    global PLAN_COMMITTED
    saved_env, saved_plan = os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED
    failed = []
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
                final = main(paths)
            return final, buffer.getvalue().splitlines()

        good = {
            "cm_a": record("observe-101.log", CM, "2030-01-01 10:00:00", cm_log(GOOD_A)),
            "bc": record("observe-102.log", BC, "2030-01-01 10:02:00", bc_log()),
            "cm_b": record("observe-103.log", CM, "2030-01-01 10:04:00", cm_log(GOOD_B)),
        }
        early = record("observe-104.log", BC, "2029-12-31 09:00:00", bc_log())
        other_game = record("observe-105.log", 999, "2030-01-01 10:06:00", bc_log())
        all_good = [good["cm_a"], good["cm_b"], good["bc"]]

        def failing(printed):
            """A check line that is not a match."""
            return (printed.endswith("-> MISMATCH") or printed.endswith("-> not decided")
                    or printed.endswith(" B2: not decided") or printed.endswith(" B3: not decided"))

        def expect(case, paths, final, line=None, exact=None):
            """main's result must be `final` and `line` must be printed;
            with `exact`, every line of it must be printed and the failing
            check lines must be exactly the failing lines of it."""
            got, lines = run(paths)
            ok = got == final and (line is None or line in lines)
            if exact is not None:
                missing = [want for want in exact if want not in lines]
                extra = sorted(set(filter(failing, lines)) - set(filter(failing, exact)))
                ok = ok and not missing and not extra
                for want in missing:
                    print(f"    missing: {want}")
                for printed in extra:
                    print(f"    failing line not expected: {printed}")
            print(f"self-check '{case}': experiment {got}, expected {final}"
                  + (f", line {'found' if line in lines else 'missing'}" if line else "")
                  + (", lines exact" if exact is not None and ok else "")
                  + f" -> {verdict(ok)}")
            if not ok:
                failed.append(case)
                for printed in lines:
                    print(f"    | {printed}")

        PLAN_COMMITTED = None
        expect("plan time not set", all_good, MISMATCH, "plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
        expect("all good", all_good, MATCH, "reading: RequestGlobalStats confirmed", exact=())
        expect("duplicate log", all_good + [good["bc"]], MISMATCH, "a log was given twice -> MISMATCH")
        expect("wrong game", all_good + [other_game], MISMATCH,
               "observe-105.log: game 999 not expected or given too often -> MISMATCH")
        expect("too early", [early, good["cm_a"], good["cm_b"]], MISMATCH,
               "observe-104.log (Bongo Cat): started 2029-12-31 09:00:00, "
               "before the plan commit 2030-01-01 09:00:00 -> MISMATCH")
        expect("a game missing", all_good[:2], MISMATCH, "1 of the two games lack accepted logs -> MISMATCH")

        slots = {"cm_a": (CM, "10:00"), "bc": (BC, "10:02"), "cm_b": (CM, "10:04")}
        good_lines = {"cm_a": cm_log(GOOD_A), "cm_b": cm_log(GOOD_B), "bc": bc_log()}

        def variant(case, final, day, exact, **logs):
            """main over three new logs on a day of their own; the good
            lines except for the logs named. `exact`: the lines that must
            be printed, among them every failing check line."""
            paths = []
            for i, key in enumerate(("cm_a", "bc", "cm_b")):
                app, at = slots[key]
                paths.append(record(f"observe-9{day:02d}{i}.log", app, f"2030-02-{day:02d} {at}:00",
                                    logs.get(key, good_lines[key])))
            expect(case, paths, final, exact=exact)

        cm = "Coin Maker Simulator Demo"
        variant("C2 mismatch: a LeaderboardUGCSet_t layout (result code, then the handle)",
                MISMATCH, 1,
                ("observe-9011.log (Bongo Cat) C2: 0 of 1 results start with the app ID, "
                 "1 with a small non-zero result code after it -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(raw=ugc_result(1)))
        variant("C2 mismatch: another game's ID", MISMATCH, 2,
                ("observe-9021.log (Bongo Cat) C2: 0 of 1 results start with the app ID, "
                 "1 with a small non-zero result code after it -> MISMATCH",),
                bc=bc_log(raw=global_result(CM)))
        variant("C2 mismatch: result code 0", MISMATCH, 3,
                ("observe-9030.log (Coin Maker Simulator Demo) C2: 4 of 4 results start with "
                 "the app ID, 0 with a small non-zero result code after it -> MISMATCH",),
                cm_a=cm_log(GOOD_A, raws=[global_result(CM, 0)] * 4))
        variant("C3 mismatch: a name before the first call of 37", MISMATCH, 4,
                ("observe-9041.log (Bongo Cat) C3: 2 STEAMUSERSTATS calls before the first call "
                 "of 37, 1 with a text -> MISMATCH",),
                bc=bc_log(name_first=True))
        variant("C1 mismatch: the only result missing", MISMATCH, 5,
                ("observe-9051.log (Bongo Cat) C1: 1 calls of 37, 1 with a 64-bit result and no "
                 "text, 0 complete results, 0 missing before the last call, 0 callback numbers "
                 "-> MISMATCH",
                 "observe-9051.log (Bongo Cat) C2: 0 of 0 results start with the app ID, 0 with "
                 "a small non-zero result code after it -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(missing=True))
        variant("C1 mismatch: a result before the last without R1 bytes", MISMATCH, 6,
                ("observe-9060.log (Coin Maker Simulator Demo) C1: 4 calls of 37, 4 with a "
                 "64-bit result and no text, 3 complete results, 1 missing before the last call, "
                 "1 callback numbers -> MISMATCH",
                 "observe-9060.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of "
                 "another position, 4 calls of 39, 4 with a name, an output address, r9 0, "
                 "result 1 and bytes after, one name: True, 3 after a new result of 37 "
                 "-> MISMATCH"),
                cm_a=cm_log(GOOD_A, missing_after=1))
        variant("C1: the last call's result may be missing", MATCH, 7,
                ("observe-9070.log (Coin Maker Simulator Demo) C1: 5 calls of 37, 5 with a "
                 "64-bit result and no text, 4 complete results, 0 missing before the last call, "
                 "1 callback numbers -> match",),
                cm_a=cm_log(GOOD_A, open_last=True))
        variant("C4 mismatch: 61 days", MISMATCH, 8,
                ("observe-9081.log (Bongo Cat) C4: 0 of 1 calls of 37 with rdx at most 60 "
                 "-> MISMATCH",),
                bc=bc_log(rdx=61))
        variant("callback numbers differ between the games", MISMATCH, 9,
                ("callback number: 2 distinct in all logs -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(callback=1110))
        variant("B1 mismatch: another position (a stat write)", MISMATCH, 10,
                ("observe-9100.log (Coin Maker Simulator Demo) B1: 1 STEAMUSERSTATS calls of "
                 "another position, 4 calls of 39, 4 with a name, an output address, r9 0, "
                 "result 1 and bytes after, one name: True, 4 after a new result of 37 "
                 "-> MISMATCH",),
                cm_a=cm_log(GOOD_A, extra_position=3))
        variant("B1 mismatch: two calls of 39 after one result", MISMATCH, 11,
                ("observe-9112.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of "
                 "another position, 5 calls of 39, 5 with a name, an output address, r9 0, "
                 "result 1 and bytes after, one name: True, 4 after a new result of 37 "
                 "-> MISMATCH",),
                cm_b=cm_log(GOOD_B, double_getter=True))
        variant("B2 not decided: values like percentages", UNDECIDED, 12,
                (f"{cm} B2: not decided",
                 "reading: narrowed to RequestGlobalStats or RequestGlobalAchievementPercentages"),
                cm_a=cm_log([struct.pack("<ff", 50.0, 0.0), struct.pack("<ff", 51.5, 0.0)] * 2),
                cm_b=cm_log([struct.pack("<ff", 50.0, 0.0)] * 4))
        variant("B2 not decided: flags 0 and 1", UNDECIDED, 13,
                (f"{cm} B2: not decided",),
                cm_a=cm_log(counts(0, 1, 0, 1)), cm_b=cm_log(counts(1, 1, 1, 1)))
        variant("B3 not decided: the same value in every call", UNDECIDED, 14,
                (f"{cm} B3: not decided",
                 "AttachLeaderboardUGC ruled out: yes"),
                cm_a=cm_log(SAME), cm_b=cm_log(SAME))
        variant("B3 not decided: the address went to another call between", UNDECIDED, 15,
                (f"{cm} B3: not decided",),
                cm_a=cm_log(counts(81302, 81302, 81302, 81400), steal_address=True),
                cm_b=cm_log(SAME))
        variant("B3 match in one run only", MATCH, 16,
                ("observe-9160.log (Coin Maker Simulator Demo) B3 (this run): a changed value at "
                 "the same address: yes",
                 "observe-9162.log (Coin Maker Simulator Demo) B3 (this run): a changed value at "
                 "the same address: no",
                 f"{cm} B3: match"),
                cm_b=cm_log(SAME))
        variant("C1 mismatch: a call result of 0 (not read)", MISMATCH, 17,
                ("observe-9171.log (Bongo Cat) C1: 1 calls of 37, 1 with a 64-bit result and no "
                 "text, 0 complete results, 0 missing before the last call, 0 callback numbers "
                 "-> MISMATCH",
                 "observe-9171.log (Bongo Cat) C2: 0 of 0 results start with the app ID, 0 with "
                 "a small non-zero result code after it -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(gar_rax=0))
        variant("C0 mismatch: 50 logged calls of one STEAMUSERSTATS position", MISMATCH, 18,
                ("observe-9181.log (Bongo Cat) C0: at most 50 logged calls of one STEAMUSERSTATS "
                 "position, 1 of Steam_GetAPICallResult -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(more_stores=49))
        variant("C0 mismatch: 50 logged calls of Steam_GetAPICallResult", MISMATCH, 19,
                ("observe-9191.log (Bongo Cat) C0: at most 1 logged calls of one STEAMUSERSTATS "
                 "position, 50 of Steam_GetAPICallResult -> MISMATCH",
                 "AttachLeaderboardUGC ruled out: no"),
                bc=bc_log(more_gar=49))
        variant("B1 mismatch: r9 not 0 at a call of 39", MISMATCH, 20,
                ("observe-9200.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of "
                 "another position, 4 calls of 39, 3 with a name, an output address, r9 0, "
                 "result 1 and bytes after, one name: True, 4 after a new result of 37 "
                 "-> MISMATCH",),
                cm_a=cm_log(GOOD_A, getter_r9=0x10))
        variant("B1 mismatch: a text at r8 at a call of 39", MISMATCH, 21,
                ("observe-9212.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of "
                 "another position, 4 calls of 39, 3 with a name, an output address, r9 0, "
                 "result 1 and bytes after, one name: True, 4 after a new result of 37 "
                 "-> MISMATCH",),
                cm_b=cm_log(GOOD_B, getter_r8_text="community_coins_stamped"))

        starts.append(f"2030-01-01 10:03:00 start {CM}")
        (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
        expect("C0 mismatch: another start between runs A and B", all_good, MISMATCH,
               f"{cm} runs A and B C0: starts differ: yes, other starts between: 1 -> MISMATCH")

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
    main(sys.argv[1:])
