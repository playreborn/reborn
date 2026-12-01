"""Experiment 41 (docs/shim/meanings.md, loop iteration 22):
STEAMAPPS_INTERFACE_VERSION008 position 4, candidates
GetCurrentGameLanguage and GetAvailableGameLanguages from
https://partner.steamgames.com/doc/api/ISteamApps (read 2026-12-01).

Games (tools/shim/games.json):
  Fallout Shelter (588430)  position 4 once at start  (group FS)
  Linsips (4301370)         position 4 once at start  (group LS)

Needs the READS entry ("STEAMAPPS_INTERFACE_VERSION008", 4,
Read::ResultText) in crates/shim-observe, added on the plan's branch (ADR
0053): after the call returns, the proxy logs `result->"<text>"` (2 to 64
printable ASCII characters) or `result: no text`.

The page: GetCurrentGameLanguage "Gets the current language that the user
has set" and "Always returns one of the languages returned by
GetAvailableGameLanguages"; GetAvailableGameLanguages "Gets a comma
separated list of the languages the current app supports".

The user's choice of language per game is in the official client's app
manifest, `UserConfig` -> `language` of
`steamapps/appmanifest_<app id>.acf` (a local file, read by this script
at evaluation time, never sent anywhere).

Assumptions (stated in the plan):
  A1  A bool, 8-, 16- or 32-bit result arrives with the upper 32 bits of
      rax zero (experiments 23, 24, 31, 32); a result with non-zero upper
      bits is a pointer or a 64-bit value.
  A2  Fallout Shelter offers more than one language, so its list contains
      a comma or is longer than one language name (checked once at
      evaluation, not by this script; see meanings.md).
  A3  `UserConfig` -> `language` in the app manifest is the language the
      official client starts the game in (the setting the page calls "the
      current language that the user has set").

Predictions, per game (A = STEAMAPPS_INTERFACE_VERSION008):
L1  A position 4 is called at least once; every call returned, with a
    result whose upper 32 bits are non-zero (A1), and has exactly one
    READS note (`result->"..."` or `result: no text`).
L2  Every note is a text of lower-case letters a-z only (one language
    name, no comma), the same text in every call of the log, and equal to
    the `language` of `UserConfig` in the game's app manifest.
Across both games:
L3  The two manifests name different languages (so one constant text
    cannot pass L2 in both games).

All three hold: GetCurrentGameLanguage (with A2 checked; the other
functions on the page that return a text or a pointer-sized value give no
language name equal to the game's manifest setting). Any text with a comma
whose items include the manifest language: GetAvailableGameLanguages.
`result: no text` everywhere: not decided (a list longer than 64
characters, or no text).

Each log must be a different file recorded by run.sh in starts.log
(observelog.app_of) for one of the two games, one log per game.
Freshness (LOOP.md step 4): a log whose start (observelog.start_of) is
earlier than PLAN_COMMITTED is rejected. PLAN_COMMITTED is the committer
time (local, as run.sh writes starts.log) of the commit on the plan
branch that holds the final plan text and this script; it is set in a
follow-up commit and stays None until then.

Prints only counts, yes/no and match/MISMATCH: never the text, the
language, addresses or account data.

Usage: python tools/shim/experiments/041_apps_language.py <log> <log>
       python tools/shim/experiments/041_apps_language.py --self-check
"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

APPS = "STEAMAPPS_INTERFACE_VERSION008"
POSITION = 4
GAMES = {
    588430: ("Fallout Shelter", "FS"),
    4301370: ("Linsips", "LS"),
}
PLAN_COMMITTED = None  # set to the plan commit's local committer time before any run
STEAM_ROOT = Path(r"C:\Program Files (x86)\Steam")
USAGE = ("usage: python tools/shim/experiments/041_apps_language.py <log> <log>\n"
         "       python tools/shim/experiments/041_apps_language.py --self-check")

TEXT_NOTE = re.compile(r'^result->"(.*)"$')
LANGUAGE = re.compile(r"^[a-z]{2,}$")


def verdict(ok):
    return "match" if ok else "MISMATCH"


def library_roots(steam_root=STEAM_ROOT):
    """Steam library folders named in libraryfolders.vdf, the root first."""
    roots = [steam_root]
    try:
        text = (steam_root / "steamapps" / "libraryfolders.vdf").read_text(
            encoding="utf-8", errors="replace")
    except OSError:
        return roots
    for raw in re.findall(r'"path"\s+"([^"]*)"', text):
        path = Path(raw.replace("\\\\", "\\"))
        if path not in roots:
            roots.append(path)
    return roots


def user_language(manifest_text):
    """`language` inside the `UserConfig` block of an app manifest, or None."""
    m = re.search(r'"UserConfig"\s*\{([^}]*)\}', manifest_text)
    if not m:
        return None
    lang = re.search(r'"language"\s+"([^"]*)"', m.group(1))
    return lang.group(1) if lang else None


def manifest_language(app):
    for root in library_roots():
        path = root / "steamapps" / f"appmanifest_{app}.acf"
        if path.is_file():
            return user_language(path.read_text(encoding="utf-8", errors="replace"))
    return None


def notes(call):
    """The READS notes of a call: ("text", t) or ("none", None)."""
    out = []
    for extra in call.extra:
        m = TEXT_NOTE.match(extra)
        if m:
            out.append(("text", m.group(1)))
        elif extra == "result: no text":
            out.append(("none", None))
    return out


def check(path, language, label):
    """L1 and L2 for one log. Returns (ok, reading)."""
    verdicts = []

    def say(point, ok, text):
        verdicts.append(ok)
        print(f"{label} {point}: {text} -> {verdict(ok)}")

    calls = [c for c in observelog.calls(path) if c.interface == APPS and c.position == POSITION]
    returned = [c for c in calls if c.rax is not None]
    wide = all(c.rax >> 32 != 0 for c in returned)
    noted = [notes(c) for c in calls]
    one_note = all(len(n) == 1 for n in noted)
    say("L1", bool(calls) and len(returned) == len(calls) and wide and one_note,
        f"{len(calls)} calls of 4, {len(returned)} returned, all results 64-bit: {wide}, "
        f"one note each: {one_note}")

    found = [n[0] for n in noted if len(n) == 1]
    texts = [t for kind, t in found if kind == "text"]
    no_text = sum(1 for kind, _ in found if kind == "none")
    words = all(LANGUAGE.match(t) for t in texts)
    same = len(set(texts)) == 1
    equal = language is not None and same and texts[0] == language
    commas = sum(1 for t in texts if "," in t)
    say("L2", bool(found) and no_text == 0 and len(texts) == len(found) and words and same and equal,
        f"{len(texts)} texts, {no_text} without text, one lower-case word each: {words}, "
        f"all the same: {same}, manifest language found: {language is not None}, "
        f"equal to it: {equal}, texts with a comma: {commas}")

    if verdicts[-1]:
        reading = "language name"
    elif texts and all("," in t and language in t.split(",") for t in texts):
        reading = "list holding the manifest language"
    elif found and no_text == len(found):
        reading = "no text (not decided)"
    else:
        reading = "neither"
    print(f"{label} reading: {reading}")
    return all(verdicts), reading


def evaluate(entries):
    """entries: [(path, app, language)] after the start checks. Returns ok."""
    ok, languages = True, []
    for path, app, language in entries:
        game, group = GAMES[app]
        good, _ = check(path, language, f"{Path(path).name} ({game})")
        ok = ok and good
        languages.append(language)
    distinct = len(languages) == 2 and None not in languages and languages[0] != languages[1]
    print(f"L3: the two manifests name different languages: {distinct} -> {verdict(distinct)}")
    return ok and distinct


def self_check():
    """Made-up logs through check(), evaluate() and main(); reads no real
    proxy log (main() looks the made-up names up in starts.log, where they
    are not)."""
    def log(dir_, name, notes_, rax=0x7FFC0000E120, extra_calls=0):
        lines = ["0 ms ThreadId(1) CreateInterface call 1 rcx=0x1 rdx=0x0 r8=0x0 r9=0x1"]
        for n, note in enumerate(notes_, start=1):
            p = f"{300 + n} ms ThreadId(1) {APPS}#{POSITION}"
            lines.append(f"{p} call {n} rcx=0x1f4 rdx=0x18 r8=0x1f4 r9=0x1")
            if rax is not None:
                lines.append(f"{p} return {n} rax=0x{rax:x}")
            if note is not None:
                lines.append(f"{p} return {n} {note}")
        for n in range(extra_calls):
            lines.append(f"400 ms ThreadId(1) {APPS}#7 call {n + 1} rcx=0x1 rdx=0x254d06 r8=0x1 r9=0xd")
            lines.append(f"400 ms ThreadId(1) {APPS}#7 return {n + 1} rax=0x0")
        path = Path(dir_) / name
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(path)

    failed = 0
    with tempfile.TemporaryDirectory() as dir_:
        cases = [
            # (name, notes, rax, manifest language, expected ok, expected reading)
            ("current language", ['result->"german"'], 0x7FFC0000E120, "german", True,
             "language name"),
            ("current language, other calls around", ['result->"english"'], 0x7FFC0000E120,
             "english", True, "language name"),
            ("list", ['result->"english,german,french"'], 0x7FFC0000E120, "german", False,
             "list holding the manifest language"),
            ("long list", ["result: no text"], 0x7FFC0000E120, "german", False,
             "no text (not decided)"),
            ("other language", ['result->"english"'], 0x7FFC0000E120, "german", False, "neither"),
            ("no manifest", ['result->"german"'], 0x7FFC0000E120, None, False, "neither"),
            ("not a language", ['result->"Ab-1"'], 0x7FFC0000E120, "german", False, "neither"),
            ("32-bit result", ['result->"german"'], 0x1, "german", False, "language name"),
            ("no read note", [None], 0x7FFC0000E120, "german", False, "neither"),
            ("no return", ['result->"german"'], None, "german", False, "language name"),
            ("two calls differ", ['result->"german"', 'result->"english"'], 0x7FFC0000E120,
             "german", False, "neither"),
            ("no call", [], 0x7FFC0000E120, "german", False, "neither"),
        ]
        for name, notes_, rax, language, want_ok, want_reading in cases:
            path = log(dir_, f"{abs(hash(name))}.log", notes_, rax,
                       extra_calls=1 if "around" in name else 0)
            ok, reading = check(path, language, f"self-check '{name}'")
            if ok != want_ok or reading != want_reading:
                failed += 1
                print(f"self-check '{name}': got {ok} {reading!r}, expected {want_ok} "
                      f"{want_reading!r} -> MISMATCH")
        fs = log(dir_, "fs.log", ['result->"german"'])
        ls = log(dir_, "ls.log", ['result->"english"'])
        if not evaluate([(fs, 588430, "german"), (ls, 4301370, "english")]):
            failed += 1
            print("self-check 'both games': expected match -> MISMATCH")
        ls_same = log(dir_, "ls-same.log", ['result->"german"'])
        if evaluate([(fs, 588430, "german"), (ls_same, 4301370, "german")]):
            failed += 1
            print("self-check 'same language in both manifests': expected MISMATCH -> MISMATCH")
        manifest = '"AppState"\n{\n\t"UserConfig"\n\t{\n\t\t"language"\t\t"german"\n\t}\n' \
                   '\t"MountedConfig"\n\t{\n\t\t"language"\t\t"english"\n\t}\n}\n'
        if user_language(manifest) != "german" or user_language('"AppState"\n{\n}\n') is not None:
            failed += 1
            print("self-check 'manifest parser' -> MISMATCH")
        # Start checks: a log given twice is rejected, PLAN_COMMITTED None rejects all.
        if main([fs, fs], quiet=True) or main([fs, ls], quiet=True):
            failed += 1
            print("self-check 'start checks': expected MISMATCH -> MISMATCH")
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


def main(paths, quiet=False):
    def say(text):
        if not quiet:
            print(text)

    ok, seen, entries = True, set(), []
    if PLAN_COMMITTED is None:
        say("plan time not set yet (PLAN_COMMITTED) -> MISMATCH")
        ok = False
    if len({Path(p).resolve() for p in paths}) != len(paths):
        say("a log was given twice -> MISMATCH")
        ok = False
    for path in paths:
        name = Path(path).name
        if not Path(path).is_file():
            say(f"{name}: not a file -> MISMATCH")
            ok = False
            continue
        app = observelog.app_of(path)
        if app not in GAMES or app in seen:
            say(f"{name}: game {app} not expected or given twice -> MISMATCH")
            ok = False
            continue
        game, _ = GAMES[app]
        started = observelog.start_of(path)
        if PLAN_COMMITTED is None or started is None or started < PLAN_COMMITTED:
            say(f"{name} ({game}): started {started}, before the plan commit {PLAN_COMMITTED} -> MISMATCH")
            ok = False
            continue
        seen.add(app)
        entries.append((path, app, manifest_language(app)))
    if seen != set(GAMES):
        say(f"logs for {len(seen)} of {len(GAMES)} games -> MISMATCH")
        ok = False
    if quiet:
        return ok
    if entries:
        ok = evaluate(entries) and ok
    print("experiment 41:", verdict(ok))
    return ok


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if len(args) != 2 or any(a.startswith("--") for a in args):
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    sys.exit(0 if main(args) else 1)
