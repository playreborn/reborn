"""Experiment 37 (docs/shim/meanings.md, "Experiment 37", ADR 0062):
candidate order rules for the official achievement list, from the schema
stat ID and bit of each of Reborn's entries.

Experiment 36 found that the official GetAchievementName(i)
(STEAMUSERSTATS_INTERFACE_VERSION011 and 012 position 15, with position
14 for the count) returns the same names as Reborn's list, in another
order. No allowed source documents that order. ADR 0062 adds two lines
the proxy writes right after the "shadow map:" line of ADR 0061, with
the same prefix (crates/shim-observe/src/daemon.rs, schema_notes):

  "<prefix> shadow schema: 0:stat/bit 1:stat/bit ... (M-1):stat/bit"
  "<prefix> shadow schema summary: stats K, ascending by stat then bit: yes|no"

or instead one line "<prefix> shadow schema: not logged, <why>". The
first gives, for each Reborn index j, its stat ID and bit in the schema.

Games (as experiment 36): Outcore: Desktop Adventure (1275670, 011) and
One's Own Exile (3086720, 012).

Checks per log (match/MISMATCH, the tool worked):
S, A, B, C  exactly as experiment 36. The script loads
   036_achievement_list_survey.py and calls its check(); the schema lines
   are left out of the lines it sees, so A to C read the log as they
   would have read an experiment 36 log.
D  Exactly one "shadow schema:" line with pairs and exactly one "shadow
   schema summary:" line, and no "shadow schema: not logged" line; both
   with the prefix of the "shadow map:" line and after it in the file.
   The schema line has exactly the indices 0 to M-1 in order, where M is
   Reborn's count from the "shadow set:" line. The summary's K equals the
   number of distinct stat IDs in the schema line, and its yes/no equals
   whether that list is strictly ascending by (stat, bit). The set
   reading of experiment 36 must be "order differs" or the identity with
   full overlap (shared = N = M, official-only = Reborn-only = 0, no
   text 0): a rule can only be evaluated when every official index maps
   to a Reborn index.
E  (survey, yes/no per rule, no verdict) With map[i] = j from the map
   line and pos[j] = (stat, bit), the official order is
   off = [pos[map[i]] for i in 0..N-1]. A rule is a sort key over
   Reborn's entries. It holds when off equals Reborn's positions sorted
   stably by that key (ties keep Reborn's order). Rules, in this order:
     R1 schema document order (Reborn's own order; control)
     R2 ascending stat, then bit
     R3 descending stat, then bit (both descending: the full reversal of R2)
     R4 ascending bit, then stat
     R5 ascending stat, then bit as text ("10" < "2"; canonical decimal text)
     R6 stat as text, then bit as text
   Each prints "holds: yes" or "holds: no (k of N indices differ)".

A rule that holds is a candidate, not an order Reborn adopts (ADR 0061,
0062): it must first predict a game's order in its own planned
experiment.

"experiment 37: survey complete" when both games have an accepted log
that matched A to D; otherwise "experiment 37: MISMATCH (survey
incomplete)". Then "rules holding in both games:" with the labels, or
"none".

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, one log per game, and both
must be given. Freshness (LOOP.md step 4): a log whose start
(observelog.start_of) is earlier than PLAN_COMMITTED is rejected.
PLAN_COMMITTED is the committer time (local, as run.sh writes starts.log)
of the commit that holds the final plan text; it is set in a follow-up
commit. While it is None, every log is rejected.

Privacy (ADR 0061, 0062): prints counts, versions, kinds of notes, the
readings, the summary, rule labels and yes/no; never a name, a digest,
an address or a register value. The index pairs i:j (from the map) and
j:stat/bit (from the schema line) are printed only with --local, for the
recorder's terminal; they never go into docs/shim/. Without --local the
pairs line of experiment 36 is held back too.

Usage: python tools/shim/experiments/037_achievement_order_rules.py [--local] <log> <log>
       python tools/shim/experiments/037_achievement_order_rules.py --self-check
(the second runs made-up logs through A to E, no file is read)
"""
import contextlib
import importlib.util
import io
import re
import sys
from pathlib import Path
from datetime import datetime

_SPEC = importlib.util.spec_from_file_location(
    "exp036", Path(__file__).resolve().parent / "036_achievement_list_survey.py")
exp036 = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(exp036)
observelog = exp036.observelog

V011, V012, GAMES = exp036.V011, exp036.V012, exp036.GAMES
verdict = exp036.verdict
PLAN_COMMITTED = datetime(2026, 12, 1, 2, 38, 39)  # commit a3d12e1 on loop/plan-19-getsteamid (account check fails closed; earlier runs had another account signed in), local committer time

USAGE = ("usage: python tools/shim/experiments/037_achievement_order_rules.py [--local] <log> <log>\n"
         "       python tools/shim/experiments/037_achievement_order_rules.py --self-check")

SCHEMA = re.compile(r"^shadow schema:((?: \d+:\d+/\d+)+)$")
SUMMARY = re.compile(r"^shadow schema summary: stats (\d+), ascending by stat then bit: (yes|no)$")
# Index pairs as experiment 36 prints them ("i:j") and as the schema line
# holds them ("j:stat/bit"); held back without --local.
PAIR = re.compile(r"\b\d+:(?:\d+|none|notext)\b")
ORDER_DIFFERS = "order differs"
SAME_ORDER = "same order (contradicts experiment 35)"

# (name, label, sort key over (stat, bit)); sorted() is stable.
RULES = (
    ("R1", "schema document order", lambda stat, bit: 0),
    ("R2", "ascending stat, then bit", lambda stat, bit: (stat, bit)),
    ("R3", "descending stat, then bit", lambda stat, bit: (-stat, -bit)),
    ("R4", "ascending bit, then stat", lambda stat, bit: (bit, stat)),
    ("R5", "ascending stat, then bit as text", lambda stat, bit: (stat, str(bit))),
    ("R6", "stat as text, then bit as text", lambda stat, bit: (str(stat), str(bit))),
)


def schema_of(rest):
    """(kind, parsed) for a schema line of ADR 0062, or None."""
    m = SCHEMA.match(rest)
    if m:
        entries = []
        for entry in m.group(1).split():
            j, at = entry.split(":")
            stat, bit = at.split("/")
            entries.append((int(j), int(stat), int(bit)))
        return "pairs", entries
    if rest.startswith("shadow schema: not logged"):
        return "not logged", rest[len("shadow schema: not logged"):].lstrip(", ")
    m = SUMMARY.match(rest)
    if m:
        return "summary", (int(m.group(1)), m.group(2) == "yes")
    if rest.startswith("shadow schema"):
        return "unparsed", None
    return None


def is_schema_line(raw):
    m = exp036.LINE.match(observelog.clean(raw))
    return bool(m) and m.group(7).startswith("shadow schema")


def scan(lines):
    """The map lines [(line index, prefix)], the schema lines [(line index,
    prefix, kind, parsed)] and the number of schema lines without a
    prefix. A prefix is (ms, thread, interface, position, call|return,
    number)."""
    maps, schema, bare = [], [], 0
    for at, raw in enumerate(lines):
        line = observelog.clean(raw)
        m = exp036.LINE.match(line)
        if not m:
            if "shadow schema" in line:
                bare += 1
            continue
        prefix, rest = m.groups()[:6], m.group(7)
        if exp036.MAP.match(rest):
            maps.append((at, prefix))
            continue
        found = schema_of(rest)
        if found is not None:
            schema.append((at, prefix, found[0], found[1]))
    return maps, schema, bare


def rule_results(pairs, positions):
    """[(name, label, k)] with k the number of official indices where the
    rule's order differs from the official one (0: the rule holds)."""
    official = [positions[j] for _, j in pairs]
    out = []
    for name, label, key in RULES:
        order = sorted(range(len(positions)), key=lambda j: key(*positions[j]))
        predicted = [positions[j] for j in order]
        out.append((name, label, sum(1 for a, b in zip(official, predicted) if a != b)))
    return out


def check(lines, label, version, local=False):
    """S, A to D and E for one log. Returns (ok, {rule name: k} or None)."""
    lines = list(lines)
    without_schema = [raw for raw in lines if not is_schema_line(raw)]
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        ok_ac, result = exp036.check(without_schema, label, version)
    held = 0
    for line in shown.getvalue().splitlines():
        if not local and (line.startswith(f"{label} pairs ") or PAIR.search(line)):
            held += 1
            continue
        print(line)
    if held:
        print(f"{label} ({held} line(s) of experiment 36 with index pairs held back; --local shows them)")
    if not ok_ac:
        print(f"{label} D: not checked (A to C) -> MISMATCH")
        print(f"{label} E: not evaluated (D)")
        return False, None

    _, surveys, _, _ = exp036.read(without_schema)
    found = {kind: parsed for (kind, parsed, _, _, _) in surveys}
    exact, pairs = found["set"], found["map"]
    n, m_count = exact["n"], exact["m"]
    maps, schema, bare = scan(lines)
    kinds = [kind for (_, _, kind, _) in schema]
    with_pairs = [s for s in schema if s[2] == "pairs"]
    summaries = [s for s in schema if s[2] == "summary"]
    not_logged = [s for s in schema if s[2] == "not logged"]

    reasons = []
    if not_logged:
        reasons.append(f"not logged ({not_logged[0][3]})")
    if len(with_pairs) != 1:
        reasons.append(f"{len(with_pairs)} schema lines with pairs")
    if len(summaries) != 1:
        reasons.append(f"{len(summaries)} summary lines")
    if kinds.count("unparsed") or bare:
        reasons.append(f"{kinds.count('unparsed')} unparsed schema lines, {bare} without a prefix")
    if result not in (ORDER_DIFFERS, SAME_ORDER):
        reasons.append(f"set reading '{result}', rules need every official index mapped")
    elif sorted(j for _, j in pairs) != list(range(m_count)) or n != m_count:
        reasons.append("map is not a permutation of Reborn's indices")
    positions, summary = None, None
    if len(maps) == 1 and len(with_pairs) == 1 and len(summaries) == 1:
        map_at, map_prefix = maps[0]
        for what, (at, prefix, _, _) in (("schema line", with_pairs[0]), ("summary", summaries[0])):
            if prefix != map_prefix:
                reasons.append(f"{what} has another prefix than the map line")
            if at <= map_at:
                reasons.append(f"{what} is not after the map line")
        entries, summary = with_pairs[0][3], summaries[0][3]
        if [j for j, _, _ in entries] != list(range(m_count)):
            reasons.append(f"schema indices are not 0 to M-1 (M {m_count}, {len(entries)} entries)")
        else:
            positions = [(stat, bit) for _, stat, bit in entries]
            stats = len({stat for stat, _ in positions})
            ascending = all(a < b for a, b in zip(positions, positions[1:]))
            if summary[0] != stats:
                reasons.append(f"summary stats {summary[0]}, schema line has {stats}")
            if summary[1] != ascending:
                reasons.append(f"summary ascending {'yes' if summary[1] else 'no'}, schema line "
                               f"{'yes' if ascending else 'no'}")
    elif len(maps) != 1:
        reasons.append(f"{len(maps)} map lines")
    ok_d = not reasons
    print(f"{label} D: schema lines {dict(sorted((k, kinds.count(k)) for k in set(kinds)))}, "
          f"{bare} without a prefix, set reading: {result}, M {m_count} -> "
          + ("match" if ok_d else f"MISMATCH ({'; '.join(reasons)})"))
    if not ok_d:
        print(f"{label} E: not evaluated (D)")
        return False, None

    print(f"{label} schema summary: stats {summary[0]}, ascending by stat then bit: "
          f"{'yes' if summary[1] else 'no'}")
    if local:
        # ADR 0062: the j:stat/bit pairs are for this terminal only.
        print(f"{label} schema pairs (local only, not for docs/shim/; Reborn j: stat/bit): "
              f"{' '.join(f'{j}:{stat}/{bit}' for j, (stat, bit) in enumerate(positions))}")
    results = rule_results(pairs, positions)
    for name, rule, k in results:
        holds = "yes" if k == 0 else f"no ({k} of {n} indices differ)"
        print(f'{label} E {name} "{rule}": holds: {holds}')
    return True, {name: k for name, _, k in results}


def self_check():
    """Made-up logs through check(); prints nothing about real logs."""
    def log(version, pairs, positions, set_line=None, normalised_line=None, schema=None,
            summary=None, drop=(), not_logged=None, before_map=False, other_prefix=False):
        n = len(pairs)
        out, prefixes = [], []
        number = 0

        def call(pos, index, rax, note):
            nonlocal number
            number += 1
            p = f"{number} ms ThreadId(1) {version}#{pos}"
            out.append(f"{p} call {number} rcx=0x1 rdx=0x{index:x} r8=0x0 r9=0x0")
            out.append(f"{p} return {number} rax=0x{rax:x}")
            out.append(f"{p} return {number} {note}")
            prefixes.append(f"{p} return {number}")

        call(14, 0, n, "shadow match")
        for i, j in pairs:
            call(15, i, 0x1000, "shadow match" if j == i else "shadow mismatch")
        prefix = prefixes[0] if other_prefix else prefixes[-1]
        full = (f"official {n} (distinct {n}, no text 0), Reborn {n} (distinct {n}); "
                f"shared {n}, official-only 0, Reborn-only 0")
        stats = len({stat for stat, _ in positions})
        ascending = all(a < b for a, b in zip(positions, positions[1:]))
        lines = {
            "set": f"shadow set: {set_line or full}",
            "normalised": "shadow set normalised: "
                          + (normalised_line or f"shared {n}, official-only 0, Reborn-only 0"),
            "map": "shadow map: " + " ".join(f"{i}:{j}" for i, j in pairs),
            "schema": schema or "shadow schema: " + " ".join(
                f"{j}:{stat}/{bit}" for j, (stat, bit) in enumerate(positions)),
            "summary": summary or (f"shadow schema summary: stats {stats}, ascending by stat "
                                   f"then bit: {'yes' if ascending else 'no'}"),
        }
        if not_logged:
            lines["not logged"] = f"shadow schema: not logged, {not_logged}"
        order = ["set", "normalised", "map", "schema", "summary", "not logged"]
        if before_map:
            order = ["set", "normalised", "schema", "map", "summary"]
        last = prefixes[-1]
        for kind in order:
            if kind in lines and kind not in drop:
                p = prefix if kind in ("schema", "summary", "not logged") else last
                out.append(f"{p} {lines[kind]}")
        return out

    def holding(*names):
        return {name for name, _, _ in RULES if name in names}

    # Official order ascending by (stat, bit); Reborn's order shuffled.
    shuffled = [(2, 1), (1, 0), (2, 0), (1, 1)]
    by_stat = [(0, 1), (1, 3), (2, 2), (3, 0)]
    # Official order by bit as text ("0", "1", "10", "2").
    text_bits = [(1, 2), (1, 10), (1, 1), (1, 0)]
    by_text_bit = [(0, 3), (1, 2), (2, 1), (3, 0)]
    # Official order by stat as text ("10", "2", "3").
    text_stats = [(3, 0), (2, 0), (10, 0), (2, 1)]
    by_text_stat = [(0, 2), (1, 1), (2, 3), (3, 0)]
    sorted_positions = [(1, 0), (1, 1), (2, 0), (2, 1)]
    identity = [(i, i) for i in range(4)]
    base = (V011, by_stat, shuffled)
    passing = [
        ("ascending stat then bit", log(*base), V011, holding("R2", "R5", "R6"),
         {"R1": 3, "R3": 4, "R4": 2}),
        ("bit as text", log(V012, by_text_bit, text_bits), V012, holding("R5", "R6"),
         {"R2": 2}),
        ("stat as text", log(V011, by_text_stat, text_stats), V011, holding("R6"),
         {"R2": 4, "R3": 2, "R4": 4}),
        ("identity with full overlap", log(V011, identity, sorted_positions), V011,
         holding("R1", "R2", "R5", "R6"), {}),
        # R3 is the full reversal (stat and bit both descending), not
        # descending stat with ascending bit.
        ("full reversal", log(V011, [(i, 3 - i) for i in range(4)], sorted_positions), V011,
         holding("R3"), {"R1": 4, "R2": 4, "R4": 2}),
    ]
    contents_differ = log(
        V011, [(0, 0), (1, "none"), (2, 2), (3, 3)], sorted_positions,
        set_line="official 4 (distinct 4, no text 0), Reborn 4 (distinct 4); shared 3, "
                 "official-only 1, Reborn-only 1",
        normalised_line="shared 3, official-only 1, Reborn-only 1")
    failing = [
        ("missing summary", log(*base, drop=("summary",))),
        ("missing schema line", log(*base, drop=("schema",))),
        ("not logged instead", log(*base, drop=("schema", "summary"),
                                   not_logged="no positions from rebornd")),
        ("not logged as well", log(*base, not_logged="no positions from rebornd")),
        ("wrong K", log(*base, summary="shadow schema summary: stats 3, ascending by stat then bit: no")),
        ("wrong yes or no",
         log(*base, summary="shadow schema summary: stats 2, ascending by stat then bit: yes")),
        ("schema line before the map line", log(*base, before_map=True)),
        ("wrong prefix", log(*base, other_prefix=True)),
        ("M mismatch, one entry more",
         log(*base, schema="shadow schema: 0:2/1 1:1/0 2:2/0 3:1/1 4:3/0")),
        ("M mismatch, one entry less", log(*base, schema="shadow schema: 0:2/1 1:1/0 2:2/0")),
        ("indices out of order", log(*base, schema="shadow schema: 0:2/1 2:2/0 1:1/0 3:1/1")),
        ("unparsed summary", log(*base, summary="shadow schema summary: stats two")),
        ("set reading contents differ", contents_differ),
    ]
    failed = 0
    for name, lines, version, holds, differ in passing:
        ok, got = check(lines, f"self-check '{name}'", version)
        got_holds = {rule for rule, k in (got or {}).items() if k == 0}
        if not ok or got_holds != holds or any(got.get(r) != k for r, k in differ.items()):
            failed += 1
            print(f"self-check '{name}': got {ok} {got}, expected holding {sorted(holds)} "
                  f"and {differ} -> MISMATCH")
    for name, lines in failing:
        got = check(lines, f"self-check '{name}'", V011)
        if got != (False, None):
            failed += 1
            print(f"self-check '{name}': got {got}, expected (False, None) -> MISMATCH")
    # Privacy: without --local no index pair is printed; with it, both kinds are.
    for local in (False, True):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            check(log(*base), "self-check 'privacy'", V011, local=local)
        text = out.getvalue()
        has_map = bool(re.search(r"\b\d+:\d+\b(?!/)", text))
        has_schema = bool(re.search(r"\b\d+:\d+/\d+\b", text))
        if (has_map or has_schema) != local or (local and not (has_map and has_schema)):
            failed += 1
            print(f"self-check 'privacy, local {local}': map pairs {has_map}, schema pairs "
                  f"{has_schema} -> MISMATCH")
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


def main(args):
    local = "--local" in args
    paths = [a for a in args if a != "--local"]
    if len(paths) != 2 or any(p.startswith("--") for p in paths):
        print(USAGE, file=sys.stderr)
        return 2
    ok, seen, results = True, set(), {}
    if PLAN_COMMITTED is None:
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
        game, version = GAMES[app]
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            print(f"{name} ({game}): started {started}, before the plan commit {PLAN_COMMITTED} -> MISMATCH")
            ok = False
            continue
        seen.add(app)
        label = f"{name} ({game})"
        with open(path, encoding="utf-8", errors="replace") as lines:
            good, rules = check(lines, label, version, local)
        print(f"{label}: {verdict(good)}")
        ok = ok and good
        if good:
            results[app] = rules
    if set(GAMES) - seen:
        print("a known game has no accepted log -> MISMATCH")
        ok = False
    print("experiment 37:", "survey complete" if ok else "MISMATCH (survey incomplete)")
    both = [f'{name} "{rule}"' for name, rule, _ in RULES
            if set(results) == set(GAMES) and all(results[app][name] == 0 for app in GAMES)]
    print("rules holding in both games:", ", ".join(both) or "none")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    sys.exit(main(sys.argv[1:]))
