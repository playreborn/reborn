"""Experiment 50 (docs/shim/meanings.md, "Experiment 50", loop iteration
33): follow-up of experiment 47 for STEAMINVENTORY_INTERFACE_V003
position 6 with the callbacks 4700 and 4701, and positions 11 and 13.
Candidates from https://partner.steamgames.com/doc/api/ISteamInventory
(read 2026-12-01).

Games (tools/shim/games.json), no input:
  Cave Crawlers (2143030)  one run     positions 6, 20, 1; callbacks 4700, 4701
  Bongo Cat (3419430)      three runs  positions 11, 13, 6, 1, 3; callbacks 4700, 4701

Reads: none new. The `after rdx->[...] before [...]` notes of 6, 11 and
13 and `after r9->[...] before [...]` of 1 are those of experiment 47
(ADR 0069); 4700 and 4701 payloads are listed since experiment 34. The
proxy has to be built from a branch that has them (main since PR #83).

Terms. S = STEAMINVENTORY_INTERFACE_V003. Order is line order in the log
("after a call" means a later line than the call line). The window is
everything (S calls and callback headers) before the first call of S 17
or 18. For a call of 6, 11 or 13: it "left h" if both readings of its rdx
note are readable and the after reading's first four bytes are h; it
"wrote h" if it left h and the before reading's first four bytes differ
(visible write). Small: below 0x10000. "The 4700s for h after a call":
callback headers 4700 with payload bytes 0..4 = h after the call and
before the next visible write of h by a later call of 6, 11 or 13
(handles are reused after they are freed). "Read by 1 or 3": a call of S
1 or 3 after the call with h in the low 32 bits of rdx.

Predictions (fixed in the plan):
H0  In at least one accepted log a call of 6 wrote its handle (visible).
H1  (every log) S 6 is called; every call returns 1 and left a small h.
H2  (every log) At least one 4701; each has payload size 4, bytes 0..4 a
    value a call of 6 left before it, and the next callback header is a
    4700 with the same bytes 0..4.
H3  (every log) Every 4700 has payload size 8 and payload bytes. Every h
    a call of 6 left gets exactly one 4700 for h after the call and is
    read by 1 or 3 after the call (experiment 47 asked for the read after
    the 4700; Cave Crawlers reads after the 4701, before the 4700).

Positions 11 and 13, per Bongo Cat log and call, with L the value it left:
K   the call returns 1, L is small, exactly one 4700 for L after the call,
    L read by 1 or 3, and L differs from every value another call of 6,
    11 or 13 in the log wrote and, if the call did not write L itself,
    from every value such a call left;
V   the call wrote L (visible);
R   the call returns 1, both readings are readable, and L is no new
    handle of the call: no 4700 for L anywhere after it in the window, or
    it did not write L and another call of 6, 11 or 13 in the log wrote L.
Outcome per position, over the three Bongo Cat logs:
  "handle at rdx"     every call in every log K, and some call V and K;
  "no handle at rdx"  some call R, and no call V and K;
  "not decided"       otherwise (also when both of the above would hold).
D   (13 only) in a log where a call of 13 is V and K, a call of 1 with r8
    0 and its L in the low 32 bits of rdx, after the 4700 for L, left a
    count of at least 1 at r9. With "handle at rdx" and D,
    DeserializeResult leaves 13's list (AS2).

Recorded, deciding nothing: X (Cave Crawlers) each 4700 not for a value
6 left, "from 20" if a call of 20 before it wrote that value at r8, else
"from no logged call"; the calls of 20 and how many had r8 0. Y (Bongo
Cat) each 4700 not for a value 6, 11 or 13 left.

What decides what (meanings.md):
  position 6, callbacks 4700, 4701:  H0, and H1-H3 in all four logs -> match
  position 11:  outcome over the Bongo Cat logs
  position 13:  outcome over the Bongo Cat logs, and D

Logs (LOOP.md step 4): exactly one Cave Crawlers and three Bongo Cat
logs, each a different file run.sh recorded in starts.log; their starts
must not be earlier than PLAN_COMMITTED, and they must be the first
Cave Crawlers log and the first three Bongo Cat logs starts.log lists
after PLAN_COMMITTED (no choosing among runs). Run order (starts.log):
the first four starts of these two games after PLAN_COMMITTED are Cave
Crawlers, then Bongo Cat three times, with no other start of them in
between; each of these starts has a log line before the next start (a
start without one is a MISMATCH "run without log", never skipped).
A failed log check makes
every part MISMATCH / not decided. PLAN_COMMITTED is the committer time
(local, as run.sh writes starts.log) of the commit with the final plan
text; while it is None every log is rejected.

Never prints a handle, a count, an address or payload bytes; only
counts of calls and callbacks, yes/no and the outcomes.

Usage: python tools/shim/experiments/050_inventory_followup.py <log>...
       python tools/shim/experiments/050_inventory_followup.py --self-check
"""
import contextlib
import io
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

INVENTORY = "STEAMINVENTORY_INTERFACE_V003"
CC, BC = 2143030, 3419430
GAMES = {CC: ("Cave Crawlers", "CC", 1), BC: ("Bongo Cat", "BC", 3)}
READY, FULL = 4700, 4701
LATE = (17, 18)
SOURCES = (6, 11, 13)
SMALL = 0x10000
PLAN_COMMITTED = datetime(2026, 12, 1, 6, 0, 5)  # commit c8a6068 on loop/plan-33-inventory-followup (plan after review, local committer time)

AROUND = re.compile(r"^after (rdx|r8|r9)->(\[[0-9a-f ]+\]|not readable) before (\[[0-9a-f ]+\]|not readable)$")
MATCH, MISMATCH = "match", "MISMATCH"
HANDLE, NO_HANDLE, OPEN = "handle at rdx", "no handle at rdx", "not decided"


def verdict(ok):
    return MATCH if ok else MISMATCH


def yes(flag):
    return "yes" if flag else "no"


def u32(data, at=0):
    if data is None or len(data) < at + 4:
        return None
    return int.from_bytes(data[at:at + 4], "little")


def parse_hex(text):
    return None if text == "not readable" else bytes.fromhex(text.strip("[]").replace(" ", ""))


def around(call, register):
    """(after bytes, before bytes) of the call's note for `register`;
    (None, None) without one; an unreadable side is None."""
    for extra in call.extra:
        m = AROUND.match(extra)
        if m and m.group(1) == register:
            return parse_hex(m.group(2)), parse_hex(m.group(3))
    return None, None


def left(call):
    """(L, wrote) for a call of 6, 11 or 13, or None if a reading is missing."""
    after, before = around(call, "rdx")
    a, b = u32(after), u32(before)
    if a is None or b is None:
        return None
    return a, a != b


@dataclass
class Callback:
    seq: int
    ms: int
    number: int
    size: int | None
    first: bytes | None

    @property
    def handle(self):
        return u32(self.first)


def parse(path):
    """S calls (with .seq, the line number of the call line) and callback
    headers of a log, in line order."""
    calls, cbs, open_calls = [], [], {}
    for seq, raw in enumerate(open(path, encoding="utf-8", errors="replace")):
        line = observelog.clean(raw)
        m = observelog.LINE.match(line)
        if m:
            ms, interface, pos, kind, number, rest = m.groups()
            if interface != INVENTORY:
                continue
            key = (int(pos), int(number))
            if kind == "call":
                if "answered by Reborn" in rest:
                    continue
                c = observelog.Call(int(ms), interface, int(pos), int(number), rest)
                c.seq = seq
                open_calls[key] = c
                calls.append(c)
            elif key in open_calls:
                c = open_calls[key]
                if rest.startswith("rax="):
                    c.rax = observelog.register("rax", rest)
                else:
                    c.extra.append(rest)
            continue
        e = observelog.EXPORT.match(line)
        if e and e.group(4) == "return" and e.group(6).startswith("wrote "):
            export = observelog.Export(int(e.group(1)), int(e.group(2)), e.group(3), "wrote",
                                       int(e.group(5)), e.group(6))
            h = observelog.header(export)
            if h is not None:
                cbs.append(Callback(seq, int(e.group(1)), h.u32(4), h.payload_size, h.payload_first))
    return calls, cbs


def window(path):
    calls, cbs = parse(path)
    cut = min((c.seq for c in calls if c.position in LATE), default=None)
    if cut is not None:
        calls = [c for c in calls if c.seq < cut]
        cbs = [cb for cb in cbs if cb.seq < cut]
    return calls, cbs, cut is not None


class Log:
    """One log's window with the derived facts."""

    def __init__(self, path):
        self.calls, self.cbs, self.cut = window(path)
        self.sources = [c for c in self.calls if c.position in SOURCES]
        self.left = {id(c): left(c) for c in self.sources}
        self.visible = [(c.seq, lv[0]) for c in self.sources if (lv := self.left[id(c)]) and lv[1]]

    def readies_for(self, call, h):
        nxt = min((s for s, v in self.visible if v == h and s > call.seq), default=None)
        return [cb for cb in self.cbs if cb.number == READY and cb.handle == h
                and cb.seq > call.seq and (nxt is None or cb.seq < nxt)]

    def read_after(self, call, h):
        return any(c.position in (1, 3) and observelog.low32(c.reg("rdx")) == h and c.seq > call.seq
                   for c in self.calls)

    def conflict(self, call, h, wrote):
        """Another call of 6, 11 or 13 wrote h, or left h while this call
        did not write it (a visible write wins over an unchanged value)."""
        return any((lv := self.left[id(c)]) is not None and lv[0] == h and (lv[1] or not wrote)
                   for c in self.sources if c is not call)

    def k(self, call):
        lv = self.left[id(call)]
        if call.rax != 1 or lv is None or lv[0] >= SMALL:
            return False
        h, wrote = lv
        return (len(self.readies_for(call, h)) == 1 and self.read_after(call, h)
                and not self.conflict(call, h, wrote))

    def v(self, call):
        lv = self.left[id(call)]
        return lv is not None and lv[1]

    def r(self, call):
        lv = self.left[id(call)]
        if call.rax != 1 or lv is None:
            return False
        h, wrote = lv
        if not any(cb.number == READY and cb.handle == h and cb.seq > call.seq for cb in self.cbs):
            return True
        return not wrote and any(v == h and s != call.seq for s, v in self.visible)


def check_common(log, label, results):
    def say(point, ok, text):
        results[point] = ok
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    gets = [c for c in log.calls if c.position == 6]
    lefts = [log.left[id(c)] for c in gets]
    ok = bool(gets) and all(c.rax == 1 for c in gets) and all(lv is not None and lv[0] < SMALL for lv in lefts)
    say("H1", ok, f"{len(gets)} calls of 6, all true and left a small value: {yes(ok)}")
    results["wrote6"] = any(lv is not None and lv[1] for lv in lefts)
    print(f"{label} 6 wrote its value visibly (for H0): {yes(results['wrote6'])}")

    fulls = [i for i, cb in enumerate(log.cbs) if cb.number == FULL]
    good = 0
    for i in fulls:
        cb = log.cbs[i]
        nxt = log.cbs[i + 1] if i + 1 < len(log.cbs) else None
        before6 = [lv[0] for c, lv in zip(gets, lefts) if lv is not None and c.seq < cb.seq]
        if (cb.size == 4 and cb.handle is not None and cb.handle in before6
                and nxt is not None and nxt.number == READY and nxt.handle == cb.handle):
            good += 1
    say("H2", bool(fulls) and good == len(fulls),
        f"{good} of {len(fulls)} callbacks 4701 with size 4, a value 6 left and a 4700 for it next")

    readies = [cb for cb in log.cbs if cb.number == READY]
    shaped = sum(1 for cb in readies if cb.size == 8 and cb.first is not None and len(cb.first) >= 8)
    once = sum(1 for c, lv in zip(gets, lefts) if lv is not None
               and len(log.readies_for(c, lv[0])) == 1 and log.read_after(c, lv[0]))
    ok = bool(readies) and shaped == len(readies) and bool(gets) and once == len(gets)
    say("H3", ok, f"{shaped} of {len(readies)} callbacks 4700 with size 8; {once} of {len(gets)} calls of 6 "
        "whose value got exactly one 4700 and was read by 1 or 3 after the call")


def record_cc(log, label):
    lefts6 = {lv[0] for c in log.sources if c.position == 6 and (lv := log.left[id(c)])}
    others = [cb for cb in log.cbs if cb.number == READY and cb.handle not in lefts6]
    w20 = []
    for c in log.calls:
        if c.position == 20:
            after, before = around(c, "r8")
            a, b = u32(after), u32(before)
            if a is not None and b is not None and a != b:
                w20.append((c.seq, a))
    by20 = sum(1 for cb in others if any(v == cb.handle and s < cb.seq for s, v in w20))
    print(f"    X (recorded): {len(others)} callbacks 4700 not for a value 6 left: {by20} from 20, "
          f"{len(others) - by20} from no logged call")
    twenties = [c for c in log.calls if c.position == 20]
    print(f"    20 (recorded): {len(twenties)} calls, {sum(1 for c in twenties if c.reg('r8') == 0)} with r8 0")


def check_bc(log, label):
    """{position: {"K": all K, "VK": some V and K, "R": some R, "D": D}} of one log."""
    out = {}
    for position in (11, 13):
        mine = [c for c in log.sources if c.position == position]
        ks = [log.k(c) for c in mine]
        vs = [log.v(c) for c in mine]
        rs = [log.r(c) for c in mine]
        d = False
        if position == 13:
            for c, k, v in zip(mine, ks, vs):
                if not (k and v):
                    continue
                h = log.left[id(c)][0]
                ready = log.readies_for(c, h)[0]
                d = d or any(o.position == 1 and o.reg("r8") == 0 and observelog.low32(o.reg("rdx")) == h
                             and o.seq > ready.seq and (n := u32(around(o, "r9")[0])) is not None and n >= 1
                             for o in log.calls)
        out[position] = {"K": bool(mine) and all(ks), "VK": any(k and v for k, v in zip(ks, vs)),
                         "R": any(rs), "D": d}
        extra = f", D: {yes(d)}" if position == 13 else ""
        print(f"{label} {position}: {len(mine)} calls; K: {sum(ks)}, V: {sum(vs)}, R: {sum(rs)}{extra}")
    tied = set()
    for c in log.sources:
        lv = log.left[id(c)]
        if lv is not None:
            tied.update(id(cb) for cb in log.readies_for(c, lv[0]))
    readies = [cb for cb in log.cbs if cb.number == READY]
    print(f"    Y (recorded): {sum(1 for cb in readies if id(cb) not in tied)} of {len(readies)} callbacks 4700 "
          "not for a value 6, 11 or 13 left")
    return out


def outcome(per_log, position):
    facts = [f[position] for f in per_log]
    if not facts:
        return OPEN
    handle = all(f["K"] for f in facts) and any(f["VK"] for f in facts)
    none = any(f["R"] for f in facts) and not any(f["VK"] for f in facts)
    if handle and not none:
        return HANDLE
    if none and not handle:
        return NO_HANDLE
    return OPEN


def runs_after_plan():
    """[(app, start time, [log names])] in starts.log order: every `start`
    line of Cave Crawlers or Bongo Cat not earlier than PLAN_COMMITTED,
    with the `log` lines of the same app that follow it before the next
    `start` line (run.sh runs one game at a time)."""
    try:
        lines = open(observelog.log_dir() / "starts.log", encoding="utf-8").read().splitlines()
    except OSError:
        return []
    runs, current = [], None
    for line in lines:
        parts = line.split()
        if len(parts) == 4 and parts[2] == "start":
            current = None
            if parts[3].isdigit() and int(parts[3]) in GAMES:
                at = datetime.strptime(parts[0] + " " + parts[1], "%Y-%m-%d %H:%M:%S")
                if at >= PLAN_COMMITTED:
                    current = (int(parts[3]), at, [])
                    runs.append(current)
        elif len(parts) == 5 and parts[2] == "log" and current is not None and parts[3] == str(current[0]):
            if parts[4] not in current[2]:
                current[2].append(parts[4])
    return runs


ORDER = [CC] + [BC] * GAMES[BC][2]


def check_runs():
    """The run order the plan sets (Cave Crawlers once, then Bongo Cat
    three times, no other start of these games in between) and a log line
    for each of these runs, from starts.log. Returns (ok, {app: [first log
    name of each of its planned runs]})."""
    runs = runs_after_plan()[:len(ORDER)]
    ok = True
    for app, at, names in runs:
        if not names:
            print(f"starts.log: {GAMES[app][0]} started {at} has no log line (run without log) -> MISMATCH")
            ok = False
    if [app for app, _, _ in runs] != ORDER:
        seen = ", ".join(GAMES[app][0] for app, _, _ in runs) or "none"
        print(f"starts.log: the first runs of these games after the plan time are {seen}; the plan sets "
              "Cave Crawlers, then Bongo Cat three times -> MISMATCH")
        ok = False
    firsts = {app: [names[0] for a, _, names in runs if a == app and names] for app in GAMES}
    return ok, firsts


def main(paths):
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
        if app not in GAMES:
            print(f"{name}: game {app} not expected -> MISMATCH")
            clean = False
            continue
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({GAMES[app][0]}): started {started}, before the plan commit "
                  f"{PLAN_COMMITTED} -> MISMATCH")
            clean = False
            continue
        accepted[app].append(path)
    if PLAN_COMMITTED is not None:
        order_ok, firsts = check_runs()
        clean = clean and order_ok
        for app, (game, _, wanted) in GAMES.items():
            names = sorted(Path(p).name for p in accepted[app])
            if len(names) != wanted:
                print(f"{game}: {len(names)} accepted logs, {wanted} needed -> MISMATCH")
                clean = False
            elif names != sorted(firsts[app]):
                print(f"{game}: not the first {wanted} log(s) after the plan time in starts.log -> MISMATCH")
                clean = False

    results, bc_facts, wrote6 = [], [], False
    for app in (CC, BC):
        for path in accepted[app]:
            label = f"{Path(path).name} ({GAMES[app][0]})"
            log = Log(path)
            print(f"{label}: window {'ends at the first call of 17 or 18' if log.cut else 'is the whole log'}")
            r = {}
            check_common(log, label, r)
            wrote6 = wrote6 or r.pop("wrote6")
            results.append(r)
            if app == CC:
                record_cc(log, label)
            else:
                bc_facts.append(check_bc(log, label))
    print(f"H0: a call of 6 wrote its value visibly in some log: {yes(wrote6)} -> {verdict(wrote6)}")

    six = clean and wrote6 and len(results) == 4 and all(r.get(p) for r in results for p in ("H1", "H2", "H3"))
    print(f"position 6 and callbacks 4700, 4701: {verdict(six)}")
    o11 = outcome(bc_facts, 11) if clean else OPEN
    o13 = outcome(bc_facts, 13) if clean else OPEN
    print(f"position 11: {o11}")
    d = clean and o13 == HANDLE and any(f[13]["D"] for f in bc_facts)
    print(f"position 13: {o13}" + (f"; DeserializeResult ruled out (D): {yes(d)}" if o13 == HANDLE else ""))
    final = MATCH if six and o11 != OPEN and o13 != OPEN else MISMATCH
    print(f"experiment 50: {final}")
    return final, six, o11, o13, d


# --- self-check -------------------------------------------------------------

S = INVENTORY
STACK, HEAP, MODULE = 0x9F0A35D828, 0x25F2D3C1F50, 0x7FFD54215620


def hexgroups(data):
    return "[" + " ".join(data[i:i + 4].hex() for i in range(0, len(data), 4)) + "]"


def le(value, size=16):
    return value.to_bytes(4, "little") + bytes(size - 4)


class Made:
    """A made-up log in the proxy's format."""

    def __init__(self):
        self.lines, self.numbers, self.cb = [], {}, 0

    def call(self, ms, position, rdx, r8, r9, rax=1, note=None):
        """`note`: (register, before or None, after or None); None is `not readable`."""
        n = self.numbers[position] = self.numbers.get(position, 0) + 1
        p = f"{ms} ms ThreadId(1) {S}#{position}"
        self.lines.append(f"{p} call {n} (rcx held the stand-in, now the real object) rcx=0x1 "
                          f"rdx=0x{rdx:x} r8=0x{r8:x} r9=0x{r9:x}")
        self.lines.append(f"{p} return {n} rax=0x{rax:x}")
        if note is not None:
            register, before, after = note
            b = hexgroups(le(before)) if before is not None else "not readable"
            a = hexgroups(le(after)) if after is not None else "not readable"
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


def cc_log(h6=0, extra=2, read_before_ready=True, twice=False, six_before=0xFFFFFFFF, read6=True, full_size=4):
    """Cave Crawlers-like: 6, 21, 20 (r8 0), a 4702, 21 twice, a 4700 for
    another handle, the 4701, 1 for 6's handle, then 6's 4700."""
    m = Made()
    m.call(1044, 6, STACK, HEAP, 0x4AB, note=("rdx", six_before, h6))
    m.call(1045, 21, 0, STACK - 0x60, 0xB, rax=0, note=("r8", 0, 0))
    m.call(1045, 20, 0xF, 0, 0xB, note=("r8", None, None))
    m.callback(1298, 4702, bytes(1))
    m.call(1298, 21, 0, STACK - 0x130, HEAP, note=("r8", 0, 5))
    m.call(1299, 21, HEAP + 0x100, STACK - 0x130, HEAP, note=("r8", 5, 5))
    m.ready(1299, extra)
    m.callback(1717, FULL, h6.to_bytes(4, "little") + bytes(full_size - 4))
    if read6 and read_before_ready:
        m.call(1717, 1, h6, 0, STACK - 0x1F8, note=("r9", 0, 0))
    m.ready(1718, h6)
    if read6 and not read_before_ready:
        m.call(1719, 1, h6, 0, STACK - 0x1F8, note=("r9", 0, 0))
    if twice:
        m.ready(1800, h6)
    return m.lines


def bc_log(h6=1, h11=2, h13=0, b13=0, ready13=None, extra=None, ret13=1, count13=1, late=False,
           unreadable13=False, b6=0, b11=0, ready11=None):
    """Bongo Cat-like: 11, 13, 6 (slots pre-zeroed: before 0), 26, a 4702,
    the 4701 and 4700 for 6, then 3, 1, 1, 3, 5 per handle. `h13` is what
    13 leaves; `ready13` the handle of the third 4700 (default h13);
    `extra` an additional 4700 handle no call left."""
    m = Made()
    m.call(699, 11, STACK, 0x18, MODULE, note=("rdx", b11, h11))
    m.call(701, 13, STACK - 0x38, HEAP, 0x2, rax=ret13,
           note=("rdx", None if unreadable13 else b13, h13))
    m.call(703, 6, STACK + 0xB00, 0x2C, MODULE, note=("rdx", b6, h6))
    m.call(703, 26, 0x18, 0x1, MODULE, rax=0x4F8293DA972D587B)
    m.callback(957, 4702, bytes(1))
    m.full(1189, h6)
    third = h13 if ready13 is None else ready13
    ms = 1189
    for handle, count in ((h6, 0x86), (h11 if ready11 is None else ready11, 1), (third, count13)):
        m.ready(ms, handle)
        m.call(ms + 1, 3, 0x9F00000000 | handle, 1, 1, rax=0x6B0E4AE3)
        m.call(ms + 1, 1, 0x25E00000000 | handle, 0, 0x9F0A35DCE8, note=("r9", 0, count))
        m.call(ms + 1, 1, 0x25E00000000 | handle, HEAP + 0x1000, 0x9F0A35DCE8, note=("r9", count, count))
        m.call(ms + 2, 5, handle, 0x25F00000000 | handle, 0x3A, rax=0x25F27501148)
        ms += 100
    if extra is not None:
        m.ready(1500, extra)
    if late:
        m.call(60257, 17, 0x18, STACK, HEAP, rax=0x25F27501148)
        m.call(60545, 18, STACK + 0x200, 0x25D0000000A, MODULE)
        m.ready(60807, 0x33)
    return m.lines


def self_check():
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

        def fresh(cc=None, bcs=None):
            """A new starts.log with one Cave Crawlers and three Bongo Cat logs."""
            starts.clear()
            bcs = bcs if bcs is not None else [bc_log(), bc_log(), bc_log()]
            return [record(CC, cc if cc is not None else cc_log())] + [record(BC, b) for b in bcs]

        def expect(case, paths, six, o11, o13, d=None, failing=(), lines=()):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                got = main(paths)
            printed = buffer.getvalue().splitlines()
            bad = sorted({m.group(1) for p in printed if (m := re.search(r"\) (H\d): .* -> MISMATCH$", p))})
            missing = [w for w in lines if w not in printed]
            ok = (got[1] == six and got[2] == o11 and got[3] == o13 and (d is None or got[4] == d)
                  and bad == sorted(failing) and not missing)
            print(f"self-check '{case}': 6 {verdict(got[1])}, 11 {got[2]}, 13 {got[3]}, D {yes(got[4])}; "
                  f"failing {bad} -> {verdict(ok)}")
            for w in missing:
                print(f"    missing: {w}")
            if not ok:
                failed.append(case)
                for p in printed:
                    print(f"    | {p}")

        PLAN_COMMITTED = None
        expect("plan time not set", fresh(), False, OPEN, OPEN,
               lines=["plan time not set yet (PLAN_COMMITTED) -> MISMATCH"])
        PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)

        # 13 left 0 unchanged in every run, a 4700 for 0: as observe-59980.
        expect("13 unchanged at 0 everywhere (as observe-59980)", fresh(), True, HANDLE, OPEN)
        # In one run 13 wrote a non-zero handle: 13 has a handle at rdx.
        paths = fresh(bcs=[bc_log(), bc_log(h6=0, h11=1, h13=2), bc_log(h6=2, h11=1, h13=0)])
        expect("13 wrote 2 in one run", paths, True, HANDLE, HANDLE, d=True,
               lines=["experiment 50: match"])
        expect("13 wrote a handle, its result has no items (no D)",
               fresh(bcs=[bc_log(h13=0), bc_log(h6=0, h11=1, h13=2, count13=0), bc_log()]),
               True, HANDLE, HANDLE, d=False)
        # 13 left 0 unchanged, no 4700 for 0, a 4700 for a handle no call left.
        paths = fresh(bcs=[bc_log(), bc_log(h6=2, h11=1, h13=0, ready13=7), bc_log()])
        expect("13 unchanged, no 4700 for its value", paths, True, HANDLE, NO_HANDLE,
               lines=["experiment 50: match"])
        # 6 wrote 0 visibly? Bongo Cat slots are 0 before: 6 left 0 unchanged and 13 too.
        expect("6 and 13 both unchanged at 0 (ambiguous)",
               fresh(bcs=[bc_log(h6=0, h11=1, h13=0, ready13=2), bc_log(), bc_log()]),
               True, HANDLE, OPEN)
        # 11 wrote 0 visibly over a slot that held something else; 13 left 0 unchanged: R.
        expect("13 unchanged at a value 11 wrote", fresh(bcs=[bc_log(h11=0, b11=5, h13=0, ready13=2),
                                                              bc_log(), bc_log()]),
               True, HANDLE, NO_HANDLE)
        expect("13 and 6 both wrote the same value", fresh(bcs=[bc_log(h6=2, h11=1, h13=2, ready13=0),
                                                                bc_log(), bc_log()]),
               True, HANDLE, OPEN)
        expect("contradiction: 13 wrote in one run, R in another",
               fresh(bcs=[bc_log(h6=0, h11=1, h13=2), bc_log(h6=2, h11=1, h13=0, ready13=7), bc_log()]),
               True, HANDLE, OPEN)
        expect("13 returns 0", fresh(bcs=[bc_log(h6=0, h11=1, h13=2, ret13=0), bc_log(), bc_log()]),
               True, HANDLE, OPEN)
        expect("13's before reading unreadable",
               fresh(bcs=[bc_log(unreadable13=True), bc_log(h6=0, h11=1, h13=2), bc_log()]),
               True, HANDLE, OPEN)
        expect("11 wrote a value without a 4700 in one run (contradiction)",
               fresh(bcs=[bc_log(h11=9, ready11=2), bc_log(), bc_log()]), True, OPEN, OPEN)
        expect("11 unchanged at 0 with a 4700 for 0, written elsewhere", fresh(bcs=[
            bc_log(h11=0, h13=2), bc_log(), bc_log()]), True, HANDLE, HANDLE)
        expect("window: a late 4700 after 17 and 18 is left out",
               fresh(bcs=[bc_log(late=True), bc_log(h6=0, h11=1, h13=2), bc_log()]), True, HANDLE, HANDLE)
        expect("Y: an extra 4700 does not decide 6", fresh(bcs=[bc_log(extra=0x33), bc_log(), bc_log()]),
               True, HANDLE, OPEN, lines=["    Y (recorded): 1 of 4 callbacks 4700 not for a value 6, 11 or 13 left"])

        # Position 6.
        expect("CC reads 6's handle after the 4701, before the 4700 (as observe-66580)",
               fresh(), True, HANDLE, OPEN,
               lines=["    X (recorded): 1 callbacks 4700 not for a value 6 left: 0 from 20, 1 from no logged call",
                      "    20 (recorded): 1 calls, 1 with r8 0"])
        expect("CC reads after the 4700", fresh(cc=cc_log(read_before_ready=False)), True, HANDLE, OPEN)
        expect("H3: two 4700s for 6's handle", fresh(cc=cc_log(twice=True)), False, HANDLE, OPEN, failing=["H3"])
        expect("H3: 6's handle never read", fresh(cc=cc_log(read6=False)), False, HANDLE, OPEN, failing=["H3"])
        expect("H2: 4701 of size 8", fresh(cc=cc_log(full_size=8)), False, HANDLE, OPEN, failing=["H2"])
        expect("H2: 4701 for 11's handle", fresh(bcs=[bc_log_wrong_full(), bc_log(), bc_log()]),
               False, HANDLE, OPEN, failing=["H2"])
        unseen = bc_log(h6=0, h11=1, h13=2)
        expect("H0: 6 never wrote visibly", fresh(cc=cc_log(six_before=0), bcs=[unseen, unseen, unseen]),
               False, HANDLE, HANDLE,
               lines=["H0: a call of 6 wrote its value visibly in some log: no -> MISMATCH"])

        # Log checks.
        good = fresh()
        expect("duplicate log", good + [good[1]], False, OPEN, OPEN, lines=["a log was given twice -> MISMATCH"])
        other = record(999, cc_log())
        expect("wrong game", good + [other], False, OPEN, OPEN,
               lines=[f"{Path(other).name}: game 999 not expected -> MISMATCH"])
        good = fresh()
        expect("only two Bongo Cat logs", good[:3], False, OPEN, OPEN,
               lines=["Bongo Cat: 2 accepted logs, 3 needed -> MISMATCH"])
        good = fresh()
        later = record(BC, bc_log(h6=0, h11=1, h13=2), at="2030-01-01 11:00:00")
        expect("a later run instead of one of the first three", good[:3] + [later], False, OPEN, OPEN,
               lines=["Bongo Cat: not the first 3 log(s) after the plan time in starts.log -> MISMATCH"])
        starts.clear()
        bongo_first = [record(BC, bc_log()), record(CC, cc_log()), record(BC, bc_log()), record(BC, bc_log())]
        expect("run order: Bongo Cat before Cave Crawlers", bongo_first, False, OPEN, OPEN,
               lines=["starts.log: the first runs of these games after the plan time are Bongo Cat, Cave Crawlers, "
                      "Bongo Cat, Bongo Cat; the plan sets Cave Crawlers, then Bongo Cat three times -> MISMATCH"])
        starts.clear()
        between = [record(CC, cc_log()), record(BC, bc_log())]
        record(CC, cc_log())
        between += [record(BC, bc_log()), record(BC, bc_log())]
        expect("run order: another Cave Crawlers start between the Bongo Cat runs", between, False, OPEN, OPEN,
               lines=["starts.log: the first runs of these games after the plan time are Cave Crawlers, Bongo Cat, "
                      "Cave Crawlers, Bongo Cat; the plan sets Cave Crawlers, then Bongo Cat three times -> MISMATCH"])
        starts.clear()
        gap = [record(CC, cc_log())]
        starts.append("2030-01-01 10:05:00 start 3419430")
        gap += [record(BC, b) for b in (bc_log(), bc_log(), bc_log())]
        expect("run without log", gap, False, OPEN, OPEN,
               lines=["starts.log: Bongo Cat started 2030-01-01 10:05:00 has no log line (run without log) -> MISMATCH",
                      "Bongo Cat: not the first 3 log(s) after the plan time in starts.log -> MISMATCH"])
        starts.clear()
        early = record(CC, cc_log(), at="2029-12-31 09:00:00")
        rest = [record(BC, b) for b in (bc_log(), bc_log(), bc_log())]
        expect("too early", [early] + rest, False, OPEN, OPEN,
               lines=[f"{Path(early).name} (Cave Crawlers): started 2029-12-31 09:00:00, before the plan commit "
                      "2030-01-01 09:00:00 -> MISMATCH",
                      "Cave Crawlers: 0 accepted logs, 1 needed -> MISMATCH"])

    if saved_env is None:
        os.environ.pop("LOCALAPPDATA", None)
    else:
        os.environ["LOCALAPPDATA"] = saved_env
    PLAN_COMMITTED = saved_plan
    print("self-check:", MATCH if not failed else f"MISMATCH ({len(failed)} cases)")
    return not failed


def bc_log_wrong_full():
    """A Bongo Cat-like log whose 4701 carries 11's handle (and the 4700
    after it too), not 6's."""
    lines = bc_log()
    out = []
    for line in lines:
        if "payload: size 4 " in line and "first [01000000]" in line:
            line = line.replace("first [01000000]", "first [02000000]")
        out.append(line)
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    main(sys.argv[1:])
