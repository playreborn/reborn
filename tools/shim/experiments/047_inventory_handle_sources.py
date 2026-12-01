"""Experiment 47 (docs/shim/meanings.md, "Experiment 47", loop iteration
29): which call wrote the result handle of each inventory callback 4700,
STEAMINVENTORY_INTERFACE_V003 positions 6, 1 and 21, and the callbacks
4700 and 4701. Candidates from
https://partner.steamgames.com/doc/api/ISteamInventory (read 2026-12-01).

Games (tools/shim/games.json), one run each, no input:
  Cave Crawlers (2143030)  positions 6, 20, 21, 1; callbacks 4700, 4701, 4702  (group CC)
  Bongo Cat (3419430)      positions 11, 13, 6, 1, 3; callbacks 4700, 4701     (group BC)

Reads (crates/shim-observe, READS; ADR 0043, 0053, 0069): positions 6
and 11 and 13 (rdx), 1 (r9), 20 and 21 (r8) as `after <reg>->[16 bytes]
before [16 bytes]`, the same 16 bytes read as the call starts and after
it returns (6 and 1 were read after the return only since experiment 14).
4700 and 4701 payloads are listed since experiment 34 (PAYLOAD_LISTED).

Terms. S = STEAMINVENTORY_INTERFACE_V003. The window is everything (calls
and callback headers) before the first call of S 17 or 18 (Bongo Cat
starts them at about 60 s; they are not in the reference runs). A call
"wrote h" (6, 11, 13 and 20 alike): its `after ... before` note has both
readings readable, their first four bytes differ, and the after reading's
first four bytes are h. For 6 this is stricter than experiments 14 and 34
(the after reading alone): a handle 0 or 1 at a stack address the game
reuses could be left over. A handle is "small" below 0x10000.
"Read by 1 or 3": a later call of S 1 or 3 has h in the low 32 bits of
rdx (3 is GetResultTimestamp, experiment 14). The 4700s "for h after a
write" are those with bytes 0..4 = h from that write up to the next write
of h by a call of 6, 11, 13 or 20 (handles are reused after they are
freed).

Assumptions (stated in the plan): A2, A3 (extended to pointers a function
reads through), A6 and A7 as in experiment 34. A1 (32-bit arguments with
zero upper bits) only for Cave Crawlers: Bongo Cat passes handles to 1, 3
and 5 with non-zero upper bits, so only low 32 bits are compared there.
A8: memory behind a parameter the page gives as input only (a const
pointer or a value) is not changed by the call. A9: a value equal to a
result handle the game just got in a 4700, in every call, is that handle,
not a CSteamID or an item definition. AS: a serialized result set, which
the page says has "a built-in timestamp" and "a short signature which
can't be forged", is longer than one byte.

Predictions, both games:
H1  S 6 is called; every call returns 1 and wrote a small handle.
H2  At least one 4701; each has payload size 4, its bytes 0..4 are a
    handle a call of 6 wrote before it, and the next callback header is
    a 4700 for the same handle.
H3  Every 4700 has payload size 8 and payload bytes. Every handle a call
    of 6 wrote gets exactly one 4700 after the write (the page: "exactly
    one callback per handle"), and is read by 1 or 3 after that 4700.

Group CC (Cave Crawlers):
C2  At least one 4702, each of payload size 1.
C3  S 21 is called before the first 4702 and after it; every call before
    returns exactly 0, every call after exactly 1; after the first 4702 a
    call with rdx 0 is directly followed (next S call) by a call of 21
    with a non-zero rdx and the same r8 (the NULL-then-buffer pair).
C4  Every non-zero rdx of 21 has non-zero upper 32 bits; at least one call
    of 21 has a wide r9, at least one a non-zero r9 below 0x10000.
C5  The pair of C3: both calls have an `after r8 ... before` note; the
    after reading's first four bytes of the NULL call are N >= 1, and
    those of the buffer call are N too.
X   (recorded, not predicted) each 4700 for a handle no call of 6 wrote,
    counted once: "from 20" if only a call of 20 before it wrote that
    handle at r8, "from 21" if only a call of 21 did, "from 20 and 21" if
    both did, else "from no logged call". The count N that 21 writes at
    r8 can equal a small handle, which gives a false "from 21"; that is
    one reason X decides nothing. Position 1: calls, whether all returned
    1, and whether every call with r8 0 left a number of at most 1 at r9.

Group BC (Bongo Cat):
B1  S 11 and 13 are each called; every call returns 1 and wrote a small
    handle at rdx.
B2  The handles written by 6, 11 and 13 are pairwise different; every
    handle a call of 11 or 13 wrote gets exactly one 4700 after the write
    and is read by 1 or 3 after it.
B3  Every 4700 carries a handle a call of 6, 11 or 13 wrote before it.
P1  S 1 is called; every call returns 1, has an `after r9 ... before`
    note, and has in the low 32 bits of rdx a handle that got a 4700 at
    or before the call.
P2  Some call of 1 with r8 0 shows different first four bytes at r9 before
    and after (it wrote there).
P3  Some call of 1 with r8 0 that returned 1 left a number of at most 1 at
    r9 (no serialized result size, AS).
P5  Some call of 1 with r8 0 that wrote at r9 left a first byte that is
    neither 0 nor printable ASCII (0x20..0x7e): no text.

What a match decides (fixed in meanings.md before the runs):
  position 6 and callbacks 4700, 4701:  H1-H3 in both logs, B2 and B3
  position 1:                           P1, P2, P3, P5
  position 21:                          C2, C3, C4, C5
  positions 11 and 13 (narrowed):       B1, B2
The experiment matches when all four match. X never decides anything.

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, one log per game.
Freshness (LOOP.md step 4): a log whose start (observelog.start_of) is
earlier than PLAN_COMMITTED is rejected. PLAN_COMMITTED is the committer
time (local, as run.sh writes starts.log) of the commit that holds the
final plan text; it is set in a follow-up commit. While it is None,
every log is rejected.

Never prints a handle, a number read from memory, an address or payload
bytes; only counts, yes/no and match / MISMATCH.

Usage: python tools/shim/experiments/047_inventory_handle_sources.py <log>...
       python tools/shim/experiments/047_inventory_handle_sources.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder through every check and through the log checks of main)
"""
import contextlib
import io
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

INVENTORY = "STEAMINVENTORY_INTERFACE_V003"
CC, BC = 2143030, 3419430
GAMES = {CC: ("Cave Crawlers", "CC"), BC: ("Bongo Cat", "BC")}
READY, FULL, DEFINITIONS = 4700, 4701, 4702
LATE = (17, 18)
PLAN_COMMITTED = datetime(2026, 12, 1, 5, 15, 13)  # commit 2082576 on loop/plan-29-inventory (plan after review, local committer time)

AROUND = re.compile(r"^after (rdx|r8|r9)->(\[[0-9a-f ]+\]|not readable) before (\[[0-9a-f ]+\]|not readable)$")
MATCH, MISMATCH = "match", "MISMATCH"


def verdict(ok):
    return MATCH if ok else MISMATCH


def high(value):
    return value is not None and value >> 32 != 0


def u32(data, at=0):
    if data is None or len(data) < at + 4:
        return None
    return int.from_bytes(data[at:at + 4], "little")


def parse_hex(text):
    return None if text == "not readable" else bytes.fromhex(text.strip("[]").replace(" ", ""))


def around(call, register):
    """(after bytes, before bytes) of the call's `after <register>->... before ...`
    note; (None, None) if there is none; an unreadable side is None."""
    for extra in call.extra:
        m = AROUND.match(extra)
        if m and m.group(1) == register:
            return parse_hex(m.group(2)), parse_hex(m.group(3))
    return None, None


def has_around(call, register):
    return any((m := AROUND.match(e)) and m.group(1) == register for e in call.extra)


def wrote_around(call, register):
    """The handle (first four bytes after) if the note shows a write, else None."""
    after, before = around(call, register)
    a, b = u32(after), u32(before)
    if a is None or b is None or a == b:
        return None
    return a


SOURCE_REGISTER = {6: "rdx", 11: "rdx", 13: "rdx", 20: "r8"}


def written(call):
    """The handle a call of 6, 11, 13 or 20 wrote (before and after
    differ), or None."""
    register = SOURCE_REGISTER.get(call.position)
    return None if register is None else wrote_around(call, register)


def callbacks(path):
    """[(ms, number, size, first payload bytes or None)] of every header."""
    out = []
    for e in observelog.exports(path):
        if e.kind != "wrote":
            continue
        h = observelog.header(e)
        if h is not None:
            out.append((e.ms, h.u32(4), h.payload_size, h.payload_first))
    return out


def window(path):
    """The S calls and callback headers before the first call of S 17 or 18."""
    calls = [c for c in observelog.calls(path) if c.interface == INVENTORY]
    cut = min((c.ms for c in calls if c.position in LATE), default=None)
    cbs = callbacks(path)
    if cut is not None:
        calls = [c for c in calls if c.ms < cut]
        cbs = [cb for cb in cbs if cb[0] < cut]
    return calls, cbs


def writes(calls, positions):
    """[(ms, handle, position)] of the handles written by calls of `positions`."""
    out = []
    for c in calls:
        if c.position in positions:
            h = written(c)
            if h is not None:
                out.append((c.ms, h, c.position))
    return out


def readies_for(cbs, all_writes, ms, handle):
    """The 4700s for `handle` from `ms` up to the next write of it."""
    nxt = min((w for w, h, _ in all_writes if h == handle and w > ms), default=None)
    return [cb for cb in cbs if cb[1] == READY and u32(cb[3]) == handle
            and cb[0] >= ms and (nxt is None or cb[0] < nxt)]


def read_after(calls, handle, ms):
    return any(c.position in (1, 3) and observelog.low32(c.reg("rdx")) == handle and c.ms >= ms
               for c in calls)


def one_ready_and_read(calls, cbs, all_writes, w):
    ms, handle, _ = w
    mine = readies_for(cbs, all_writes, ms, handle)
    return len(mine) == 1 and read_after(calls, handle, mine[0][0])


def check_common(calls, cbs, all_writes, say):
    gets = [c for c in calls if c.position == 6]
    handles6 = [written(c) for c in gets]
    ok = bool(gets) and all(c.rax == 1 for c in gets) and all(h is not None and h < 0x10000 for h in handles6)
    say("H1", ok, f"{len(gets)} calls of 6, all true with a small handle written: {'yes' if ok else 'no'}")

    w6 = [w for w in all_writes if w[2] == 6]
    fulls = [i for i, cb in enumerate(cbs) if cb[1] == FULL]
    good = 0
    for i in fulls:
        ms, _, size, first = cbs[i]
        handle = u32(first)
        nxt = cbs[i + 1] if i + 1 < len(cbs) else None
        if (size == 4 and handle is not None and any(h == handle and w <= ms for w, h, _ in w6)
                and nxt is not None and nxt[1] == READY and u32(nxt[3]) == handle):
            good += 1
    say("H2", bool(fulls) and good == len(fulls),
        f"{good} of {len(fulls)} callbacks 4701 with size 4, a handle of 6 and a 4700 for it next")

    readies = [cb for cb in cbs if cb[1] == READY]
    shaped = sum(1 for cb in readies if cb[2] == 8 and cb[3] is not None and len(cb[3]) >= 8)
    once = sum(1 for w in w6 if one_ready_and_read(calls, cbs, all_writes, w))
    ok = bool(readies) and shaped == len(readies) and bool(w6) and once == len(w6)
    say("H3", ok, f"{shaped} of {len(readies)} callbacks 4700 with size 8; {once} of {len(w6)} handles of 6 "
        "with exactly one 4700, read by 1 or 3 after it")


def check_cc(calls, cbs, all_writes, say):
    defs = [cb for cb in cbs if cb[1] == DEFINITIONS]
    all_one = all(cb[2] == 1 for cb in defs)
    say("C2", bool(defs) and all_one, f"{len(defs)} callbacks 4702, all size 1: {'yes' if all_one else 'no'}")
    ids = [c for c in calls if c.position == 21]
    pair = None
    if defs:
        first_def = defs[0][0]
        before = [c for c in ids if c.ms < first_def]
        after = [c for c in ids if c.ms >= first_def]
        for at, c in enumerate(calls):
            if c.position != 21 or c.ms < first_def or pair is not None:
                continue
            nxt = calls[at + 1] if at + 1 < len(calls) else None
            if (c.reg("rdx") == 0 and nxt is not None and nxt.position == 21
                    and nxt.reg("rdx") not in (None, 0) and nxt.reg("r8") == c.reg("r8")):
                pair = (c, nxt)
        false_before = all(c.rax == 0 for c in before)
        true_after = all(c.rax == 1 for c in after)
        ok = bool(before) and bool(after) and false_before and true_after and pair is not None
        say("C3", ok, f"{len(before)} calls of 21 before the first 4702 (all false: "
            f"{'yes' if false_before else 'no'}), {len(after)} after (all true: "
            f"{'yes' if true_after else 'no'}), NULL-then-buffer pair: {'yes' if pair else 'no'}")
    else:
        say("C3", False, "no 4702")

    buffers = [c.reg("rdx") for c in ids if c.reg("rdx") not in (None, 0)]
    wide = bool(buffers) and all(high(v) for v in buffers)
    wide_r9 = any(high(c.reg("r9")) for c in ids)
    small_r9 = any(c.reg("r9") is not None and 0 < c.reg("r9") < 0x10000 for c in ids)
    say("C4", wide and wide_r9 and small_r9,
        f"buffers wide: {'yes' if wide else 'no'}, a wide r9: {'yes' if wide_r9 else 'no'}, "
        f"a small non-zero r9: {'yes' if small_r9 else 'no'}")

    ok = False
    if pair is not None:
        n_null, n_buffer = u32(around(pair[0], "r8")[0]), u32(around(pair[1], "r8")[0])
        ok = n_null is not None and n_null >= 1 and n_buffer == n_null
    say("C5", ok, f"a count of at least 1 at r8 after the NULL call, the same after the buffer call: "
        f"{'yes' if ok else 'no'}")

    handles6 = {h for _, h, p in all_writes if p == 6}
    others = [cb for cb in cbs if cb[1] == READY and u32(cb[3]) not in handles6]
    w20 = [w for w in all_writes if w[2] == 20]
    w21 = [(c.ms, wrote_around(c, "r8")) for c in ids]
    kinds = {"20": 0, "21": 0, "both": 0, "none": 0}
    for cb in others:
        by20 = any(h == u32(cb[3]) and w <= cb[0] for w, h, _ in w20)
        by21 = any(h == u32(cb[3]) and w <= cb[0] for w, h in w21 if h is not None)
        kinds["both" if by20 and by21 else "20" if by20 else "21" if by21 else "none"] += 1
    print(f"    X (recorded): {len(others)} callbacks 4700 not for a handle of 6: {kinds['20']} from 20, "
          f"{kinds['21']} from 21, {kinds['both']} from 20 and 21, {kinds['none']} from no logged call")
    ones = [c for c in calls if c.position == 1]
    nulls = [c for c in ones if c.reg("r8") == 0]
    small = sum(1 for c in nulls if (n := u32(around(c, "r9")[0])) is not None and n <= 1)
    print(f"    position 1 (recorded): {len(ones)} calls, all true: "
          f"{'yes' if all(c.rax == 1 for c in ones) else 'no'}; at most 1 at r9 after "
          f"{small} of {len(nulls)} calls with r8 0")


def check_bc(calls, cbs, all_writes, say):
    ok = True
    counts = []
    for position in (11, 13):
        mine = [c for c in calls if c.position == position]
        good = [c for c in mine if c.rax == 1 and (h := wrote_around(c, "rdx")) is not None and h < 0x10000]
        counts.append(f"{len(good)} of {len(mine)} calls of {position}")
        ok = ok and bool(mine) and len(good) == len(mine)
    say("B1", ok, f"{', '.join(counts)} true with a small handle written at rdx")

    firsts = {}
    for _, h, p in all_writes:
        if p in (6, 11, 13):
            firsts.setdefault(p, h)
    distinct = len(firsts) == 3 and len(set(firsts.values())) == 3
    w_promo = [w for w in all_writes if w[2] in (11, 13)]
    once = sum(1 for w in w_promo if one_ready_and_read(calls, cbs, all_writes, w))
    say("B2", distinct and bool(w_promo) and once == len(w_promo),
        f"handles of 6, 11 and 13 all different: {'yes' if distinct else 'no'}; {once} of {len(w_promo)} "
        "handles of 11 and 13 with exactly one 4700, read by 1 or 3 after it")

    sources = [w for w in all_writes if w[2] in (6, 11, 13)]
    readies = [cb for cb in cbs if cb[1] == READY]
    tied = sum(1 for cb in readies if any(h == u32(cb[3]) and w <= cb[0] for w, h, _ in sources))
    say("B3", bool(readies) and tied == len(readies),
        f"{tied} of {len(readies)} callbacks 4700 for a handle 6, 11 or 13 wrote")

    ones = [c for c in calls if c.position == 1]
    readied = [(cb[0], u32(cb[3])) for cb in readies]
    good = sum(1 for c in ones if c.rax == 1 and has_around(c, "r9") and any(
        h == observelog.low32(c.reg("rdx")) and ms <= c.ms for ms, h in readied))
    say("P1", bool(ones) and good == len(ones),
        f"{good} of {len(ones)} calls of 1 true, with bytes before and after at r9, for a handle with a 4700")
    nulls = [c for c in ones if c.reg("r8") == 0]
    wrote = [c for c in nulls if wrote_around(c, "r9") is not None]
    say("P2", bool(wrote), f"{len(wrote)} of {len(nulls)} calls of 1 with r8 0 wrote at r9")
    small = [c for c in nulls if c.rax == 1 and (n := u32(around(c, "r9")[0])) is not None and n <= 1]
    say("P3", bool(small), f"{len(small)} of {len(nulls)} calls of 1 with r8 0 left at most 1 at r9")
    no_text = [c for c in wrote if (a := around(c, "r9")[0]) and a[0] != 0 and not 0x20 <= a[0] <= 0x7E]
    say("P5", bool(no_text), f"{len(no_text)} of {len(wrote)} writing calls of 1 left a first byte "
        "that is no text")


def check(path, group, label):
    """Every check of one log; returns {check: bool}."""
    results = {}

    def say(point, ok, text):
        results[point] = ok
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    calls, cbs = window(path)
    late = any(c.position in LATE for c in observelog.calls(path) if c.interface == INVENTORY)
    print(f"{label}: window {'ends at the first call of 17 or 18' if late else 'is the whole log'}")
    all_writes = writes(calls, (6, 11, 13, 20))
    check_common(calls, cbs, all_writes, say)
    if group == "CC":
        check_cc(calls, cbs, all_writes, say)
    else:
        check_bc(calls, cbs, all_writes, say)
    return results


MEANINGS = (
    ("position 6 and callbacks 4700, 4701", (("CC", "H1"), ("CC", "H2"), ("CC", "H3"), ("BC", "H1"),
                                             ("BC", "H2"), ("BC", "H3"), ("BC", "B2"), ("BC", "B3"))),
    ("position 1", (("BC", "P1"), ("BC", "P2"), ("BC", "P3"), ("BC", "P5"))),
    ("position 21", (("CC", "C2"), ("CC", "C3"), ("CC", "C4"), ("CC", "C5"))),
    ("positions 11 and 13 (narrowed)", (("BC", "B1"), ("BC", "B2"))),
)


def main(paths):
    """Checks the logs; prints and returns the experiment's result."""
    clean = True
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        clean = False
    accepted, seen = {}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print("a log was given twice -> MISMATCH")
            clean = False
            continue
        seen.add(resolved)
        app = observelog.app_of(path)
        if app not in GAMES or GAMES[app][1] in accepted:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            clean = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            clean = False
            continue
        accepted[GAMES[app][1]] = (path, app)
    if len(accepted) != len(GAMES):
        print(f"{len(GAMES) - len(accepted)} of the two games lack an accepted log -> MISMATCH")
        clean = False
    results = {group: check(path, group, f"{Path(path).name} ({GAMES[app][0]})")
               for group, (path, app) in accepted.items()}
    finals = []
    for meaning, needs in MEANINGS:
        ok = clean and all(results.get(group, {}).get(point, False) for group, point in needs)
        finals.append(ok)
        print(f"{meaning}: {verdict(ok)}")
    final = verdict(all(finals))
    print("experiment 47:", final)
    return final


# --- self-check -------------------------------------------------------------

S = INVENTORY
STACK, HEAP = 0xDA28EEF18, 0x1C56556CCC0


def hexgroups(data):
    return "[" + " ".join(data[i:i + 4].hex() for i in range(0, len(data), 4)) + "]"


def le(value, size=16):
    return value.to_bytes(4, "little") + bytes(size - 4) if value is not None else None


class Log:
    """Builds a made-up log in the proxy's format."""

    def __init__(self):
        self.lines, self.numbers, self.cb = [], {}, 0

    def call(self, ms, position, rdx, r8, r9, rax=1, around=None):
        """`around`: (register, before value or None, after value or None)
        for an `after ... before` note; None is `not readable`."""
        n = self.numbers[position] = self.numbers.get(position, 0) + 1
        p = f"{ms} ms ThreadId(1) {S}#{position}"
        self.lines.append(f"{p} call {n} rcx=0x1 rdx=0x{rdx:x} r8=0x{r8:x} r9=0x{r9:x}")
        self.lines.append(f"{p} return {n} rax=0x{rax:x}")
        if around is not None:
            register, before, value = around
            b = hexgroups(le(before)) if before is not None else "not readable"
            a = hexgroups(le(value)) if value is not None else "not readable"
            self.lines.append(f"{p} return {n} after {register}->{a} before {b}")

    def callback(self, ms, number, payload):
        self.cb += 1
        header = (1).to_bytes(4, "little") + number.to_bytes(4, "little") + bytes(8) \
            + len(payload).to_bytes(4, "little") + bytes(4)
        first = f" first {hexgroups(payload)}" if number in (READY, FULL) else ""
        self.lines.append(f"{ms} ms ThreadId(1) Steam_BGetCallback return {self.cb} wrote rdx->{hexgroups(header)} "
                          f"r8->[00000000 00000000 00000000 00000000] payload: size {len(payload)} "
                          f"sha256 {'0' * 64}{first}")

    def ready(self, ms, handle):
        self.callback(ms, READY, handle.to_bytes(4, "little") + (1).to_bytes(4, "little"))

    def full(self, ms, handle):
        self.callback(ms, FULL, handle.to_bytes(4, "little"))


def cc_log(h6=0, extra=1, from20=False, ret6=1, twice=False, early21=0, small_r9=True, n_buffer=5,
           def_size=1, six_before=0xFFFFFFFF, n_null=5, read6=True, extra2=None):
    """A Cave Crawlers-like log: 6, 21, 20, a 4702, 21 twice, two 4700 (three
    with `extra2`), a 4701, 1."""
    log = Log()
    log.call(838, 6, STACK, HEAP, 0x163, rax=ret6, around=("rdx", six_before, h6))
    log.call(839, 21, 0, STACK - 0x60, 0x173 if small_r9 else 0x1C773C39390, rax=early21,
             around=("r8", 0xAAAA, 0xAAAA))
    log.call(840, 20, 0xF, HEAP, 0x16F, around=("r8", 0x8888, extra if from20 else 0x8888))
    log.callback(1038, DEFINITIONS, bytes(def_size))
    log.call(1038, 21, 0, STACK - 0x130, 0x1C773C39390, around=("r8", 0, n_null))
    log.call(1038, 21, 0x1C8845B41A0, STACK - 0x130, 0x1C773C39390, around=("r8", n_null, n_buffer))
    log.ready(1038, extra)
    if extra2 is not None:
        log.ready(1039, extra2)
    log.full(1312, h6)
    if read6:
        log.call(1313, 1, h6, 0, STACK - 0x1F8, around=("r9", 0, 0))
    log.ready(1313, h6)
    if twice:
        log.ready(1400, h6)
    return log.lines


def bc_log(h6=2, h11=0, h13=1, wrong_full=False, write11=True, extra=False, late_extra=False,
           r9_writes=True, counts=(1, 1, 133), orphan=False, before13=0xFFFFFFFF):
    """A Bongo Cat-like log: 11, 13, 6, 26, a 4702, 4701 and 4700s, then 3, 1, 1, 3, 5 per handle."""
    log = Log()
    log.call(760, 11, STACK, 0x28, 0x7FFD53D65620, around=("rdx", 0xFFFFFFFF, h11 if write11 else 0xFFFFFFFF))
    log.call(761, 13, STACK - 0x38, HEAP, 0x2, around=("rdx", before13, h13))
    log.call(764, 6, STACK + 0xB00, 0x27, 0x7FFD53D65620, around=("rdx", 0xFFFFFFFF, h6))
    log.call(765, 26, 0x18, 0x1, 0x7FFD53D65620, rax=0xEB7B40A81B864836)
    log.callback(1013, DEFINITIONS, bytes(1))
    log.full(1319, h6 + 9 if wrong_full else h6)
    previous = 0x4B
    ms = 1319
    for handle, count in ((h6, counts[2]), (h13, counts[1]), (h11, counts[0])):
        log.ready(ms, handle)
        wide = 0x24100000000 | handle
        log.call(ms + 1, 3, 0x4B00000000 | handle, 1, 1, rax=0x6B0E2D27)
        log.call(ms + 1, 1, wide, 0, 0x4B60CEDDF8, around=("r9", previous if r9_writes else count, count))
        log.call(ms + 1, 1, wide, HEAP + 0x1000, 0x4B60CEDDF8, around=("r9", count, count))
        log.call(ms + 2, 5, handle, wide, 0x3A, rax=0x241A78B1148)
        previous = count
        ms += 50
    if extra:
        log.ready(1500, 0x33)
    if orphan:
        log.call(1510, 1, 0x24100000044, 0, 0x4B60CEDDF8, around=("r9", 7, 1))
    if late_extra:
        log.call(60298, 17, 0x18, STACK, HEAP, rax=0x23F0ED61148)
        log.call(60603, 18, STACK + 0x200, 0x23D0000000A, 0x7FFDB58A5620)
        log.ready(60898, 0x33)
    return log.lines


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
        starts, counter = [], [0]

        def record(app, lines, at="2030-01-01 10:00:00"):
            counter[0] += 1
            name = f"observe-{counter[0]}.log"
            (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
            starts.append(f"{at} start {app}")
            starts.append(f"{at[:-2]}30 log {app} {name}")
            (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
            return str(folder / name)

        def run(paths):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                final = main(paths)
            return final, buffer.getvalue().splitlines()

        def expect(case, paths, final, failing=(), line=None):
            """main's result must be `final`; the checks printed as MISMATCH
            must be exactly `failing` (labels such as "H1"), and `line` (one
            line or a list of lines), if given, must be printed."""
            got, lines = run(paths)
            wanted = [] if line is None else [line] if isinstance(line, str) else list(line)
            missing = [w for w in wanted if w not in lines]
            bad = sorted({m.group(1) for printed in lines
                          if (m := re.search(r"\) (\w+): .* -> MISMATCH$", printed))})
            ok = got == final and bad == sorted(failing) and not missing
            print(f"self-check '{case}': experiment {got}, expected {final}; failing checks {bad}, "
                  f"expected {sorted(failing)}" + (f"; {len(wanted) - len(missing)} of {len(wanted)} lines found"
                                                   if wanted else "") + f" -> {verdict(ok)}")
            for w in missing:
                print(f"    missing: {w}")
            if not ok:
                failed.append(case)
                for printed in lines:
                    print(f"    | {printed}")

        def pair(cc=None, bc=None):
            return [record(CC, cc if cc is not None else cc_log()), record(BC, bc if bc is not None else bc_log())]

        def labels(paths):
            """The line labels of a pair: (Cave Crawlers, Bongo Cat)."""
            return f"{Path(paths[0]).name} (Cave Crawlers)", f"{Path(paths[1]).name} (Bongo Cat)"

        def x_line(total, by20, by21, both, none):
            return (f"    X (recorded): {total} callbacks 4700 not for a handle of 6: {by20} from 20, "
                    f"{by21} from 21, {both} from 20 and 21, {none} from no logged call")

        good = pair()
        PLAN_COMMITTED = None
        expect("plan time not set", good, MISMATCH, line="plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
        expect("all good (the extra 4700 from no logged call)", good, MATCH, line=x_line(1, 0, 0, 0, 1))
        expect("the extra 4700 from 20", pair(cc=cc_log(from20=True)), MATCH, line=x_line(1, 1, 0, 0, 0))
        # 21's NULL call writes N = 5 at r8; a 4700 for handle 5 counts as
        # "from 21" (as a coincidence of N and a handle would, too).
        expect("the extra 4700 from 21", pair(cc=cc_log(extra=5)), MATCH, line=x_line(1, 0, 1, 0, 0))
        expect("the extra 4700 from 20 and 21", pair(cc=cc_log(extra=5, from20=True)), MATCH,
               line=x_line(1, 0, 0, 1, 0))
        expect("one extra 4700 from 20, one from 21", pair(cc=cc_log(from20=True, extra2=5)), MATCH,
               line=x_line(2, 1, 1, 0, 0))
        expect("handle 0 and 1 swapped", pair(cc=cc_log(h6=7, extra=6), bc=bc_log(h6=5, h11=7, h13=6)), MATCH)
        expect("duplicate log", good + [good[0]], MISMATCH, line="a log was given twice -> MISMATCH")
        other = record(999, cc_log())
        expect("wrong game", good + [other], MISMATCH,
               line=f"{Path(other).name}: game 999 not expected or given twice -> MISMATCH")
        early = record(CC, cc_log(), at="2029-12-31 09:00:00")
        expect("too early", [early, good[1]], MISMATCH,
               line=f"{Path(early).name} (Cave Crawlers): started 2029-12-31 09:00:00, before the plan "
                    "commit 2030-01-01 09:00:00 -> MISMATCH")
        expect("a game missing", good[:1], MISMATCH, line="1 of the two games lack an accepted log -> MISMATCH")
        expect("H1: 6 returns 0", pair(cc=cc_log(ret6=0)), MISMATCH, ["H1"])
        expect("H2: 4701 for another handle", pair(bc=bc_log(wrong_full=True)), MISMATCH, ["H2"])
        expect("H3: two 4700 for 6's handle", pair(cc=cc_log(twice=True)), MISMATCH, ["H3"])
        paths = pair(cc=cc_log(read6=False))
        expect("H3: 6's handle never read by 1 or 3", paths, MISMATCH, ["H3"],
               line=f"{labels(paths)[0]} H3: 2 of 2 callbacks 4700 with size 8; 0 of 1 handles of 6 with "
                    "exactly one 4700, read by 1 or 3 after it -> MISMATCH")
        paths = pair(cc=cc_log(six_before=0))
        cc_label = labels(paths)[0]
        expect("H1: 6 leaves the handle that was there (before == after, not written)", paths, MISMATCH,
               ["H1", "H2", "H3"],
               line=[f"{cc_label} H1: 1 calls of 6, all true with a small handle written: no -> MISMATCH",
                     f"{cc_label} H2: 0 of 1 callbacks 4701 with size 4, a handle of 6 and a 4700 for it "
                     "next -> MISMATCH",
                     f"{cc_label} H3: 2 of 2 callbacks 4700 with size 8; 0 of 0 handles of 6 with exactly "
                     "one 4700, read by 1 or 3 after it -> MISMATCH",
                     x_line(2, 0, 0, 0, 2)])
        expect("C2: 4702 of size 2", pair(cc=cc_log(def_size=2)), MISMATCH, ["C2"])
        expect("C3: 21 true before the 4702", pair(cc=cc_log(early21=1)), MISMATCH, ["C3"])
        expect("C4: no small r9", pair(cc=cc_log(small_r9=False)), MISMATCH, ["C4"])
        expect("C5: another count after the buffer call", pair(cc=cc_log(n_buffer=6)), MISMATCH, ["C5"])
        paths = pair(cc=cc_log(n_null=0, n_buffer=0))
        expect("C5: the NULL call leaves 0", paths, MISMATCH, ["C5"],
               line=f"{labels(paths)[0]} C5: a count of at least 1 at r8 after the NULL call, the same after "
                    "the buffer call: no -> MISMATCH")
        expect("B1: 11 writes nothing", pair(bc=bc_log(write11=False)), MISMATCH, ["B1", "B2", "B3"])
        paths = pair(bc=bc_log(before13=None))
        bc_label = labels(paths)[1]
        expect("B1: 13's bytes before the call not readable", paths, MISMATCH, ["B1", "B2", "B3"],
               line=[f"{bc_label} B1: 1 of 1 calls of 11, 0 of 1 calls of 13 true with a small handle written "
                     "at rdx -> MISMATCH",
                     f"{bc_label} B2: handles of 6, 11 and 13 all different: no; 1 of 1 handles of 11 and 13 "
                     "with exactly one 4700, read by 1 or 3 after it -> MISMATCH",
                     f"{bc_label} B3: 2 of 3 callbacks 4700 for a handle 6, 11 or 13 wrote -> MISMATCH"])
        expect("B2: 13 and 11 write the same handle", pair(bc=bc_log(h13=0)), MISMATCH, ["B2"])
        expect("B3: a 4700 for a handle no call wrote", pair(bc=bc_log(extra=True)), MISMATCH, ["B3"])
        expect("window: the same 4700 after 17 and 18", pair(bc=bc_log(late_extra=True)), MATCH)
        expect("P1: 1 for a handle without a 4700", pair(bc=bc_log(orphan=True)), MISMATCH, ["P1"])
        expect("P2: r9 the same before and after", pair(bc=bc_log(r9_writes=False)), MISMATCH,
               ["P2", "P5"])
        expect("P3: every count above 1", pair(bc=bc_log(counts=(2, 3, 133))), MISMATCH, ["P3"])
        expect("P5: a printable first byte", pair(bc=bc_log(counts=(0, 0, 0x41))), MISMATCH, ["P5"])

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
