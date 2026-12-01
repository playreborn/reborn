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
  A2  Each game offers more than one language, so its list contains a
      comma or is longer than one language name. Checked by L0 from the
      official client's local app info cache.
  A3  `UserConfig` -> `language` in the app manifest is the language the
      official client starts the game in (the setting the page calls "the
      current language that the user has set").

The supported languages of a game are the subkeys of `common` ->
`supported_languages` in its entry of the official client's
`appcache/appinfo.vdf` whose object holds `supported` "true" (a local
file, read by this script at evaluation time, never sent anywhere; see
read_appinfo() for the format and its sources).

Predictions, per game (A = STEAMAPPS_INTERFACE_VERSION008):
L0  The game's app info entry lists at least 2 supported languages, and
    the manifest's `UserConfig` -> `language` is one of them (A2 by
    script, not by hand).
L1  A position 4 is called at least once; every call returned, with a
    result whose upper 32 bits are non-zero (A1), and has exactly one
    READS note (`result->"..."` or `result: no text`).
L2  Every note is a text of lower-case letters a-z only (one language
    name, no comma), the same text in every call of the log, and equal to
    the `language` of `UserConfig` in the game's app manifest.
Across both games:
L3  The two manifests name different languages (so one constant text
    cannot pass L2 in both games).

L0 to L3 hold: GetCurrentGameLanguage (the other functions on the page
that return a text or a pointer-sized value give no language name equal
to the game's manifest setting). L1 to L3 hold but L0 does not in a game:
only narrowed, not confirmed (with a single language the list would be
that one name too). Any text with a comma whose items include the manifest
language: GetAvailableGameLanguages. `result: no text` everywhere: not
decided (a list longer than 64 characters, or no text).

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
       python tools/shim/experiments/041_apps_language.py --l0
       python tools/shim/experiments/041_apps_language.py --self-check
(--l0 runs only L0 for both games, from the local files, without logs.)
"""
import re
import struct
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import observelog  # noqa: E402

APPS = "STEAMAPPS_INTERFACE_VERSION008"
POSITION = 4
GAMES = {
    588430: ("Fallout Shelter", "FS"),
    4301370: ("Linsips", "LS"),
}
PLAN_COMMITTED = datetime(2026, 12, 1, 3, 1, 6)  # commit f6fd01a on loop/plan-22-apps-language (plan after review, local committer time)
STEAM_ROOT = Path(r"C:\Program Files (x86)\Steam")
USAGE = ("usage: python tools/shim/experiments/041_apps_language.py <log> <log>\n"
         "       python tools/shim/experiments/041_apps_language.py --l0\n"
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


# The official client's app info cache (`appcache/appinfo.vdf`), read
# only far enough to find one app's entry. Sources, read 2026-12-01 (all
# MIT; written from their descriptions, not copied):
#   - SteamDatabase/SteamAppInfo, README.md "appinfo.vdf" (commit
#     7858626): header (magic, universe, from version 41 an int64 offset
#     of the string table); app entries (app ID, size up to the end of the
#     binary VDF, info state, last updated, PICS token, SHA-1, change
#     number, from version 40 the binary SHA-1, then the binary VDF) until
#     an app ID of 0; the string table (uint32 count, NUL-terminated
#     strings); the magic numbers per version (0x07564428 = 40,
#     0x07564429 = 41, 0x0756442A = 42; the local file on 2026-12-01 is
#     41, whose low byte 0x29 is why it is also called "v29"); from
#     version 42, 256 shard files `appinfo/appinfo_XX.vdf` (header, index,
#     string table, data) and the shard index from the MurmurHash3
#     finalizer of the app ID.
#   - SteamDatabase/SteamAppInfo, SteamAppInfoParser/AppInfo.cs (same
#     commit), `Read` and `ReadShard`: the order of the shard header and
#     index entry fields, and that a shard data entry's size includes its
#     20-byte binary SHA-1.
#   - ValveResourceFormat/ValveKeyValue,
#     ValveKeyValue/Deserialization/KeyValues1/KV1BinaryReader.cs
#     (`ReadKeyForNextValue`, `ReadValue`) and KeyValues1/KV1BinaryNodeType.cs
#     (commit cbabd33): with a string table every key is an int32 index
#     into it; type 9 is a blob with a uint32 length.
#   - Value types and byte order as in Reborn's crates/formats/src/binary.rs
#     (SteamKit2 KeyValue.cs, TryReadAsBinaryCore); keys compared without
#     case, as KeyValues keys are.
APPINFO_MAGIC = 0x075644  # the magic without its version byte
APPINFO_VERSIONS = (40, 41, 42)
KV_MAX_DEPTH = 128  # as crates/formats/src/vdf.rs MAX_DEPTH


class AppInfoError(Exception):
    """The app info cache is not in a form this reader knows."""


class _Bytes:
    """A bounded little-endian reader over data[pos:end]."""

    def __init__(self, data, pos=0, end=None):
        self.data, self.pos = data, pos
        self.end = len(data) if end is None else end
        if not 0 <= pos <= self.end <= len(data):
            raise AppInfoError("range outside the file")

    def take(self, n):
        if n < 0 or self.pos + n > self.end:
            raise AppInfoError("unexpected end")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def unpack(self, fmt):
        return struct.unpack(fmt, self.take(struct.calcsize(fmt)))[0]

    def cstring(self):
        end = self.data.find(b"\0", self.pos, self.end)
        if end < 0:
            raise AppInfoError("unterminated string")
        raw = self.data[self.pos:end]
        self.pos = end + 1
        return raw.decode("utf-8", errors="replace")


def parse_binary_kv(reader, strings):
    """Binary KeyValues from reader.pos up to the top-level end marker (or
    reader.end) as nested dicts, keys lower-cased, the first of equal keys
    kept, numbers as decimal text. `strings`: the string table, or None when
    keys are inline NUL-terminated strings (version 40)."""
    stack, current = [], {}
    while True:
        if reader.pos >= reader.end:
            if stack:
                raise AppInfoError("object not closed")
            return current
        kind = reader.unpack("<B")
        if kind in (8, 11):  # end of object
            if not stack:
                return current
            key, parent = stack.pop()
            parent.setdefault(key, current)
            current = parent
            continue
        if strings is None:
            key = reader.cstring()
        else:
            index = reader.unpack("<i")
            if not 0 <= index < len(strings):
                raise AppInfoError("key outside the string table")
            key = strings[index]
        key = key.lower()
        if kind == 0:
            if len(stack) >= KV_MAX_DEPTH:
                raise AppInfoError("objects nested too deep")
            stack.append((key, current))
            current = {}
            continue
        if kind == 1:
            value = reader.cstring()
        elif kind in (2, 4, 6):
            value = str(reader.unpack("<i"))
        elif kind == 3:
            value = str(reader.unpack("<f"))
        elif kind == 7:
            value = str(reader.unpack("<Q"))
        elif kind == 10:
            value = str(reader.unpack("<q"))
        elif kind == 9:
            value = reader.take(reader.unpack("<I"))
        else:  # 5 (wide string) is not supported, as in binary.rs
            raise AppInfoError(f"value type {kind} not supported")
        current.setdefault(key, value)


def shard_of(app):
    """The shard file index of an app (version 42): the low byte of the
    MurmurHash3 finalizer of its app ID."""
    h = app & 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h & 0xFF


def _string_table(reader, count):
    return [reader.cstring() for _ in range(count)]


def appinfo_entry(data, app):
    """The binary KeyValues of `app` in one app info file (version 40 or 41,
    or one version 42 shard), or None when the file does not list it."""
    r = _Bytes(data)
    magic = r.unpack("<I")
    version = magic & 0xFF
    if magic >> 8 != APPINFO_MAGIC or version not in APPINFO_VERSIONS:
        raise AppInfoError("unknown app info format")
    r.unpack("<I")  # universe
    if version == 42:
        (_shard, _count, apps, index_size, string_count, string_size, data_size,
         _index_crc, _header_crc) = struct.unpack("<9I", r.take(36))
        strings_at = r.pos + index_size
        data_at = strings_at + string_size
        if data_at + data_size > len(data):
            raise AppInfoError("shard sizes exceed the file")
        strings = _string_table(_Bytes(data, strings_at, data_at), string_count)
        index = _Bytes(data, r.pos, strings_at)
        for _ in range(apps):
            app_id, offset, size, summary = struct.unpack("<4I", index.take(16))
            index.take(summary)  # values derived from the binary VDF
            if app_id != app:
                continue
            if offset + size > data_size:
                raise AppInfoError("entry outside the data")
            entry = _Bytes(data, data_at + offset, data_at + offset + size)
            entry.take(20)  # binary SHA-1
            kv = parse_binary_kv(entry, strings)
            if entry.pos != entry.end:
                raise AppInfoError("entry size does not match")
            return kv
        return None
    strings = None
    if version == 41:
        table = _Bytes(data, r.unpack("<q"))
        strings = _string_table(table, table.unpack("<I"))
    while True:
        app_id = r.unpack("<I")
        if app_id == 0:
            return None
        size = r.unpack("<I")
        entry = _Bytes(data, r.pos, r.pos + size)
        r.pos = entry.end
        if app_id != app:
            continue
        # info state, last updated, PICS token, SHA-1, change number, binary SHA-1
        entry.take(4 + 4 + 8 + 20 + 4 + 20)
        kv = parse_binary_kv(entry, strings)
        if entry.pos != entry.end:
            raise AppInfoError("entry size does not match")
        return kv


def read_appinfo(app, appcache=STEAM_ROOT / "appcache"):
    """The app's entry from `appinfo.vdf`, or from its shard file once the
    official client has split the cache (version 42), or None."""
    single = appcache / "appinfo.vdf"
    if single.is_file():
        return appinfo_entry(single.read_bytes(), app)
    shard = appcache / "appinfo" / f"appinfo_{shard_of(app):02x}.vdf"
    return appinfo_entry(shard.read_bytes(), app)


def supported_languages(app, appcache=STEAM_ROOT / "appcache"):
    """The languages under `common` -> `supported_languages` of the app's
    app info whose object holds `supported` "true", lower-case; None when
    the cache cannot be read or the app or the key is missing."""
    try:
        node = read_appinfo(app, appcache)
    except (OSError, AppInfoError):
        return None
    for key in ("appinfo", "common", "supported_languages"):
        node = node.get(key) if isinstance(node, dict) else None
    if not isinstance(node, dict):
        return None
    return {language for language, entry in node.items()
            if isinstance(entry, dict) and isinstance(entry.get("supported"), str)
            and entry["supported"].lower() == "true"}


def check_l0(supported, language, label):
    """L0 for one game; prints counts and yes/no only."""
    found = supported is not None
    count = len(supported) if found else 0
    among = found and language is not None and language.lower() in supported
    ok = count >= 2 and among
    print(f"{label} L0: app info read: {found}, {count} supported languages, "
          f"manifest language found: {language is not None}, among them: {among} "
          f"-> {verdict(ok)}")
    return ok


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
    """entries: [(path, app, language, supported languages)] after the start
    checks. Returns ok (L0 to L3)."""
    ok, l0, languages = True, True, []
    for path, app, language, supported in entries:
        game, group = GAMES[app]
        label = f"{Path(path).name} ({game})"
        l0 = check_l0(supported, language, label) and l0
        good, _ = check(path, language, label)
        ok = ok and good
        languages.append(language)
    distinct = len(languages) == 2 and None not in languages and languages[0] != languages[1]
    print(f"L3: the two manifests name different languages: {distinct} -> {verdict(distinct)}")
    ok = ok and distinct
    if ok and l0:
        print("reading: GetCurrentGameLanguage confirmed")
    elif ok:
        print("reading: narrowed only, not confirmed (L0 mismatch, A2 not shown)")
    return ok and l0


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
        many = {"english", "german", "french"}
        if not evaluate([(fs, 588430, "german", many), (ls, 4301370, "english", many)]):
            failed += 1
            print("self-check 'both games': expected match -> MISMATCH")
        ls_same = log(dir_, "ls-same.log", ['result->"german"'])
        if evaluate([(fs, 588430, "german", many), (ls_same, 4301370, "german", many)]):
            failed += 1
            print("self-check 'same language in both manifests': expected MISMATCH -> MISMATCH")
        if evaluate([(fs, 588430, "german", many), (ls, 4301370, "english", {"english"})]):
            failed += 1
            print("self-check 'one game with one language': expected MISMATCH -> MISMATCH")

        # L0 on made-up language sets: (name, supported, manifest language, expected).
        for name, supported, language, want in [
            ("two languages, manifest among them", {"english", "german"}, "german", True),
            ("manifest language in upper case", {"english", "german"}, "German", True),
            ("one language", {"english"}, "english", False),
            ("manifest language not among them", {"english", "french"}, "german", False),
            ("no supported language", set(), "german", False),
            ("app info not read", None, "german", False),
            ("no manifest language", {"english", "german"}, None, False),
        ]:
            if check_l0(supported, language, f"self-check L0 '{name}'") != want:
                failed += 1
                print(f"self-check L0 '{name}': expected {want} -> MISMATCH")

        # The app info reader on made-up caches (versions 40, 41 and a 42 shard).
        failed += appinfo_self_check(Path(dir_))
        manifest = '"AppState"\n{\n\t"UserConfig"\n\t{\n\t\t"language"\t\t"german"\n\t}\n' \
                   '\t"MountedConfig"\n\t{\n\t\t"language"\t\t"english"\n\t}\n}\n'
        if user_language(manifest) != "german" or user_language('"AppState"\n{\n}\n') is not None:
            failed += 1
            print("self-check 'manifest parser' -> MISMATCH")
        # Start checks: made-up logs are not in starts.log, so main rejects them.
        if main([fs, ls], quiet=True):
            failed += 1
            print("self-check 'logs not in starts.log': expected MISMATCH -> MISMATCH")
        failed += start_self_check(fs, ls)
    print("self-check:", "match" if failed == 0 else f"MISMATCH ({failed} cases)")
    return failed == 0


def start_self_check(fs, ls):
    """main()'s start checks with a plan time set and starts.log replaced by
    made-up answers, so a duplicate log is rejected for being a duplicate."""
    global PLAN_COMMITTED
    failed = 0
    saved = PLAN_COMMITTED, observelog.app_of, observelog.start_of
    apps = {Path(fs).name: 588430, Path(ls).name: 4301370}
    try:
        PLAN_COMMITTED = datetime(2026, 1, 1, 12, 0, 0)
        observelog.app_of = lambda path: apps.get(Path(path).name)
        observelog.start_of = lambda path: datetime(2026, 1, 1, 12, 0, 1)
        said = []
        if not main([fs, ls], quiet=True, said=said):
            failed += 1
            print(f"self-check 'start checks pass': {len(said)} rejections -> MISMATCH")
        said = []
        twice = main([fs, fs], quiet=True, said=said)
        if twice or "a log was given twice -> MISMATCH" not in said:
            failed += 1
            print("self-check 'log given twice': expected its rejection -> MISMATCH")
        said = []
        twice = main([fs, str(Path(fs).parent / "." / Path(fs).name)], quiet=True, said=said)
        if twice or "a log was given twice -> MISMATCH" not in said:
            failed += 1
            print("self-check 'log given twice, other spelling': expected its rejection -> MISMATCH")
        observelog.start_of = lambda path: datetime(2026, 1, 1, 11, 59, 59)
        if main([fs, ls], quiet=True):
            failed += 1
            print("self-check 'log before the plan time': expected MISMATCH -> MISMATCH")
        PLAN_COMMITTED = None
        observelog.start_of = lambda path: datetime(2026, 1, 1, 12, 0, 1)
        said = []
        if main([fs, ls], quiet=True, said=said) or                 "plan time not set yet (PLAN_COMMITTED) -> MISMATCH" not in said:
            failed += 1
            print("self-check 'no plan time': expected its rejection -> MISMATCH")
    finally:
        PLAN_COMMITTED, observelog.app_of, observelog.start_of = saved
    return failed


def appinfo_self_check(dir_):
    """supported_languages() on made-up app info caches. Returns failures."""
    tree = {"appinfo": {"appid": 588430, "common": {
        "name": "Made Up", "supported_languages": {
            "english": {"supported": "true", "subtitles": "true"},
            "German": {"Supported": "TRUE"},
            "french": {"subtitles": "true"},
            "latam": {"supported": "false"}}}}}
    other = {"appinfo": {"appid": 1, "common": {"name": "Other"}}}
    want = {"english", "german"}

    def kv(node, strings):
        out = bytearray()
        for key, value in node.items():
            kind = 0 if isinstance(value, dict) else 2 if isinstance(value, int) else 1
            out.append(kind)
            if strings is None:
                out += key.encode() + b"\0"
            else:
                if key not in strings:
                    strings.append(key)
                out += struct.pack("<i", strings.index(key))
            if kind == 0:
                out += kv(value, strings) + b"\x08"
            elif kind == 2:
                out += struct.pack("<i", value)
            else:
                out += value.encode() + b"\0"
        return bytes(out)

    def single(version, apps):
        strings = None if version == 40 else []
        body = b"".join(
            struct.pack("<II", app, 60 + len(blob)) + bytes(60) + blob
            for app, blob in ((app, kv(t, strings) + b"\x08") for app, t in apps))
        body += struct.pack("<I", 0)
        head = struct.pack("<II", (APPINFO_MAGIC << 8) | version, 1)
        if version == 40:
            return head + body
        table = struct.pack("<I", len(strings)) + b"".join(s.encode() + b"\0" for s in strings)
        return head + struct.pack("<q", len(head) + 8 + len(body)) + body + table

    def shard(apps):
        strings, index, data = [], b"", b""
        for app, t in apps:
            entry = bytes(20) + kv(t, strings) + b"\x08"
            summary = bytes(7)
            index += struct.pack("<4I", app, len(data), len(entry), len(summary)) + summary
            data += entry
        table = b"".join(s.encode() + b"\0" for s in strings)
        head = struct.pack("<2I9I", (APPINFO_MAGIC << 8) | 42, 1, shard_of(588430), 256,
                           len(apps), len(index), len(strings), len(table), len(data), 0, 0)
        return head + index + table + data

    def cache(name, files):
        root = dir_ / name
        for rel, content in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(content)
        return root

    v41 = single(41, [(1, other), (588430, tree)])
    shard_name = f"appinfo/appinfo_{shard_of(588430):02x}.vdf"
    cases = [
        # (name, cache files, app, expected)
        ("version 41", {"appinfo.vdf": v41}, 588430, want),
        ("version 40", {"appinfo.vdf": single(40, [(588430, tree), (1, other)])}, 588430, want),
        ("version 42 shard", {shard_name: shard([(1, other), (588430, tree)])}, 588430, want),
        ("app not listed", {"appinfo.vdf": v41}, 4301370, None),
        ("no supported_languages", {"appinfo.vdf": v41}, 1, None),
        ("truncated", {"appinfo.vdf": v41[:len(v41) // 2]}, 588430, None),
        ("unknown magic", {"appinfo.vdf": b"\x27\x44\x56\x07" + v41[4:]}, 588430, None),
        ("no cache", {}, 588430, None),
    ]
    failed = 0
    for n, (name, files, app, expected) in enumerate(cases):
        got = supported_languages(app, cache(f"cache{n}", files))
        if got != expected:
            failed += 1
            count = None if got is None else len(got)
            print(f"self-check app info '{name}': got {count} languages, expected "
                  f"{None if expected is None else len(expected)} -> MISMATCH")
    if shard_of(0) != 0 or not all(0 <= shard_of(a) <= 255 for a in (588430, 4301370)):
        failed += 1
        print("self-check 'shard index' -> MISMATCH")
    return failed


def l0_only():
    """L0 for both games from the local files, without logs."""
    ok = True
    for app, (game, _) in GAMES.items():
        ok = check_l0(supported_languages(app), manifest_language(app), game) and ok
    print("experiment 41 L0:", verdict(ok))
    return ok


def main(paths, quiet=False, said=None):
    def say(text):
        if said is not None:
            said.append(text)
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
        entries.append((path, app))
    if seen != set(GAMES):
        say(f"logs for {len(seen)} of {len(GAMES)} games -> MISMATCH")
        ok = False
    if quiet:
        return ok
    if entries:
        ok = evaluate([(path, app, manifest_language(app), supported_languages(app))
                       for path, app in entries]) and ok
    print("experiment 41:", verdict(ok))
    return ok


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--self-check"]:
        sys.exit(0 if self_check() else 1)
    if args == ["--l0"]:
        sys.exit(0 if l0_only() else 1)
    if len(args) != 2 or any(a.startswith("--") for a in args):
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    sys.exit(0 if main(args) else 1)
