"""Experiment 59 (docs/shim/meanings.md, "Experiment 59"): the second wave
of reference recordings of the popular games (ADR 0071, ADR 0072,
docs/shim/popular-games.md). A survey: no meaning is claimed.

One run per game with the proxy, in this order (run.sh with NOAPP=1 and
EXE=<the game's executable>, every call forwarded to the official client;
the plan says which input each run uses and when a game stops):

  1551360  Forza Horizon 5  ForzaHorizon5.exe (Start pressed, ADR 0072)
  526870   Satisfactory     FactoryGameSteam-Win64-Shipping.exe
  1091500  Cyberpunk 2077   Cyberpunk2077.exe (only if its start without
                            the proxy did not crash)

Per log (all survey lines, no verdict; only counts, interface names,
positions and image names are printed):

  P  whether the proxy's own first line ("loading the real DLL from ...",
     proxy.rs load_real) is in the log; the path itself is never printed
  R  the number of interface method calls (lines "<Interface>#<n> call")
  C  the SteamClient version the game asked CreateInterface for (other
     than SteamClient017, as coverage.md's game table)
  V  the interface versions called and the positions called in each
  N  which of those positions and interface versions coverage.md does not
     list yet ("new"); coverage.md is read as it is when the script runs,
     which the plan fixes as before this experiment's games are added

A game is "recorded" when its log has at least one interface method call;
whether it also passed the plan's screen check comes from the run's
screenshots (the plan's result), not from this script. Games without a
log are "not run".

Log checks (LOOP.md step 4): each log a different file that exists,
recorded by run.sh in starts.log (observelog.app_of) for one of the three
games, with the process image name run.sh recorded for it
(observelog.image_of, the `image` line run.sh writes with EXE set) equal
to the game's executable above (ignoring case), at most one per game, and
started (observelog.start_of) not before PLAN_COMMITTED, the committer
time (local) of the commit with the final plan and this script, set in a
follow-up commit. While it is None every log is rejected. coverage.md
must have its position table and must not list any of the three games
yet (by code or app ID). A rejected log or a rejected coverage.md means
nothing is decided.

Usage: python tools/shim/experiments/059_popular_wave2.py <log> ... (up to three logs)
       python tools/shim/experiments/059_popular_wave2.py --self-check
(the second runs made-up logs, a made-up starts.log and a made-up
coverage.md in a temporary folder, with LOCALAPPDATA pointed there,
through every survey line and the checks of main; no real log, no real
starts.log and no real coverage.md is read)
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

ROOT = Path(__file__).resolve().parents[3]
COVERAGE = ROOT / "docs" / "shim" / "coverage.md"
FH, SA, CP = 1551360, 526870, 1091500
GAMES = {  # run order of meanings.md
    FH: "Forza Horizon 5",
    SA: "Satisfactory",
    CP: "Cyberpunk 2077",
}
CODES = {FH: "FH", SA: "SA", CP: "CP"}  # games.json codes
EXES = {  # the executable whose log counts (EXE= of run.sh)
    FH: "ForzaHorizon5.exe",
    SA: "FactoryGameSteam-Win64-Shipping.exe",
    CP: "Cyberpunk2077.exe",
}
PLAN_COMMITTED = datetime(2026, 12, 1, 13, 22, 47)  # commit 8f72a2b on loop/plan-44-popular-wave2 (plan after review, local committer time)
MISMATCH = "MISMATCH"
LINE = re.compile(r"^(\d+) ms ThreadId\((\d+)\) (\S+?)#(\d+) (call|return) (\d+) (.*)$")
CLIENT = re.compile(r'CreateInterface call \d+ .*?rcx->"(SteamClient\d+)"')
LOADED = "loading the real DLL from "
GAME_ROW = re.compile(r"^\| .+ \((\d+)\) \| ([A-Z]{2}) \|")
POSITION_ROW = re.compile(r"^\| `([^`]+)` \| \d+ \| ([^|]+) \|")
NOT_RUN, NO_CALLS, RECORDED = "not run", "no interface method calls", "recorded"


def read_coverage(path):
    """(app IDs and codes in the game table, {interface: positions}) of
    coverage.md. Positions come from the "Positions called" cells, with the
    game codes in brackets removed."""
    games, positions = set(), {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        m = GAME_ROW.match(raw)
        if m:
            games.update({int(m.group(1)), m.group(2)})
            continue
        m = POSITION_ROW.match(raw)
        if m:
            cell = re.sub(r"\([^)]*\)", " ", m.group(2))
            positions[m.group(1)] = {int(p) for p in re.findall(r"\d+", cell)}
    return games, positions


def survey(path):
    """(proxy line seen, SteamClient version, {interface: positions called},
    number of calls) of one log."""
    loaded, client, called, calls = False, None, {}, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if line.startswith(LOADED):
                loaded = True
            m = CLIENT.search(line)
            if m and client is None and m.group(1) != "SteamClient017":
                client = m.group(1)
            m = LINE.match(line)
            if m and m.group(5) == "call":
                calls += 1
                called.setdefault(m.group(3), set()).add(int(m.group(4)))
    return loaded, client, called, calls


def listing(called):
    return "; ".join(f"{name} {' '.join(map(str, sorted(called[name])))}"
                     for name in sorted(called)) or "none"


def new_of(called, known):
    """(new positions as "Interface#n", new interface versions)."""
    positions = [f"{name}#{p}" for name in sorted(called) for p in sorted(called[name])
                 if p not in known.get(name, set())]
    versions = [name for name in sorted(called) if name not in known]
    return positions, versions


def check_log(path, app, known):
    """Prints P, R, C, V and N for one log; returns (outcome, called)."""
    label = f"{Path(path).name} ({GAMES[app]})"
    loaded, client, called, calls = survey(path)
    print(f"{label} P: proxy line {'seen' if loaded else 'missing'}")
    print(f"{label} R: {calls} interface method calls")
    print(f"{label} C: SteamClient version {client or 'none asked'}")
    count = sum(len(p) for p in called.values())
    print(f"{label} V: {len(called)} interface versions, {count} positions: {listing(called)}")
    positions, versions = new_of(called, known)
    print(f"{label} N: {len(positions)} positions new to coverage.md "
          f"({', '.join(positions) or 'none'}); {len(versions)} interface versions new to "
          f"coverage.md ({', '.join(versions) or 'none'})")
    outcome = RECORDED if calls else NO_CALLS
    print(f"{label}: {outcome}")
    return outcome, called


def main(paths):
    """Checks the logs and coverage.md; prints the survey; returns True if
    nothing was rejected."""
    rejected = False
    if PLAN_COMMITTED is None:
        print("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        rejected = True
    listed, known = read_coverage(COVERAGE)
    if not known:
        print("coverage.md: no position table found -> MISMATCH")
        rejected = True
    already = [CODES[app] for app in GAMES if app in listed or CODES[app] in listed]
    if already:
        print(f"coverage.md already lists a game of this experiment ({', '.join(already)}) "
              "-> MISMATCH")
        rejected = True
    accepted, seen = {app: [] for app in GAMES}, set()
    for path in paths:
        name, resolved = Path(path).name, Path(path).resolve()
        if resolved in seen:
            print(f"{name}: a log was given twice -> MISMATCH")
            rejected = True
            continue
        seen.add(resolved)
        if not Path(path).is_file():
            print(f"{name}: no such log file -> MISMATCH")
            rejected = True
            continue
        app = observelog.app_of(path)
        if app not in GAMES:
            print(f"{name}: game {app} not expected -> MISMATCH")
            rejected = True
            continue
        image = observelog.image_of(path)
        if image is None:
            print(f"{name} ({GAMES[app]}): no process image name recorded in starts.log "
                  "-> MISMATCH")
            rejected = True
            continue
        if image.lower() != EXES[app].lower():
            print(f"{name} ({GAMES[app]}): process image {image}, not {EXES[app]} -> MISMATCH")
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
        print("experiment 59: not decided (a log or coverage.md was rejected) -> MISMATCH")
        return False

    outcome, union = {}, {}
    for app in GAMES:
        if accepted[app]:
            outcome[app], called = check_log(accepted[app][0], app, known)
            for name, positions in called.items():
                union.setdefault(name, set()).update(positions)
        else:
            outcome[app] = NOT_RUN
            print(f"{GAMES[app]}: no log given, not run this round")

    def names(kind):
        return ", ".join(GAMES[a] for a in GAMES if outcome[a] == kind) or "none"

    ran = sum(1 for a in GAMES if outcome[a] != NOT_RUN)
    print(f"survey: run {ran} of {len(GAMES)} games; recorded: {names(RECORDED)}; "
          f"no interface method calls: {names(NO_CALLS)}; not run: {names(NOT_RUN)}")
    positions, versions = new_of(union, known)
    print(f"wave: {sum(len(p) for p in union.values())} distinct positions in {len(union)} "
          f"interface versions; {len(positions)} positions new to coverage.md; "
          f"{len(versions)} interface versions new to coverage.md")
    print(f"recorded (popular entries for games.json after the evaluation, if the run "
          f"passed its screen check): {names(RECORDED)}")
    print("experiment 59: survey done")
    return True


# --- self-check -------------------------------------------------------------

COVERAGE_TEXT = """# Coverage

## Games

| Game | Code | `SteamClient` | Recorded by | List |
| --- | --- | --- | --- | --- |
| Linsips (4301370) | LS | `SteamClient023` | agent | M4 |
| Sons Of The Forest (1326470) | SF | `SteamClient021` | agent | popular |

## Positions by interface version

| Interface version | Games | Positions called | Status |
| --- | --- | --- | --- |
| `SteamController008` | 17 | 2 | confirmed: 2 RunFrame |
| `SteamUtils010` | 18 | 9 14 (LS, SF); 4 9 14 17 (FS) | confirmed: 4 GetIPCountry, 9 GetAppID |
| `SteamUser023` | 14 | 1 2 (BC, AC); 2 (CM, LS) | candidate: 1 BLoggedOn |
"""
# Made-up texts and values that must never be printed.
LEAKS = ("made-up-folder", "secret-text", "0x", "rcx->", "steamclient64")
DEFAULT = object()


def game_log(methods=(("SteamUtils010", 9), ("SteamUtils010", 14), ("SteamUser023", 2)),
             loaded=True, client="SteamClient021"):
    """A made-up log: the proxy line, CreateInterface calls, then one call
    and its result per (interface, position)."""
    out = []
    if loaded:
        out.append(LOADED + "C:\\made-up-folder\\steamclient64.dll")
    out.append('0 ms ThreadId(1) CreateInterface call 1 rcx->"SteamClient017" rdx=0x0')
    if client:
        out.append(f'0 ms ThreadId(1) CreateInterface call 2 rcx->"{client}" rdx=0x0')
    for at, (name, position) in enumerate(methods, 1):
        out.append(f'{at} ms ThreadId(1) {name}#{position} call 1 rcx=0x1 '
                   f'rdx->"secret-text" r8=0x3')
        out.append(f"{at} ms ThreadId(1) {name}#{position} return 1 rax=0x1")
    return out


def self_check():
    """Runs made-up logs through main (log checks and every survey line) in a
    temporary folder (LOCALAPPDATA pointed there, restored after)."""
    global PLAN_COMMITTED, COVERAGE
    saved_env, saved_plan, saved_cov = os.environ.get("LOCALAPPDATA"), PLAN_COMMITTED, COVERAGE
    failed = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LOCALAPPDATA"] = tmp
            folder = observelog.log_dir()
            folder.mkdir(parents=True)
            COVERAGE = Path(tmp) / "coverage.md"
            COVERAGE.write_text(COVERAGE_TEXT, encoding="utf-8")
            starts = []
            counter = [0]

            def record(app, lines, at=None, image=DEFAULT, name=None):
                """Writes a log and its start, image and log lines as run.sh
                does (the image line only if `image` is not None; by default
                the game's executable); returns its path."""
                counter[0] += 1
                n = counter[0]
                name = name or f"observe-{1000 + n}.log"
                at = at or f"2030-01-01 {10 + n // 60:02d}:{n % 60:02d}:00"
                if image is DEFAULT:
                    image = EXES.get(app)
                (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
                starts.append(f"{at} start {app}")
                if image is not None:
                    starts.append(f"{at[:-2]}29 image {app} {name} {image}")
                starts.append(f"{at[:-2]}30 log {app} {name}")
                (folder / "starts.log").write_text("\n".join(starts) + "\n", encoding="utf-8")
                return str(folder / name)

            def expect(case, paths, final, exact, absent=()):
                """main's result must be `final`; every line of `exact` must
                be printed, no line of `absent`, the MISMATCH lines printed
                must be exactly those of `exact`, and no made-up text or
                value may be printed."""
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
                print(f"self-check '{case}': main {got}, expected {final}"
                      f"{', lines exact' if ok else ''} -> {'match' if ok else MISMATCH}")
                if not ok:
                    failed.append(case)
                    for want in missing:
                        print(f"    missing: {want}")
                    for printed in present:
                        print(f"    line not expected: {printed}")
                    for printed in extra:
                        print(f"    MISMATCH line not expected: {printed}")
                    for printed in leaked:
                        print(f"    made-up text printed: {printed}")
                    for printed in lines:
                        print(f"    | {printed}")

            undecided = "experiment 59: not decided (a log or coverage.md was rejected) -> MISMATCH"
            good = {app: record(app, game_log()) for app in GAMES}
            three = list(good.values())
            n = {app: Path(p).name for app, p in good.items()}
            all_names = ", ".join(GAMES.values())

            PLAN_COMMITTED = None
            expect("plan time not set", three, False, [
                "plan time not set yet (PLAN_COMMITTED) -> MISMATCH"]
                + [f"{n[app]} ({GAMES[app]}): started 2030-01-01 10:0{i}:00, before the plan "
                   "commit None -> MISMATCH" for i, app in enumerate(GAMES, 1)]
                + [undecided],
                absent=["experiment 59: survey done"])

            PLAN_COMMITTED = datetime(2030, 1, 1, 9, 0, 0)
            expect("all three recorded, nothing new", three, True, [
                f"{n[FH]} ({GAMES[FH]}) P: proxy line seen",
                f"{n[FH]} ({GAMES[FH]}) R: 3 interface method calls",
                f"{n[FH]} ({GAMES[FH]}) C: SteamClient version SteamClient021",
                f"{n[FH]} ({GAMES[FH]}) V: 2 interface versions, 3 positions: "
                "SteamUser023 2; SteamUtils010 9 14",
                f"{n[FH]} ({GAMES[FH]}) N: 0 positions new to coverage.md (none); 0 interface "
                "versions new to coverage.md (none)",
                f"{n[SA]} ({GAMES[SA]}): recorded",
                f"{n[CP]} ({GAMES[CP]}): recorded",
                f"survey: run 3 of 3 games; recorded: {all_names}; no interface method calls: "
                "none; not run: none",
                "wave: 3 distinct positions in 2 interface versions; 0 positions new to "
                "coverage.md; 0 interface versions new to coverage.md",
                f"recorded (popular entries for games.json after the evaluation, if the run "
                f"passed its screen check): {all_names}",
                "experiment 59: survey done"])

            # Log checks.
            expect("duplicate log", three + [good[SA]], False, [
                f"{n[SA]}: a log was given twice -> MISMATCH", undecided])
            linsips = record(4301370, game_log())
            simulator = record(2670630, game_log())
            expect("wrong game (an M4 game, a game of experiment 58)",
                   [good[FH], linsips, simulator], False, [
                       f"{Path(linsips).name}: game 4301370 not expected -> MISMATCH",
                       f"{Path(simulator).name}: game 2670630 not expected -> MISMATCH",
                       undecided])
            stub = record(SA, game_log(), image="FactoryGameSteam.exe")
            launcher = record(CP, game_log(), image="REDlauncher.exe")
            expect("a helper's log (Satisfactory's stub, Cyberpunk 2077's launcher)",
                   [stub, launcher], False, [
                       f"{Path(stub).name} (Satisfactory): process image FactoryGameSteam.exe, "
                       "not FactoryGameSteam-Win64-Shipping.exe -> MISMATCH",
                       f"{Path(launcher).name} (Cyberpunk 2077): process image REDlauncher.exe, "
                       "not Cyberpunk2077.exe -> MISMATCH", undecided])
            plain = record(FH, game_log(), image=None)
            expect("no image line (run.sh without EXE)", [plain], False, [
                f"{Path(plain).name} (Forza Horizon 5): no process image name recorded in "
                "starts.log -> MISMATCH", undecided])
            # A reused log name: an older run's image line, then a newer run
            # of the same log name without one; the older line must not count.
            reused = record(FH, game_log(), name="observe-7777.log")
            record(FH, game_log(), image=None, name="observe-7777.log")
            expect("a reused log name whose last run has no image line", [reused], False, [
                "observe-7777.log (Forza Horizon 5): no process image name recorded in "
                "starts.log -> MISMATCH", undecided])
            other_case = record(CP, game_log(), image="CYBERPUNK2077.EXE")
            expect("image name in other case", [other_case], True, [
                f"{Path(other_case).name} (Cyberpunk 2077): recorded",
                "experiment 59: survey done"])
            second = record(SA, game_log())
            expect("two logs of one game", three + [second], False, [
                f"{Path(second).name} (Satisfactory): more than one log of this game "
                "-> MISMATCH", undecided])
            early = record(SA, game_log(), at="2030-01-01 08:59:59")
            expect("too early", [good[FH], early], False, [
                f"{Path(early).name} (Satisfactory): started 2030-01-01 08:59:59, before the "
                "plan commit 2030-01-01 09:00:00 -> MISMATCH", undecided])
            on_time = record(SA, game_log(), at="2030-01-01 09:00:00")
            expect("started at the plan time", [on_time], True, [
                f"{Path(on_time).name} (Satisfactory): recorded", "experiment 59: survey done"])
            unlisted = folder / "observe-9999.log"
            unlisted.write_text("\n".join(game_log()) + "\n", encoding="utf-8")
            expect("not in starts.log", [good[FH], str(unlisted)], False, [
                "observe-9999.log: game None not expected -> MISMATCH", undecided])
            expect("no such log file", [str(folder / "observe-8888.log")], False, [
                "observe-8888.log: no such log file -> MISMATCH", undecided])

            # coverage.md checks.
            COVERAGE.write_text(COVERAGE_TEXT.replace("| Linsips (4301370) | LS |",
                                                      "| Linsips (4301370) | LS |\n"
                                                      "| Satisfactory (526870) | SA |"),
                                encoding="utf-8")
            expect("coverage.md already lists a game (code and app ID)", [good[FH]], False, [
                "coverage.md already lists a game of this experiment (SA) -> MISMATCH",
                undecided])
            COVERAGE.write_text(COVERAGE_TEXT.replace("| Linsips (4301370) | LS |",
                                                      "| Linsips (1551360) | LS |"),
                                encoding="utf-8")
            expect("coverage.md already lists a game (app ID only)", [good[SA]], False, [
                "coverage.md already lists a game of this experiment (FH) -> MISMATCH",
                undecided])
            COVERAGE.write_text(COVERAGE_TEXT.replace("| Linsips (4301370) | LS |",
                                                      "| Something (1) | CP |"),
                                encoding="utf-8")
            expect("coverage.md already lists a game (code only)", [good[SA]], False, [
                "coverage.md already lists a game of this experiment (CP) -> MISMATCH",
                undecided])
            COVERAGE.write_text(COVERAGE_TEXT.split("## Positions")[0], encoding="utf-8")
            expect("coverage.md without its position table", [good[FH]], False, [
                "coverage.md: no position table found -> MISMATCH", undecided])
            COVERAGE.write_text(COVERAGE_TEXT, encoding="utf-8")

            # Survey outcomes.
            novel = record(FH, game_log(methods=(
                ("SteamUtils010", 9), ("SteamUtils010", 18), ("SteamController008", 2),
                ("SteamController008", 3), ("SteamApps099", 7), ("SteamApps099", 1),
                ("SteamUtils010", 9))))
            bare = record(SA, game_log(methods=(), loaded=False, client=None))
            expect("new positions and versions; a log without calls or proxy line",
                   [bare, novel], True, [
                       f"{Path(novel).name} (Forza Horizon 5) R: 7 interface method calls",
                       f"{Path(novel).name} (Forza Horizon 5) V: 3 interface versions, 6 "
                       "positions: SteamApps099 1 7; SteamController008 2 3; SteamUtils010 9 18",
                       f"{Path(novel).name} (Forza Horizon 5) N: 4 positions new to "
                       "coverage.md (SteamApps099#1, SteamApps099#7, SteamController008#3, "
                       "SteamUtils010#18); 1 interface versions new to coverage.md "
                       "(SteamApps099)",
                       f"{Path(bare).name} (Satisfactory) P: proxy line missing",
                       f"{Path(bare).name} (Satisfactory) R: 0 interface method calls",
                       f"{Path(bare).name} (Satisfactory) C: SteamClient version none asked",
                       f"{Path(bare).name} (Satisfactory) V: 0 interface versions, 0 "
                       "positions: none",
                       f"{Path(bare).name} (Satisfactory): no interface method calls",
                       "Cyberpunk 2077: no log given, not run this round",
                       "survey: run 2 of 3 games; recorded: Forza Horizon 5; no interface "
                       "method calls: Satisfactory; not run: Cyberpunk 2077",
                       "wave: 6 distinct positions in 3 interface versions; 4 positions new to "
                       "coverage.md; 1 interface versions new to coverage.md",
                       "recorded (popular entries for games.json after the evaluation, if the "
                       "run passed its screen check): Forza Horizon 5",
                       "experiment 59: survey done"],
                   absent=[f"{Path(bare).name} (Satisfactory): recorded"])
            expect("no game run", [], True, [
                f"{name}: no log given, not run this round" for name in GAMES.values()] + [
                "survey: run 0 of 3 games; recorded: none; no interface method calls: none; "
                f"not run: {all_names}",
                "wave: 0 distinct positions in 0 interface versions; 0 positions new to "
                "coverage.md; 0 interface versions new to coverage.md",
                "recorded (popular entries for games.json after the evaluation, if the run "
                "passed its screen check): none",
                "experiment 59: survey done"])
            later = record(CP, game_log(client="SteamClient020", methods=(("SteamUser023", 1),)))
            expect("only the last game, another SteamClient", [later], True, [
                f"{Path(later).name} (Cyberpunk 2077) C: SteamClient version SteamClient020",
                f"{Path(later).name} (Cyberpunk 2077) N: 0 positions new to coverage.md (none); "
                "0 interface versions new to coverage.md (none)",
                "Forza Horizon 5: no log given, not run this round",
                "Satisfactory: no log given, not run this round",
                "survey: run 1 of 3 games; recorded: Cyberpunk 2077; no interface method "
                "calls: none; not run: Forza Horizon 5, Satisfactory"])
    finally:
        PLAN_COMMITTED, COVERAGE = saved_plan, saved_cov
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
