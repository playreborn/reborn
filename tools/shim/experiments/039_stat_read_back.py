"""Experiment 39 (docs/shim/meanings.md, "Experiment 39", loop iteration
20): STEAMUSERSTATS_INTERFACE_VERSION013 positions 1 and 3. Candidates
from https://partner.steamgames.com/doc/api/ISteamUserStats (read
2026-12-01): position 1 `GetStat( const char *pchName, int32 *pData )`,
position 3 `SetStat( const char *pchName, int32 nData )`.

Games (tools/shim/games.json):
  Pixel Puzzles Ultimate Jigsaw Puzzles (351030)  group PP
  Bongo Cat (3419430)                              group BC
No input in either game; both call positions 1 and 3 in their first
two seconds. Two fresh run.sh runs per game (run A, then run B, at least
1 minute apart, which run.sh enforces), in this order: Pixel Puzzles A,
Bongo Cat A, Pixel Puzzles B, Bongo Cat B. The logs of the two B runs
are given on the command line; each one's run A is found in starts.log.

Needs READS (crates/shim-observe, ADR 0043 and 0053), added on the
plan's branch: ("STEAMUSERSTATS_INTERFACE_VERSION013", 1,
Read::OutputBytes("r8")), the first 16 bytes at r8 after position 1
returns. The candidates write a stat value, an unlock flag, a global
total or a percentage there; none is a ticket, a token, a password or an
account identifier. The bytes stay in the local log; this script prints
only counts and match/MISMATCH, never a value, an address or a name.

The idea: a value position 3 got in r8 in run A of a game (followed by
a call of position 9, confirmed StoreStats) must come back from position
1 for the same name in run B, as the page says of GetStat ("Gets the
current value of the a stat for the current user") and SetStat ("Sets /
updates the value of a given stat"). Run A (the "previous run") is found
in starts.log: the game's `log` line just before run B's `start` line,
with no other start of that game between. Its log must still be in the
proxy's folder, and it must pass the freshness rule too (start at or
after PLAN_COMMITTED), so both runs are made after the plan and after
run.sh's account check (check_account.py).

A name X is *linked* when, in both logs, no call other than 013
positions 1 and 3 got X as a text, the previous log has a call of 3 with
X and the new log a call of 1 with X. For a linked X, N is the low 32
bits of r8 of the last call of 3 with X in the previous log. If run A
of a game made no call of 3 with any name run B gives position 1, that
game's comparison is "not decided": C2 and C3 print "not decided", and
the group is "not decided" unless another check gave MISMATCH. "Not
decided" is not a match. (A name set in run A and read in run B that
some other position also got is not linked; if that leaves none, C2
gives MISMATCH as before.)

Assumptions (stated in the plan):
  A1  A bool, 8-, 16- or 32-bit argument or result arrives with the upper
      32 bits of its 64-bit register zero (experiments 23, 24, 31, 32).
  A3  A pointer a function writes through is NULL or an address of at
      least 0x10000 (experiment 34).
  A6  A SteamAPICall_t result has non-zero upper 32 bits (experiment 23,
      C).
  A7  A stat of the account changes between two consecutive run.sh
      starts of a game only through calls that game makes in those runs
      (no play outside run.sh, no change on the server's side), and a
      position with fewer than 50 logged calls had all its calls logged.
  A8  Game memory at r8 that position 1 did not write does not happen to
      hold the value the previous run gave position 3 for that name.

Checks per log (S = STEAMUSERSTATS_INTERFACE_VERSION013):
  C0  The previous run is found, started at or after PLAN_COMMITTED, and
      its log is readable; every position
      of every STEAMUSERSTATS interface has fewer than 50 logged calls in
      it (A7).
  C1  S position 1 is called at least once; every call has an
      `after r8` note, an rdx text, no r8 text, and returns 0 or 1.
      Every call of S position 3 has an rdx text, no r8 text, r8 with
      upper 32 bits zero, and returns 0 or 1. (Rules out FindLeaderboard
      and FindOrCreateLeaderboard by A6, the GetUser* functions and
      GetAchievementDisplayAttribute, which need a text or name in r8.)
  C2  At least one linked name (not decided if run A set none of the
      names run B reads). For each: the last call of 3 with X in
      the previous log has r8 with upper 32 bits zero and a call of S
      position 9 after it; in the new log no call of 3 with X comes
      before the first call of 1 with X.
  C3  For every linked X, the first call of 1 with X in the new log
      returns 1 and the first four bytes of its `after r8` note, as a
      little-endian number, equal N. For at least one linked X,
      2 <= N < 0x800000 and N's lowest byte is at least 2 (so the bytes
      are no float holding N, whose bits are at least 0x3f800000, and no
      single unlock flag byte of 0 or 1).
  C4  At least one call of 3 returning 1 with 0 < r8 < 0x10000 (A3: no
      pointer, rules out GetStat, GetAchievement, GetGlobalStat and other
      writers at 3) and with r9's upper 32 bits non-zero or r8's low 32
      bits >= r9's (IndicateAchievementProgress needs a uint32 maximum
      greater than the current progress to return true, A1).
Group PP only:
  P1  The first call of any STEAMUSERSTATS interface in the new log is a
      call of S position 1 (no RequestGlobalStats or
      RequestGlobalAchievementPercentages before it, which GetGlobalStat,
      GetGlobalStatHistory and GetAchievementAchievedPercent need).
  P2  At least one call of S position 1 with 0 < r9 < 0x10000 (A3: no
      pointer, rules out GetAchievementAndUnlockTime).
Group BC only:
  B1  At least one call of S position 1 with non-zero upper 32 bits in r8
      (A1: no int32, rules out SetStat and IndicateAchievementProgress at
      position 1).

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, one log per game, and both
must be given. Freshness (LOOP.md step 4): a log, or the previous run's
log, whose start (observelog.start_of) is earlier than PLAN_COMMITTED is
rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text; it is set in a follow-up
commit. While it is None, every log is rejected.

Usage: python tools/shim/experiments/039_stat_read_back.py <run B log> <run B log>
       python tools/shim/experiments/039_stat_read_back.py --self-check
(the second runs made-up logs and a made-up starts.log in a temporary
folder through every check; no real file is read)
"""
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

S = "STEAMUSERSTATS_INTERFACE_VERSION013"
STATS_PREFIX = "STEAMUSERSTATS_INTERFACE_VERSION"
GET, SET, STORE = 1, 3, 9  # STORE: confirmed StoreStats (experiments 23 and 25)
LOGGED = 50  # the proxy logs the first 50 calls of each kind
GAMES = {
    351030: ("Pixel Puzzles Ultimate Jigsaw Puzzles", "PP"),
    3419430: ("Bongo Cat", "BC"),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 3, 4, 4)  # commit c0b4db2 on loop/plan-20-userstats013 (plan after review, local committer time)

USAGE = ("usage: python tools/shim/experiments/039_stat_read_back.py <run B log> <run B log>\n"
         "       python tools/shim/experiments/039_stat_read_back.py --self-check")


MATCH, MISMATCH, UNDECIDED = "match", "MISMATCH", "not decided"


def verdict(ok):
    return MATCH if ok else MISMATCH


def high(value):
    return value is not None and value >> 32 != 0


def previous_log(path, plan_committed):
    """The log of the run of the same game just before this one (run A),
    from starts.log, or (None, why). The game's lines must end with
    `log <previous>`, `start`, `log <this>` (the last `log` line for
    this log wins, as in observelog.app_of). Run A must have started at
    or after plan_committed (freshness, as for run B)."""
    name = Path(path).name
    try:
        lines = open(observelog.log_dir() / "starts.log", encoding="utf-8").read().splitlines()
    except OSError:
        return None, "no starts.log"
    at, app = None, None
    for i, line in enumerate(lines):
        parts = line.split()
        if len(parts) == 5 and parts[2] == "log" and parts[4] == name:
            at, app = i, parts[3]
    if at is None:
        return None, "log not in starts.log"
    own = [line.split() for line in lines[:at]]
    own = [p for p in own if len(p) >= 4 and p[2] in ("start", "log") and p[3] == app]
    if len(own) < 2 or own[-1][2] != "start" or own[-2][2] != "log" or len(own[-2]) != 5:
        return None, "no previous run just before this one"
    previous = observelog.log_dir() / own[-2][4]
    if not previous.is_file():
        return None, "previous log not in the proxy's folder"
    started = observelog.start_of(previous)
    if plan_committed is None or started is None or started < plan_committed:
        return None, f"previous run started {started}, before the plan commit {plan_committed}"
    return previous, None


def stats_calls(calls):
    return [c for c in calls if c.interface.startswith(STATS_PREFIX)]


def texts_elsewhere(calls):
    """Texts that some call other than S positions 1 and 3 got."""
    out = set()
    for c in calls:
        if c.interface == S and c.position in (GET, SET):
            continue
        out.update(c.texts.values())
    return out


def bool_result(c):
    return c.rax in (0, 1)


def check(new_path, prev_path, group, label):
    """C0 to C4 and the group's checks for one log. Returns MATCH,
    MISMATCH or UNDECIDED (run A set none of the names run B reads at
    position 1, every other check matched)."""
    verdicts = []

    def say(point, ok, text):
        verdicts.append(ok)
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    def undecided(point, text):
        print(f"{label} {point}: {text} -> {UNDECIDED}")

    new = observelog.calls(new_path)
    prev = observelog.calls(prev_path)
    counts = {}
    for c in stats_calls(prev):
        counts[(c.interface, c.position)] = counts.get((c.interface, c.position), 0) + 1
    full = bool(counts) and max(counts.values()) < LOGGED
    say("C0", full, f"previous run found and fresh, {len(counts)} positions called in it, "
        f"all with fewer than {LOGGED} logged calls: {full}")

    gets = [c for c in new if c.interface == S and c.position == GET]
    sets = [c for c in new if c.interface == S and c.position == SET]
    gets_ok = all(observelog.after_u32(c, "r8") is not None and "rdx" in c.texts
                  and "r8" not in c.texts and bool_result(c) for c in gets)
    sets_ok = all("rdx" in c.texts and "r8" not in c.texts and not high(c.reg("r8"))
                  and bool_result(c) for c in sets)
    say("C1", bool(gets) and gets_ok and sets_ok,
        f"{len(gets)} calls of 1 (each with an after-r8 note, a name, no r8 text, a 0/1 "
        f"result: {gets_ok}), {len(sets)} calls of 3 (each with a name, no r8 text, a "
        f"32-bit r8, a 0/1 result: {sets_ok})")

    elsewhere = texts_elsewhere(new) | texts_elsewhere(prev)
    prev_set_names = {c.texts["rdx"] for c in prev
                      if c.interface == S and c.position == SET and "rdx" in c.texts}
    new_get_names = {c.texts["rdx"] for c in gets if "rdx" in c.texts}
    shared = prev_set_names & new_get_names
    linked = sorted(shared - elsewhere)
    prev_at = {id(c): i for i, c in enumerate(prev)}
    new_at = {id(c): i for i, c in enumerate(new)}
    pairs, ok_c2 = [], bool(linked)
    for x in linked:
        last = [c for c in prev if c.interface == S and c.position == SET
                and c.texts.get("rdx") == x][-1]
        stored = any(c.interface == S and c.position == STORE
                     and prev_at[id(c)] > prev_at[id(last)] for c in prev)
        first_get = next(c for c in gets if c.texts.get("rdx") == x)
        set_before = any(c.texts.get("rdx") == x and new_at[id(c)] < new_at[id(first_get)]
                         for c in sets)
        if high(last.reg("r8")) or not stored or set_before:
            ok_c2 = False
        pairs.append((observelog.low32(last.reg("r8")), first_get))
    if shared:
        say("C2", ok_c2, f"{len(linked)} linked names, each stored after its last set in "
            f"the previous run and not set before its first read: {ok_c2}")
        equal = [n is not None and g.rax == 1 and observelog.after_u32(g, "r8") == n
                 for n, g in pairs]
        decisive = [n is not None and 2 <= n < 0x800000 and n & 0xFF >= 2 for n, _ in pairs]
        ok_c3 = bool(pairs) and all(equal) and any(e and d for e, d in zip(equal, decisive))
        say("C3", ok_c3, f"{sum(equal)} of {len(pairs)} linked names read back as the value "
            f"set in the previous run, {sum(decisive)} of them decisive")
    else:
        undecided("C2", "run A set none of the names run B reads at position 1")
        undecided("C3", "nothing to compare")

    small = [c for c in sets if c.rax == 1 and c.reg("r8") is not None
             and 0 < c.reg("r8") < 0x10000 and c.reg("r9") is not None
             and (high(c.reg("r9")) or observelog.low32(c.reg("r8")) >= observelog.low32(c.reg("r9")))]
    say("C4", bool(small), f"{len(small)} calls of 3 with a small non-zero r8, result 1 and "
        f"r9 no greater 32-bit maximum")

    if group == "PP":
        first = next(iter(stats_calls(new)), None)
        ok_p1 = first is not None and first.interface == S and first.position == GET
        say("P1", ok_p1, f"first STEAMUSERSTATS call is a call of 1: {ok_p1}")
        small_r9 = [c for c in gets if c.reg("r9") is not None and 0 < c.reg("r9") < 0x10000]
        say("P2", bool(small_r9), f"{len(small_r9)} calls of 1 with a small non-zero r9")
    else:
        wide = [c for c in gets if high(c.reg("r8"))]
        say("B1", bool(wide), f"{len(wide)} calls of 1 with a 64-bit r8")

    result = MISMATCH if not all(verdicts) else MATCH if shared else UNDECIDED
    print(f"{label} group {group}: {result}")
    return result


def evaluate(paths, plan_committed):
    """MATCH if both groups match, MISMATCH if anything gave MISMATCH or
    was rejected, otherwise UNDECIDED (not a match)."""
    ok, seen, undecided = True, set(), False
    if plan_committed is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        ok = False
    if len({Path(p).resolve() for p in paths}) != len(paths):
        print("a log was given twice -> MISMATCH")
        ok = False
    for path in paths:
        name = Path(path).name
        if not Path(path).is_file():
            print(f"{name}: not a file -> MISMATCH")
            ok = False
            continue
        app = observelog.app_of(path)
        if app not in GAMES or app in seen:
            print(f"{name}: game {app} not expected or given twice -> MISMATCH")
            ok = False
            continue
        game, group = GAMES[app]
        started = observelog.start_of(path)
        if plan_committed is None or started is None or started < plan_committed:
            print(f"{name} ({game}): started {started}, before the plan commit "
                  f"{plan_committed} -> MISMATCH")
            ok = False
            continue
        seen.add(app)
        label = f"{name} ({game})"
        prev, why = previous_log(path, plan_committed)
        if prev is None:
            print(f"{label} C0: {why} -> MISMATCH")
            print(f"{label} group {group}: MISMATCH")
            ok = False
            continue
        result = check(path, prev, group, label)
        ok = ok and result != MISMATCH
        undecided = undecided or result == UNDECIDED
    if set(GAMES) - seen:
        print("a known game has no accepted log -> MISMATCH")
        ok = False
    result = MISMATCH if not ok else UNDECIDED if undecided else MATCH
    print("experiment 39:", result)
    return result


def self_check():
    """Made-up logs and starts.log in a temporary folder; no real file."""
    def line(ms, iface, pos, n, regs, text=None, rax=1, after=None):
        out = [f"{ms} ms ThreadId(1) {iface}#{pos} call {n} rcx=0x1 " + " ".join(
            f"{r}=0x{v:x}" for r, v in regs.items()) + (f' rdx->"{text}"' if text else "")]
        out.append(f"{ms} ms ThreadId(1) {iface}#{pos} return {n} rax=0x{rax:x}")
        if after is not None:
            out.append(f"{ms} ms ThreadId(1) {iface}#{pos} return {n} after r8->["
                       f"{after.to_bytes(4, 'little').hex()} 00000000 11223344 55667788]")
        return out

    stack, heap = 0x7ff0_0000_1000, 0x7ff0_0000_2000

    def prev_log(game, value=0x54B, name="BongoTap", stored=True, extra_text=False, many=False,
                 wide_r8=False, no_set=False):
        out = []
        r8 = (1 << 40) | value if wide_r8 else value
        if game == "PP":
            out += line(10, S, GET, 1, {"rdx": heap, "r8": 0x15D340, "r9": 0x23}, name, after=None)
            if not no_set:
                out += line(11, S, SET, 1, {"rdx": heap, "r8": r8, "r9": 2}, name)
        else:
            out += line(10, S, 15, 1, {"rdx": 0x1100001, "r8": stack, "r9": 0x18}, rax=0xABCD << 32)
            out += line(11, S, GET, 1, {"rdx": heap, "r8": stack, "r9": stack}, name)
            if not no_set:
                out += line(12, S, SET, 1, {"rdx": heap, "r8": r8, "r9": stack}, name)
        if extra_text:
            out += line(13, S, 22, 1, {"rdx": heap, "r8": 0, "r9": 0}, name, rax=0xABCE << 32)
        if many:
            for k in range(LOGGED):
                out += line(20 + k, S, 5, k + 2, {"rdx": heap, "r8": stack, "r9": 1}, "other")
        if stored:
            out += line(90, S, STORE, 1, {"rdx": 0, "r8": stack, "r9": 0x12})
        return out

    def new_log(game, read=0x54B, name="BongoTap", early=False, wide_result=False, set_first=False,
                no_after=False, set_value=None):
        out = []
        if early:
            out += line(5, S, 37, 1, {"rdx": 1, "r8": 0, "r9": 0}, rax=0xABCF << 32)
        if set_first:
            out += line(6, S, SET, 9, {"rdx": heap, "r8": 7, "r9": 2}, name)
        r8 = 0x15D340 if game == "PP" else stack
        r9 = 0x23 if game == "PP" else stack
        out += line(10, S, GET, 1, {"rdx": heap, "r8": r8, "r9": r9}, name,
                    rax=(5 << 32) if wide_result else 1, after=None if no_after else read)
        value = read + 1 if set_value is None else set_value
        out += line(11, S, SET, 1, {"rdx": heap, "r8": value, "r9": 2 if game == "PP" else stack}, name)
        out += line(12, S, STORE, 1, {"rdx": 0, "r8": r8, "r9": 0x12})
        return out

    pp, bc = 351030, 3419430
    cases = [
        # name, {app: (prev lines, new lines)}, extra starts.log lines, expected
        ("both games as predicted",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MATCH),
        ("read value differs",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 2, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("float bits instead of an int",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 0x40400000, "players", set_value=4)),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("only a flag-like value (N = 1)",
         {pp: (prev_log("PP", 1, "players"), new_log("PP", 1, "players")),
          bc: (prev_log("BC", 0x100), new_log("BC", 0x100))}, None, MISMATCH),
        ("no after-r8 note",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players", no_after=True)),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("previous set not stored",
         {pp: (prev_log("PP", 3, "players", stored=False), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("name also given to another position",
         {pp: (prev_log("PP", 3, "players", extra_text=True), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("50 logged calls in the previous run",
         {pp: (prev_log("PP", 3, "players", many=True), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("a stats call before the first read (PP)",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players", early=True)),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("a 64-bit result of 1",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC", wide_result=True))}, None, MISMATCH),
        ("set before the first read",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players", set_first=True)),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("a 64-bit r8 at position 3 in the previous run",
         {pp: (prev_log("PP", 3, "players", wide_r8=True), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, None, MISMATCH),
        ("another start between the runs",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, "extra start", MISMATCH),
        ("a log started before the plan",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, "old", MISMATCH),
        ("a log given twice",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, "twice", MISMATCH),
        ("previous run before the plan",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC"), new_log("BC"))}, "prev old", MISMATCH),
        ("run A of Bongo Cat sets no name (not decided)",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC", no_set=True), new_log("BC"))}, None, UNDECIDED),
        ("run A sets another name than run B reads (not decided)",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players")),
          bc: (prev_log("BC", name="BongoBeat"), new_log("BC"))}, None, UNDECIDED),
        ("not decided in one game, a mismatch in the other",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 2, "players")),
          bc: (prev_log("BC", no_set=True), new_log("BC"))}, None, MISMATCH),
        ("one game missing",
         {pp: (prev_log("PP", 3, "players"), new_log("PP", 3, "players"))}, None, MISMATCH),
    ]
    plan = datetime(2026, 12, 1, 12, 0, 0)
    failed = 0
    saved_env = os.environ.get("LOCALAPPDATA")
    try:
        for name, games, twist, expected in cases:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["LOCALAPPDATA"] = tmp
                folder = observelog.log_dir()
                folder.mkdir(parents=True)
                starts, given = [], []
                for k, (app, (prev, new)) in enumerate(games.items()):
                    prev_name, new_name = f"observe-{100 + k}.log", f"observe-{200 + k}.log"
                    (folder / prev_name).write_text("\n".join(prev) + "\n", encoding="utf-8")
                    (folder / new_name).write_text("\n".join(new) + "\n", encoding="utf-8")
                    # Run A at 12:1k, run B at 13:0k (both after the plan
                    # time 12:00), unless a twist moves one before it.
                    day_a = "2026-11-23" if twist in ("prev old", "old") and k == 0 else "2026-12-01"
                    starts += [f"{day_a} 12:1{k}:00 start {app}",
                               f"{day_a} 12:1{k}:30 log {app} {prev_name}"]
                    if twist == "extra start" and k == 0:
                        starts.append(f"2026-12-01 12:30:00 start {app}")
                    day = "2026-11-30" if twist == "old" and k == 0 else "2026-12-01"
                    starts += [f"{day} 13:0{k}:00 start {app}", f"{day} 13:0{k}:30 log {app} {new_name}"]
                    given.append(str(folder / new_name))
                if twist == "twice":
                    given.append(given[0])
                (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
                print(f"--- self-check '{name}'")
                got = evaluate(given, plan)
                if got != expected:
                    failed += 1
                    print(f"self-check '{name}': got {got}, expected {expected} -> MISMATCH")
        # PLAN_COMMITTED not set: every log is rejected.
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LOCALAPPDATA"] = tmp
            print("--- self-check 'plan time not set'")
            if evaluate([], None) != MISMATCH:
                failed += 1
                print("self-check 'plan time not set': accepted -> MISMATCH")
    finally:
        if saved_env is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = saved_env
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


def main(args):
    if len(args) != 2 or any(a.startswith("--") for a in args):
        print(USAGE, file=sys.stderr)
        return 2
    return 0 if evaluate(args, PLAN_COMMITTED) == MATCH else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(main(sys.argv[1:]))
