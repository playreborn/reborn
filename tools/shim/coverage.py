"""Regenerates the tables of docs/shim/coverage.md and docs/shim/gaps.md.

Reads the reference runs listed in games.json from the local proxy logs
and the statuses in status.json. Run from the repository root:

    python tools/shim/coverage.py
    python tools/shim/coverage.py --self-check   # no logs read, nothing written

The logs stay on the recorder's computer; only interface version texts,
position numbers and counts go into the docs.

games.json has three lists, each entry in exactly one of them:
- `games`: the 20 games of the M4 list (`docs/shim/m4-games.md`);
- `extra`: recordings of other games (ADR 0056 decision 3);
- `popular`: the popular games of ADR 0071 (`docs/shim/popular-games.md`).
All three count in the tables and the gap list. The totals are also
printed for the M4 games alone, for the percentages of PROGRESS.md, and
for the popular games alone, for its "Popular games" section.

gaps.md order (ADR 0071): status first (unknown before candidates), then
the number of games of the two goal lists (M4 and popular together) that
call the position, then the number of all recorded games, then interface
and position.
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import observelog  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent

# Key in games.json, and the label coverage.md shows in its "List" column.
LISTS = (("games", "M4"), ("extra", "other"), ("popular", "popular"))
GOAL_LISTS = ("M4", "popular")
RECORDERS = ("maintainer", "agent")

Gap = collections.namedtuple("Gap", "status games m4 popular interface position meaning")


def check_games(data):
    """Problems with the shape of games.json; an empty list when it is fine."""
    problems = []
    if not isinstance(data, dict):
        return ["the top level is not an object"]
    known = {key for key, _label in LISTS}
    for key in data:
        if not key.startswith("_") and key not in known:
            problems.append(f"unknown list '{key}'")
    if not data.get("games"):
        problems.append("the M4 list 'games' is missing or empty")
    codes, apps = {}, {}
    for key, _label in LISTS:
        entries = data.get(key, [])
        if not isinstance(entries, list):
            problems.append(f"'{key}' is not a list")
            continue
        for entry in entries:
            if not (isinstance(entry, list) and len(entry) == 5
                    and isinstance(entry[0], str) and isinstance(entry[1], str)
                    and isinstance(entry[2], int) and isinstance(entry[3], str)
                    and isinstance(entry[4], str)):
                problems.append(f"'{key}': entry {entry!r} is not [code, name, app ID, log, recorder]")
                continue
            code, _name, app, log, who = entry
            if not re.fullmatch(r"[A-Z]{2}", code):
                problems.append(f"'{key}': code {code!r} is not two capital letters")
            if code in codes:
                problems.append(f"code {code} is in '{codes[code]}' and '{key}'")
            codes.setdefault(code, key)
            if app in apps:
                problems.append(f"app {app} is in '{apps[app]}' and '{key}'")
            apps.setdefault(app, key)
            if not re.fullmatch(r"observe-\d+\.log", log):
                problems.append(f"'{key}': log {log!r} is not observe-<pid>.log")
            if who not in RECORDERS:
                problems.append(f"'{key}': recorder {who!r} is not one of {', '.join(RECORDERS)}")
    return problems


def games_of(data):
    """Entries of all lists as [code, name, app, log, who, list label]."""
    problems = check_games(data)
    if problems:
        raise SystemExit("games.json: " + "; ".join(problems))
    return [list(entry) + [label] for key, label in LISTS for entry in data.get(key, [])]


def load():
    data = json.loads((HERE / "games.json").read_text(encoding="utf-8"))
    status = json.loads((HERE / "status.json").read_text(encoding="utf-8"))
    status.pop("_comment", None)
    return games_of(data), status


def collect(games):
    use = collections.defaultdict(lambda: collections.defaultdict(set))
    interface_positions = collections.defaultdict(set)
    clients = {}
    for code, _name, _app, log, _who, _list in games:
        path = observelog.log_dir() / log
        for c in observelog.calls(path):
            use[c.interface][code].add(c.position)
            if "r9" in c.texts or (c.position == 9 and c.interface.startswith("SteamClient")):
                interface_positions[c.interface].add(c.position)
        clients[code] = observelog.first_steam_client(path)
    return use, interface_positions, clients


def status_of(status, interface, position, interface_positions):
    entry = status.get(interface, {})
    if str(position) in entry:
        return entry[str(position)]
    if position in interface_positions.get(interface, ()) and "*interface" in entry:
        return entry["*interface"]
    return ["not known", ""]


def sort_key(interface):
    return (re.sub(r"\d+$", "", interface).lower(), interface)


def tables(games, status, collected):
    use, interface_positions, clients = collected
    order = [g[0] for g in games]
    list_of = {g[0]: g[5] for g in games}
    game_rows = ["| Game | Code | `SteamClient` | Recorded by | List |", "| --- | --- | --- | --- | --- |"]
    for code, name, app, _log, who, label in games:
        game_rows.append(f"| {name} ({app}) | {code} | `{clients[code]}` | {who} | {label} |")
    pos_rows = ["| Interface version | Games | Positions called | Status |", "| --- | --- | --- | --- |"]
    gaps = []
    for interface in sorted(use, key=sort_key):
        by = use[interface]
        groups = collections.OrderedDict()
        for code in order:
            if code in by:
                groups.setdefault(" ".join(map(str, sorted(by[code]))), []).append(code)
        positions = "; ".join(f"{p} ({', '.join(c)})" for p, c in groups.items()) if len(groups) > 1 else next(iter(groups))
        known = collections.OrderedDict()
        all_positions = sorted(set().union(*by.values()))
        for p in all_positions:
            st, meaning = status_of(status, interface, p, interface_positions)
            calling = [code for code in by if p in by[code]]
            m4 = sum(1 for code in calling if list_of[code] == "M4")
            popular = sum(1 for code in calling if list_of[code] == "popular")
            if st in ("confirmed", "candidate"):
                known.setdefault(st, []).append(f"{p} {meaning}".strip())
            gaps.append(Gap(st, len(calling), m4, popular, interface, p, meaning))
        cell = "; ".join(f"{st}: " + ", ".join(items) for st, items in known.items()) or "not known"
        pos_rows.append(f"| `{interface}` | {len(by)} | {positions} | {cell} |")
    return "\n".join(game_rows), "\n".join(pos_rows), gaps


def write_coverage(game_table, pos_table):
    path = ROOT / "docs" / "shim" / "coverage.md"
    text = path.read_text(encoding="utf-8")
    a = text.index("## Games\n\n") + len("## Games\n\n")
    b = text.index("\n\n## Positions")
    text = text[:a] + game_table + text[b:]
    marker = "Positions are listed in the order of their numbers.\n\n"
    a = text.index(marker) + len(marker)
    b = text.index("\n\nBeyond these")
    text = text[:a] + pos_table + text[b:]
    path.write_text(text, encoding="utf-8", newline="\n")


def gap_order(gaps):
    """Open positions in the order the loop takes them (ADR 0051, 0071)."""
    rank = {"not known": 0, "candidate": 1, "objects": 2, "confirmed": 3}
    return sorted((g for g in gaps if g.status != "confirmed"),
                  key=lambda g: (rank[g.status], -(g.m4 + g.popular), -g.games, g.interface, g.position))


def summary(gaps):
    """(recorded, confirmed) for all positions, the M4 ones and the popular ones."""
    def count(rows):
        rows = list(rows)
        return len(rows), sum(1 for g in rows if g.status == "confirmed")
    return {
        "all": count(gaps),
        "M4": count(g for g in gaps if g.m4),
        "popular": count(g for g in gaps if g.popular),
    }


def gaps_text(gaps, counts):
    """The text of gaps.md; counts maps each list label to its number of games."""
    open_gaps = gap_order(gaps)
    s = summary(gaps)
    total = sum(counts.values())
    lines = [
        "# Gaps",
        "",
        "Generated by `tools/shim/coverage.py` from the recordings of",
        f"`coverage.md` ({total} games: {counts.get('M4', 0)} on the M4 list, "
        f"{counts.get('popular', 0)} on the popular list, {counts.get('other', 0)} other) and",
        "`tools/shim/status.json`. Do not edit by hand. The loop (`LOOP.md`,",
        "ADR 0051) takes the first row: unknown positions before candidates,",
        "then the positions called by the most games of the M4 and popular",
        "lists together (ADR 0071), then by the most recorded games.",
        "",
        f"Positions recorded: {s['all'][0]}; confirmed: {s['all'][1]}; open: {len(open_gaps)}.",
        f"Of these, called by the M4 games: {s['M4'][0]}; confirmed: {s['M4'][1]}; open: {s['M4'][0] - s['M4'][1]}.",
        f"Of these, called by the popular games: {s['popular'][0]}; confirmed: {s['popular'][1]}; "
        f"open: {s['popular'][0] - s['popular'][1]}.",
        "",
        "| Status | Games | M4 | Popular | Interface version | Position | Candidate |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for g in open_gaps:
        lines.append(f"| {g.status} | {g.games} | {g.m4} | {g.popular} | `{g.interface}` | {g.position} | {g.meaning} |")
    return "\n".join(lines) + "\n"


def list_counts(games):
    return collections.Counter(g[5] for g in games)


def self_check():
    """Checks the schema check, the counts and the gap order on made-up data.

    Reads no proxy log and writes no file; the real games.json is only
    checked for its shape.
    """
    failed = []

    def expect(name, got, want):
        if got != want:
            failed.append(name)
            print(f"self-check '{name}': got {got!r}, expected {want!r} -> MISMATCH")

    real = json.loads((HERE / "games.json").read_text(encoding="utf-8"))
    expect("games.json shape", check_games(real), [])

    good = {
        "_comment": "made up",
        "games": [["AA", "M4 game A", 1, "observe-1.log", "agent"],
                  ["AB", "M4 game B", 2, "observe-2.log", "maintainer"]],
        "extra": [["XA", "Other game", 3, "observe-3.log", "agent"]],
        "popular": [["PA", "Popular game A", 4, "observe-4.log", "agent"],
                    ["PB", "Popular game B", 5, "observe-5.log", "agent"]],
    }
    expect("valid data", check_games(good), [])
    expect("popular is optional", check_games({k: v for k, v in good.items() if k != "popular"}), [])
    bad = json.loads(json.dumps(good))
    bad["popular"].append(["AA", "Same code", 6, "observe-6.log", "agent"])
    expect("code in two lists", check_games(bad), ["code AA is in 'games' and 'popular'"])
    bad = json.loads(json.dumps(good))
    bad["popular"].append(["PC", "Same app", 1, "observe-7.log", "agent"])
    expect("app in two lists", check_games(bad), ["app 1 is in 'games' and 'popular'"])
    bad = json.loads(json.dumps(good))
    bad["planned"] = []
    expect("unknown list", check_games(bad), ["unknown list 'planned'"])
    bad = json.loads(json.dumps(good))
    bad["popular"].append(["PD", "No log yet", 8, "", "agent"])
    expect("entry without a log", check_games(bad), ["'popular': log '' is not observe-<pid>.log"])
    bad = json.loads(json.dumps(good))
    bad["popular"].append(["PE", "Four fields", 9, "observe-9.log"])
    expect("malformed entry", len(check_games(bad)), 1)

    games = games_of(good)
    expect("list labels", [g[5] for g in games], ["M4", "M4", "other", "popular", "popular"])
    calls = {
        # interface: {code: positions}
        "SteamUtils010": {"AA": {1, 2}, "AB": {1}, "PA": {2, 3}, "PB": {3}, "XA": {4}},
        "SteamApps008": {"XA": {0, 5}, "AA": {5}, "PA": {6}},
    }
    use = collections.defaultdict(lambda: collections.defaultdict(set))
    for interface, by in calls.items():
        for code, positions in by.items():
            use[interface][code] |= positions
    clients = {g[0]: "SteamClient020" for g in games}
    status = {"SteamUtils010": {"1": ["confirmed", "`Known`"], "3": ["candidate", "`Maybe`"]}}
    game_table, _pos_table, gaps = tables(games, status, (use, {}, clients))
    expect("game table row", game_table.splitlines()[-1],
           "| Popular game B (5) | PB | `SteamClient020` | agent | popular |")
    by_key = {(g.interface, g.position): (g.games, g.m4, g.popular) for g in gaps}
    expect("counts", by_key, {
        ("SteamUtils010", 1): (2, 2, 0), ("SteamUtils010", 2): (2, 1, 1),
        ("SteamUtils010", 3): (2, 0, 2), ("SteamUtils010", 4): (1, 0, 0),
        ("SteamApps008", 0): (1, 0, 0), ("SteamApps008", 5): (2, 1, 0),
        ("SteamApps008", 6): (1, 0, 1),
    })
    # Unknown first; among them two goal games (Utils 2) before one goal
    # game (Apps 5 with two games before Apps 6 with one), then the
    # positions only the other game calls; the candidate last.
    expect("gap order", [(g.interface, g.position) for g in gap_order(gaps)], [
        ("SteamUtils010", 2), ("SteamApps008", 5), ("SteamApps008", 6),
        ("SteamApps008", 0), ("SteamUtils010", 4), ("SteamUtils010", 3),
    ])
    expect("summary", summary(gaps), {"all": (7, 1), "M4": (3, 1), "popular": (3, 0)})
    text = gaps_text(gaps, list_counts(games))
    expect("gaps.md list counts", "(5 games: 2 on the M4 list, 2 on the popular list, 1 other)" in text, True)
    expect("gaps.md popular line",
           "Of these, called by the popular games: 3; confirmed: 0; open: 3." in text, True)
    expect("gaps.md first row", text.splitlines()[15], "| not known | 2 | 1 | 1 | `SteamUtils010` | 2 |  |")
    empty = gaps_text(gaps, collections.Counter({"M4": 2}))
    expect("no popular games yet", "2 on the M4 list, 0 on the popular list, 0 other" in empty, True)

    print("self-check:", "match" if not failed else f"MISMATCH ({len(failed)} cases)")
    return not failed


def main():
    if sys.argv[1:] == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if sys.argv[1:]:
        raise SystemExit("usage: python tools/shim/coverage.py [--self-check]")
    games, status = load()
    game_table, pos_table, gaps = tables(games, status, collect(games))
    write_coverage(game_table, pos_table)
    (ROOT / "docs" / "shim" / "gaps.md").write_text(gaps_text(gaps, list_counts(games)), encoding="utf-8", newline="\n")
    s = summary(gaps)
    open_count = len(gap_order(gaps))
    print(f"coverage.md and gaps.md written: {s['all'][0]} positions, {s['all'][1]} confirmed, {open_count} open; "
          f"M4 games alone: {s['M4'][0]} positions, {s['M4'][1]} confirmed; "
          f"popular games alone: {s['popular'][0]} positions, {s['popular'][1]} confirmed")


if __name__ == "__main__":
    main()
