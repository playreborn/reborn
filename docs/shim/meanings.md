# Meanings of recorded calls

Step 4a of ADR 0042. A meaning is a **candidate** when a page of Valve's
public documentation describes a function whose parameters and result
fit a recording, and **confirmed** only after an experiment planned
here in advance matched its prediction. Positions come only from the
recordings in `objects.md`; the order of functions on a documentation
page is never used. Descriptions are in Reborn's own words; the pages
are linked, not copied. The shim implements only confirmed meanings.

## `STEAMREMOTESTORAGE_INTERFACE_VERSION014`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamRemoteStorage>,
  read 2026-11-21; it opened without signing in or accepting an
  agreement. Its constants name the version text
  `STEAMREMOTESTORAGE_INTERFACE_VERSION014`, the same one Cave Crawlers
  asked for.
- **Recording:** Cave Crawlers (2143030), Windows, 2026-11-21, the step
  3c and step 4b runs (`objects.md`). At start the game called, in this
  order, positions 13, 21, 22, 15 and 1; position 0 it called later,
  while playing and at exit.

### Position 0: confirmed `FileWrite` (experiment 1)

- **Recorded:** `rdx` pointed to a file name (`MainPlayerData.json`, once
  `BackUp_MainPlayerData.json`), `r8` held an address, `r9` a number
  (`0xaf4b` = 44875 every time); the result was 1. Called while playing
  and twice at exit (the backup name first).
- **Fit:** the page documents a function that takes a file name, the
  address of the bytes to write and their count, and reports success as
  true or false. Of the documented functions that take a file name, an
  address and a count, it is the only one that reports success: the
  reading one returns a byte count (it would have been 44875, as at
  position 1), and the asynchronous writing one returns a call handle,
  which 1 does not look like.

### Position 1: confirmed `FileRead` (experiment 1)

- **Recorded:** once at start: `rdx` pointed to `MainPlayerData.json`,
  `r8` held an address, `r9` was 44875; the result was 44875, the same
  as `r9`.
- **Fit:** the page documents a function that takes a file name, the
  address of a buffer and how many bytes to read into it, and returns
  how many bytes it read.

### Position 15: confirmed `GetFileSize` (experiment 1)

- **Recorded:** once at start, just before position 1: `rdx` pointed to
  `MainPlayerData.json`; the result was 44875, the number the game then
  passed to position 1.
- **Fit:** the page documents a function that takes a file name and
  returns the file's size in bytes. The other documented functions that
  take only a file name return true or false, a platform bit field, a
  timestamp or a handle; 44875 used as a buffer size fits a size best.

### Shadow mode for positions 15 and 1 (ADR 0055 stage 1; planned, not run)

Added 2026-11-22; no live run yet.

- **What:** the proxy's `SHADOWS` lists position 15 as
  `Shadow::FileSize` and position 1 as `Shadow::FileRead`. When the call
  starts, the proxy copies the file name at `rdx` (at most 1024 bytes of
  UTF-8, `VirtualQuery`-checked) and, for position 1, the buffer address
  in `r8` and the size in `r9`. After the official call returns, a worker
  thread asks `rebornd`'s read-only shadow session `CloudFileSize { name
  }` or `CloudRead { name, max: r9 }`. `rebornd` answers from the
  session's separate **shadow folder**
  (`<Reborn data>/shadow-cloud/<account>/<app>/`), which it filled once
  when `arm` registered the app: one app info, one cloud listing and one
  SHA-1-checked download per file a game can read through the API (at
  most 64 files and 64 MiB; at most one fill a minute, one at a time;
  `reborn_core::shadow_cloud`, `docs/protocol/cloud.md`). Nothing is
  written in the official client's folders or the cloud.
- **Compared:** position 15: the low 32 bits of `rax` with Reborn's size.
  Position 1, by size and SHA-1 only (ADR 0055): the official result (a
  byte count, at most the low 32 bits of `r9` and 16 MiB) and the SHA-1
  of that many bytes at `r8`, hashed on the game's thread right after the
  return in 64 KiB pieces and only if `VirtualQuery` shows the whole range
  readable, with the count and SHA-1 of
  Reborn's bytes. A file Reborn does not have is not compared (the
  official answer for a missing file is not recorded).
- **Logged:** only `shadow match`, `shadow mismatch`, `shadow: no Reborn
  answer (<reason>)` or `shadow: skipped, <reason>`. No file names and no
  sizes: the call line shows `rcx`, `rdx` and `r8` as raw addresses, says
  `r9 hidden (account data)` and shows no register text (no file name at
  `rdx`, no old buffer contents at `r8`); the return line says `rax
  hidden (account data)`; the shadow line never carries the file name, a
  size or contents. The same holds for `BIsSubscribed`. The game always
  gets the official client's result;
  neither position is in `ANSWERS`. Position 0 (`FileWrite`) is never
  shadowed (ADR 0055: writes go to answer mode in stage 3).
- **Prediction for a live run** (Cave Crawlers, 2143030, which calls 15
  then 1 with `MainPlayerData.json` at start): `rebornd` signed in to the
  test account, the official client running; `reborn-observe arm --app
  2143030`; `rebornd`'s log says the shadow folder was filled (2 written);
  both positions log `shadow match`. A mismatch is expected if the
  official client's local file differs from the cloud version at arm
  time (for example a save not yet uploaded); it is then noted here, not
  explained away.
- **First run:** experiment 33, match (end of this file).

### Position 13: candidates `FileExists`, `FilePersisted`, `FileForget`

- **Recorded:** once at start, first of the five: `rdx` pointed to
  `MainPlayerData.json` (`r8` and `r9` did not look like arguments); the
  result was 1.
- **Fit:** the page documents several functions that take only a file
  name and return true or false. One of them deletes the file locally;
  the game read the file right after, so that one does not fit. Three
  remain: whether the file exists, whether it is kept in the cloud, and
  one that removes it from the cloud but keeps it on disk.

### Positions 21 and 22: not known

- **Recorded:** once each at start, between positions 13 and 15: `rdx`
  was 15, `r8` an address, `r9` 33 (position 21) or 9 (position 22); the
  result was 1. In experiment 1 `rdx` was 15 again, `r9` 645 and 4.
- No candidate yet: no recorded call returned 15, so what that argument
  is cannot be told from the recordings.

### Experiment 1 (planned and run 2026-11-21)

Cave Crawlers with the step 4b proxy, as before.

1. Before starting: write down the size in bytes and the time of
   `MainPlayerData.json` in the game's cloud folder of the official
   client (`userdata\<account>\2143030\remote\`; the account folder
   stays out of the docs).
2. Play until the save changes (some progress), then quit normally.
3. After quitting: write down size and time again.

Predictions from the page:

- **Position 15 (`GetFileSize`):** its result at start equals the size
  from step 1.
- **Position 1 (`FileRead`):** `r9` and its result at start equal the
  size from step 1.
- **Position 0 (`FileWrite`):** the last call with `MainPlayerData.json`
  before exit has `r9` equal to the size from step 3, and result 1; the
  file's time in step 3 is later than in step 1.
- **Position 13:** result 1, as all three candidates predict for a file
  that exists and is in the cloud. Telling them apart needs a later
  experiment.

A prediction that does not match leaves the candidate as it is, with
the mismatch noted here.

**Result** (run by the maintainer, 2026-11-21, `observe-<pid>.log` of
the step 4b proxy; the game ran normally). Making progress was not
possible over the remote connection, so the recorder changed game
settings instead; the save changed all the same.

- Step 1: 44875 bytes; step 3: 44877 bytes, written about 20 minutes
  later.
- Position 15: result 44875. **Matches.**
- Position 1: `r9` 44875, result 44875. **Matches.**
- Position 0: seven calls; the last one with `MainPlayerData.json`,
  right before exit, had `r9` = 44877 and result 1. **Matches.** The
  earlier calls had, in order, 44875, 46785, 44875, 44875, 44877, and
  44877 with the backup name just before the last call; all returned
  1.
- Position 13: result 1. **Matches** all three candidates, as expected.

Positions 0, 1 and 15 are confirmed for
`STEAMREMOTESTORAGE_INTERFACE_VERSION014`; position 13 stays a
candidate.

Evidence (excerpt; floating-point registers and the `rcx` note left
out):

```text
1085 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#15 call 1 rdx=0x1e8ac9a0500 r8=0x1e51f3e8340 r9=0x8101010101010100 rdx->"MainPlayerData.json"
1085 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#15 return 1 rax=0xaf4b
1086 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#1 call 1 rdx=0x1e8ac9a06a0 r8=0x1e8a397f020 r9=0xaf4b rdx->"MainPlayerData.json"
1086 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#1 return 1 rax=0xaf4b
176310 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#0 call 7 rdx=0x1e8e3019fb0 r8=0x1e8db5b2020 r9=0xaf4d rdx->"MainPlayerData.json"
176317 ms ThreadId(1) STEAMREMOTESTORAGE_INTERFACE_VERSION014#0 return 7 rax=0x1
```

## `STEAMUSERSTATS_INTERFACE_VERSION011`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamUserStats>,
  read 2026-11-21; it opened without signing in or accepting an
  agreement. Its constants name the version text
  `STEAMUSERSTATS_INTERFACE_VERSION011`, the same one Cave Crawlers
  asked for. Bongo Cat and Coin Maker Simulator asked for
  `STEAMUSERSTATS_INTERFACE_VERSION013`, which the page does not name;
  their calls are not covered here.
- **Recording:** Cave Crawlers (2143030), Windows, 2026-11-21, the
  experiment 1 run with the step 4b proxy. The game called positions 0
  (once), 4 (3 times), 6 (50 000 times or more), 10 (5 times) and 12
  (50 times or more; the proxy logs the first 50 calls of each kind,
  then every 10 000th). The step 3c run, which ended at the main menu,
  has no calls at position 12.

### Position 12: confirmed `GetAchievementDisplayAttribute` (experiment 2)

- **Recorded:** 50 logged calls between about 12 and 19 seconds after
  start. Each passed a name in `rdx` (34 different names, for example
  `PlayWith10Players` and `Hit_Into_Spikes`) and the text `name` in
  `r8`. Each result was a different address, mostly 0x20 above the one
  before; none had the step 3a shape.
- **Fit:** the page documents one function that takes an achievement
  name and a second text and returns text: a display attribute of the
  achievement, picked by the second text, and `name` is one of the keys
  it lists (the achievement's name in the player's language). The other
  documented functions that take an achievement name return true or
  false, a number or an image handle. Different addresses close
  together fit short texts better.

### Position 6: candidates that read a value by name

- **Recorded:** about 300 calls a second, from 120 ms to the end of the
  run. Every logged call passed `Keep_PotionEffect` in `rdx`, the same
  address on the game's stack in `r8` and the same value in `r9`
  (`0x7ffe4c781890`); the result was 1 every time.
  `Keep_PotionEffect` is also one of the names the game passed to
  position 12.
- **Fit:** the page documents several functions that take a name and
  the address of a place for the answer, and report success as true or
  false: the unlock state of an achievement, the player's own value of
  a stat (one for whole numbers, one for floating-point numbers), the
  share of all players who unlocked an achievement, and the total of a
  global stat. One more also takes a second address for the unlock
  time; whether `r9` is an argument is not known, so it is not ruled
  out. Which of them it is cannot be told from the recording: what the
  client wrote to the address in `r8` was not read. That the same name
  went to position 12 hints at an achievement, but a hint is not a
  source.
- **Experiment 2** ruled out the share of players; the other candidates
  remain (see its result below).
- **Further run** (2026-11-21, an AI agent on the maintainer's computer,
  on the maintainer's instruction, ADR 0044; the game ran to its menu
  only): 55 logged calls at position 6, all with `Keep_PotionEffect`;
  the 16 bytes after each were `009b0ad4 a0020000 e4f959f8 fc7f0000`.
  The first byte was 0 again, bytes 2 to 8 differed from experiment 2.
  That fits a call that writes only the first byte, but it was not a
  planned experiment, so it changes no status.

### Position 4: candidates that set a value by name

- **Recorded:** three calls: `PrestigeLevel` at about 1 second,
  `SingleRunDamage` at about 2 and 122 seconds. `r8` was 0 every time,
  `r9` the same value each time (`0x7ffe4c781810`); the result was 1.
- **Fit:** the page documents three functions that take a name and one
  or two numbers and report success as true or false: setting a stat to
  a value (one for whole numbers, one for floating-point numbers), and
  updating an average-rate stat (with floating-point numbers). The
  whole-number one fits `r8` = 0 directly; the other two carry their
  numbers in floating-point registers, which are not evaluated here,
  so they are not ruled out. A fourth one, showing progress towards an
  achievement, takes two counts; `r9` does not look like a count, so it
  fits less well. The page says such a set only changes the client's
  copy until another call sends it to the server.
- These are writes the game asked for; the proxy only passes them on
  (red line 4).

### Positions 0 and 10: not known

- **Recorded:** position 0 once at 87 ms and position 10 first at about
  1 second, both with `rdx` = 15, an address in `r8` and `r9` = 807
  (`0x327`); the result was 1. This is the same pattern as positions 21
  and 22 of `STEAMREMOTESTORAGE_INTERFACE_VERSION014` (`rdx` = 15, an
  address, a number). The other four calls at position 10 (two at about
  2 seconds, two at about 122 seconds) had the same address in `rdx` and `r8` and another
  address in `r9`; the result was 1.
- No candidate: without knowing what 15 is, no documented function fits
  better than another.

### What confirming these needs

The proxy logs texts only for arguments (ADR 0038) and the bytes behind
an address only after `Steam_BGetCallback` (ADR 0042). None of the
candidates above can be confirmed with that:

- **Position 12:** the text at the returned address. A prediction would
  be that it matches the achievement's name as the official client
  shows it in Cave Crawlers' achievement list.
- **Position 6:** the first bytes at the address in `r8` after the call
  returns. A prediction for the unlock state would be one byte, 0 or 1,
  matching whether the test account has unlocked `Keep_PotionEffect`
  in the official client; a stat would fill four bytes.
- **Position 4:** no experiment yet; it needs a way to see the stat's
  value that does not change it.

Reading either needs a new ADR before any experiment is planned here
(ADR 0043).

### Experiment 2 (planned and run 2026-11-21)

Cave Crawlers with the step 4c proxy (ADR 0043), which logs the result
text of position 12 and the first 16 bytes at `r8` after position 6.
Nothing on the account is changed; the game is only played as usual.

1. Before starting: open Cave Crawlers' achievements in the official
   client and keep the list at hand (names in the client's language,
   and which ones are unlocked).
2. Start the game, play until the game shows its achievements or for
   about a minute, then quit normally. (In experiment 1, position 12
   was first called at about 12 seconds.)
3. After quitting: from the log, take the `result->"..."` lines of
   position 12 and the `after r8->[...]` lines of position 6.

Predictions from the page:

- **Position 12 (`GetAchievementDisplayAttribute`):** every logged call
  with the key `name` returns text, and each text is the name of one of
  the achievements in the official client's list from step 1, in the
  client's language. Different achievement names in `rdx` give different
  texts.
- **Position 6:** the candidates write different amounts to the address
  in `r8`:
  - unlock state of an achievement: the first byte is 0 or 1, and it is
    1 exactly if the achievement whose display name position 12 returns
    for `Keep_PotionEffect` is unlocked in the list from step 1;
  - the player's own stat value: four bytes, a whole number or a
    floating-point number;
  - the share of players who unlocked an achievement: four bytes, a
    floating-point number between 0 and 100;
  - a global stat total: eight bytes.
  The proxy cannot see which bytes the call wrote and which were there
  before. If the achievement is locked and the first byte is 0, that
  does not tell the unlock state apart from a stat of 0, and the
  candidates stay as they are.

The account's achievement state is noted here only as a match or a
mismatch with the prediction (ADR 0043).

**Result** (run by the maintainer, 2026-11-21, `observe-<pid>.log` of
the step 4c proxy; the game ran normally for about three minutes).
Playing was not possible over the remote connection, so the game stayed
in its menus; position 12 was first called at about 88 seconds.

- **Position 12:** 50 logged calls with 34 different achievement names,
  all with the key `name`. 48 returned text the proxy could read, 33
  different texts for the 33 names (for example `PlayWith10Players` →
  "The Whole Squad", `Hit_Into_Spikes` → "THIS IS SPARTA!",
  `Keep_PotionEffect` → "Potion Addict", `SloshKill_Normal` → "Tier 1
  Crawler"). The recorder found these four in the official client's
  achievement list for Cave Crawlers. The two calls with `EmptyTorch`
  showed `result: no text`: the proxy logs only 2 to 64 printable ASCII
  characters, so a longer name or one with other characters looks like
  this; what it returned is not known. **Matches**, with that one name
  not checked.
- **Position 6:** 55 logged calls (the 50 000th at about 169 seconds),
  all with `Keep_PotionEffect` and the same `r8`; every time the 16
  bytes after the call were `00a5ddca f4010000 e4f96bfa fc7f0000`. The
  first byte is 0, which the recorder compared with the state of
  "Potion Addict" in the official client: **matches** the unlock
  state. Read as four bytes, the start is a negative floating-point
  number, outside 0 to 100: **does not match** the share of players,
  which is ruled out. The next three bytes are not 0, so a stat of 0
  written as four bytes does not fit either; a stat with another value,
  and a global total in eight bytes, are not ruled out by the
  predictions. (The first eight bytes read as an address in the range
  this run's heap addresses had, which hints at a leftover value with
  only the first byte written, but a hint is not a source.)

Position 12 is confirmed as `GetAchievementDisplayAttribute` for
`STEAMUSERSTATS_INTERFACE_VERSION011`. Position 6 stays a candidate:
unlock state of an achievement, the player's own stat value, or a
global stat total. A later run after "Potion Addict" has been unlocked
by playing normally would tell the unlock state apart (first byte 1).

Evidence (excerpt; floating-point registers and the `rcx` note left
out):

```text
124 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 call 1 rcx=0x1f48a130450 rdx=0x1f68e52b7b0 r8=0x2aa7aef070 r9=0x7ffe058c1890 rdx->"Keep_PotionEffect"
124 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 return 1 rax=0x1
124 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 return 1 after r8->[00a5ddca f4010000 e4f96bfa fc7f0000]
87673 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 call 1 rcx=0x1f48a130450 rdx=0x1f68ef88c20 r8=0x1f68efe3df0 r9=0x7ffe058c1990 rdx->"PlayWith10Players" r8->"name"
87673 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 1 rax=0x1f6901b0ec2
87673 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 1 result->"The Whole Squad"
87674 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 call 5 rcx=0x1f48a130450 rdx=0x1f68ef88ae0 r8=0x1f68efe3f40 r9=0x7ffe058c1990 rdx->"EmptyTorch" r8->"name"
87675 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 5 rax=0x1f6901b0f42
87675 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 5 result: no text
87682 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 call 32 rcx=0x1f48a130450 rdx=0x1f68ef88d60 r8=0x1f68efe3df0 r9=0x7ffe058c1990 rdx->"Keep_PotionEffect" r8->"name"
87682 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 32 rax=0x1f6901c02a2
87682 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 32 result->"Potion Addict"
169079 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 return 50000 after r8->[00a5ddca f4010000 e4f96bfa fc7f0000]
```

Evidence (excerpt, `observe-<pid>.log` of experiment 1; floating-point
registers and the `rcx` note left out):

```text
87 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#0 call 1 rcx=0x1e6a5ec0450 rdx=0xf r8=0x1e51f3eb580 r9=0x327
88 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#0 return 1 rax=0x1
120 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 call 1 rcx=0x1e6a5ec0450 rdx=0x1e8acc6a890 r8=0x7393cef100 r9=0x7ffe4c781890 rdx->"Keep_PotionEffect"
120 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 return 1 rax=0x1
1100 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#4 call 1 rcx=0x1e6a5ec0450 rdx=0x1e8ac98e320 r8=0x0 r9=0x7ffe4c781810 rdx->"PrestigeLevel"
1100 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#4 return 1 rax=0x1
1101 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#10 call 1 rcx=0x1e6a5ec0450 rdx=0xf r8=0x1e51f3e9f00 r9=0x327
1101 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#10 return 1 rax=0x1
11870 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 call 1 rcx=0x1e6a5ec0450 rdx=0x1e8ad3bc8d0 r8=0x1e8ac98ed40 r9=0x7ffe4c781990 rdx->"PlayWith10Players" r8->"name"
11870 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 1 rax=0x1e8aea80ec2
11870 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 call 2 rcx=0x1e6a5ec0450 rdx=0x1e8ad3bc4d0 r8=0x1e8ac98ee90 r9=0x7ffe4c781990 rdx->"Hit_Into_Spikes" r8->"name"
11871 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#12 return 2 rax=0x1e8aea80ee2
169724 ms ThreadId(1) STEAMUSERSTATS_INTERFACE_VERSION011#6 call 50000 rcx=0x1e6a5ec0450 rdx=0x1e8e3019dd0 r8=0x7393cef100 r9=0x7ffe4c781890 rdx->"Keep_PotionEffect"
```

## `SteamUtils009` and `SteamUtils010`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamUtils>, read
  2026-11-21. Its constants name the version text `SteamUtils009`, the
  one Cave Crawlers asked for. Bongo Cat, Coin Maker Simulator, Baldi's
  Basics and Linsips asked for `SteamUtils010`, which the page does not
  name; for them the entry is a candidate only (ADR 0042, versions).
- **Recording:** all five recorded games call position 9 about twice at
  start and position 14 about 50 to 90 times (`coverage.md`).

### Position 9: confirmed `GetAppID` for `SteamUtils010` (experiment 3); candidate for `SteamUtils009`

- **Recorded:** the result was, in every recorded game, that game's own
  app ID: Cave Crawlers `0x20b336` (2143030, `SteamUtils009`), Bongo Cat
  `0x342d26` (3419430), Coin Maker Simulator `0x4f37ce` (5191630),
  Baldi's Basics `0x1a22be` (1712830), Linsips `0x41a23a` (4301370). The
  argument registers held leftovers that changed between games (`rdx`
  0 or an address, `r9` small numbers).
- **Fit:** the page documents a function that takes no arguments and
  returns the app ID of the current process. Of the other documented
  functions without arguments that return a 32-bit number (lengths,
  counts, seconds, server time), none would equal the app ID in five
  games.

### Experiment 3 (planned 2026-11-21 12:48, before reading the runs)

The agent's batch of stage 3 runs (ADR 0044) was running in the
background with these games (correction: its first game started at
12:47:52, not at about 12:35 as first written): Paper Lily - Chapter 1 (2220360), Please, Touch The
Artwork 2 (2600140), Cube Escape: Paradox (909080), Katawa Shoujo
(3068300), Higurashi When They Cry Hou - Ch.1 (310360), SCP –
Containment Breach (2178380), Travellin Cats in Paris (2313250), An
Arcade Full of Cats (2368470). Their logs had not been read when this
plan was written.

**Prediction from the page:** in every one of these games that loads the
proxy and asks for `SteamUtils009` or `SteamUtils010`, the first result
of position 9 is that game's app ID. A game that does not load the proxy
or does not call position 9 counts neither way. A single game where the
result differs is a mismatch.

**Result** (read after the plan was committed at 12:48:44; agent runs,
ADR 0044). Three of the eight games loaded the proxy and called
position 9 of `SteamUtils010`; in all three the first result was the
game's app ID: Paper Lily `0x21e148` (2220360), Please, Touch The
Artwork 2 `0x27accc` (2600140), An Arcade Full of Cats `0x2423d6`
(2368470). **Matches.** The other five count neither way: four are
32-bit games (Katawa Shoujo and SCP loaded `steamclient.dll`, which the
64-bit proxy does not replace; Travellin Cats in Paris and Cube Escape
ship only a 32-bit `steam_api.dll`), and Higurashi waited for a
language choice before loading Steam.

The maintainer gave the OK on 2026-11-21 (ADR 0044): position 9 is
confirmed as `GetAppID` for `SteamUtils010`. For `SteamUtils009` it
stays a candidate: no `SteamUtils009` game was part of experiment 3.

Evidence (excerpt; floating-point registers and the `rcx` note left
out; one game per pair of lines, in the order above):

```text
63 ms ThreadId(1) SteamUtils010#9 call 1 rcx=0x2705a7802e0 rdx=0x7ffdaf9041d0 r8=0x2707b621500 r9=0xd
63 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x21e148
61 ms ThreadId(1) SteamUtils010#9 call 1 rcx=0x1d7c26702e0 rdx=0x7ffdaf9041d0 r8=0x1d535b872c0 r9=0xd
61 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x27accc
61 ms ThreadId(1) SteamUtils010#9 call 1 rcx=0x14245f202e0 rdx=0x0 r8=0x14251867ec0 r9=0xc
61 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x2423d6
```

**Further run** (not part of experiment 3, which did not list it):
Gravitas (1067310) asked for `SteamUtils009`, like Cave Crawlers, and
position 9 returned `0x10492e` (1067310), its app ID. It changes no
status.

```text
64 ms ThreadId(1) SteamUtils009#9 call 1 rcx=0x265b1df02e0 rdx=0x7ffdaef341d0 r8=0x265ad201680 r9=0xd
64 ms ThreadId(1) SteamUtils009#9 return 1 rax=0x10492e
```

## Positions most games share: further candidates

Read 2026-11-21 from the pages linked below; recordings from the 14
games in `coverage.md`. None of these is confirmed; each needs an
experiment, and the open question is written down with it.

### `SteamController007` and `SteamController008` position 2: candidate `RunFrame`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamController>;
  its constants name `SteamController007` (Cave Crawlers, Outcore). Ten
  games asked for `SteamController008`, which the page does not name.
- **Recorded:** called about as often as the game draws frames (50 to 66
  logged calls within the first seconds, then every 10 000th), always
  with `rdx` = 0; the result register held 0 or the same leftover
  address in every call of a game, which fits a function without a
  result.
- **Fit:** the page documents exactly one function without arguments
  and without a result: it brings the interface up to date with the
  latest controller input, optional for lower latency.
- **Open:** a function without arguments or result leaves little to
  predict. An experiment would need a visible effect, for example
  controller input arriving only when it runs; not planned yet.

### `SteamInput006` position 3: candidate `RunFrame`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamInput>; its
  constants name `SteamInput007`. Ten games asked for `SteamInput006`
  (and two for `SteamInput001`), which the page does not name.
- **Recorded:** called about as often as frames are drawn, `rdx` 0 or 1
  (the first call of Baldi's Basics had 1), result register 0 or a
  leftover address.
- **Fit:** the page documents a function to call every frame that takes
  one reserved true/false argument and returns nothing.
- **Open:** as for `SteamController`.

### `SteamUser020` to `SteamUser023` position 2: candidate `GetSteamID`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamUser>; its
  constants name `SteamUser019`, which no recorded game asked for. All
  14 games called position 2 of `SteamUser020`, `021`, `022` or `023`,
  once at start.
- **Recorded:** `rdx` held an address on the game's stack and the result
  was that same address.
- **Fit:** the page documents two functions without arguments that
  return something other than a number or true/false: the account's
  Steam ID, and a user handle. Microsoft's x64 calling convention
  returns a value that does not fit into a register through an address
  the caller passes and gives that address back as the result, which is
  what was recorded.
- **Open:** confirming it means reading what the client wrote to that
  address, which would be the account's Steam ID. ADR 0043 does not
  allow a read entry for a call that could hand back an account
  identifier; that needs its own ADR first.
- **Since 2026-12-01:** ADR 0063 lets a shadow comparison read it, by
  SHA-256 only; experiment 38 plans it (end of this file).
- **Answer mode in the shim (2026-12-01, LOOP.md step 7):** experiment
  38 (repeat, 2026-12-01) matched in three games (Dark Deception and
  Gravitas on `SteamUser020`, A Park Full of Cats on `SteamUser023`;
  its results section at the end of this file), which confirms `020`
  and `023` position 2 as "`GetSteamID` (experiment 38, under A1)" and
  meets step 7's "shadow mode matched in three games". ADR 0068 (decided
  by the agent under ADR 0060, amending ADR 0055) hands the account's
  Steam ID to a shim-mode run (protocol 0.6, `SteamId`), and the shim
  answers position 2 of `SteamUser020` and `023` only
  (`crates/shim/src/objects.rs`, `get_steam_id`): the 8 bytes of
  `rebornd`'s answer, little-endian (the plan's A2), written to the
  address in `rdx`, which is returned (the shape of all 554 recorded
  calls). No answer stops the game. `SteamUser021` and `022` stay
  candidates and have no object. Not built yet: callback 0x44d, whose
  bytes 12..20 the same experiment confirmed as the account's Steam ID.

### Shadow mode for `GetAppID` (ADR 0046)

Three agent runs on 2026-11-21 with `reborn-observe arm --app <id>`:
Linsips, Paper Lily - Chapter 1 and Chronigma. Every logged call at
position 9 of `SteamUtils010` gave `shadow match`: the official client's
result and Reborn's answer (the app ID Reborn started the game with)
were the same. The games ran normally and closed on a close request.
Under ADR 0046 this is the three-game condition for answer mode; answer
mode also needs the maintainer's OK.

```text
79 ms ThreadId(1) SteamUtils010#9 return 1 shadow match: client 4301370, Reborn 4301370
67 ms ThreadId(1) SteamUtils010#9 return 1 shadow match: client 2220360, Reborn 2220360
60 ms ThreadId(1) SteamUtils010#9 return 1 shadow match: client 4051150, Reborn 4051150
```

### Experiment 4: answer mode for `GetAppID` (planned 2026-11-21, before the runs)

The maintainer gave the OK for answer mode (ADR 0046). In these runs the
proxy does not forward position 9 of `SteamUtils010` to the official
client; the game gets Reborn's answer, the app ID given to
`reborn-observe arm --app`. Every other call goes to the official client
as before.

Games: Baldi's Basics Classic Remastered (1712830), Plant Therapy
(2505120) and An Arcade Full of Cats (2368470), each already recorded in
a normal stage 3 run.

**Prediction:** in each game, (1) the log shows position 9 answered by
Reborn with the game's app ID, (2) the game loads the proxy, reaches the
same first screen and closes on a close request as in its stage 3 run,
and (3) the set of interface versions and positions it calls in the
first run seconds is the same as in its stage 3 run. A game that
behaves differently is a mismatch.

**Result of experiment 4** (agent runs, 14:28 to 14:33, after the plan
was committed at 14:27:34):

- (1) **Matches** in all three: position 9 was answered by Reborn and
  returned the game's app ID (`0x1a22be`, `0x2639a0`, `0x2423d6`).
- (2) **Matches** in all three: each game loaded the proxy, reached its
  first screen and closed on a close request.
- (3) **Matches** for Plant Therapy only. Baldi's Basics also called
  position 6 of `STEAMUSERSTATS_INTERFACE_VERSION012` (at 443 ms, with
  the text `ACH_NULL`), and An Arcade Full of Cats also called positions
  23 and 28 of it (at about 30 seconds); neither had these calls in its
  stage 3 run. **Does not match.**

Whether answering `GetAppID` caused the extra calls or whether they vary
from run to run anyway (they come later, and stats arrive from the
server asynchronously) cannot be told from one normal run per game; the
prediction did not allow for run-to-run differences. Answer mode for
`GetAppID` is therefore **not confirmed** as harmless; it stays in the
proxy's list only for planned experiments.

```text
62 ms ThreadId(1) SteamUtils010#9 call 1 answered by Reborn, not forwarded
62 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x1a22be
64 ms ThreadId(1) SteamUtils010#9 call 1 answered by Reborn, not forwarded
64 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x2639a0
62 ms ThreadId(1) SteamUtils010#9 call 1 answered by Reborn, not forwarded
62 ms ThreadId(1) SteamUtils010#9 return 1 rax=0x2423d6
```

### Experiment 5 (planned 2026-11-21, before the runs): how much normal runs vary

Baldi's Basics and An Arcade Full of Cats, two normal runs each (no
`--app`, so no answer and no shadow), then two answer-mode runs each,
all with the same waiting time (30 seconds after the `[S_API]` line).

**Prediction:** if answering `GetAppID` does not change what the game
does, then every interface version and position called in an
answer-mode run is also called in at least one of the three runs of
that game without answer mode (its two new normal runs and its stage 3
run; the experiment 4 runs are not counted), and the other way round for the
positions called within the first 2 seconds. A position seen only in
answer-mode runs, or a position within the first 2 seconds missing from
them, is a mismatch.

**Result of experiment 5** (agent runs, after the plan and its wording
fix were committed):

- All eight runs loaded the proxy, reached the first screen and closed
  normally. In the four answer-mode runs position 9 was answered by
  Reborn (twice per run).
- Baldi's Basics: no position appeared only in an answer-mode run, and
  none of the positions called in the first 2 seconds of the normal runs
  was missing from them. **Matches.** The two new normal runs called
  positions 0 and 6 of `STEAMUSERSTATS_INTERFACE_VERSION012`, which the
  stage 3 run had not: the calls that made experiment 4 mismatch also
  vary between normal runs.
- An Arcade Full of Cats: the same. **Matches.** The extra positions 23
  and 28 of experiment 4 (at about 30 seconds) appeared in none of the
  eight runs.

Answer mode for `GetAppID` matched experiment 5 in both games, which
with Plant Therapy in experiment 4 makes three games. The maintainer
gave the OK on 2026-11-21 (ADR 0044): answering `GetAppID` at position 9
of `SteamUtils010` with the app ID Reborn started the game with is
confirmed for the shim.

### `SteamUtils010` position 14: not known

- **Recorded:** called about as often as frames are drawn; the first
  call of each game had an address in `r8`, later ones `r8` = 1; the
  result was `0xffffffff` every time in all games.
- No candidate: none of the functions on the `ISteamUtils` page that
  take no or simple arguments obviously gives the same 32-bit value
  every frame in every game.

## `SteamClient020`, `SteamClient021` and `SteamClient023`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamClient>, read
  2026-11-22. It opened without signing in. Unlike the other pages it
  names no version constant, so which `SteamClient` version it describes
  is not known; every entry here is for the version text recorded, and
  positions come only from `objects.md` and the raw logs.
- **Recording:** the 20 games of `coverage.md`; the examples below are
  from Cave Crawlers (020), Baldi's Basics (020) and Cartapli (023).
- In all calls `rcx` held the object. Handles appear in the low 32 bits
  of `rdx`, `r8` and `r9`; the upper 32 bits were often leftovers
  (`0xcf00000001`), so only the low 32 bits are compared below.

### Position 0: candidate `CreateSteamPipe`

- **Recorded:** the first call through every `SteamClient` object, in
  every game; `rdx` 0, `r9` a small number; the result was 1.
- **Fit:** the page documents a function without arguments that opens a
  communication pipe to the client and returns its handle.

### Position 2: candidate `ConnectToGlobalUser`

- **Recorded:** the second call; `rdx` 1 (the result of position 0),
  `r8` an address on the stack; the result was 1.
- **Fit:** the page documents a function that takes a pipe handle and
  returns the handle of the user signed in to the client.

### Per-interface positions and position 12: candidates `GetISteam…` and `GetISteamGenericInterface`

- **Recorded:** `rdx` 1 or 0, `r8` 1, `r9` an interface version text
  (`objects.md`); the result an object. Position 9 differs: `rdx` 1 and
  the text in `r8`. Position 12 took every kind of text; the positions
  of their own took one kind each (for example `STEAMHTTP_…` only at 24
  of 020 and 021, 23 of 023).
- **Fit:** the page documents one function per interface that takes a
  user handle, a pipe handle and a version text and returns that
  interface; one generic function with the same arguments for any
  interface; and one for `ISteamUtils` that takes only a pipe handle and
  a version text. The two-argument shape matches position 9, where only
  `SteamUtils…` texts were passed. Which documented function belongs to
  which position number is not taken from the page; it follows only
  from which texts a position was called with.

### At exit (Cave Crawlers, `SteamClient020`): positions 4, 1, 23

- **Recorded:** right before the game exited, in this order: position 4
  with `rdx` 1, `r8` 1 (result register leftover `0x13`); position 1
  with `rdx` 1 (result low byte 1); position 23 with `rdx` 0 (result 1).
- **Fit (candidates):** position 4 `ReleaseUser` (takes a pipe and a user
  handle, returns nothing); position 1 `BReleaseSteamPipe` (takes a pipe
  handle, returns true or false); position 23
  `BShutdownIfAllPipesClosed` (no arguments, returns true or false).

### Position 34 (020) and 30 (023): candidate `SetWarningMessageHook`

- **Recorded:** once at start; `rdx` an address in the range where
  Windows loads program modules (for example `0x7ffe4c783820`); result
  0.
- **Fit:** the page documents a function that takes a pointer to a
  function and returns nothing. Not part of experiment 7: the proxy
  does not check whether the address is code.
- **Later:** confirmed in experiment 40 (34 of 020, 32 of 021, 30 of
  023, under A1 and A2; "`ISteamClient` warning hook" below).

### Experiment 7 (planned 2026-11-22, before the runs)

Four agent runs (ADR 0044) with the step 4c proxy and `GetAppID`
answered by Reborn as usual: Plant Therapy (020), Outcore (020),
Chronigma (021) and Cartapli (023). Each game runs to its first screen
and is closed by a close request.

**Predictions from the page**, on the low 32 bits, for each game:

1. The first call through the `SteamClient` object is position 0; call
   its result `P`.
2. The next call is position 2 with `rdx` = `P`; call its result `U`.
3. Every call of position 9 has `rdx` = `P` and a `SteamUtils…` text in
   `r8`.
4. Every call of position 12 and of the per-interface positions has
   `r8` = `P` and `rdx` = `U` or 0.
5. For the `SteamClient020` games, if the game calls positions 4, 1 and
   23 when it closes: position 4 has `rdx` = `P` and `r8` = `U`,
   position 1 has `rdx` = `P`, and position 23 comes after position 1.
   A game that does not call them at close counts neither way for this
   point.

A single call that breaks 1 to 4, or a call at close that breaks 5, is a
mismatch for that position.

**Result of experiment 7** (agent runs after the plan was committed at
02:02:33; checked with a small script over the raw logs):

- Plant Therapy (020), Outcore (020), Chronigma (021), Cartapli (023):
  points 1 to 4 **match** in all four, without a single mismatch. Point
  5 **matches** in both `SteamClient020` games: each called positions 4,
  1 and 23 at close, in that order, with the predicted handles.
- Outcore first waited in the official client's launch-option window;
  the agent chose the default option and clicked Play (ADR 0049).
- **Limit:** in all four games both handles were 1 (`P` = `U` = 1), so
  the runs cannot tell the pipe handle from the user handle; points 2 to
  5 would also have matched with the two swapped. Telling them apart
  needs a run in which the two differ, which has not been seen.

```text
observe-50924.log SteamClient020: P=1 U=1 | 1: match | 2: match | 3: 1 calls | 4: 31 calls | mismatches: 0
    5: close calls [4, 1, 23] -> match
observe-47724.log SteamClient020: P=1 U=1 | 1: match | 2: match | 3: 0 calls | 4: 26 calls | mismatches: 0
    5: close calls [4, 1, 23] -> match
observe-11304.log SteamClient021: P=1 U=1 | 1: match | 2: match | 3: 1 calls | 4: 31 calls | mismatches: 0
observe-34580.log SteamClient023: P=1 U=1 | 1: match | 2: match | 3: 1 calls | 4: 29 calls | mismatches: 0
```

Evidence (Plant Therapy; floating-point registers and the `rcx` note
left out):

```text
16 ms ThreadId(1) SteamClient020#0 call 1 rcx=0x7ffceac307f0 rdx=0x0 r8=0x252f5714bc0 r9=0xe
55 ms ThreadId(1) SteamClient020#0 return 1 rax=0x1
55 ms ThreadId(1) SteamClient020#2 call 1 rcx=0x7ffceac307f0 rdx=0x1 r8=0x7ffdb1f1efc0 r9=0x1c
56 ms ThreadId(1) SteamClient020#2 return 1 rax=0x1
90305 ms ThreadId(1) SteamClient020#4 call 1 rcx=0x7ffceac307f0 rdx=0x1 r8=0x1 r9=0x255618547b0
90327 ms ThreadId(1) SteamClient020#4 return 1 rax=0x19
90327 ms ThreadId(1) SteamClient020#1 call 1 rcx=0x7ffceac307f0 rdx=0x1 r8=0x252f5711bc0 r9=0x1c
90327 ms ThreadId(1) SteamClient020#1 return 1 rax=0xffffff01
90327 ms ThreadId(1) SteamClient020#23 call 1 rcx=0x7ffceac307f0 rdx=0x0 r8=0x252f5711bc0 r9=0x1c
90327 ms ThreadId(1) SteamClient020#23 return 1 rax=0x1
```

Status: positions 0 (`CreateSteamPipe`), 2 (`ConnectToGlobalUser`), 9
(`GetISteamUtils`), 12 (`GetISteamGenericInterface`) and the
per-interface `GetISteam…` positions for `SteamClient020`, `021` and
`023`, and positions 4, 1, 23 (`ReleaseUser`, `BReleaseSteamPipe`,
`BShutdownIfAllPipesClosed`) for `SteamClient020`, matched experiment 7;
the maintainer gave the OK on 2026-11-22 (ADR 0044), so they are
confirmed for these versions. Which handle is the pipe
and which the user stays open (limit above).

## `STEAMAPPS_INTERFACE_VERSION008`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamApps>, read
  2026-11-22; its constants name `STEAMAPPS_INTERFACE_VERSION008`, the
  version the recorded games asked for.
- **Recording:** the games of `coverage.md` that called it: positions 7
  (Cave Crawlers, Please, Touch The Artwork 2, Outcore, Plant Therapy), 6
  (Plant Therapy), 4 (Linsips, Fallout Shelter) and 0 (An Arcade Full of
  Cats, Gravitas, Dark Deception, A Park Full of Cats).
- These are ownership calls. Under ADR 0046 their answers always come
  from Valve's servers through `rebornd`, never from the proxy or the
  shim on their own; a meaning here only says what is asked.

### Position 7: candidates `BIsDlcInstalled`, `BIsSubscribedApp`

- **Recorded:** `rdx` an app ID that is not the game's own: 2444550 in
  Cave Crawlers, 2544540 in Plant Therapy. Their store pages, read
  2026-11-22, say they are DLC of exactly these games ("Cave Crawlers:
  Expedition Pass", "Plant Therapy: Queens"). The result was 0. The test
  account owns no DLC (`reborn-cli library --all`, 2026-11-22).
- **Fit:** the page documents functions that take one app ID and return
  true or false: whether a DLC is owned and installed, whether the user
  is subscribed to an app, and whether an app is installed. For a DLC
  that is neither owned nor installed all three give false; telling the
  first two apart needs a DLC that is owned but not installed, which the
  test account does not have. `BIsAppInstalled` fits less well, since
  the game asks about its own DLC.

### Position 6: candidates `BIsSubscribedApp`, `BIsAppInstalled`

- **Recorded:** once in Plant Therapy, `rdx` 2505120, the game's own app
  ID; result 1.
- **Fit:** the same three functions; for the game itself, owned and
  installed, "subscribed" and "installed" both give true, while "DLC
  owned and installed" makes little sense for a base game.

### Position 0: candidate `BIsSubscribed`

- **Recorded:** once at start; `rdx` 1, `r8` a value that is not an
  address (`0x7ffffffffffffffc`); result 1.
- **Fit:** the page documents several functions without arguments that
  return true or false. For a game the account owns permanently, only
  "subscribed to the current app" is expected to be true; "from a free
  weekend", "from family sharing", "cyber cafe", "low violence" and "VAC
  banned" are expected to be false for the test account.
- **Shadow mode** (ADR 0046 as amended by ADR 0055, stage 1; added
  2026-11-22, not run yet): the proxy's `SHADOWS` lists position 0 as
  `Shadow::Subscribed`. After the official client's call returns, a
  worker thread in the proxy asks `rebornd` (`AppOwnership` for the app
  given to `reborn-observe arm --app`, on the read-only shadow session
  `arm` registered) and compares the answer with the lowest byte of
  `rax`. The log line says only `shadow match` or `shadow mismatch`
  (account data), or `shadow: no Reborn answer (<reason>)`; the call's
  own return line then says `rax hidden (account data)` instead of the
  value, so the two lines together do not give Reborn's answer. The game
  always gets the official client's result; position 0 is never in
  `ANSWERS`. Position 7 is not shadowed: it is narrowed to two meanings,
  not confirmed as one, and the shadow session knows no DLC yet.

### Position 4: candidates `GetCurrentGameLanguage`, `GetAvailableGameLanguages`

- **Recorded:** once at start in Linsips and Fallout Shelter; result an
  address inside `steamclient64.dll`'s range.
- **Fit:** the page documents two functions without arguments that
  return text: the language the user set, and the comma-separated list
  of the game's languages. Telling them apart needs the text at the
  result (ADR 0043); not planned yet.

### Experiment 8 (planned 2026-11-22, before the runs)

Agent runs (ADR 0044) of Cave Crawlers and Plant Therapy (position 7),
and of An Arcade Full of Cats, Dark Deception and A Park Full of Cats
(position 0), each to the first screen.

**Predictions:**

1. Every call of position 7 has in `rdx` an app ID whose store page says
   it is DLC of that game, and the result is 0 (the account owns no DLC).
2. Every call of position 0 returns 1 in its lowest byte.

A call that breaks 1 or 2 is a mismatch.

**Result of experiment 8** (agent runs after the plan was committed at
02:34:20):

- (1) **Matches.** Cave Crawlers asked about 2444550 again (result 0).
  Plant Therapy went through eight app IDs again and again (2544540,
  2664530, 2783580, 2997420, 3078370, 3308530, 3406390, 3761200; every
  logged call returned 0), and A Park Full of Cats asked twice about
  2673390 (result 0). The store page of each of these nine IDs, read one
  at a time on 2026-11-22, says it is DLC of exactly the game that asked
  (for example "Plant Therapy: Cat Art Pack", "A Park Full of Cats:
  Haunted Ride").
- (2) **Matches.** Position 0 returned 1 in An Arcade Full of Cats, Dark
  Deception and A Park Full of Cats.

What the experiment shows is limited by the account: it cannot tell
"DLC owned and installed" from "subscribed to the app" at position 7,
and it rules the other no-argument functions out at position 0 only by
their expected value for this account. Both stay candidates in that
sense; position 7 is narrowed to two functions and position 0 to one; the
maintainer gave the OK on 2026-11-22 (ADR 0044): position 0 is confirmed
as `BIsSubscribed`, position 7 as one of `BIsDlcInstalled` and
`BIsSubscribedApp` (the same answer for every DLC the account does not
own).

Evidence (excerpt; floating-point registers and the `rcx` note left
out; Cave Crawlers, Plant Therapy, Dark Deception):

```text
1168 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#7 call 1 rcx=0x29e9db90520 rdx=0x254d06 r8=0x29d5718d8c0 r9=0xd
1168 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#7 return 1 rax=0x0
98 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#7 call 2 rcx=0x1a1e0620a60 rdx=0x28a852 r8=0x19f169acf00 r9=0x3c
98 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#7 return 2 rax=0x0
77 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#0 call 1 rcx=0x1c27dc40a40 rdx=0x1 r8=0x7ffffffffffffffc r9=0x13
77 ms ThreadId(1) STEAMAPPS_INTERFACE_VERSION008#0 return 1 rax=0x1
```

## `SteamUtils010` positions 5 and 6: candidates `GetImageSize`, `GetImageRGBA`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamUtils>, read
  again 2026-11-22 (it names `SteamUtils009`; candidate only for 010, as
  for `GetAppID`).
- **Recorded:** Please, Touch The Artwork 2, stage 3 run: four pairs, each
  first position 5 then position 6 with the same small number in `rdx`
  (3, 3, 11, 10). Position 5 got two stack addresses 8 bytes apart in
  `r8` and `r9`; position 6 got a heap address in `r8` and `0x21100` =
  135424 in `r9`; both returned 1.
- **Fit:** the page documents a function that takes an image handle and
  two places for width and height and reports success, and one that
  takes the same handle, a buffer and the buffer's size and fills it
  with the image as RGBA; the page says to size the buffer as width ×
  height × 4. 135424 = 184 × 184 × 4.

### Experiment 9 (planned 2026-11-22, before the runs)

Two agent runs of Please, Touch The Artwork 2 to its first screen.

**Predictions:**

1. Every call of position 6 follows a call of position 5 with the same
   `rdx` (low 32 bits), with no other position 5 or 6 call in between.
2. The size in `r9` of every position 6 call is a multiple of 4, and a
   quarter of it is a square number (a square image, as an avatar or an
   icon is; a non-square image would not break the meaning, only this
   prediction, and is noted).
3. Both return 1 in their lowest byte.

**Result of experiment 9** (two agent runs after the plan was committed
at 02:57:11):

- (1) **Matches.** In both runs four pairs, each position 5 then position
  6 with the same handle (3, 10, 3, 11), nothing in between.
- (2) **Matches.** Every position 6 call had `r9` = 135424 = 4 × 184².
- (3) **Matches.** All 16 calls returned 1.

Positions 5 and 6 of `SteamUtils010` matched `GetImageSize` and
`GetImageRGBA`; the maintainer gave the OK on 2026-11-22 (ADR 0044), so
they are confirmed for `SteamUtils010`. Only one game
called them; whether the handles name avatars or other images is not
known (the handles come from other interfaces, not covered here).

Evidence (excerpt; floating-point registers and the `rcx` note left
out):

```text
2055 ms ThreadId(1) SteamUtils010#5 call 1 rcx=0x26739b502e0 rdx=0x3 r8=0xf1ee58df40 r9=0xf1ee58df38
2055 ms ThreadId(1) SteamUtils010#5 return 1 rax=0x1
2055 ms ThreadId(1) SteamUtils010#6 call 1 rcx=0x26739b502e0 rdx=0x3 r8=0x26738c10020 r9=0x21100
2056 ms ThreadId(1) SteamUtils010#6 return 1 rax=0x1
```

## `SteamUtils009` and `SteamUtils010` position 14: candidate `GetCurrentBatteryPower`

- **Page:** <https://partner.steamgames.com/doc/api/ISteamUtils>, read
  2026-11-22 (names `SteamUtils009`; candidate only for 010).
- **Recorded:** 14 of the 20 games call position 14 of `SteamUtils010`,
  four call it on `SteamUtils009`, about as often as frames are drawn.
  The first call had an address in `r8`, later ones 1; the result was
  `0xffffffff` every time, in every game, on the maintainer's desktop
  computer.
- **Fit:** of the functions without arguments on the page, one returns a
  single byte: the battery level in percent, or 255 when the computer is
  on AC power. The others return times and counts that change, an app
  ID, small enum values, or true/false; none would give a lowest byte of
  255 in every call of every game.

### Experiment 10 (planned 2026-11-22, before the runs)

Agent runs of Linsips, Chronigma and Cartapli (`SteamUtils010`) and of
Outcore (`SteamUtils009`) to the first screen, on the same desktop
computer, which runs on AC power.

**Prediction:** every logged call of position 14 returns 255 in its
lowest byte. Checked by `tools/shim/experiments/010_battery_power.py`.

**Limit, known in advance:** a desktop on AC power cannot show the
battery case (0 to 100); only a laptop on battery could.

**Result of experiment 10** (agent runs after the plan was committed at
04:03:12): Linsips, Chronigma and Cartapli **match**: every logged call of
position 14 returned 255 in its lowest byte. Outcore was not run (its
launch-option window was answered too late, the run timed out), so
`SteamUtils009` position 14 stays a candidate. Under ADR 0051 position 14
of `SteamUtils010` is confirmed as `GetCurrentBatteryPower`, with the
known limit that only the AC-power case was observed. The review pass
noted that this prediction repeats the observation that led to the
candidate (it could only have failed if the behaviour changed); the
meaning rests mainly on the elimination of the other functions on the
page. A run on a laptop on battery would make it a real test.

```text
observe-46356.log: 108 logged calls, 0 not 255 -> match
observe-18812.log: 64 logged calls, 0 not 255 -> match
observe-34072.log: 66 logged calls, 0 not 255 -> match
experiment 10: match
```

```text
78 ms ThreadId(1) SteamUtils010#14 call 1 rcx=0x19f0f8f02e0 rdx=0x0 r8=0x19f0bee1500 r9=0x1a
79 ms ThreadId(1) SteamUtils010#14 return 1 rax=0xffffffff
```

## `STEAMUSERSTATS_INTERFACE_VERSION011/012` position 0: candidates `RequestCurrentStats`, `StoreStats`

- **Recorded:** once early in eleven games (65 to 2339 ms after start),
  with leftovers in `rdx`, `r8`, `r9` that differ between games; the
  result was 1 every time.
- **Fit:** the `ISteamUserStats` page (read 2026-11-21, names version
  011) documents two functions without arguments that report success as
  true or false: one asks for the current user's stats and achievements,
  one sends changed stats to the server. A call at start, before any
  stat is set, fits the first better, but nothing recorded so far tells
  them apart; telling them apart probably needs the callbacks of ADR 0050.
  No experiment planned yet.

## `SteamClient021` and `SteamClient023`: the calls at close

- **Recorded** (the reference runs of `coverage.md`): every `SteamClient021`
  game called positions 4, 1 and 23 when it closed, every
  `SteamClient023` game positions 4, 1 and 22, in that order, with the
  same handles as the `SteamClient020` games (experiment 7). Position 32
  (021) and 30 (023) took a function address at start, like 34 in 020.
- **Fit:** the same functions as for `SteamClient020`: `ReleaseUser`,
  `BReleaseSteamPipe`, `BShutdownIfAllPipesClosed`
  (<https://partner.steamgames.com/doc/api/ISteamClient>); 32 and 30 are
  candidates for `SetWarningMessageHook`, not tested (later confirmed in
  experiment 40, under A1 and A2).

### Experiment 11 (planned 2026-11-22, before the runs)

Agent runs of Chronigma and Fallout Shelter (021) and Linsips and
Cartapli (023), each closed by a close request.

**Prediction:** at close, position 4 with `rdx` = `P` and `r8` = `U`, then
position 1 with `rdx` = `P` returning true, then position 23 (021) or 22
(023) returning true (`P`, `U` as in experiment 7). Checked by
`tools/shim/experiments/011_close_calls.py`.

**Result of experiment 11** (agent runs after the plan was committed at
04:33:39): **match** in all four games; checked by the script.

```text
observe-35536.log SteamClient021: P=1 U=1 close calls [4, 1, 23] -> match
observe-45648.log SteamClient021: P=1 U=1 close calls [4, 1, 23] -> match
observe-21344.log SteamClient023: P=1 U=1 close calls [4, 1, 22] -> match
observe-11536.log SteamClient023: P=1 U=1 close calls [4, 1, 22] -> match
experiment 11: match
```

The logs: `observe-35536.log` Chronigma, `observe-45648.log` Fallout
Shelter (both 021), `observe-21344.log` Linsips, `observe-11536.log`
Cartapli (both 023); Windows 11, 2026-11-22, step 4c proxy with
`GetAppID` answered by Reborn; recorded by the agent (ADR 0044).

Evidence (Linsips, the close calls; floating-point registers and the
`rcx` note left out):

```text
88945 ms ThreadId(1) SteamClient023#4 call 1 rcx=0x7ffceac30808 rdx=0x1 r8=0x1 r9=0x1
88945 ms ThreadId(1) SteamClient023#4 return 1 rax=0x5
88945 ms ThreadId(1) SteamClient023#1 call 1 rcx=0x7ffceac30808 rdx=0x1 r8=0x27ee0a23c00 r9=0x1c
88945 ms ThreadId(1) SteamClient023#1 return 1 rax=0xffffff01
88945 ms ThreadId(1) SteamClient023#22 call 1 rcx=0x7ffceac30808 rdx=0x0 r8=0x27ee0a23c00 r9=0x1c
88945 ms ThreadId(1) SteamClient023#22 return 1 rax=0x1
```

Under ADR 0051, positions 4, 1 and 23 of `SteamClient021` and 4, 1 and
22 of `SteamClient023` are confirmed as `ReleaseUser`,
`BReleaseSteamPipe` and `BShutdownIfAllPipesClosed`.

## More candidates from the gap list (loop iteration 3)

Pages: `ISteamUserStats` (read 2026-11-21, `RequestUserStats` checked
again 2026-11-22), `ISteamUser` (2026-11-21),
<https://partner.steamgames.com/doc/api/ISteamFriends> (2026-11-22),
`ISteamInput` (2026-11-22). Correction made before the runs: the first
version of this list named pages that had not been re-read for these
entries; `RequestUserStats` and the `ISteamFriends` entry were then
checked on their pages, the other entries rest on the pages as read on
the dates given. Each entry
is a candidate unless an experiment below confirms it.

- **`STEAMUSERSTATS_INTERFACE_VERSION012` positions 0 and 10:** position 0
  once early, position 10 once when the game closed (An Arcade Full of
  Cats, One's Own Exile, A Park Full of Cats), both returning 1 with
  leftovers in the registers. The page documents two functions without
  arguments that return true or false: asking for the current stats, and
  sending changed stats to the server. Candidates: 0 `RequestCurrentStats`,
  10 `StoreStats`.
- **`STEAMUSERSTATS_INTERFACE_VERSION013` position 15:** once early in
  three games; `rdx` held the test account's own Steam ID (the value is
  left out here, ADR 0050), the result looked like a random 64-bit
  number. The page documents a function that takes a Steam ID and returns
  a call handle for an asynchronous request of that user's stats.
  Candidate: `RequestUserStats`. Not tested: confirming the handle needs
  `Steam_GetAPICallResult` and the callbacks.
- **`SteamInput006` position 0:** once at start, before any other
  `SteamInput006` call, `rdx` 0 or 1, result 1. The page names an
  initialization function that takes one true/false argument ("call
  RunFrame yourself") and returns true or false. Candidate: `Init`.
- **`SteamInput006` position 6:** every frame in three games; `rdx` an
  address, result 0. The page documents a function that fills a buffer
  with the handles of connected controllers and returns how many; no
  controller was connected. Candidate: `GetConnectedControllers`.
- **`SteamInput001` position 2:** every frame in four games, `rdx` an
  address, the result register a leftover. Only a guess from the shape:
  a per-frame function like `RunFrame` of `SteamInput006` position 3.
  `SteamInput001` is an older version than the one the `ISteamInput` page
  describes, and the address in `rdx` is not explained by that; no page
  backs this entry yet.
- **`SteamUser023` position 1:** once early, no argument used, result 1.
  The `ISteamUser` page documents several functions without arguments
  that return true or false; whether the client is connected to Steam is
  the one a game would ask first. Candidate: `BLoggedOn` (also
  `BIsBehindNAT` and the phone and two-factor checks fit the shape).
- **`SteamFriends017` position 0:** once early, no argument used, result
  an address in the heap. The `ISteamFriends` page documents one function
  without arguments that returns text: the user's display name.
  Candidate: `GetPersonaName`. That text is account data, so it is not
  read (ADR 0043).

### Experiment 12 (planned 2026-11-22, before the runs)

Agent runs of An Arcade Full of Cats, One's Own Exile and A Park Full of
Cats (UserStats012) and of Baldi's Basics, Chronigma and HoloCure
(`SteamInput006`), each closed by a close request after about 30
seconds.

**Predictions** (`tools/shim/experiments/012_stats_and_input_init.py`):

- A: position 0 of `STEAMUSERSTATS_INTERFACE_VERSION012` is called once,
  within the first 3 seconds, returning true; position 10 once, at least
  20 seconds later (at close), returning true.
- B: position 0 of `SteamInput006` is the first `SteamInput006` call, is
  called once and returns true.

**Result of experiment 12** (agent runs after the plan was committed;
logs: `observe-33776` An Arcade Full of Cats, `observe-612` One's Own
Exile, `observe-50224` A Park Full of Cats, `observe-46700` Baldi's
Basics, `observe-43372` Chronigma, `observe-8424` HoloCure):

```text
observe-33776.log A: position 0 at [63] ms, position 10 at [88250] ms -> match
observe-33776.log B: first SteamInput006 call is position 3, 0 position-0 calls -> MISMATCH
observe-612.log A: position 0 at [63] ms, position 10 at [87666] ms -> match
observe-50224.log A: position 0 at [63] ms, position 10 at [87886] ms -> match
observe-50224.log B: first SteamInput006 call is position 3, 0 position-0 calls -> MISMATCH
observe-46700.log A: position 0 at [144] ms, position 10 at [] ms -> MISMATCH
observe-46700.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
observe-43372.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
observe-8424.log A: position 0 at [63] ms, position 10 at [] ms -> MISMATCH
observe-8424.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
experiment 12: MISMATCH
```

The games were closed about 86 to 89 seconds after the proxy started,
not after about 30 seconds as planned (the waits of `run.sh` add up);
no verdict depends on that.

The script as committed reports **MISMATCH**, so nothing is confirmed
(ADR 0051 needs a script-checked match). Why, without changing the
script afterwards:

- In the games each prediction named, both matched: A in An Arcade Full
  of Cats, One's Own Exile and A Park Full of Cats; B in Baldi's Basics,
  Chronigma and HoloCure.
- The script applied both predictions to every log. Outside the named
  games: Baldi's Basics and HoloCure called position 0 of
  `STEAMUSERSTATS_INTERFACE_VERSION012` but not position 10 at close (a
  game that changed no stat may well not store them), and An Arcade Full
  of Cats and A Park Full of Cats used `SteamInput006` without ever
  calling position 0 (`Init` is not needed by every game, or happens
  elsewhere).
- Lesson for the loop: the check script must encode which games each
  prediction is about. A new experiment with such a script is needed to
  confirm these positions; until then they stay candidates.

### Experiment 13 (planned 2026-11-22, before the runs)

Experiment 12 again, with the lesson from its result: each prediction is
checked only in the games it names, and a named game whose log lacks the
interface counts as a mismatch. Agent runs of An Arcade Full of Cats,
One's Own Exile and A Park Full of Cats (part A) and of Baldi's Basics
Classic Remastered, Chronigma and HoloCure (part B), each closed by a
close request after about 30 seconds or more.

**Predictions** (`tools/shim/experiments/013_stats_and_input_init_scoped.py`,
each log given as `A:<log>` or `B:<log>`):

- A: position 0 of `STEAMUSERSTATS_INTERFACE_VERSION012` is called once,
  within the first 3 seconds, returning true; position 10 once, at least
  20 seconds later (at close), returning true. Candidates: 0
  `RequestCurrentStats`, 10 `StoreStats`.
- B: position 0 of `SteamInput006` is the first `SteamInput006` call, is
  called once and returns true. Candidate: `Init`.

The experiment matches only with three logs per part, all matching.

**Result of experiment 13** (agent runs after the plan was committed at
07:46:59; logs: `observe-42400` An Arcade Full of Cats, `observe-47612`
One's Own Exile, `observe-28456` A Park Full of Cats, `observe-50248`
Baldi's Basics, `observe-51752` Chronigma, `observe-2896` HoloCure):
**match**, checked by the script.

```text
observe-42400.log A: position 0 at [47] ms, position 10 at [87929] ms -> match
observe-47612.log A: position 0 at [46] ms, position 10 at [88220] ms -> match
observe-28456.log A: position 0 at [46] ms, position 10 at [87758] ms -> match
observe-50248.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
observe-51752.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
observe-2896.log B: first SteamInput006 call is position 0, 1 position-0 calls -> match
part A: 3 logs, match
part B: 3 logs, match
experiment 13: match
```

The games were closed about 88 seconds after the proxy started (the
waits of `run.sh` add up), as in experiment 12; no verdict depends on
that. Under ADR 0051, positions 0 and 10 of
`STEAMUSERSTATS_INTERFACE_VERSION012` are confirmed as
`RequestCurrentStats` and `StoreStats`, and position 0 of `SteamInput006`
as `Init`. Not in the shim yet: neither interface has an object there, and
an honest answer to `RequestCurrentStats` needs the stats from Valve's
servers and the callbacks (ADR 0050).

**In the shim since 2026-12-01** (`crates/shim/src/objects.rs`,
`input_init`): `SteamInput006` position 0 answers true, the result part B
recorded, with no condition (the shim sets nothing up for controller
input, Reborn's choice). Shadow entry in the proxy (`Shadow::InputInit`,
compared with the lowest byte); not run yet.

**Correction (loop iteration 10a, after a review pass):** the plan listed
two functions without arguments, but the `ISteamUserStats` page also
documents `ResetAllStats` (one `bool`, returns `bool`, "automatically
calls StoreStats"). Experiment 13 did not rule it out for position 10:
it was called once at close and returned true, which `ResetAllStats`
would do too, and `rdx` was 1 in all three games, which also fits a
`bool` argument. Position 10 of `STEAMUSERSTATS_INTERFACE_VERSION012` is
therefore **narrowed to `StoreStats` or `ResetAllStats`**, not confirmed
(`status.json` changed accordingly). Position 0 (`RequestCurrentStats`)
is not affected.

## `STEAMINVENTORY_INTERFACE_V003`: result handles (loop iteration 6)

Page read 2026-11-22: <https://partner.steamgames.com/doc/api/ISteamInventory>.

- **Recorded** (reference runs of Cave Crawlers and Bongo Cat):
  - Position 6: `rdx` an address on the stack, result 1 (Cave Crawlers 7
    calls, Bongo Cat 1). In Cave Crawlers three calls in a row were
    followed by position 1 calls whose `rdx` held 2, 3 and 4.
  - Position 1: `rdx` a small number in its low 32 bits (0 to 7), `r8` 0 or
    an address, `r9` an address, result 1. Bongo Cat called it twice for
    the same number, first with `r8` 0, then with an address.
  - Position 3 (Bongo Cat): `rdx` the same kind of small number, the
    result's low 32 bits a number that read as a Unix time is the day of
    the reference run.
- **Fit:** the page documents `GetAllItems(SteamInventoryResult_t
  *pResultHandle)`, which returns true and "a new result handle" through
  the pointer; `GetResultItems(resultHandle, pOutItemsArray,
  punOutItemsArraySize)`, where a NULL array returns "the number of
  elements the array needs to hold"; and `GetResultTimestamp(resultHandle)`,
  which returns "Unix epoch time". `GetItemsByID` also writes a handle, but
  takes a count as its third argument, and `r9` held an address in Cave
  Crawlers. Candidates: 6 `GetAllItems`, 1 `GetResultItems`, 3
  `GetResultTimestamp`.

### Experiment 14 (planned 2026-11-22, before the runs)

The proxy now reads, after the call returns (ADR 0043), the first 16
bytes at `rdx` for position 6 and at `r9` for position 1. Agent runs of
Cave Crawlers and Bongo Cat, each closed by a close request.

**Predictions** (`tools/shim/experiments/014_inventory_handles.py`):

- A (both games): position 6 is called at least once; every logged call
  returns true, and the first four bytes at `rdx` after it are a handle
  below 0x10000 that a later position 1 call has in the low 32 bits of
  `rdx`.
- B (Bongo Cat): position 3 is called at least once; each result's low
  32 bits are a Unix time within one day of the log's last write, and its
  `rdx` is a handle also given to position 1.

Position 1 is recorded, not predicted (the item count it writes is read
but not part of a prediction). Each log must be recorded by `run.sh` for
its game in `starts.log`, one log per game.

**Result of experiment 14** (agent runs after the plan was committed at
08:33:53; logs recorded by `run.sh` in `starts.log`: `observe-31272`
Cave Crawlers, `observe-47280` Bongo Cat): **match**, checked by the
script.

```text
observe-31272.log (Cave Crawlers) A: 1 position-6 calls, handles [7] -> match
observe-47280.log (Bongo Cat) A: 1 position-6 calls, handles [5] -> match
observe-47280.log (Bongo Cat) B: 7 position-3 calls, result minus log time [-87, -87, -87, -87, -87, -87, -27] s -> match
experiment 14: match
```

Cave Crawlers called position 6 once this time (seven times in its
reference run).

**Review finding (before merge):** the predictions do not tell
`GetAllItems` apart from other functions on the page that write "a new
result handle" through `SteamInventoryResult_t *pResultHandle` and return
true: `GrantPromoItems(pResultHandle)` has the same signature, and
`TriggerItemDrop` and `AddPromoItem` take an item definition as a second
argument (in the new Bongo Cat log `r8` held a small number). Likewise
`SerializeResult(resultHandle, pOutBuffer, punOutBufferSize)` has the
shape of `GetResultItems`. So, although the script reported a match:

- position 3 is confirmed as `GetResultTimestamp`: it is the only
  function on the page that takes a result handle and returns a `uint32`,
  and the result was a Unix time 27 to 87 seconds before the log's last
  write;
- position 6 stays a candidate: `GetAllItems`, `GrantPromoItems`,
  `TriggerItemDrop` or `AddPromoItem` (it writes a result handle);
- position 1 stays a candidate: `GetResultItems` or `SerializeResult`.

Telling them apart needs another experiment. Lesson for the loop: before
planning, list every function on the page with the recorded shape, not
only the best fit. Not in the shim yet: it has no inventory object, and
an honest answer needs the account's inventory from Valve's servers.

## `STEAMREMOTESTORAGE_INTERFACE_VERSION016` position 13 (loop iteration 7)

Page: <https://partner.steamgames.com/doc/api/ISteamRemoteStorage>
(re-read 2026-11-22).

- **Recorded** (reference runs): Bongo Cat and Linsips called it once
  early (about 0.7 and 1.5 seconds), the only
  `STEAMREMOTESTORAGE_INTERFACE_VERSION016` call of the run, with a file
  name as text in `rdx` (`presets.json`, `progress.dat`); the result was
  0 both times. In Bongo Cat `r8` held bytes of the file name, not an
  address.
- **Fit:** every function on the page that takes only a file name:
  `FileExists`, `FilePersisted`, `FileForget`, `FileDelete` (true or
  false), and `GetFileSize`, `GetFileTimestamp`, `GetSyncPlatforms`,
  `FileShare`, `FileWriteStreamOpen` (other results, 0 possible for a
  missing file). Position 13 of version 014 was narrowed to the first
  three, but nothing shows that 016 keeps 014's order, and here no call
  follows that would rule `FileDelete` out. All stay candidates.
- **No experiment yet**, and no shim answer: several candidates change
  what is stored or synced.

## UserStats: reading a value by name (loop iteration 7)

Page: <https://partner.steamgames.com/doc/api/ISteamUserStats> (re-read
2026-11-22).

- **`STEAMUSERSTATS_INTERFACE_VERSION012` position 6:** One's Own Exile
  called it 16 times early with a name as text in `rdx` (for example
  `Adornments`), the same `r8` address each time, result 1. Fallout
  Shelter called it 35 times, 27 of them with a name as text in `rdx` and
  `r9` the length of the name plus one (a leftover), all with result 0.
- **`STEAMUSERSTATS_INTERFACE_VERSION013` position 5:** Cartapli called it
  19 times within 5 ms at start, each with an achievement-like name as
  text in `rdx` (`CLEAR_TUTORIAL_ACHIEVEMENT` and so on), the same `r8`
  address each time, `r9` the length of the name plus one; 12 results
  were 1, 7 were 0. Bongo Cat called it once with `PET_1`, result 1.
- **Fit, for both:** the functions on the page that take a name and an
  output pointer and return true or false: `GetAchievement`, `GetStat`
  (two kinds), `GetGlobalStat` (two kinds),
  `GetAchievementAchievedPercent`. (Experiment 2 ruled the last one out
  for position 6 of version 011, not for these versions.)
  `GetAchievementAndUnlockTime` needs a pointer in `r9`, which held a
  length in Fallout Shelter and Cartapli. If `r8` were a leftover too,
  the name-only writes `SetAchievement`, `ClearAchievement` and
  `SetStat` (float, value in a floating-point register) would also fit;
  a constant `r8` across 19 different names fits an output slot better,
  but nothing recorded rules them out. All stay candidates; telling them
  apart needs the bytes written at `r8` (ADR 0043, 0053).

## `SteamUtils009` positions 9 and 14 (loop iteration 8)

Page re-read 2026-11-22: <https://partner.steamgames.com/doc/api/ISteamUtils>.

- **Recorded** (reference runs, `coverage.md`): position 9 in all five
  `SteamUtils009` games (Cave Crawlers, Outcore, UNBEATABLE [white
  label], Gravitas, Dark Deception), position 14 in four of them, both
  without arguments; the same positions as `GetAppID` and
  `GetCurrentBatteryPower` in `SteamUtils010` (experiments 3 and 10).
- **Every function on the page without arguments** (LOOP step 3):
  `BOverlayNeedsPresent`, `GetAppID`, `GetConnectedUniverse`,
  `GetCurrentBatteryPower`, `GetEnteredGamepadTextLength`,
  `GetIPCCallCount`, `GetIPCountry`, `GetSecondsSinceAppActive`,
  `GetSecondsSinceComputerActive`, `GetServerRealTime`,
  `GetSteamHardwareDefaultConfig`, `GetSteamUILanguage`,
  `InitFilterText`, `IsOverlayEnabled`, `IsRunningOnSteamHardware`,
  `IsRunningUnderProton`, `IsSteamChinaLauncher`,
  `IsSteamInBigPictureMode`, `IsSteamRunningInVR`,
  `IsSteamRunningOnSteamDeck`, `IsVRHeadsetStreamingEnabled`,
  `StartVRDashboard`.
  - Only `GetAppID` is described as returning the app ID; a result equal
    to the app ID in four different games rules the others out (the
    true/false ones return 0 or 1, the counters and times are not equal
    to four different app IDs, the texts are addresses).
  - Only `GetCurrentBatteryPower` documents the value 255 ("Returns 255
    when the user is on AC power"). The two hardware enums have no values
    on the page; that 255 stands for one of them on a desktop is not
    ruled out by the page, only by the same reading as experiment 10.

### Experiment 15 (planned 2026-11-22, before the runs)

Agent runs of Cave Crawlers, Gravitas, Dark Deception and UNBEATABLE
[white label] (Outcore needs its launch dialog and is left out), each
closed by a close request. `run.sh` arms with `--app`; answer mode covers
only `SteamUtils010`, so `SteamUtils009` calls reach the official client.

**Predictions** (`tools/shim/experiments/015_utils009.py`):

- A (all four): position 9 is called, and every result's low 32 bits are
  the game's app ID.
- B (Cave Crawlers, Dark Deception, UNBEATABLE): position 14 is called,
  and every result's lowest byte is 255.

**Result of experiment 15** (agent runs after the plan was committed at
11:14:42; logs recorded by `run.sh` in `starts.log`: `observe-48520`
Cave Crawlers, `observe-22464` Gravitas, `observe-9812` Dark Deception,
`observe-54100` UNBEATABLE [white label]): **match**, checked by the
script.

```text
observe-48520.log (Cave Crawlers) A: 2 calls, results [2143030] -> match
observe-48520.log (Cave Crawlers) B: 52 calls, lowest bytes [255] -> match
observe-22464.log (Gravitas) A: 5 calls, results [1067310] -> match
observe-9812.log (Dark Deception) A: 5 calls, results [332950] -> match
observe-9812.log (Dark Deception) B: 63 calls, lowest bytes [255] -> match
observe-54100.log (UNBEATABLE [white label]) A: 2 calls, results [1290490] -> match
observe-54100.log (UNBEATABLE [white label]) B: 61 calls, lowest bytes [255] -> match
experiment 15: match
```

Gravitas wrote no `[S_API]` debug line, so the first run's log was not
recorded in `starts.log`; `run.sh` now also records a log by the game's
process ID, and Gravitas was started a second time (the first log,
`observe-50860`, is not used). Under ADR 0051, positions 9 and 14 of
`SteamUtils009` are confirmed as `GetAppID` and `GetCurrentBatteryPower`
(for 14 with the caveat written above). Added to the shim (same answers
as for 010) and to shadow mode; a shadow run of Dark Deception
(`observe-53604`) matched in all 68 logged calls (5 at position 9, 63 at
position 14).

**Corrections from the review (before merge):** the plan said the two
hardware enums have no values on the page; it does list them
(`ESteamHardwareType` 0 to 3, `ESteamHardwareDefaultConfig` 0 to 7), so
255 rules out `IsRunningOnSteamHardware` and
`GetSteamHardwareDefaultConfig` too, and the caveat for position 14 does
not apply. The counters and times (`GetIPCCallCount`,
`GetSecondsSince…`, `GetServerRealTime`) are ruled out because their
lowest byte would not stay 255 over 52 to 63 calls in three games, the
text results because they are addresses, `StartVRDashboard` because a
void function in every frame of three games does not fit, and the
true/false ones because they return 0 or 1. The second Gravitas run used
the changed `run.sh`.

## Callback 0x44d: stats received (loop iteration 9)

Pages read 2026-11-22: <https://partner.steamgames.com/doc/api/ISteamUserStats>
(callback structs, no numeric IDs on the page) and
<https://partner.steamgames.com/doc/api/steam_api> (`k_EResultOK` = 1,
`k_EResultFail` = 2; the layout of a game ID is not described).

- **Recorded** (step 4d logs of 2026-11-22: Cave Crawlers, Gravitas, Dark
  Deception, all `STEAMUSERSTATS_INTERFACE_VERSION011`): one callback
  with number 0x44d per run, data size 24, 250 to 310 ms after the first
  call of `STEAMUSERSTATS_INTERFACE_VERSION011` position 0 (candidate
  `RequestCurrentStats` or `StoreStats`).
- **Every callback on the page, by size** (fields as listed there,
  `uint64` and `CSteamID` 8 bytes, `EResult` and `int` 4): 24 bytes fit
  `UserStatsReceived_t` (`m_nGameID`, `m_eResult`, `m_steamIDUser`) and
  `LeaderboardScoresDownloaded_t` (two handles and a count); 16 bytes fit
  `UserStatsStored_t`, `GlobalStatsReceived_t` and
  `GlobalAchievementPercentagesReady_t`; the others are larger or
  smaller. Callbacks of other pages could also have 24 bytes; the
  predictions below are about content, which rules those out unless they
  also start with the app ID followed by a result code and the same
  8-byte value in every game.
- **Candidates:** 0x44d `UserStatsReceived_t`; position 0 of
  `STEAMUSERSTATS_INTERFACE_VERSION011` `RequestCurrentStats` (the page:
  its result arrives as `UserStatsReceived_t`).

### Experiment 20 (planned 2026-11-22, before the runs)

The proxy logs the first 64 bytes of callbacks 0x44d and 0x44e (ADR
0050, 0054). 0x44d carries a Steam ID in bytes 16 to 24 if the candidate
is right; that value stays in the local log, the script only compares
it. 0x44e (16 bytes) is recorded, not predicted. Agent runs of Cave
Crawlers, Gravitas and Dark Deception, each closed after about 30
seconds.

**Predictions** (`tools/shim/experiments/020_stats_received_callback.py`):

- A: one 0x44d callback per game, size 24, bytes 0 to 4 the game's app
  ID, bytes 8 to 12 equal to 1 or 2.
- B: bytes 16 to 24 are the same in all three games.
- C: the callback comes after the first call of
  `STEAMUSERSTATS_INTERFACE_VERSION011` position 0, at most 5 seconds
  later.

**Result of experiment 20** (agent runs after the plan was committed at
12:05:59; logs recorded by `run.sh`: `observe-42504` Cave Crawlers,
`observe-31124` Gravitas, `observe-47852` Dark Deception): **mismatch**,
as scripted.

```text
observe-42504.log (Cave Crawlers) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-42504.log (Cave Crawlers) C: callback 265 ms after the first position-0 call -> match
observe-31124.log (Gravitas) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-31124.log (Gravitas) C: callback 268 ms after the first position-0 call -> match
observe-47852.log (Dark Deception) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-47852.log (Dark Deception) C: callback 285 ms after the first position-0 call -> match
B: bytes 16..24 the same in 3 logs -> MISMATCH
experiment 20: MISMATCH
```

A and C matched (the result code was 1 in all three). B did not: the
8 bytes at 16 to 24 differ between games. Looked at afterwards, without
printing any value: bytes 12 to 20 are the same in all three games and
only bytes 20 to 24 differ. That fits the user's Steam ID at 12 to 20
(the fields packed on 4 bytes) and 4 bytes of leftover at the end, not
the layout the plan assumed. Nothing is confirmed; 0x44d stays a
candidate for `UserStatsReceived_t`, position 0 of
`STEAMUSERSTATS_INTERFACE_VERSION011` a candidate for
`RequestCurrentStats`.

### Experiment 21 (planned 2026-11-22, before the runs)

Experiment 20 again, with the layout its result suggested, on fresh runs
of the same three games (they are the only `…VERSION011` games).

**Predictions** (`tools/shim/experiments/021_stats_received_layout.py`):
A and C as in experiment 20; B: bytes 12 to 20 are the same in all three
games and their upper four bytes are not zero.

**Result of experiment 21** (agent runs after the plan was committed at
12:15:06; logs recorded by `run.sh`: `observe-752` Cave Crawlers,
`observe-47412` Gravitas, `observe-52328` Dark Deception): **match**,
checked by the script.

```text
observe-752.log (Cave Crawlers) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-752.log (Cave Crawlers) C: callback 309 ms after the first position-0 call -> match
observe-47412.log (Gravitas) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-47412.log (Gravitas) C: callback 290 ms after the first position-0 call -> match
observe-52328.log (Dark Deception) A: 1 callbacks 0x44d, size [24], app ID matches, result 1 -> match
observe-52328.log (Dark Deception) C: callback 305 ms after the first position-0 call -> match
B: bytes 12..20 the same in 3 logs -> match
experiment 21: match
```

Under ADR 0051:

- callback number **0x44d (1101)** is confirmed as `UserStatsReceived_t`:
  24 bytes, the app ID in bytes 0 to 4 (bytes 4 to 8, the rest of the
  game ID, were not checked), the result (`EResult`) in 8 to 12, and in
  12 to 20 the same 8 bytes in every game, read as the user's Steam ID;
- position 0 of `STEAMUSERSTATS_INTERFACE_VERSION011` is confirmed as
  `RequestCurrentStats` (the page: its result arrives as
  `UserStatsReceived_t`; `StoreStats` answers with `UserStatsStored_t`).

Not in the shim yet: it does not deliver callbacks (experiment 19, loop
iteration 9b, plans that protocol), and the stats themselves have to come
from Valve's servers through `rebornd`.

**Review findings (before merge):**

- The size list in the plan assumed natural alignment (8 + 4 + 4 padding
  + 8 = 24). With the Steam ID at 12 to 20 the fields take 20 bytes; why
  the size is 24 (4 bytes at the end that differ between games) is not
  explained by the observation. The 16-byte candidates for 0x44e rest on
  the same assumption and are only a guess until 0x44e is tested.
- Prediction B only shows the same 8 bytes in three games. Before the
  shim writes this field, an experiment compares bytes 12 to 20 with the
  account's own Steam ID seen elsewhere in the same log (printing only
  match or mismatch).
- Scripts from now on also reject logs recorded before their plan
  commit (`LOOP.md`).

**Shadow mode** (ADR 0046 as amended by ADR 0055, stage 1:
`RequestCurrentStats` "compared by 0x44d's size and a hash of its
confirmed fields"; added 2026-11-22, **planned, not run yet**): when
`Steam_BGetCallback` returns 1 with a 0x44d header, the proxy reads the
payload size and only payload bytes 0..12, and hands them to its shadow
worker thread (the bounded queue of the `BIsSubscribed` shadow; never on
the game's thread). The worker sends `RequestStats` on the read-only
shadow session `reborn-observe arm --app` registered and waits up to
30 s for `rebornd`'s `StatsReceived`. **Match** means: size 24, bytes
0..4 equal to the app given to `arm` (the session's own app, the only
one `RequestStats` answers), and bytes 8..12 equal to the `EResult` of
`StatsReceived`. The fields are compared directly rather than by a
hash; only the verdict is logged, so the effect is the same. The log
line says only `shadow match`, `shadow mismatch` (not which field), or
`shadow: no Reborn answer (<reason>)`, never the values. The game always
gets the official callback unchanged.

Left out on purpose:

- bytes 12..20 (read as the user's Steam ID): not compared until the
  experiment from the review findings above has compared them with the
  account's own Steam ID (ADR 0055, stage 0). The comparison does not
  read bytes 12..20; the step-4b line still logs the 0x44d payload
  locally (ADR 0050, 0054), as before;
- bytes 4..8 (never checked) and 20..24 (unexplained);
- achievement names: 0x44d carries none; ADR 0055 shadows them
  separately, through `GetAchievementDisplayAttribute`.

A limit to keep in mind for the run: a 0x44d that answers a
`RequestUserStats` for another user (experiment 22) would be compared
with the account's own stats and may show a mismatch. The three
`…VERSION011` games, Cave Crawlers, Gravitas and Dark Deception, got
exactly one 0x44d per run in experiments 20 and 21.

### Experiment 30 (planned 2026-11-22, before the runs; loop iteration 14a)

The first live run of the stats shadow above, in Cave Crawlers
(2143030), Gravitas (1067310) and Dark Deception (332950), one fresh
`run.sh` run each, armed with `reborn-observe arm --app <id>`.

**Conditions for the runs.** `rebornd` is signed in to the test account
with the stored login while the official client runs and stays signed in
to the same account (the maintainer allowed such shadow runs on
2026-11-22, ADR 0055 stage 1). The agent stops at once, and the run does
not count, if Steam asks for Steam Guard or any other sign-in step, or
if either client is logged off or kicked (ADR 0055, "Two sign-ins at
once"; LOOP.md "Stop and ask the maintainer"). Each game stays running
for at least a minute after its start, so that the shadow worker (which
waits up to 30 s for `StatsReceived`) can write its line before the game
exits. `rebornd` is shut down after the runs.

**What the proxy writes** (`crates/shim-observe/src/proxy.rs`,
`observe_return` and `answer_asks`; `daemon.rs`,
`compare_stats_received`): the step-4b line
`<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> wrote rdx->[…] …`
for a header naming 0x44d, and later, from the shadow worker,
`<ms> ms ThreadId(<t>) Steam_BGetCallback return <n> callback 0x44d <note>`
with the same `<ms>`, `<t>` and `<n>`, where `<note>` is
`shadow match`, `shadow mismatch`, `shadow: no Reborn answer (<why>)`,
`shadow: no app ID given`, `shadow: skipped, <why>` or
`shadow: no worker thread`.

**Predictions** (`tools/shim/experiments/030_stats_shadow.py`), per
game:

- A: the log has at least one step-4b line for callback 0x44d;
- B: every such line is followed by exactly one stats shadow line with
  the same thread and call number, and no stats shadow line is without
  one;
- C: every stats shadow line says exactly `shadow match` (no mismatch,
  no "no Reborn answer", nothing skipped).

All three games must match. The script rejects a log given twice, logs
not recorded by `run.sh` for these games (`observelog.app_of`) and logs
whose start (`observelog.start_of`) is earlier than the plan commit
(`PLAN_COMMITTED`, set in a follow-up commit). It prints only counts,
the kind of each note and match or MISMATCH: no payload bytes, IDs,
registers or reason texts.

**What a full match confirms** (ADR 0055 stage 1, `RequestCurrentStats`
"compared by 0x44d's size and … its confirmed fields"): in three games
the stats-received callback Reborn would deliver agrees with the official
one in size (24), app ID (bytes 0..4) and `EResult` (bytes 8..12), with
`rebornd`'s `StatsReceived` from Valve's servers. **What stays open:**

- bytes 12..20 (read as the user's Steam ID) are not compared; the
  experiment ADR 0055 stage 0 asks for (compare them with the account's
  own Steam ID, match or mismatch only) still has to run before the shim
  writes that field; bytes 4..8 and 20..24 stay unexplained;
- achievement names are not covered (0x44d has none); they need the
  separate `GetAchievementDisplayAttribute` shadow;
- answer mode for stats is not allowed by this result: it needs the
  maintainer's OK and, per game, every account-data call matched in
  shadow mode (ADR 0055 stage 2).

A mismatch or "no Reborn answer" is recorded as such; nothing is
changed in the shim to make it match without a new plan.

**Result of experiment 30** (agent runs by the main session after the
plan time 18:57:28, proxy built from PR #36's head `3d2e878`; `rebornd`
signed in with the stored login while the official client ran; logs
recorded by `run.sh`: `observe-52568` Cave Crawlers, `observe-59640`
Gravitas, `observe-62168` Dark Deception): **match**, checked by the
script.

```text
observe-52568.log (Cave Crawlers) A: 1 step-4b lines for callback 0x44d -> match
observe-52568.log (Cave Crawlers) B: per 0x44d [1 shadow line(s): 1], 0 shadow lines without a 0x44d -> match
observe-52568.log (Cave Crawlers) C: shadow notes {'match': 1} -> match
observe-52568.log (Cave Crawlers): match
observe-59640.log (Gravitas) A: 1 step-4b lines for callback 0x44d -> match
observe-59640.log (Gravitas) B: per 0x44d [1 shadow line(s): 1], 0 shadow lines without a 0x44d -> match
observe-59640.log (Gravitas) C: shadow notes {'match': 1} -> match
observe-59640.log (Gravitas): match
observe-62168.log (Dark Deception) A: 1 step-4b lines for callback 0x44d -> match
observe-62168.log (Dark Deception) B: per 0x44d [1 shadow line(s): 1], 0 shadow lines without a 0x44d -> match
observe-62168.log (Dark Deception) C: shadow notes {'match': 1} -> match
observe-62168.log (Dark Deception): match
experiment 30: match
```

As fixed beforehand: in three games the stats-received callback Reborn
would deliver agrees with the official one in size, app ID and
`EResult` (ADR 0055 stage 1). No logoff, kick or Steam Guard prompt
(none in `rebornd`'s local log); `rebornd` was shut down afterwards. The
"What stays open" items above stay open.

**Not in this plan, noted afterwards (2026-11-23):** after signing in,
`rebornd` (`watch_friends`, `apps/rebornd/src/daemon.rs`) sent one
`set_persona_state` to online, because Reborn's own-status setting
(`%APPDATA%\Reborn\config\own-status`) held `online`. That is one
status change of the account that the plan did not list; the maintainer
accepted it on 2026-11-23. Experiment 33 lists it under its conditions.

## Callback delivery: `Steam_BGetCallback`, `Steam_FreeLastCallback`, `Steam_GetAPICallResult` (loop iteration 9b)

Pages read 2026-11-22, both opened without signing in:
<https://partner.steamgames.com/doc/sdk/api> (callbacks, call results,
manual dispatch) and <https://partner.steamgames.com/doc/api/ISteamUtils>
(`GetAPICallResult`, `SteamAPICallCompleted_t`).

- **What the pages say, in Reborn's words:** a callback is a struct with a
  unique identifier and a small amount of data. Besides the automatic
  dispatch, there is a manual one that works like a window message loop:
  the game fetches the next available callback in a loop and dispatches it
  itself; the details are only in `steam_api.h`, which is excluded (red
  line 6), so the pages say nothing about a header, a size, freeing a
  callback or the order of calls. Call results go to one listener; a game
  can also ask `ISteamUtils` whether a call has finished and get its
  result. `GetAPICallResult` takes a call handle, a buffer, the buffer's
  size, the callback identifier the game expects and a pointer to a
  failure flag, and returns true if the handle is valid and the call is
  finished. `SteamAPICallCompleted_t` holds a call handle
  (`SteamAPICall_t`), a callback identifier (`int`) and the size of the
  finished result (`uint32`). The page does not give the width of
  `SteamAPICall_t`. That it is 64 bits, and so that the struct has 16
  bytes, is derived from the recorded `rdx` values of
  `Steam_GetAPICallResult`, which use all 64 bits; it is not read on a
  page. No page gives a callback's numeric identifier.
- **The flat export is on no public page.** The pages describe the
  `ISteamUtils` method `GetAPICallResult`, not the entry point
  `Steam_GetAPICallResult`, and not `Steam_BGetCallback` or
  `Steam_FreeLastCallback`. Linking the export to the method rests on the
  name and the recorded shape only. That the export takes one extra
  leading argument (`rcx`, a handle) before the method's parameters in
  their documented order is an **unverified inference** (ADR 0042: names
  and the order on a page are not sources for positions or registers).
- **Every `ISteamUtils` function that takes a call handle** (LOOP step 3):
  - `GetAPICallResult` (handle, buffer, buffer size, expected number,
    failure flag; true or false): fits `rdx` a 64-bit handle, `r8` a heap
    address, `r9` a size-like 8 to 792, result 0 or 1.
  - `IsAPICallCompleted` (handle, failure flag; true or false): fits if
    `r8` were the flag pointer and `r9` a leftover. Not ruled out by the
    registers alone.
  - `GetAPICallFailureReason` (handle only; an enum result): fits if `r8`
    and `r9` were leftovers and the value were 0 or 1. Not ruled out by the
    registers alone.
  - Only F tells them apart: if bytes 12..16 of the 703 payload (the size
    of the finished result) equal `r9` in every call, `r9` is an argument
    carrying that size, which only `GetAPICallResult` takes. Until F is
    checked, the meaning of `Steam_GetAPICallResult` stays a candidate.
- **Recorded** (logs with the step 4d `payload:` notes, recorded by
  `run.sh`: `observe-31272` and `observe-48520` Cave Crawlers,
  `observe-47280` Bongo Cat, `observe-9812` and `observe-53604` Dark
  Deception, `observe-54100` UNBEATABLE [white label], `observe-22464`
  Gravitas; raw logs stay local):
  - 119 headers; in every one bytes 0..4 were 1, bytes 16..20 a size of 1
    to 784 that made a readable range with the address in bytes 8..16, and
    bytes 20..24 were 0. The same number (bytes 4..8) always came with the
    same size, in all seven logs: 15 numbers, for example 703 with 16, 1101
    with 24, 1040044 with 784, 1080000 with 628.
  - After every header, exactly one `Steam_FreeLastCallback` call came on
    the same thread before that thread's next logged `Steam_BGetCallback`
    line; there were exactly as many frees as headers (14, 14, 26, 23, 21,
    2 and 19, in the order the logs are listed above).
  - `Steam_GetAPICallResult` (only Bongo Cat, 6 calls) came only after a
    header with the number 703 and before its free, exactly once after each
    of the six; `rcx` low 32 bits 1, `rdx` a 64-bit value, `r8` an address,
    `r9` 8 to 792. Three of the six `rdx` values were, earlier in the log,
    the result of a call through `STEAMUSERSTATS_INTERFACE_VERSION013`
    (positions 15 and 37) or `STEAMINVENTORY_INTERFACE_V003` (position 26);
    the other three appear nowhere else in the log.
  - **New:** Dark Deception (`SteamClient019`) and Gravitas
    (`SteamClient018`) poll from a second thread and alternate
    `Steam_BGetCallback` calls with `rcx` 1 and `rcx` 2, each with its own
    `rdx`/`r8` addresses. The handle 2 is the one these games pass to
    `SteamClient` positions 4 and 1 at close and in `r8` to position 6 with
    a `SteamGameServer012` text: in both games position 4 was called with
    `rdx` 2, `r8` 1 and position 6 with `rdx` 1, `r8` 2. So, in the
    `SteamClient` shapes of 018 and 019 (not confirmed for those
    versions), the user on pipe 2 is also handle 1. Headers from polls
    with `rcx` 2 still had bytes 0..4 = 1, and their numbers (1080000, 1080001) were never seen
    from polls with `rcx` 1. The frees after them had `rcx` 2.
  - The result of `Steam_BGetCallback` had lowest byte 0 or 1 every time
    (upper bits sometimes leftovers, such as `0xffffff00`).
  - `r8` of `Steam_FreeLastCallback` held the payload size in Dark
    Deception and an address in Bongo Cat: a leftover, not an argument.

Evidence (Dark Deception, thread 2; hashes, `r8` bytes and floating-point
registers left out):

```text
168 ms ThreadId(2) Steam_BGetCallback call 2 rcx=0x1 rdx=0xca29a7fd10 r8=0xca29a7fd50 r9=0x16
168 ms ThreadId(2) Steam_BGetCallback return 2 wrote rdx->[01000000 50010000 10001dc6 b0020000 0c000000 00000000] r8->[…] payload: size 12 sha256 …
169 ms ThreadId(2) Steam_FreeLastCallback call 2 rcx=0x1 rdx=0x0 r8=0xc r9=0x7ffe4c8fc100
169 ms ThreadId(2) Steam_BGetCallback call 5 rcx=0x2 rdx=0xca29a7fd70 r8=0xca29a7fdb0 r9=0x12
169 ms ThreadId(2) Steam_BGetCallback return 5 wrote rdx->[01000000 c17a1000 0000fdc6 b0020000 04000000 00000000] r8->[…] payload: size 4 sha256 …
169 ms ThreadId(2) Steam_FreeLastCallback call 4 rcx=0x2 rdx=0x0 r8=0x4 r9=0x7ffe4c8fc104
```

### Readings and their alternatives

| Part | Reading | Alternatives | Ruled out by |
| --- | --- | --- | --- |
| `rcx` of all three entry points | the handle of the pipe the game polls | the user handle; a constant | A2 (a pipe-2 poll freed with `rcx` 2) rules out a constant; pipe vs. user only via the `SteamClient` positions (2 is the handle released at close), not by this experiment |
| header bytes 0..4 | the user handle `U` | a copy of `rcx`; the pipe handle; a constant 1; a count; the user on that pipe | A rules out a copy of `rcx` (pipe-2 polls with bytes 0..4 = 1). It rules out the pipe handle provided `rcx` is the pipe, which comes from the 018/019 `SteamClient` shapes and is not confirmed for those versions. A constant 1 and "the user on that pipe" are **not** ruled out: `U` was 1 in every game, and in Dark Deception and Gravitas the user on pipe 2 is also 1 (position 4 with `rdx` 2, `r8` 1; position 6 with `rdx` 1, `r8` 2) |
| bytes 4..8 | the callback identifier | a sequence counter; a tag shared by several structs | C (same number, same size in five games) and E (`GetAPICallResult` only after 703) rule out a counter; a tag shared by structs of one size is not ruled out |
| bytes 8..16 | the address of the callback's data | another readable address | B only shows it is readable together with the size |
| bytes 16..20 | the size of the data | a count of items; flags | C rules out per-call values; a fixed per-type count is not ruled out |
| bytes 20..24 | padding (always 0) | the upper half of a 64-bit size | not distinguishable while sizes stay small |
| result of `Steam_BGetCallback` | true when a callback was handed over | a count of waiting callbacks | D (lowest byte only 0 or 1, one free per header) |
| `Steam_FreeLastCallback` | releases the callback just fetched, on that pipe | called on a timer; frees several at once | D (exactly one per header, before the next poll, never without a header) |
| `Steam_GetAPICallResult` | `GetAPICallResult`: fetches the result a 703 callback announced (`rcx` pipe, `rdx` call handle, `r8` buffer, `r9` its size; expected number and failure flag would be on the stack, not logged; the parameter order is the unverified inference above) | polling independent of callbacks; `IsAPICallCompleted`; `GetAPICallFailureReason` | E rules out independent polling (only in a 703 window, exactly one per 703); the other two functions only F |
| number 703 | `SteamAPICallCompleted_t` (16 bytes: handle, number, size) | any other 16-byte callback | only F: bytes 0..8 equal `rdx` and bytes 12..16 `r9` of the following `GetAPICallResult`. Needs 703 in `PAYLOAD_LISTED` (ADR 0050); per the page the struct carries a call handle, a number and a size, no account identifier |

### Experiment 19 (planned 2026-11-22, before the runs)

**Predictions** (`tools/shim/experiments/019_callback_delivery.py`; registers
compared on their low 32 bits):

- A: every header's bytes 0..4 equal `U`, the first result of
  `SteamClient` position 2 in the same log; across all logs, at least one
  header comes from a logged poll whose `rcx` differs from its bytes 0..4.
- A2: the free and any `GetAPICallResult` that belong to a header have the
  same `rcx` as the logged poll that fetched it.
- B: every header has 24 bytes, a `payload: size N sha256` note with `N` =
  bytes 16..20, and bytes 20..24 = 0.
- C: one size per number, in every log and across all logs.
- D: per thread, exactly one free after each header before the next logged
  poll, no free without an open header, and the poll result's lowest byte
  only 0 or 1.
- E: every `GetAPICallResult` call lies in a 703 window on the same
  thread, and every 703 window holds exactly one; at least one log has a
  703 callback.
- F (only once 703's first payload bytes are logged): bytes 0..8 = `rdx`
  (all 64 bits, on purpose) and bytes 12..16 = the low 32 bits of `r9` of
  that window's `GetAPICallResult`. Without them, F is reported as not
  checked and does not count.

Each log must be a different file recorded by `run.sh` in `starts.log`,
with step 4d notes; at least three different games. Logs with more than 50
frees or `GetAPICallResult` calls cannot be checked for D and E (the proxy
logs only the first 50 calls of each entry point) and count as a mismatch.
A2 must be checked at least once across all logs, and a `wrote` line
without a readable header is a mismatch. **Freshness:** a log whose
`start` line in `starts.log` (the last `start` of the same app before its
`log` line) is earlier than the commit time of the final plan is rejected;
the script holds that time as `PLAN_COMMITTED`, 2026-11-22 12:41:02 (commit
`ea39f6e`; local time, as `run.sh`
writes `starts.log`). `Steam_BGetCallback` call lines are logged only for calls 1 to 50 (and
every 10000th), so A2 covers only headers from those polls, and "before
the next poll" in D means the next *logged* poll line.

**Games to run:** Dark Deception (332950) and Gravitas (1067310) for the
two pipes (A, A2); Bongo Cat (3419430) and Coin Maker Simulator Demo
(5191630) for 703 and `GetAPICallResult` (E, and F once 703 is listed);
Cave Crawlers (2143030) as the plain case. Each runs to its first screen
and is closed by a close request.

**What a full match confirms** (for the recorded `SteamClient` versions
and the five games' `steam_api` builds):

- header bytes 4..8 are the callback number, bytes 8..16 the address of its
  data, and bytes 16..20 the size of that data (B, C, E);
- the poll and free order of D: a result with lowest byte 1 hands over one
  callback, and the game frees it with exactly one `Steam_FreeLastCallback`
  on the same `rcx` and thread before it polls again (D, A2);
- E's window rule: `Steam_GetAPICallResult` is called only while a 703
  callback is held, once per 703.

**What stays a candidate even on a full match:**

- header bytes 0..4: the user handle `U`, a constant 1, or the user on
  that pipe (all 1 in every recording);
- bytes 20..24: padding or the upper half of the size;
- 703 = `SteamAPICallCompleted_t`, and `Steam_GetAPICallResult` =
  `GetAPICallResult` rather than `IsAPICallCompleted` or
  `GetAPICallFailureReason`: both need F;
- whether `rcx` of the three entry points is the pipe or the user handle.

**Already seen:** the seven existing logs above give "match" for A to E
(F not checked). The predictions were written from these logs, so they
are not the test; only fresh runs after this plan is committed are.

**What the logs contradict in earlier notes:** `entry-points.md` (step 4b)
says bytes 0..4 are the same as the lowest four bytes of `rcx` of the
call (that entry now points here); with pipe-2 polls they are not (`rcx` 2, bytes 0..4 = 1). ADR 0042
and stage 2 say `rcx` was 1 in every `Steam_BGetCallback` call and every
call came from one thread; that held for Cave Crawlers, not for Dark
Deception and Gravitas. Dark Deception also calls
`Steam_ReleaseThreadLocalMemory` (at least 50 times, on both threads;
the proxy logs only the first 50), which stage 2 did not see.

**Result of experiment 19** (agent runs after the plan time 12:41:02;
logs recorded by `run.sh`: `observe-51204` Dark Deception, `observe-12256`
Gravitas, `observe-51224` Bongo Cat, `observe-25680` Coin Maker
Simulator Demo, `observe-52912` Cave Crawlers): **match** for A to E, F
not checked, checked by the script.

```text
observe-51204.log (app 332950) A: 21 headers, bytes 0..4 [1], P=1 U=1, 10 from a call whose rcx differs -> match
observe-51204.log (app 332950) A2: 15 frees and GetAPICallResult calls with a logged poll -> match
observe-51204.log (app 332950) B: size note equals bytes 16..20, bytes 20..24 zero, 0 unreadable headers -> match
observe-51204.log (app 332950) C: 8 numbers, 0 with more than one size -> match
observe-51204.log (app 332950) D: 21 frees for 21 headers, result lowest bytes [0, 1] -> match
observe-51204.log (app 332950) E: 0 GetAPICallResult calls, 0 callbacks 703 -> match
observe-51204.log (app 332950) F: 0 of 0 703 callbacks with payload bytes -> not checked
observe-12256.log (app 1067310) A: 21 headers, bytes 0..4 [1], P=1 U=1, 10 from a call whose rcx differs -> match
observe-12256.log (app 1067310) A2: 15 frees and GetAPICallResult calls with a logged poll -> match
observe-12256.log (app 1067310) B: size note equals bytes 16..20, bytes 20..24 zero, 0 unreadable headers -> match
observe-12256.log (app 1067310) C: 6 numbers, 0 with more than one size -> match
observe-12256.log (app 1067310) D: 21 frees for 21 headers, result lowest bytes [0, 1] -> match
observe-12256.log (app 1067310) E: 0 GetAPICallResult calls, 0 callbacks 703 -> match
observe-12256.log (app 1067310) F: 0 of 0 703 callbacks with payload bytes -> not checked
observe-51224.log (app 3419430) A: 26 headers, bytes 0..4 [1], P=1 U=1, 0 from a call whose rcx differs -> match
observe-51224.log (app 3419430) A2: 9 frees and GetAPICallResult calls with a logged poll -> match
observe-51224.log (app 3419430) B: size note equals bytes 16..20, bytes 20..24 zero, 0 unreadable headers -> match
observe-51224.log (app 3419430) C: 10 numbers, 0 with more than one size -> match
observe-51224.log (app 3419430) D: 26 frees for 26 headers, result lowest bytes [0, 1] -> match
observe-51224.log (app 3419430) E: 6 GetAPICallResult calls, 6 callbacks 703 -> match
observe-51224.log (app 3419430) F: 0 of 6 703 callbacks with payload bytes -> not checked
observe-25680.log (app 5191630) A: 20 headers, bytes 0..4 [1], P=1 U=1, 0 from a call whose rcx differs -> match
observe-25680.log (app 5191630) A2: 17 frees and GetAPICallResult calls with a logged poll -> match
observe-25680.log (app 5191630) B: size note equals bytes 16..20, bytes 20..24 zero, 0 unreadable headers -> match
observe-25680.log (app 5191630) C: 5 numbers, 0 with more than one size -> match
observe-25680.log (app 5191630) D: 20 frees for 20 headers, result lowest bytes [0, 1] -> match
observe-25680.log (app 5191630) E: 12 GetAPICallResult calls, 12 callbacks 703 -> match
observe-25680.log (app 5191630) F: 0 of 12 703 callbacks with payload bytes -> not checked
observe-52912.log (app 2143030) A: 14 headers, bytes 0..4 [1], P=1 U=1, 0 from a call whose rcx differs -> match
observe-52912.log (app 2143030) A2: 1 frees and GetAPICallResult calls with a logged poll -> match
observe-52912.log (app 2143030) B: size note equals bytes 16..20, bytes 20..24 zero, 0 unreadable headers -> match
observe-52912.log (app 2143030) C: 9 numbers, 0 with more than one size -> match
observe-52912.log (app 2143030) D: 14 frees for 14 headers, result lowest bytes [0, 1] -> match
observe-52912.log (app 2143030) E: 0 GetAPICallResult calls, 0 callbacks 703 -> match
observe-52912.log (app 2143030) F: 0 of 0 703 callbacks with payload bytes -> not checked
C across all logs: 15 numbers -> match
    number 304 (0x130): size [16]
    number 336 (0x150): size [12]
    number 703 (0x2bf): size [16]
    number 1101 (0x44d): size [24]
    number 1102 (0x44e): size [16]
    number 1222 (0x4c6): size [260]
    number 1281 (0x501): size [272]
    number 4700 (0x125c): size [8]
    number 4701 (0x125d): size [4]
    number 4702 (0x125e): size [1]
    number 1040011 (0xfde8b): size [260]
    number 1040015 (0xfde8f): size [20]
    number 1040044 (0xfdeac): size [784]
    number 1080000 (0x107ac0): size [628]
    number 1080001 (0x107ac1): size [4]
F not checked (703 payload bytes not logged)
experiment 19: match
```

Under ADR 0051 (for the recorded `SteamClient` versions and the five
games' `steam_api` builds) the readings listed above under "What a full match
confirms" are confirmed: header bytes 4 to 8 the callback number, 8 to 16
the address of its data, 16 to 20 its size; one callback per poll that
returns 1, freed by exactly one `Steam_FreeLastCallback` on the same `rcx`
and thread before the next poll; `Steam_GetAPICallResult` only while a
703 callback is held, once per 703. The readings under "What stays a
candidate" stay candidates. Not in the shim at the time: the shim's
`Steam_BGetCallback` aborted until PR #24; delivering callbacks needs
their contents, which come from `rebornd`.

**In the shim since PR #24** (`crates/shim/src/callbacks.rs`): the delivery
machinery, a queue per `rcx` value with the header above (bytes 0..4
written as 1 and 20..24 as 0, as recorded), result 1 or 0, and one free
per header (a free with nothing held returns 0, as Linsips recorded).
Nothing fills the queue yet, so no game gets a callback from the shim.

**Correction (loop iteration 10a, after a review pass):** a Linsips run
(`observe-55108`, app 4301370) recorded after experiment 19 and outside
its five games breaks two of its rules. D: the game called
`Steam_FreeLastCallback` 11 times for 10 headers, once after a poll that
returned 0, so "no free without an open header" is not a rule for every
game. E: it freed its one 703 callback without calling
`Steam_GetAPICallResult`, and the next callback was a 0x44d, so "exactly
one `GetAPICallResult` per 703" is not a rule for every game either. The
confirmation above stays scoped to the five games' builds. For the shim
this means `Steam_FreeLastCallback` must be harmless when nothing is held.
Whether Linsips ignored the 703 or received the result as an ordinary
callback is open; one run does not tell.

## `SteamUser`, `SteamFriends`, `SteamController` and `SteamInput` (loop iteration 9a)

Pages read 2026-11-22, each opened without signing in:
<https://partner.steamgames.com/doc/api/ISteamUser> (its constants name
`SteamUser019`), <https://partner.steamgames.com/doc/api/ISteamFriends>
(its constants name `SteamFriends015`; games asked for `017` and `018`),
<https://partner.steamgames.com/doc/api/ISteamController> (its constants
name `SteamController007`) and
<https://partner.steamgames.com/doc/api/ISteamInput>. No page describes
`SteamUser020` to `023`, `SteamFriends017`/`018`, `SteamController008`,
`SteamInput001` or `SteamInput006`; as before, a page gives the meaning of
a function, never a position. Recordings: the reference runs of
`tools/shim/games.json`, read with `tools/shim/observelog.py`. Steam IDs in
registers were compared inside scripts only; no value of one is written
here. Planning only: no game was run for this section.

### `SteamUser020` to `023` position 2: candidate `GetSteamID`, no experiment

- **Recorded:** all 20 games, once to 50 logged times; in every call the
  result was the address `rdx` held, an address on the game's stack that
  changes between call sites.
- **Every function on the page, by shape** (LOOP step 3):
  - returns a class through the caller's address, the recorded shape:
    `GetSteamID` (`CSteamID`), the only one;
  - return a number, enum, true/false or handle in the result register,
    which would not equal a fresh stack address in every call:
    `BeginAuthSession`, `BIsBehindNAT`, `BIsPhoneIdentifying`,
    `BIsPhoneRequiringVerification`, `BIsPhoneVerified`,
    `BIsTwoFactorEnabled`, `BLoggedOn`, `BSetDurationControlOnlineState`,
    `DecompressVoice`, `GetAuthSessionTicket`, `GetAuthTicketForWebApi`,
    `GetAvailableVoice`, `GetDurationControl`, `GetEncryptedAppTicket`,
    `GetGameBadgeLevel`, `GetHSteamUser`, `GetPlayerSteamLevel`,
    `GetUserDataFolder`, `GetVoice`, `GetVoiceOptimalSampleRate`,
    `InitiateGameConnection`, `RequestEncryptedAppTicket`,
    `RequestStoreAuthURL`, `UserHasLicenseForApp`;
  - take a Steam ID first, which `rdx` would then hold as a value (as
    `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 shows), not a stack
    address: `AdvertiseGame`, `EndAuthSession`;
  - return nothing, so the result register is a leftover:
    `CancelAuthTicket`, `StartVoiceRecording`, `StopVoiceRecording`,
    `TerminateGameConnection`, `TrackAppUsageEvent`.
- **Why no experiment:** the functions without a result are ruled out only
  by the bytes the call writes to the address in `rdx`, which would be the
  test account's Steam ID. ADR 0043 and 0053 do not allow a read entry for
  a call whose candidate hands back an account identifier. A script that
  compares that value with later Steam ID arguments (for example
  `SteamFriends017` position 36 in Please, Touch The Artwork 2), printing
  only match or mismatch, needs its own ADR and the maintainer.
  Since 2026-12-01: ADR 0063 (decided by the agent under ADR 0060) and
  experiment 38 (end of this file).

### `SteamUser023` and `SteamUser021` position 1: candidates, no experiment

- **Recorded:** `SteamUser023` position 1 once or twice early in Bongo Cat,
  An Arcade Full of Cats, One's Own Exile, A Park Full of Cats and Fallout
  Shelter, result 1; `rdx` held 0x18 or 1. `SteamUser021` position 1 once in
  HoloCure, `rdx` an address in the heap, result 1.
- **Every function on the page that fits a result of 1:** the no-argument
  true/false checks `BLoggedOn`, `BIsBehindNAT`, `BIsPhoneIdentifying`,
  `BIsPhoneRequiringVerification`, `BIsPhoneVerified`,
  `BIsTwoFactorEnabled`; `GetHSteamUser` (the user handle; the result of
  `ConnectToGlobalUser` was 1 in the runs of experiment 7);
  `GetPlayerSteamLevel` and `GetGameBadgeLevel` (a level of 1);
  `BSetDurationControlOnlineState` (true when set); `StartVoiceRecording`
  and `StopVoiceRecording` (a leftover of 1). With 0x18 or 1 in `rdx`,
  functions that write through a pointer in `rdx` (`GetAvailableVoice`) or
  read a text from it (`GetAuthTicketForWebApi`, `RequestStoreAuthURL`)
  would fault, so they are out for `023`; for `021` (one call, `rdx` a heap
  address) they are not, and `GetAuthTicketForWebApi` returns a ticket
  handle, so no read is planned for that position.
- **Why no experiment:** `BLoggedOn` and `GetHSteamUser` both return 1 for
  a signed-in client; only a run with the client offline would tell them
  apart, which changes the sign-in state (stop and ask, `LOOP.md`).

### `SteamUser020` position 12: candidate `GetVoiceOptimalSampleRate`

- **Recorded:** Cave Crawlers (reference run and two agent runs) and Outcore
  called it once early; the result was the same number every time, from
  11025 to 48000 (the value is not written here: until the meaning is
  settled it could be the account's Steam level), `rdx` 0xf in Cave
  Crawlers and a stack address in Outcore.
- **Every function on the page, by shape** (the arguments in Cave Crawlers
  were 0xf, a heap address and 0x33a):
  - return a number without needing a valid pointer:
    `GetVoiceOptimalSampleRate` (uint32, the voice decoder's native rate;
    the page gives 11025 to 48000 as the decoder's range),
    `GetPlayerSteamLevel`, `GetGameBadgeLevel`, `GetHSteamUser`,
    `GetDurationControl` (a call handle), `UserHasLicenseForApp` (an enum;
    `rdx` would be a Steam ID), `GetVoice(bWantCompressed, …)` (an enum;
    its second argument, `r8`, is the destination buffer), the true/false
    functions;
  - need a valid pointer in `rdx`, which 0xf is not:
    `InitiateGameConnection`, `GetAuthSessionTicket`,
    `GetAuthTicketForWebApi`, `GetAvailableVoice`, `DecompressVoice`,
    `GetUserDataFolder`, `GetEncryptedAppTicket`, `RequestEncryptedAppTicket`,
    `RequestStoreAuthURL`, `BeginAuthSession`;
  - return nothing, so the result register is a leftover:
    `StartVoiceRecording`, `StopVoiceRecording`, `CancelAuthTicket`,
    `EndAuthSession`, `AdvertiseGame`, `TerminateGameConnection`,
    `TrackAppUsageEvent`;
  - `GetSteamID` returns through the address in `rdx` (0xf).
- **Ruled out by the prediction below:** the true/false functions (the
  value is not 0 or 1), `GetHSteamUser` (the result is compared with the
  user handle), `GetDurationControl` (a call handle; those seen in
  `Steam_GetAPICallResult` are 64-bit values, not the same small number in
  two games and three runs), `GetGameBadgeLevel` (the page bounds it: "the
  regular badge (max level 5) and the foil badge (max level 1)"),
  `GetSteamID` (0xf is not writable).
- **Residual judgement (for the review):** `GetPlayerSteamLevel` has no
  upper limit on the page; it is ruled out only because a Steam level of
  at least 11025 for the test account is not credible. `UserHasLicenseForApp`
  (0xf is not a Steam ID) and `GetVoice` (it would write voice data into
  the heap buffer in `r8`) return enums whose values were not checked on
  the page; they are ruled out only because an enum value of at least
  11025 is not credible. The void functions are ruled out only because a
  leftover that is the same value in the decoder's range in two games and
  three runs is not credible. So a match
  of experiment 18 records position 12 as **narrowed** to
  `GetVoiceOptimalSampleRate`, not as confirmed.

### `SteamFriends017` and `SteamFriends018`

- **Recorded** (reference runs):
  - `017` position 43, Cave Crawlers: 14 logged calls, `rdx` a key as text
    (`steam_display`, `status`, `steam_player_group`,
    `steam_player_group_size`), `r8` a value as text (for example
    `#Status`, `Main Menu`) in 12 of them, result 1. Position 44 came
    directly before the first call of each group (no argument used, result
    an address in the heap).
  - `017` position 3, Please, Touch The Artwork 2 (once) and Fallout
    Shelter (13 times): `rdx` 4, result a small number. Position 4 followed:
    `rdx` an address on the stack and the result that same address, `r8`
    0, 1, 2, … below the position 3 result, `r9` 4.
  - `017` position 36, Please, Touch The Artwork 2: `rdx` a Steam ID; the
    first call (right after `SteamUser023` position 2) returned a small
    number that was then given to `SteamUtils010` positions 5 and 6
    (`GetImageSize`, `GetImageRGBA`, confirmed; `r9` of the latter 0x21100,
    a 184 by 184 by 4 byte buffer); the next calls, with the Steam IDs from
    position 4, returned -1 or a positive handle. After each -1 came position 37
    with the same Steam ID and `r8` 0, result 0.
  - `017` position 0 (Paper Lily, An Arcade Full of Cats, Dark Deception,
    UNBEATABLE, A Park Full of Cats): no argument used, result an address
    in the heap.
  - `018`, Bongo Cat, once each right after `SteamUser023` position 2, `rdx`
    a Steam ID: position 36 (`r8` 0) result 0, position 6 result an address
    in the heap, position 9 result 0.
- **Candidates, from the page (all 74 functions listed there checked by
  shape):**
  - **Position 43: `SetRichPresence`.** The only function on the page that
    takes two texts. An empty value removes the key (page), which fits the
    calls whose `r8` was not logged as text. Every other function taking a
    text has it together with a Steam ID, an app ID or an enum
    (`ActivateGameOverlay…`, `InviteUserToGame`, `ReplyToFriendMessage`,
    `SendClanChatMessage`, `GetFriendRichPresence`).
  - **Position 3: `GetFriendCount`, position 4: `GetFriendByIndex`.** 4 is
    `k_EFriendFlagImmediate` on the page. `GetFriendByIndex(iFriend,
    iFriendFlags)` returns a `CSteamID` through the caller's address (`rdx`),
    with the index in `r8` and the flags in `r9`. Functions of the same
    shape: `GetCoplayFriendCount`/`GetCoplayFriend` and
    `GetClanCount`/`GetClanByIndex` take no flags, so `rdx` of position 3
    and `r9` of position 4 would both be leftovers, equal to each other in
    every call; `GetFriendsGroupMembersCount(friendsGroupID)` has no index
    function returning a `CSteamID`; `GetFriendFromSourceByIndex`,
    `GetClanOfficerByIndex` and `GetChatMemberByIndex` would have a Steam ID
    in `r8`, not 0, 1, 2. **Residual judgement (for the review):**
    `GetClanCount`/`GetClanByIndex` and `GetCoplayFriendCount`/`GetCoplayFriend`
    are excluded only because a leftover in `rdx` and `r9` would not be 4
    every time; the prediction checks that `r9` follows `rdx` of position 3,
    which a script can check, but that the 4 is an argument is a judgement.
  - **Position 36: `GetLargeFriendAvatar`.** Only the three avatar
    functions return an image handle for `GetImageSize`/`GetImageRGBA`;
    only the large one documents -1 ("not loaded yet"). **Residual
    judgement:** the page gives 32 by 32 (small), 64 by 64 (medium) and
    128 by 128 (large) pixels, but the recorded buffer (184 by 184 by 4
    bytes) already contradicts the page's size for the large one, so the
    sizes on the page are not a reliable test. The prediction's buffer size
    larger than 64 by 64 by 4 bytes is kept, but it rules out the small and
    medium functions only by judgement. A -1 result, seen in the reference
    run, is not required (avatars may now be cached) and the script does
    not report whether one occurred, so a match records position 36 as
    **narrowed** to `GetLargeFriendAvatar`, not as confirmed.
  - **Position 37 and `018` position 36** (Steam ID and 0 in, 0 out):
    `RequestUserInformation(steamID, false)` ("false means that we already
    have all the details") fits the call after a -1 avatar, but so do
    `HasFriend` (flags 0), `BHasEquippedProfileItem`, `IsUserInSource`,
    `IsClanChatAdmin`, `GetFriendGamePlayed` and `GetClanActivityCounts`
    with a null pointer, `SetInGameVoiceSpeaking` (no result), and every
    function that takes only a Steam ID and returns 0 when `r8` is a
    leftover. No experiment.
  - **`018` position 6** (Steam ID in, heap address out): the functions
    taking a Steam ID that return text: `GetFriendPersonaName`,
    `GetPlayerNickname`, `GetClanName`, `GetClanTag`,
    `GetFriendPersonaNameHistory`, `GetFriendRichPresenceKeyByIndex`
    (`r8` as an index); `GetFriendRichPresence` would need a key as text in
    `r8`. Several return account data; no read, no experiment.
  - **`018` position 9** (Steam ID in, 0 out): every function on the page
    that takes a Steam ID and returns a number, enum or true/false can
    return 0 (for example `GetFriendRelationship`, `GetFriendPersonaState`,
    `GetFriendSteamLevel`, `GetFriendCoplayTime`, the avatar functions,
    `IsClanPublic`). No candidate stands out; no experiment.
  - **Positions 0 and 44** (no argument, heap address out): the page has
    one function without arguments that returns text, `GetPersonaName`,
    and one without arguments and without a result, `ClearRichPresence`,
    whose leftover can be an address. Position 44 coming directly before
    each group of `SetRichPresence` calls fits `ClearRichPresence`; nothing
    recorded rules out either for either position. Telling them apart
    needs the result text, which for `GetPersonaName` is account data
    (ADR 0043). No experiment. ADR 0056 now allows comparing position 0's
    text with the persona name without reading it out; see "Shadow
    comparison for `SteamFriends017` position 0" at the end. **Position 0
    is now confirmed as `GetPersonaName` (experiment 33, under A1)**;
    position 44 stays narrowed.

### `SteamController007`/`008` position 2 and `SteamInput001` position 2 / `SteamInput006` position 3: `RunFrame`

- **Recorded:** in all 18 games with these objects, the `SteamInput` call
  came first and was followed directly, on the same thread, by the
  `SteamController` call, about once per frame, mostly directly before a
  run of `Steam_BGetCallback` calls. `rdx` was 0, except `SteamInput006` in
  Baldi's Basics and HoloCure (1 in calls the games make themselves after
  `Init`) and `SteamInput001`, where `rdx` held one address per game. In
  most games both calls returned one and the same register value
  (0x7ffcea7d4dc0 in most, 0 in Chronigma); in Baldi's Basics and HoloCure
  the two differed.
- **Every function on the pages with the shape** (no argument or a
  true/false argument, called every frame):
  - `ISteamController` (34 functions): `RunFrame` (no result; "performed
    automatically by SteamAPI_RunCallbacks"), `Init` and `Shutdown`
    ("always returns true"). The other 31 take a controller handle, a name
    or an output pointer; with 0 in `rdx` those that return a value would
    return a handle, a count, a struct through `rdx` (0, which would
    fault) or true/false, and the void ones (`ActivateActionSet`,
    `ActivateActionSetLayer`, `DeactivateActionSetLayer`,
    `DeactivateAllActionSetLayers`, `StopAnalogActionMomentum`,
    `SetLEDColor`, `TriggerHapticPulse`, `TriggerRepeatedHapticPulse`,
    `TriggerVibration`) act on one controller.
  - `ISteamInput` (48 functions): `RunFrame(bReservedValue)` (no result,
    also "performed automatically by SteamAPI_RunCallbacks"),
    `EnableDeviceCallbacks` (no argument, no result),
    `EnableActionEventCallbacks(pCallback)` (no result; 0 in `rdx` would be
    a null callback), and the true/false functions `BNewDataAvailable`,
    `BWaitForData`, `Init` (confirmed as position 0 of `006`), `Shutdown`;
    the void ones that act on one controller are as above
    (`ActivateActionSet`, `ActivateActionSetLayer`,
    `DeactivateActionSetLayer`, `DeactivateAllActionSetLayers`,
    `StopAnalogActionMomentum`, `SetLEDColor`, `Legacy_TriggerHapticPulse`,
    `Legacy_TriggerRepeatedHapticPulse`, `TriggerSimpleHapticEvent`,
    `TriggerVibration`, `TriggerVibrationExtended`,
    `SetDualSenseTriggerEffect`); the rest return a value and take a
    handle, a name or a pointer.
- **What rules them out** (experiment 16):
  - A: a true/false function sets the lowest result byte to 0 or 1 in every
    call, so one call with another lowest byte rules out all of them.
  - D: no other position of the two interfaces is called in the game. Both
    pages say `Init` "must be called when starting use of" the interface,
    and a per-controller function needs a handle from
    `GetConnectedControllers` or `GetControllerForGamepadIndex` (other
    positions); a game that calls neither cannot be acting on a controller
    or setting up action callbacks every frame. That, and B (the pair
    comes directly before the callback pump) and C (the same leftover from
    both), fit the pages' statement that `SteamAPI_RunCallbacks` runs
    `RunFrame` on both interfaces.
  - **Residual judgement (for the review):** the void functions
    (`EnableDeviceCallbacks`, `EnableActionEventCallbacks(NULL)` and the
    per-controller ones called with handle 0) return a leftover just like
    `RunFrame` would, so they are ruled out by D and the `Init` rule, not
    by a byte a script reads.
- **`SteamInput001`:** no page describes that version, and the address in
  `rdx` is not explained by `RunFrame(bool)` (its lowest byte, 0xd0 or 0xc0,
  is not 1). A match records `SteamInput001` position 2 only as
  **narrowed** to a `RunFrame`-like per-frame call, not as confirmed.

### Experiment 16 (planned 2026-11-22, before the runs)

Agent runs (`tools/shim/run.sh <app id>`, each closed by a close request
after about 30 seconds or more) of Cave Crawlers, Dark Deception and
UNBEATABLE [white label] (`SteamController007` + `SteamInput001`) and of
Bongo Cat, Linsips and Cartapli : Fold Quest (`SteamController008` +
`SteamInput006`). No input.

**Predictions** (`tools/shim/experiments/016_run_frame.py`), for each game,
C the `SteamController` call and I the `SteamInput` call:

- A: C and I are each logged at least 20 times, and each returns, in at
  least one call, a lowest byte other than 0 and 1.
- B: every logged I call is followed directly, on its thread, by a C call,
  and at least 10 of these pairs are followed directly by
  `Steam_BGetCallback`.
- C: within a game, all logged C and I calls return one and the same value.
- D: within a game, no other position of the game's `SteamController` and
  `SteamInput` versions is called.

All six games are needed, one log each, recorded by `run.sh` in
`starts.log` and started at or after the plan commit (the script has its
time). A match confirms `SteamController007`/`008` position 2 and
`SteamInput006` position 3 as `RunFrame` (with the residual judgement
above, for the review) and narrows `SteamInput001` position 2.

### Experiment 17 (planned 2026-11-22, before the runs)

Agent runs of Cave Crawlers, Please, Touch The Artwork 2 and Fallout
Shelter, each closed by a close request after about 30 seconds or more. No
input; the calls predicted came within the first 3 seconds in the reference
runs (the Cave Crawlers main menu sets its rich presence at about 2
seconds).

**Predictions** (`tools/shim/experiments/017_friends.py`):

- A (Cave Crawlers): `SteamFriends017` position 43 is called; every call
  has a text in `rdx` and returns true; at least one also has a text in
  `r8`.
- B (Please, Touch The Artwork 2; Fallout Shelter): position 3 is called,
  always with 4 in `rdx`; position 4 is called, every call after a
  position 3 call, returning its `rdx`, with `r9` equal to `rdx` of the
  latest position 3 call and `r8` from 0 to below that call's result.
- C (Please, Touch The Artwork 2): position 36 is called; every result is
  -1, 0 or positive, at least one is positive, and every positive result is
  later given to `SteamUtils010` position 5 and to position 6 with a buffer
  larger than 64 by 64 by 4 bytes.

Friend counts, indices, Steam IDs and avatar results are compared inside
the script; for parts B and C only match or mismatch is printed (no call
counts, no handle counts, no result kinds, which could reveal the friend
count). All three games are needed, one log each, started at or after the
plan commit. A match confirms position 43 as `SetRichPresence` and
positions 3 and 4 as `GetFriendCount` and `GetFriendByIndex` (with the
residual judgement above, for the review), and narrows position 36 to
`GetLargeFriendAvatar`.

**Implementing** `SetRichPresence`, `GetFriendCount` and `GetFriendByIndex`
in the shim waits for the maintainer, even after a match: they act on or
hand out account and friends data (ADR 0051 keeps actions on the account
and friends with the maintainer).

### Experiment 18 (planned 2026-11-22, before the runs)

An agent run of Cave Crawlers (it can be the run of experiments 16 and 17).

**Prediction** (`tools/shim/experiments/018_voice_sample_rate.py`):
`SteamUser020` position 12 is called; every call returns one and the same
value from 11025 to 48000 (upper 32 bits zero), different from the user
handle `SteamClient020` position 2 returned. The script prints only that
verdict, not the value (it could be the account's Steam level). The log
must be started at or after the plan commit. Because of the residual
judgement above, a match records position 12 only as **narrowed** to
`GetVoiceOptimalSampleRate`, not as confirmed.

**Before the runs:** while planning, the three scripts were tried on the
reference logs and on earlier agent runs (`observe-48520`, `observe-31272`,
`observe-42504`, `observe-9812`, `observe-54100`, `observe-47280`) to check
that they read the logs correctly; those logs are not evidence for these
experiments, which are evaluated only on runs made after this plan is
committed. Each script rejects a log whose `start` line in `starts.log`
(read with the new `observelog.started_at`) is earlier than the plan commit
time written into the script (`LOOP.md`). No proxy read (`READS`) or
callback payload entry is added.

**Corrections from the review (before any run):** prediction D added to
experiment 16; parts B and C of experiment 17 print only match or
mismatch; experiment 18 prints no value; the residual judgements and the
"narrowed" outcomes above were written down; the void functions and
`GetVoice` were added to the list for position 12, and `GetGameBadgeLevel`
is ruled out by the page's limits (5 and 1).

**Results of experiments 16 to 18** (agent runs by the main session after
the plan time 12:42:38; logs recorded by `run.sh` in `starts.log`:
`observe-52912` Cave Crawlers (used for 16, 17 and 18), `observe-51828`
Dark Deception, `observe-55256` UNBEATABLE [white label], `observe-51224`
Bongo Cat, `observe-55108` Linsips, `observe-50768` Cartapli : Fold Quest,
`observe-42892` Please, Touch The Artwork 2, `observe-29128` Fallout
Shelter): all three **match**, checked by the scripts.

```text
observe-52912.log (Cave Crawlers) A: 53 SteamController007#2 and 53 SteamInput001#2 calls, a result byte other than 0/1: True/True -> match
observe-52912.log (Cave Crawlers) B: 53 pairs, 0 unpaired, 49 followed by Steam_BGetCallback -> match
observe-52912.log (Cave Crawlers) C: 1 distinct result values -> match
observe-52912.log (Cave Crawlers) D: other positions called: none -> match
observe-51828.log (Dark Deception) A: 68 SteamController007#2 and 68 SteamInput001#2 calls, a result byte other than 0/1: True/True -> match
observe-51828.log (Dark Deception) B: 68 pairs, 0 unpaired, 35 followed by Steam_BGetCallback -> match
observe-51828.log (Dark Deception) C: 1 distinct result values -> match
observe-51828.log (Dark Deception) D: other positions called: none -> match
observe-55256.log (UNBEATABLE [white label]) A: 67 SteamController007#2 and 67 SteamInput001#2 calls, a result byte other than 0/1: True/True -> match
observe-55256.log (UNBEATABLE [white label]) B: 67 pairs, 0 unpaired, 65 followed by Steam_BGetCallback -> match
observe-55256.log (UNBEATABLE [white label]) C: 1 distinct result values -> match
observe-55256.log (UNBEATABLE [white label]) D: other positions called: none -> match
observe-51224.log (Bongo Cat) A: 58 SteamController008#2 and 58 SteamInput006#3 calls, a result byte other than 0/1: True/True -> match
observe-51224.log (Bongo Cat) B: 58 pairs, 0 unpaired, 49 followed by Steam_BGetCallback -> match
observe-51224.log (Bongo Cat) C: 1 distinct result values -> match
observe-51224.log (Bongo Cat) D: other positions called: none -> match
observe-55108.log (Linsips) A: 127 SteamController008#2 and 127 SteamInput006#3 calls, a result byte other than 0/1: True/True -> match
observe-55108.log (Linsips) B: 127 pairs, 0 unpaired, 117 followed by Steam_BGetCallback -> match
observe-55108.log (Linsips) C: 1 distinct result values -> match
observe-55108.log (Linsips) D: other positions called: none -> match
observe-50768.log (Cartapli : Fold Quest) A: 72 SteamController008#2 and 72 SteamInput006#3 calls, a result byte other than 0/1: True/True -> match
observe-50768.log (Cartapli : Fold Quest) B: 72 pairs, 0 unpaired, 59 followed by Steam_BGetCallback -> match
observe-50768.log (Cartapli : Fold Quest) C: 1 distinct result values -> match
observe-50768.log (Cartapli : Fold Quest) D: other positions called: none -> match
experiment 16: match
```

```text
observe-52912.log (Cave Crawlers) A: 2 position-43 calls, 2 with two texts -> match
observe-42892.log (Please, Touch The Artwork 2) B: positions 3 and 4 checked -> match
observe-42892.log (Please, Touch The Artwork 2) C: position 36 checked -> match
observe-29128.log (Fallout Shelter) B: positions 3 and 4 checked -> match
experiment 17: match
```

```text
observe-52912.log (Cave Crawlers): one value from 11025 to 48000, not a user handle -> match
experiment 18: match
```

As the plan fixed beforehand, under ADR 0051:

- confirmed: `SteamController007` and `SteamController008` position 2 and
  `SteamInput006` position 3 as `RunFrame` (with the residual judgement
  written above); `SteamFriends017` position 43 `SetRichPresence`,
  3 `GetFriendCount`, 4 `GetFriendByIndex` (with the residual judgement
  written above);
- narrowed, still candidates: `SteamInput001` position 2 (a
  `RunFrame`-like per-frame call), `SteamFriends017` position 36
  (`GetLargeFriendAvatar`), `SteamUser020` position 12
  (`GetVoiceOptimalSampleRate`).

Not in the shim yet. `SetRichPresence`, `GetFriendCount` and
`GetFriendByIndex` wait for the maintainer even then (account and friends
data).

**In the shim since 2026-12-01** (`crates/shim/src/objects.rs`,
`controller_run_frame`, `input_run_frame`): `SteamController007`/`008`
position 2 and `SteamInput006` position 3 return no result and change
nothing (the shim reads no controllers yet, Reborn's choice); the
argument of `SteamInput006` 3 is not read. No shadow entry: there is no
result to compare. `SteamInput001` position 2 (narrowed) has no object.

## More callbacks: 703 and 0x44e (loop iteration 10a)

Pages read 2026-11-22, both opened without signing in:
<https://partner.steamgames.com/doc/api/ISteamUtils> (callback structs,
`GetAPICallResult`, `IsAPICallCompleted`, `GetAPICallFailureReason`) and
<https://partner.steamgames.com/doc/api/ISteamUserStats> (callback and call
result structs; which functions trigger `UserStatsStored_t`; which
functions return `SteamAPICall_t`). No page gives a callback's numeric
identifier or a struct's packing.

**Logs looked at** (step 4d logs recorded by `run.sh`, raw logs stay
local): those of experiment 19 (`observe-51204`, `observe-12256`,
`observe-51224`, `observe-25680`, `observe-52912`), the runs after it
(`observe-51828` Dark Deception, `observe-55256` UNBEATABLE [white
label], `observe-55108` Linsips, `observe-50768` Cartapli : Fold Quest,
`observe-42892` Please, Touch The Artwork 2, `observe-29128` Fallout
Shelter), and the experiment 20 and 21 logs of Cave Crawlers. Payload
bytes were compared inside scripts only; nothing below quotes them.

**Packing.** Experiment 21 found the fields of 0x44d 4-byte packed (the
Steam ID at 12 to 20) and left the size 24 unexplained. Natural alignment
is therefore not assumed: a size below rules a struct out only if the
struct cannot fit in the recorded size under any packing. The predictions
rest on content and timing.

### 703 (0x2bf): candidate `SteamAPICallCompleted_t`

- **Recorded:** 703 callbacks (size 16) in Bongo Cat (6), Coin Maker (12),
  Fallout Shelter (29), Cartapli (4), Please, Touch The Artwork 2 (3) and
  Linsips (1). In all but Linsips each 703 window held one
  `Steam_GetAPICallResult` call. Its `r9` depended on where its `rdx`
  came from: a handle returned earlier by
  `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 (candidate
  `RequestUserStats`) came with `r9` 24 (Bongo Cat, Cartapli); one from
  `…VERSION013` positions 22 and 37 and from `…VERSION012` position 23
  with 16; one from `…VERSION012` position 29 with 24; one from
  `STEAMINVENTORY_INTERFACE_V003` position 26 with 8. Handles with no
  earlier source in the log came with 32 or 792.
- **Linsips (`observe-55108`) breaks experiment 19's D and E** (see the
  correction note at the end of the loop iteration 9b section): it freed
  its one 703 callback without calling `Steam_GetAPICallResult` (the next
  callback was a 0x44d), and it called `Steam_FreeLastCallback` 11 times
  for 10 headers.
- **Every callback on the `ISteamUtils` page** (LOOP step 3; fields as the
  page lists them): `CheckFileSignature_t` (one enum),
  `GamepadTextInputDismissed_t` (`bool`, `uint32`), `LowBatteryPower_t`
  (`uint8`), and `FloatingGamepadTextInputDismissed_t`, `IPCountry_t`,
  `AppResumingFromSuspend_t` and `SteamShutdown_t` (no fields): none
  fills 16 bytes under any packing. `SteamAPICallCompleted_t`
  (`m_hAsyncCall` `SteamAPICall_t`, `m_iCallback` `int`, `m_cubParam`
  `uint32`) has 16 bytes with a 64-bit handle under 4-byte packing and
  natural alignment alike (8 + 4 + 4, no padding either way; the 64 bits
  are derived from the recorded `rdx` values, experiment 19, not read on
  a page). Callbacks of other pages could also have 16 bytes; F rules out
  every struct that does not hold, at 0..8, the handle the game then
  passes to `Steam_GetAPICallResult` and, at 12..16, the size it passes.
- **`Steam_GetAPICallResult` against the other `ISteamUtils` functions
  that take a call handle:** `IsAPICallCompleted` (handle, failure flag)
  and `GetAPICallFailureReason` (handle) take no size. Ruling them out is
  an inference from F: if `r9` always equals the size of the finished
  result, `r9` is read as an argument carrying that size, which only
  `GetAPICallResult` takes; a leftover that always equals the size is not
  strictly excluded.
- **Every `SteamAPICall_t` function on the `ISteamUserStats` page** (G):
  `RequestUserStats` (call result `UserStatsReceived_t`),
  `RequestGlobalStats` (`GlobalStatsReceived_t`),
  `RequestGlobalAchievementPercentages`
  (`GlobalAchievementPercentagesReady_t`), `FindLeaderboard` and
  `FindOrCreateLeaderboard` (`LeaderboardFindResult_t`),
  `DownloadLeaderboardEntries` and `DownloadLeaderboardEntriesForUsers`
  (`LeaderboardScoresDownloaded_t`), `UploadLeaderboardScore`
  (`LeaderboardScoreUploaded_t`), `AttachLeaderboardUGC`
  (`LeaderboardUGCSet_t`), `GetNumberOfCurrentPlayers`
  (`NumberOfCurrentPlayers_t`). Only `RequestUserStats` finishes as
  `UserStatsReceived_t` (1101, experiment 21).

### 0x44e (1102): candidate `UserStatsStored_t`

- **Recorded:** Cave Crawlers (`…VERSION011`) called position 10 three
  times (about 1.2 and 2.4 seconds after start, the first right after
  position 4, candidate `SetStat`); three 0x44e callbacks followed, 7,
  139 and 137 ms after the call of the same rank. Bongo Cat
  (`…VERSION013`) called position 9 five times (four within 2 ms at about
  1.45 s, one at about 61 s); five 0x44e callbacks followed, 1 to 7 ms
  after. All eight had size 16, bytes 0..4 the game's app ID, bytes 4..8
  zero, bytes 8..12 equal to 1, bytes 12..16 zero. No 0x44e in any log
  without those calls. Both trigger positions returned 1 and had no text
  argument. The lowest byte of `rdx` was 15 in the first Cave Crawlers
  call of every recording (later calls 0, 64 or 192) and 24 in every
  Bongo Cat call. (`…VERSION012` position 10, narrowed to `StoreStats` or
  `ResetAllStats` in experiment 13, see the correction there, was seen
  only at close in logs from before step 4d; those games polled no
  callback after it, so they cannot test 0x44e.)
- **Every callback and call result struct on the `ISteamUserStats` page**
  (LOOP step 3):
  - `UserStatsStored_t` (`m_nGameID` `uint64`, `m_eResult`): fits the
    content (game ID, then result). The page says `StoreStats` and
    `IndicateAchievementProgress` trigger it, and that `ResetAllStats`
    "automatically calls StoreStats"; all three return `bool`.
  - `GlobalStatsReceived_t` and `GlobalAchievementPercentagesReady_t`
    (the same two fields): fit the content too; the page names them as
    call results of `RequestGlobalStats` and
    `RequestGlobalAchievementPercentages`, which return `SteamAPICall_t`.
    C rules them out: the trigger's result has lowest byte 1 and upper
    32 bits zero, not a 64-bit handle (every recorded handle used the
    upper 32 bits), and no 703 between trigger and callback announces a
    finished result with number 1102.
  - `UserStatsReceived_t`: is 0x44d (experiment 21).
  - `UserAchievementStored_t` (`uint64`, `bool`, a name of
    `k_cchStatNameMax` chars, two `uint32`): needs at least
    8 + 1 + 1 + 4 + 4 = 18 bytes, more than 16 under any packing.
  - `UserAchievementIconFetched_t` (`CGameID`, a name, `bool`, `int`):
    bytes 8..12 would start the name; B (byte 8 is 1, bytes 9..12 zero)
    leaves no name.
  - `UserStatsUnloaded_t` (`m_steamIDUser` only): B (bytes 4..8 zero)
    rules it out; the upper half of the Steam ID is not zero (experiment
    21, B).
  - `LeaderboardFindResult_t`, `LeaderboardScoresDownloaded_t`,
    `LeaderboardScoreUploaded_t`, `LeaderboardUGCSet_t`,
    `NumberOfCurrentPlayers_t`: call results of `SteamAPICall_t`
    functions (C), and none starts with a game ID (B).
  - Callbacks of other pages with a game ID and a result, triggered by the
    same call, are not ruled out (as in experiment 20). The meaning below
    is claimed only among the structs of the `ISteamUserStats` page.
- **The trigger positions:** the page names three functions that lead to
  `UserStatsStored_t`: `StoreStats` (no arguments),
  `IndicateAchievementProgress` (an achievement name and two numbers) and
  `ResetAllStats` (one `bool`, "automatically calls StoreStats"). D (no
  text argument) rules out `IndicateAchievementProgress`. E tells
  `StoreStats` from `ResetAllStats`: the Microsoft x64 calling convention
  (<https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention>)
  passes the second integer argument of a call, the first after the
  object in `rcx`, in `rdx`, "right-justified", so a `bool` argument
  sits in the lowest byte of `rdx`. That a `bool` is passed as 0 or 1 is
  **an assumption** (the page says only that the callee may ignore the
  upper bits; the value of a `bool` is not on it). A lowest byte other
  than 0 or 1 therefore rules out `ResetAllStats` under that assumption.
  Candidates: `…VERSION011` position 10 and `…VERSION013` position 9
  `StoreStats` or `ResetAllStats`.

### The other recorded numbers

304, 336, 1222, 1281, 4700, 4701, 4702, 1040011, 1040015, 1040044,
1080000 and 1080001: **no candidate** in this iteration. No page gives
numeric identifiers, and none of them follows a call whose meaning is
confirmed closely enough to point at one struct (4700 to 4702 come near
the stats calls of Cave Crawlers and Bongo Cat, 304 and 336 in pairs about
2.5 s after start in Cave Crawlers, 1222 and 1281 only in games that also
have 703). Their payloads are not asked for.

### Experiment 22 (planned 2026-11-22, before the runs)

**Needs `PAYLOAD_LISTED`:** 703 (0x2bf). Reason: F, G and H compare its
payload bytes with the registers of `Steam_GetAPICallResult` and with
results of earlier calls. Per the `ISteamUtils` page it carries a call
handle, a callback number and a size: no Steam ID, name, ticket, token or
password (ADR 0054). Added by the main session before the runs.

**Predictions** (`tools/shim/experiments/022_api_call_completed.py`; a
703 window is the time from a 703 header to the next
`Steam_FreeLastCallback` call on the same thread, experiment 19):

- P: every 703 callback has size 16 and its first payload bytes logged.
- F: for every window with a `Steam_GetAPICallResult` call, payload bytes
  0..8 equal its `rdx` (all 64 bits) and bytes 12..16 the low 32 bits of
  its `r9`; at least 10 windows checked across all logs; a log with 50 or
  more such calls (the proxy logs only the first 50) is a mismatch.
- G: every 703 whose bytes 0..8 equal a result of a
  `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 call made before that
  703 has bytes 8..12
  = 1101 (0x44d, `UserStatsReceived_t`) and bytes 12..16 = 24; checked at
  least once in each of Bongo Cat, Cartapli and Linsips (Linsips calls no
  `GetAPICallResult`, so G links through position 15's result, not
  `rdx`).
- H: windows whose `GetAPICallResult` handle came from the same interface
  position all carry one number in bytes 8..12 (the script prints only
  how many numbers per position).

**Games to run:** Bongo Cat (3419430), Coin Maker Simulator Demo
(5191630), Fallout Shelter (588430), Cartapli : Fold Quest (4314560),
Linsips (4301370); one fresh log each, all five needed, each run to its
first screen and closed by a close request.

**What a full match confirms:**

- callback 703 is `SteamAPICallCompleted_t`: bytes 0..8 the call handle
  and 12..16 the size of the finished result (F);
- jointly, by G: bytes 8..12 are the callback number of the finished
  result, and `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 is
  `RequestUserStats` (its handle finishes with 1101 =
  `UserStatsReceived_t`, and among the `SteamAPICall_t` functions of the
  page listed above only `RequestUserStats` finishes as that struct). The
  two readings rest on each other: G could not match if either were
  wrong, but neither is shown without the other;
- `Steam_GetAPICallResult` is `GetAPICallResult`, with `rdx` the call
  handle and `r9` the buffer size (the inference from F above rules out
  `IsAPICallCompleted` and `GetAPICallFailureReason`).

**What stays a candidate:** the numbers in bytes 8..12 for the other
source positions (H only shows one per position); the arguments on the
stack (expected number, failure flag), which are not logged; experiment
19's parameter order inference beyond `rdx` and `r9`; whether `rcx` is the
pipe or the user handle.

### Experiment 23 (planned 2026-11-22, before the runs)

0x44e is already in `PAYLOAD_LISTED` (experiment 20); nothing new to list.

**Predictions** (`tools/shim/experiments/023_stats_stored.py`; trigger:
`…VERSION011` position 10 in Cave Crawlers, `…VERSION013` position 9 in
Bongo Cat):

- A: the trigger is called at least once and there are exactly as many
  0x44e callbacks as trigger calls; paired in order, each callback comes
  0 to 1000 ms after its call; none before the first call.
- B: every 0x44e has size 16, bytes 0..4 the app ID, bytes 4..8 zero,
  bytes 8..12 = 1 (`k_EResultOK`). Bytes 12..16 are not predicted.
- C: every trigger call's result has lowest byte 1 and upper 32 bits zero
  (a `bool` true, not a 64-bit call handle), and no 703 callback between
  a trigger call and its 0x44e has 1102 in bytes 8..12 (703 is listed for
  experiment 22; a 703 between them without logged payload bytes is a
  mismatch).
- D: no trigger call has a text argument.
- E: in each game, at least one trigger call has a lowest `rdx` byte
  other than 0 and 1.

**Games to run:** Cave Crawlers (2143030) and Bongo Cat (3419430); one
fresh log each, both needed (the Bongo Cat run of experiment 22 can serve
both scripts). Risk: if Bongo Cat calls position 9 just before the close
request and exits before polling again, A mismatches.

**What a full match confirms:**

- callback 0x44e (1102) is `UserStatsStored_t`, among the structs of the
  `ISteamUserStats` page: 16 bytes, the app ID in 0..4 and zero in 4..8
  (the game ID), the result in 8..12 (A to D rule out the other structs
  of the page, as listed above);
- `…VERSION011` position 10 and `…VERSION013` position 9 are `StoreStats`:
  D rules out `IndicateAchievementProgress`, and E rules out
  `ResetAllStats` **under the assumption above** (a `bool` argument
  arrives as 0 or 1 in the lowest byte of `rdx`). The confirmation names
  that assumption; if it is ever shown wrong, the two positions fall back
  to "narrowed: `StoreStats` or `ResetAllStats`".

**What stays a candidate:** bytes 12..16 (zero in every recording, not
explained, like the last four bytes of 0x44d); whether 0x44e ever carries
another result code; a struct of another page with the same content and
trigger.

**Freshness (both scripts):** a log whose `start` line in `starts.log` is
earlier than `PLAN_COMMITTED` is rejected; both scripts hold the commit
time of the final plan on `loop/plan-10a` (local time, as `run.sh` writes
`starts.log`): 2026-11-22 13:39:41 (commit `3185f1f`). The first plan time (13:26:55) is superseded by this revised plan.

**Already seen:** run on the existing logs with the plan time lifted,
experiment 23 gives "match" on `observe-52912` and `observe-51224` and
experiment 22 "MISMATCH" (703 payload bytes not logged yet). In an older
Bongo Cat log (`observe-47280`) three 703 callbacks fell between a
trigger call and its 0x44e; C checks those through their payload bytes. The predictions were written from these logs, so
they are not the test; only fresh runs after the plan commit are.

**Results of experiments 22 and 23** (agent runs by the main session after
the plan time 13:39:41, with 703 listed in `PAYLOAD_LISTED`; logs recorded
by `run.sh` in `starts.log`: `observe-42296` Bongo Cat (used for both),
`observe-11744` Coin Maker Simulator Demo, `observe-12404` Fallout
Shelter, `observe-22200` Cartapli : Fold Quest, `observe-45668` Linsips,
`observe-20708` Cave Crawlers): both **match**, checked by the scripts.

```text
observe-42296.log (Bongo Cat) P: 6 callbacks 703, 6 with payload bytes -> match
observe-42296.log (Bongo Cat) F: 6 windows with GetAPICallResult checked, 6 equal, 6 calls logged -> match
observe-42296.log (Bongo Cat) G: 1 callbacks 703 for a position-15 handle, 1 with number 1101 and size 24 -> match
observe-11744.log (Coin Maker Simulator Demo) P: 13 callbacks 703, 13 with payload bytes -> match
observe-11744.log (Coin Maker Simulator Demo) F: 13 windows with GetAPICallResult checked, 13 equal, 13 calls logged -> match
observe-11744.log (Coin Maker Simulator Demo) G: 0 callbacks 703 for a position-15 handle, 0 with number 1101 and size 24 -> match
observe-12404.log (Fallout Shelter) P: 29 callbacks 703, 29 with payload bytes -> match
observe-12404.log (Fallout Shelter) F: 29 windows with GetAPICallResult checked, 29 equal, 29 calls logged -> match
observe-12404.log (Fallout Shelter) G: 0 callbacks 703 for a position-15 handle, 0 with number 1101 and size 24 -> match
observe-22200.log (Cartapli : Fold Quest) P: 4 callbacks 703, 4 with payload bytes -> match
observe-22200.log (Cartapli : Fold Quest) F: 4 windows with GetAPICallResult checked, 4 equal, 4 calls logged -> match
observe-22200.log (Cartapli : Fold Quest) G: 1 callbacks 703 for a position-15 handle, 1 with number 1101 and size 24 -> match
observe-45668.log (Linsips) P: 1 callbacks 703, 1 with payload bytes -> match
observe-45668.log (Linsips) F: 0 windows with GetAPICallResult checked, 0 equal, 0 calls logged -> match
observe-45668.log (Linsips) G: 1 callbacks 703 for a position-15 handle, 1 with number 1101 and size 24 -> match
F across all logs: 52 windows checked (at least 10) -> match
    H: STEAMINVENTORY_INTERFACE_V003 position 26: 1 number(s)
    H: STEAMUSERSTATS_INTERFACE_VERSION012 position 23: 1 number(s)
    H: STEAMUSERSTATS_INTERFACE_VERSION012 position 29: 1 number(s)
    H: STEAMUSERSTATS_INTERFACE_VERSION013 position 15: 1 number(s)
    H: STEAMUSERSTATS_INTERFACE_VERSION013 position 22: 1 number(s)
    H: STEAMUSERSTATS_INTERFACE_VERSION013 position 37: 1 number(s)
H: 6 source positions, one number each -> match
experiment 22: match
```

```text
observe-20708.log (Cave Crawlers) A: 3 calls of position 10, 3 callbacks 0x44e, gaps [4, 126, 124] ms -> match
observe-20708.log (Cave Crawlers) B: size, app ID, zero bytes 4..8 and result 1 in every callback -> match
observe-20708.log (Cave Crawlers) C: 3 of 3 results a bool true, 0 callbacks 703 in between (0 without payload bytes, 0 announcing 1102) -> match
observe-20708.log (Cave Crawlers) D: 0 trigger calls with a text argument -> match
observe-20708.log (Cave Crawlers) E: 3 of 3 trigger calls with a lowest rdx byte other than 0 and 1 -> match
observe-42296.log (Bongo Cat) A: 7 calls of position 9, 7 callbacks 0x44e, gaps [6, 7, 7, 7, 0, 1, 0] ms -> match
observe-42296.log (Bongo Cat) B: size, app ID, zero bytes 4..8 and result 1 in every callback -> match
observe-42296.log (Bongo Cat) C: 7 of 7 results a bool true, 0 callbacks 703 in between (0 without payload bytes, 0 announcing 1102) -> match
observe-42296.log (Bongo Cat) D: 0 trigger calls with a text argument -> match
observe-42296.log (Bongo Cat) E: 7 of 7 trigger calls with a lowest rdx byte other than 0 and 1 -> match
experiment 23: match
```

As the plans fixed beforehand, under ADR 0051:

- confirmed: callback 703 is `SteamAPICallCompleted_t` (handle in 0..8,
  callback number in 8..12, size in 12..16); `Steam_GetAPICallResult` is
  `GetAPICallResult` (`rdx` the handle, `r9` the buffer size);
  `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 is `RequestUserStats`;
- confirmed: callback 0x44e (1102) is `UserStatsStored_t` (among the
  structs of the `ISteamUserStats` page); `…VERSION011` position 10 and
  `…VERSION013` position 9 are `StoreStats`, under the stated assumption
  that a `bool` argument arrives as 0 or 1 in the lowest byte of `rdx`;
- the "What stays a candidate" items above stay candidates.

Linsips again freed its 703 without `Steam_GetAPICallResult` (F: 0
windows), as in the correction note of the 9b section.

## `SteamClient018` and `SteamClient019`: two pipes (loop iteration 11a)

- **Page:** <https://partner.steamgames.com/doc/api/ISteamClient>, read
  2026-11-22 (31 functions; no version constant, as noted for 020 to
  023), and the `EAccountType` table of
  <https://partner.steamgames.com/doc/api/steam_api> (3 is
  `k_EAccountTypeGameServer`, "Persistent (not anonymous) game server
  account").
- **Recording:** the reference runs of `coverage.md` (`observe-496`
  Gravitas, `SteamClient018`; `observe-44940` Dark Deception,
  `SteamClient019`) and the ten runs of 2026-11-22 recorded by `run.sh`
  (Gravitas `observe-22464`, `-31124`, `-47412`, `-12256`; Dark Deception
  `observe-9812`, `-53604`, `-47852`, `-52328`, `-51204`, `-51828`).
  Every run of the same game had the same sequence; the reference run of
  Gravitas stops after 134 ms with one close sequence (pipe 1 only).
- Both games make the same calls in the same order (low 32 bits; `P`,
  `U` as in experiment 7):

  | Position | Recorded (all runs) |
  | --- | --- |
  | 0 | first call; result 1 (`P`) |
  | 2 | `rdx` 1 (`P`); result 1 (`U`) |
  | 9 | `rdx` 1, later also 2, `r8` `SteamUtils009`; result with the step 3a shape |
  | 34 | once, before 5; `rdx` an address in the module range; result 0 |
  | 5 | `rdx` 1, `r8` 1, `r9` `SteamUser020`; object |
  | 12 | `rdx` 1 or 0 (0 only with `SteamUtils009`), `r8` 1 or 2, `r9` any text; object |
  | 7 | once, after the second `CreateInterface` call; `rdx` 0, `r8` 0x1e62, `r9` a stack address (the same as `r8` of position 2); `rax` an address in `steamclient64` |
  | 3 | once, right after 7; `rdx` an address in the game's module range, `r8` 3; result 1 |
  | 6 | right after 3; `rdx` 1, `r8` 2, `r9` `SteamGameServer012`; object |
  | 26, 38 | `rdx` 1, `r8` 1, `r9` `SteamController007` and `SteamInput001`; objects (in Gravitas only in its runs of 2026-11-22, not in its reference run) |
  | 4, 1, 23 | at close, twice: 4 with (`rdx`, `r8`) = (1, 1) and (2, 1), each directly followed by 1 with the same `rdx` (lowest result byte 1) and then 23; Dark Deception releases pipe 1 first, Gravitas pipe 2 first; the first 23 had lowest result byte 0, the second 1 |

- The handle 2 is the result of no call; it first appears in `r8` of
  position 6, right after position 3. With pipe 2, positions 9 and 12 gave
  other objects (other stand-ins) for the same texts (`SteamUtils009`,
  `SteamNetworking005`) than with pipe 1.

Evidence (Gravitas, `observe-12256`; floating-point registers and the
`rcx` note left out):

```text
77 ms ThreadId(1) SteamClient018#7 call 1 rcx=0x7ffceac307e0 rdx=0x0 r8=0x1e62 r9=0x7ffdcdb9efa8
77 ms ThreadId(1) SteamClient018#3 call 1 rcx=0x7ffceac307e0 rdx=0x7ffe4d8737a8 r8=0x3 r9=0x1c
128 ms ThreadId(1) SteamClient018#3 return 1 rax=0x1
128 ms ThreadId(1) SteamClient018#6 call 1 rcx=0x7ffceac307e0 rdx=0x1 r8=0x2 r9=0x7ffe4d8567b8 r9->"SteamGameServer012"
130 ms ThreadId(1) SteamClient018#9 call 2 rcx=0x7ffceac307e0 rdx=0x2 r8=0x7ffe4d856318 r9=0x7ffdcdb9efa8 r8->"SteamUtils009"
89639 ms ThreadId(1) SteamClient018#4 call 1 rcx=0x7ffceac307e0 rdx=0x2 r8=0x1 r9=0x24
89652 ms ThreadId(1) SteamClient018#1 call 1 rcx=0x7ffceac307e0 rdx=0x2 r8=0x17880a31500 r9=0x1c
89653 ms ThreadId(1) SteamClient018#1 return 1 rax=0xffffff01
89653 ms ThreadId(1) SteamClient018#23 return 1 rax=0x7ffcead24500
89653 ms ThreadId(1) SteamClient018#4 call 2 rcx=0x7ffceac307e0 rdx=0x1 r8=0x1 r9=0x73e
89653 ms ThreadId(1) SteamClient018#1 return 2 rax=0x1
89724 ms ThreadId(1) SteamClient018#23 return 2 rax=0x1
```

### Every function of the page against the recorded shapes

Argument registers follow the Microsoft x64 convention (`rcx` the
object, then `rdx`, `r8`, `r9`), as in experiment 7.

| Function (page) | Shape on the page | Fits |
| --- | --- | --- |
| `CreateSteamPipe` | no arguments; `HSteamPipe` | 0 (first call, result 1); experiment 7 for 020 to 023 |
| `ConnectToGlobalUser` | pipe; `HSteamUser` | 2 (`rdx` = `P`) |
| `CreateLocalUser` | `HSteamPipe *`, `EAccountType`; `HSteamUser`; "Only used by game servers" | 3: `rdx` an address (where the pipe would be written), `r8` 3 = `k_EAccountTypeGameServer`, result 1; position 6 then asks for `SteamGameServer012` with the new handle 2 in the pipe slot |
| `SetLocalIPBinding` | `uint32` IP, `uint16` port; nothing; "This must be set before calling CreateLocalUser!" | 7: `rdx` 0 (IP), `r8` 0x1e62 (fits 16 bits), called right before 3; `rax` a leftover |
| `SetWarningMessageHook` | a function pointer; nothing | 34 (an address in the module range, result 0); 7 also fits by shape (`rdx` 0, a null pointer) |
| `ReleaseUser` | pipe, user; nothing | 4 (`rdx` the pipe, `r8` the user) |
| `BReleaseSteamPipe` | pipe; `bool` | 1 |
| `BShutdownIfAllPipesClosed` | none; `bool`; "Triggers global shutdown for the DLL if all pipes are closed." | 23: false after the first pipe is released, true after the second |
| `GetIPCCallCount` | none; `uint32` | none: every position's result is a handle, an object, a `bool`, 0, or (7) has non-zero upper 32 bits, which a `uint32` result written to `eax` would clear (x64 zero-extends 32-bit register writes; an assumption about the compiled code, not from the page) |
| `GetISteamUtils` | pipe, text; object | 9 (only `SteamUtils…` texts, in `r8`) |
| `GetISteamGenericInterface` | user, pipe, text; object | 12 (every kind of text) |
| `GetISteamUser`, `GetISteamGameServer`, `GetISteamController` | user, pipe, text; object | 5, 6, 26 by their texts; which documented getter belongs to which number follows only from the texts, as for 020 to 023 |
| a `SteamInput` getter | not on the page | 38 takes `SteamInput001` and returns an object; no function of the page names it |
| the other `GetISteam…` (Apps, Friends, GameServerStats, HTMLSurface, HTTP, Inventory, Matchmaking, MatchmakingServers, Music, MusicRemote, Networking, RemoteStorage, Screenshots, UGC, UnifiedMessages, UserStats, Video) | user, pipe, text; object | no position of their own is called: these games ask for them only at 12 |

Candidates (for 018 and 019): 0 `CreateSteamPipe`, 2
`ConnectToGlobalUser`, 3 `CreateLocalUser`, 7 `SetLocalIPBinding`, 9
`GetISteamUtils`, 12 `GetISteamGenericInterface`, 5, 6 and 26
per-interface getters, 4 `ReleaseUser`, 1 `BReleaseSteamPipe`, 23
`BShutdownIfAllPipesClosed`, 34 `SetWarningMessageHook`; 38 hands out
`SteamInput001` objects (no page function).

### Experiment 24 (planned 2026-11-22, before the runs)

**Needs READS** (`crates/shim-observe`, ADR 0043 and 0053; added by the
main session, not by this plan's branch): `("SteamClient018", 3,
Read::OutputBytes("rdx"))` and `("SteamClient019", 3,
Read::OutputBytes("rdx"))`, so the proxy logs `after rdx->[…]` (the
first 16 bytes at the address `rdx` held) when position 3 returns. Per
the page `CreateLocalUser` writes an `HSteamPipe` there: a pipe handle,
not a ticket, token, password or account identifier. Without the entry H
mismatches.

**Predictions** (`tools/shim/experiments/024_two_pipes.py`, low 32 bits;
`V` = result of 3, `Q` = the pipe slot of the first getter call (5, 6,
9, 12, 26, 38) after 3 returned; "before 3 returned" means on a log line
before the line of 3's return):

- A: the first `SteamClient` call is 0 (result `P`), the next 2 with
  `rdx` = `P` (result `U`).
- B: 3 is called exactly once, with `r8` = 3, `rdx` at least 0x10000 (an
  address, not a handle) and 0 < `V` < 0x10000; 7 exactly once, before
  3, with `r8` at most 0xffff. A register missing from the log is a
  mismatch.
- C: `Q` is neither `P` nor 0; no call or entry point of any interface
  that returned before 3 returned had `Q` as its result, and no
  `SteamClient` call made before 3 returned has `Q` in `rdx` or `r8`.
- D: every getter call passes a pipe in {`P`, `Q`}; with `P` the user
  slot (`rdx`, none at 9) is `U` or 0, with `Q` it is `V` or 0; at least
  one call of 9 passes `Q`.
- E: every getter call passes a text of its position's kind (5
  `SteamUser…`, 6 `SteamGameServer…` without `Stats`, 9 `SteamUtils…`,
  26 `SteamController…`, 38 `SteamInput…`, 12 any), and its result has
  the step 3a shape and gets a stand-in for that text; the same (text,
  pipe) always gets the same stand-in; a text asked over both pipes gets
  two different stand-ins, and at least one text is.
- F: 4 is called exactly twice, with (`P`, `U`) and (`Q`, `V`); each is
  directly followed by 1 with the same pipe (lowest result byte 1) and
  that by 23, whose lowest result byte is 1 once both pipes are released
  and 0 before.
- G: 34 is called exactly once, before 3, with `rdx` at least
  0x7ff000000000, result 0.
- H: after 3 returned, the first four bytes at the address `rdx` held
  (`observelog.after_u32(call, "rdx")`) equal `Q`, the pipe later passed
  at 6, 9, 12 and 1.

The script rejects a log given twice, maps each log to its game through
`starts.log` (`observelog.app_of`), needs one log of each game and
rejects a log whose start (`observelog.start_of`) is earlier than the
plan commit (`PLAN_COMMITTED`, the local committer time of the commit on
`loop/plan-11a` that holds this text and the final script, set in a
follow-up commit: 2026-11-22 14:34:22, commit `e21b039` (rebased as `f51ab72`); the first plan
time 14:24:36, commit `79db875` before the rebase, is superseded). It
prints only positions, small handle values, counts and match/MISMATCH.

**Games to run:** Gravitas (1067310) and Dark Deception (332950), each
to its first screen and closed by a close request (F needs a normal
close), after the READS entry above is in the proxy. No experiment 25 is
needed.

**What a full match confirms** (under ADR 0051, for `SteamClient018` and
`019` only):

- 0 `CreateSteamPipe`, 2 `ConnectToGlobalUser`, 9 `GetISteamUtils`, 12
  `GetISteamGenericInterface`, 5, 6 and 26 the per-interface getters
  (`GetISteamUser`, `GetISteamGameServer`, `GetISteamController` by
  their texts), 4 `ReleaseUser`, 1 `BReleaseSteamPipe`, 23
  `BShutdownIfAllPipesClosed`, as experiment 7 did for 020 to 023;
- 3 `CreateLocalUser`: it writes the handle `Q` at the address it is
  given (H), the handle the game then uses as a pipe (C, D, F), and takes
  3 = `k_EAccountTypeGameServer` (B). Of the page's functions only
  `CreateLocalUser` takes an address it writes a pipe to; the
  no-argument functions are ruled out by H, in particular
  `GetIPCCallCount`, which takes no argument and writes nothing, so it
  cannot put `Q` at the address in `rdx`. (H reads the bytes only after
  the call; that they already held `Q` before is not ruled out by a
  reading, only by C: nothing before 3 returned produced `Q`.)
- **pipe and user told apart** for these versions, from the positions
  that take a pipe as their only handle (ADR 0042: no inference from
  argument order alone): 9 (`GetISteamUtils`, pipe and text) is called
  with `Q` (D) and 1 (`BReleaseSteamPipe`, a pipe only) with `Q` and
  with `P` (F), while `Q` differs from `V`; so `Q` and `P` are pipes. 23
  turning true only after both are released (F) fits. Experiment 7's open
  point stays open for 020 to 023, where both handles were 1.

**What stays a candidate:**

- 7: "narrowed: `SetLocalIPBinding` or `SetWarningMessageHook` with a
  null pointer (experiment 24)". Both return nothing and fit the
  arguments; B's order before 3 fits the page's note on
  `SetLocalIPBinding` but does not rule out the other.
- 34 `SetWarningMessageHook`: the proxy does not check whether `rdx`
  points to code; G only narrows.
- 38: hands out `SteamInput001` objects; the page names no function for
  it.
- `U` and `V` were both 1 in every run, so which of the two users a call
  passes is not told apart.

**Already seen:** run with the plan time lifted on the ten runs of
2026-11-22 listed above (the two reference runs have no `starts.log`
line, so the script cannot take them), A to G match in each; H
mismatches ("not logged"), since no READS entry existed for position 3.
The predictions were written from these logs, so they are not the test;
only fresh runs after the plan commit are.

**Result of experiment 24** (agent runs by the main session after the
plan time 14:34:22, with the two `READS` entries for position 3 committed
at 14:37:02 before the runs; logs recorded by `run.sh` in `starts.log`:
`observe-15876` Gravitas, `observe-31232` Dark Deception): **match**,
checked by the script.

```text
observe-15876.log (Gravitas, SteamClient018) A: first calls [0, 2], P=1 U=1 -> match
observe-15876.log (Gravitas, SteamClient018) B: 1 calls of 3 (r8 [3], V=1), 1 calls of 7, 7 before 3: True -> match
observe-15876.log (Gravitas, SteamClient018) C: Q=2, a result or SteamClient argument before position 3 returned: False -> match
observe-15876.log (Gravitas, SteamClient018) D: 24 getter calls, 0 with other handles, 1 calls of 9 with Q -> match
observe-15876.log (Gravitas, SteamClient018) E: 0 getter calls without the text's shape and stand-in, 0 (text, pipe) with more than one stand-in, 2 texts over both pipes, 0 of them sharing a stand-in -> match
observe-15876.log (Gravitas, SteamClient018) F: ReleaseUser (pipe, user) [(1, 1), (2, 1)], sequences [[4, 1, 23], [4, 1, 23]] -> match
observe-15876.log (Gravitas, SteamClient018) G: 1 calls of 34 -> match
observe-15876.log (Gravitas, SteamClient018) H: first four bytes at rdx after position 3: Q -> match
observe-31232.log (Dark Deception, SteamClient019) A: first calls [0, 2], P=1 U=1 -> match
observe-31232.log (Dark Deception, SteamClient019) B: 1 calls of 3 (r8 [3], V=1), 1 calls of 7, 7 before 3: True -> match
observe-31232.log (Dark Deception, SteamClient019) C: Q=2, a result or SteamClient argument before position 3 returned: False -> match
observe-31232.log (Dark Deception, SteamClient019) D: 27 getter calls, 0 with other handles, 1 calls of 9 with Q -> match
observe-31232.log (Dark Deception, SteamClient019) E: 0 getter calls without the text's shape and stand-in, 0 (text, pipe) with more than one stand-in, 2 texts over both pipes, 0 of them sharing a stand-in -> match
observe-31232.log (Dark Deception, SteamClient019) F: ReleaseUser (pipe, user) [(1, 1), (2, 1)], sequences [[4, 1, 23], [4, 1, 23]] -> match
observe-31232.log (Dark Deception, SteamClient019) G: 1 calls of 34 -> match
observe-31232.log (Dark Deception, SteamClient019) H: first four bytes at rdx after position 3: Q -> match
experiment 24: match
```

As the plan fixed beforehand, under ADR 0051, for `SteamClient018` and
`SteamClient019`: confirmed 0 `CreateSteamPipe`, 1 `BReleaseSteamPipe`,
2 `ConnectToGlobalUser`, 3 `CreateLocalUser`, 4 `ReleaseUser`, 5/6/26
the per-interface getters (`GetISteamUser`, `GetISteamGameServer`,
`GetISteamController`, by their texts), 9 `GetISteamUtils`, 12
`GetISteamGenericInterface`, 23 `BShutdownIfAllPipesClosed`; P and Q are
pipes (positions 9 and 1). Position 7 stays narrowed, 34 a candidate, 38
"objects". Now in the shim (`crates/shim/src/objects.rs`):
the confirmed positions, with getters on pipe 2 stopping (no objects for
the game server pipe).

## Three new games with stats (loop iteration 12a)

ADR 0055 ("Decided by the maintainer") asks for a third recorded game that
calls `StoreStats` before its stats-store stage; today only Cave Crawlers
(`…VERSION011` position 10) and Bongo Cat (`…VERSION013` position 9) are
recorded doing it (experiment 23). This iteration plans first recordings
of three free games from `recording-candidates.md` whose store pages list
**Stats** and **Steam Achievements**. A feature on the store page makes a
stats call likely, not certain; which `STEAMUSERSTATS_INTERFACE_VERSION0xx`
a game asks for, and which positions it calls, shows only in a recording.

| App | Name | Store page, re-read 2026-11-22 (one fetch each) | Min. disk |
| --- | --- | --- | --- |
| 1920960 | VPet-Simulator | free to play; Single-player, Online Co-op, Steam Achievements, Steam Workshop, Steam Cloud, Stats, Steam Leaderboards; no EULA, third-party account or anti-cheat named | 1 GB |
| 351030 | Pixel Puzzles Ultimate Jigsaw Puzzles | free to play (paid DLC); Single-player, Steam Achievements, Steam Cloud, Stats, Steam Leaderboards; no EULA, third-party account or anti-cheat named | 300 MB |
| 1036950 | Super Jigsaw Puzzle: Generations | free to play (paid DLC); Single-player, Steam Achievements, Stats, Steam Leaderboards, Steam Cloud; no EULA, third-party account or anti-cheat named | 650 MB |

None of the three pages says whether the game is 64-bit; that shows only
after installing (`m4-games.md`). A 32-bit game cannot be recorded by the
proxy yet (noted for M5), and its part of the experiment is then a
mismatch.

This plan names the three games, so under ADR 0044 and 0052 their free
licenses may be added to the test account for this experiment (3 of the
50 a day), each after checking size and price once more right before
adding it. Ownership stays real (red line 3); the account owns none of
their paid DLC, and nothing claims otherwise.

### Experiment 25 (planned 2026-11-22, before the runs)

0x44e and 703 are already in `PAYLOAD_LISTED` (experiments 20 and 22);
nothing new to list.

**Runs:** one fresh log per game with `tools/shim/run.sh <app id>`, each
run to the game's first screen and closed by a close request ("first
screen + close"). **No input is planned.** Under ADR 0049 input would be
allowed only to reach the screen this run needs (past a launcher or a
language choice); it is never sent to play, to change a stat or to earn an
achievement or any other reward (red lines 4 and 5). Any stats write in
these runs is one the game makes by itself through the official client, as
in experiment 23; it is not the Reborn-initiated live stats write of ADR
0055, for which the maintainer is asked again before its single run.

**Honest expectation:** games call `StoreStats` when a stat changed. A
game that changes nothing between its first screen and the close request
stores nothing, and then A to E below have nothing to check, which counts
as a **mismatch** ("nothing checked" is not a match). A store may also
come only at close; if the game exits before polling its callbacks
again, the 0x44e is missing and A mismatches (the risk named in
experiment 23). Both outcomes are recorded as they are; the run is not
repeated with input to provoke a store.

**Risk, VPet-Simulator:** a desktop pet may hide in the notification area
on a close request instead of exiting. If it has not exited two minutes
after the close request, the agent stops and reports (ADR 0044); it does
not force a kill.

**Predictions** (`tools/shim/experiments/025_new_stats_games.py`, one log
per game). The positions are not known in advance, so `StoreStats` is
predicted over **any position of the game's
`STEAMUSERSTATS_INTERFACE_VERSION0xx`**: a position T *qualifies* when
its calls pair one to one, in order, with the 0x44e callbacks of the log
(as many calls as callbacks, the i-th callback 0 to 1000 ms after the
i-th call, no 0x44e before the first call). This is the shape of
experiment 23's A, with the position found instead of named.

- S (survey, no verdict): every interface and position the game called,
  with call counts. LOOP step 2 data for later rows of `gaps.md`.
- U: the game calls at least one position of a
  `STEAMUSERSTATS_INTERFACE_VERSION0xx` interface.
- A: at least one 0x44e callback, and exactly one (interface, position)
  of the game's UserStats interfaces qualifies as T.
- B: every 0x44e has size 16, bytes 0..4 the app ID, bytes 4..8 zero,
  bytes 8..12 = 1 (`k_EResultOK`). Bytes 12..16 are not predicted.
- C: every call of T returns a `bool` true (lowest byte 1, upper 32 bits
  zero, not a call handle), and no 703 between the i-th call of T and the
  i-th 0x44e has 1102 in bytes 8..12 (a 703 in between without payload
  bytes is a mismatch).
- D: no call of T has a text argument (rules out
  `IndicateAchievementProgress`).
- E: at least one call of T has a lowest `rdx` byte other than 0 and 1
  (rules out `ResetAllStats` under experiment 23's assumption that a
  `bool` argument arrives as 0 or 1 in the lowest byte of `rdx`).
- F: if T's interface has a confirmed `StoreStats` position (`…VERSION011`
  position 10, `…VERSION013` position 9), T is that position. For any
  other version (including `…VERSION012`, whose position 10 is narrowed to
  `StoreStats` or `ResetAllStats`, experiment 13) F only prints T.

The script prints a verdict per game (U, A to F) and "experiment 25:
match" only when all three named games have a fresh log and every
prediction matches.

**What a match confirms** (fixed now, before the runs):

- **Per game** (U and A to F all match for that game): that game is a
  recorded game showing the `StoreStats` → `UserStatsStored_t` exchange
  (a call of T, then exactly one 0x44e with the app ID, zero and result
  1). ADR 0055's three-game rule asks for such a recording, not for a new
  meaning, so each game that matches counts as a game for that rule. If T
  is `…VERSION011` position 10 or `…VERSION013` position 9, it is a
  further game for an already confirmed meaning (experiment 23).
- **Full match** (all three games): the above for each, and B and C in
  three more games for the layout of 0x44e (experiment 23's confirmation
  is not widened: still among the structs of the `ISteamUserStats` page).
- **Not confirmed by a match:** the meaning of any T that is **not** an
  already confirmed position (`…VERSION012` position 10, a position of
  another version, or a new version). Such a T was picked by the data,
  not named in advance, so it is recorded as **"narrowed: `StoreStats`
  (experiment 25)"** under experiment 23's assumption and needs its own
  experiment that names it beforehand. For `…VERSION012` position 10 a
  match with E is written down as evidence against `ResetAllStats` there,
  not as a confirmation.

**What stays a candidate:** bytes 12..16 of 0x44e; any other result code;
a struct of another page with the same content and trigger (as in
experiment 23); every position in the survey S (S is data, not a test).

**A game that matches nothing:** if a game shows no 0x44e (no store, a
store only at exit, or no UserStats interface at all), its part is a
mismatch and the three-game rule stays open; the next attempt is a new
plan, not a re-run with input.

**Freshness:** a log whose `start` line in `starts.log` is earlier than
`PLAN_COMMITTED` is rejected; the script holds the commit time of the
final plan on `loop/plan-12a` (local time, as `run.sh` writes
`starts.log`): 2026-11-22 14:50:51 (commit `09a72bb`).

**Already seen:** with `GAMES` changed to Bongo Cat and Cave Crawlers and
the plan time lifted (a scratch copy, not committed), the script finds
`…VERSION013` position 9 in `observe-42296` and `…VERSION011` position 10
in `observe-20708` as the only qualifying positions, and U and A to F
match in both. That checks the search, not the new games: none of the
three was ever recorded.

**Result of experiment 25** (agent runs by the main session after the
plan time 14:50:51 — the branch was rebased afterwards, the plan content
is identical by `git range-diff`, and the author time of the rebased plan
commit 8b45509 is 14:50:51; the three licenses were added and installed after the
plan was pushed): **mismatch** as scripted.

- Super Jigsaw Puzzle: Generations (1036950) ships only `steam_api.dll`
  (32-bit) and loaded no proxy; no log, so the game is missing (32-bit
  games belong to M5).
- Pixel Puzzles Ultimate (351030, `observe-51312`): U, A to D and F
  match (`…VERSION013` position 9, two calls, each followed by one 0x44e),
  but **E mismatches**: in both calls the lowest byte of `rdx` was 0 or 1.
  The game did not exit on the close request within two minutes. The
  agent then ended it by hand with `taskkill /F`: **a deviation from ADR
  0044** ("never a forced kill"; stop and report instead), reported to the
  maintainer. The data is not affected.
- VPet-Simulator (1920960, `observe-23624`): all predictions match (24
  calls of `…VERSION013` position 9, each followed by one 0x44e 1 to 271
  ms later). On its first start the official client showed its
  launch-options dialog for VPet ("VPet spielen"), which blocked the first
  run; on the second run the agent chose "VPet spielen" there (ADR 0049's
  clause for the Play button of a game the test account owns). VPet
  stayed running after the close request (tray) and was left running as
  the plan says; the maintainer was asked to close it. The block below was
  taken at about 15:16 while VPet was still running and its log still
  growing (a later run of the script counted 40 calls and 40 callbacks,
  still all matching, plus `STEAMREMOTESTORAGE_INTERFACE_VERSION016` calls).

```text
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) S: 20 positions called
    S: STEAMSCREENSHOTS_INTERFACE_VERSION003 position 3: 1 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 74: 1 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 1: 15 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 3: 9 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 5: 13 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 9: 2 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 22: 2 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 23: 2 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 30: 2 calls
    S: SteamClient021 position 0: 1 calls
    S: SteamClient021 position 2: 1 calls
    S: SteamClient021 position 5: 1 calls
    S: SteamClient021 position 12: 9 calls
    S: SteamClient021 position 32: 1 calls
    S: SteamController008 position 2: 53 calls
    S: SteamInput006 position 3: 53 calls
    S: SteamUser023 position 1: 3 calls
    S: SteamUser023 position 2: 1 calls
    S: SteamUtils010 position 9: 6 calls
    S: SteamUtils010 position 14: 53 calls
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) U: 45 calls of ['STEAMUSERSTATS_INTERFACE_VERSION013'] -> match
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) A: 2 callbacks 0x44e, qualifying positions ['STEAMUSERSTATS_INTERFACE_VERSION013 position 9'] -> match
    A: 2 calls of T, gaps [313, 512] ms
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) B: size, app ID, zero bytes 4..8 and result 1 in every callback -> match
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C: 2 of 2 results a bool true, 1 callbacks 703 in between (0 without payload bytes, 0 announcing 1102) -> match
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) D: 0 calls of T with a text argument -> match
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) E: 0 of 2 calls of T with a lowest rdx byte other than 0 and 1 -> MISMATCH
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles) F: T is STEAMUSERSTATS_INTERFACE_VERSION013 position 9, confirmed StoreStats is position 9 -> match
observe-51312.log (Pixel Puzzles Ultimate Jigsaw Puzzles): MISMATCH
observe-23624.log (VPet-Simulator) S: 23 positions called
    S: STEAMUGC_INTERFACE_VERSION020 position 2: 36 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 4: 36 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 5: 50 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 9: 50 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 12: 52 calls
    S: STEAMUGC_INTERFACE_VERSION020 position 77: 50 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 3: 50 calls
    S: STEAMUSERSTATS_INTERFACE_VERSION013 position 9: 24 calls
    S: SteamClient021 position 0: 1 calls
    S: SteamClient021 position 2: 1 calls
    S: SteamClient021 position 5: 1 calls
    S: SteamClient021 position 12: 26 calls
    S: SteamClient021 position 32: 2 calls
    S: SteamController008 position 2: 52 calls
    S: SteamFriends017 position 0: 4 calls
    S: SteamFriends017 position 43: 50 calls
    S: SteamInput006 position 3: 52 calls
    S: SteamUser023 position 2: 5 calls
    S: SteamUser023 position 12: 1 calls
    S: SteamUtils010 position 9: 2 calls
    S: SteamUtils010 position 11: 50 calls
    S: SteamUtils010 position 13: 36 calls
    S: SteamUtils010 position 14: 52 calls
observe-23624.log (VPet-Simulator) U: 74 calls of ['STEAMUSERSTATS_INTERFACE_VERSION013'] -> match
observe-23624.log (VPet-Simulator) A: 24 callbacks 0x44e, qualifying positions ['STEAMUSERSTATS_INTERFACE_VERSION013 position 9'] -> match
    A: 24 calls of T, gaps [271, 8, 6, 13, 9, 10, 6, 3, 13, 15, 4, 16, 12, 4, 12, 1, 5, 15, 3, 9, 12, 257, 8, 5] ms
observe-23624.log (VPet-Simulator) B: size, app ID, zero bytes 4..8 and result 1 in every callback -> match
observe-23624.log (VPet-Simulator) C: 24 of 24 results a bool true, 0 callbacks 703 in between (0 without payload bytes, 0 announcing 1102) -> match
observe-23624.log (VPet-Simulator) D: 0 calls of T with a text argument -> match
observe-23624.log (VPet-Simulator) E: 24 of 24 calls of T with a lowest rdx byte other than 0 and 1 -> match
observe-23624.log (VPet-Simulator) F: T is STEAMUSERSTATS_INTERFACE_VERSION013 position 9, confirmed StoreStats is position 9 -> match
observe-23624.log (VPet-Simulator): match
experiment 25: MISMATCH
```

As fixed before the runs: VPet-Simulator counts as a third recorded game
with the `StoreStats` → `UserStatsStored_t` exchange (ADR 0055's
three-game rule: Cave Crawlers, Bongo Cat, VPet-Simulator), and as a
further game for `…VERSION013` position 9 = `StoreStats`. Pixel Puzzles
does not count. Its E mismatch does not contradict `StoreStats`, but it
shows that a lowest `rdx` byte of 0 or 1 does occur with this position,
so prediction E cannot rule out `ResetAllStats` for every game; the
confirmation of experiment 23 rests on its own games and stays under its
stated assumption. Survey (S) data of both games, new positions such as
`STEAMUGC_INTERFACE_VERSION020`, `STEAMSCREENSHOTS_INTERFACE_VERSION003`
3 and `SteamUtils010` 11 and 13, are left for later rows (the logs stay
local).

## Shadow mode with real account data: `BIsSubscribed` (ADR 0055 stage 1)

First live run of ADR 0055's read-only shadow session (2026-11-22, agent
runs by the main session with the maintainer's OK): `rebornd` signed in to
the test account with the stored login (no Steam Guard prompt) while the
official client stayed signed in to the same account; `reborn-observe arm
--app` registered a shadow session, and the proxy compared the official
answer of `STEAMAPPS_INTERFACE_VERSION008` position 0 (`BIsSubscribed`,
confirmed in experiment 8) with `rebornd`'s `AppOwnership` for the game's
own app. The game always got the official answer; the log shows only
"shadow match" or "shadow mismatch" and hides `rax` (account data).

| Game | Log | Result |
| --- | --- | --- |
| Dark Deception (332950) | `observe-60764` | shadow match |
| A Park Full of Cats (2610090) | `observe-62092` | shadow match |
| An Arcade Full of Cats (2368470) | `observe-29424` | shadow match |

No logoff or kick of either client and no Steam Guard prompt during the
runs (`rebornd`'s local log shows none; observed by the agent); `rebornd`
was shut down afterwards. A first attempt failed before the proxy was
installed (VPet-Simulator, still running from experiment 25, held the
proxy file); that run is not counted.

Shadow mode for `BIsSubscribed` (ownership of the game itself, this one
call) has matched in three games. **Maintainer decision (2026-11-22):**
answer mode for this call is allowed: in shim mode the shim asks
`rebornd` instead of the official client, for the game itself only. A
game qualifies for answer mode as a whole only when all of its
account-data calls (position 7, cloud, stats and so on) have matched in
shadow mode (ADR 0055 stage 2); none of those is shadowed yet.

## Survey positions of experiment 25 (loop iteration 13a)

Positions from the survey (S) of experiment 25 and from the M4 gaps that a
public page can explain. No game was run for this plan; the shapes below
come from the two experiment 25 logs (`observe-23624` VPet-Simulator,
`observe-51312` Pixel Puzzles Ultimate) and, for
`STEAMSCREENSHOTS_INTERFACE_VERSION003`, from HoloCure's reference run
(`observe-11624`, `coverage.md`). The VPet log covers about three hours,
because VPet stayed in the notification area after the close request.
Argument registers follow the Microsoft x64 convention (`rcx` the object,
then `rdx`, `r8`, `r9`, further arguments on the stack, not logged), as in
experiment 7. The proxy logs the first 50 calls of each position and then
every 10 000th, so counts of 50 are the logging limit, not the game's.
No value that could be account data is written here: IDs, handles, sizes
and texts only as "a text", "an address", "small"; the raw logs stay on
the recorder's computer.

ADR 0056 (accepted by the maintainer, pull request #41) changes three
things for this plan: the proxy may read call results (`SteamUtils010`
13), `rebornd` may compare the persona name (match or mismatch only), and
the recordings of games outside the M4 list count in `coverage.md` and
`gaps.md` (VPet-Simulator and Pixel Puzzles are now extra entries of
`tools/shim/games.json`).

Pages, each fetched once on 2026-11-22:
<https://partner.steamgames.com/doc/api/ISteamUGC> (93 function entries;
`GetAppDependencies` appears twice, once returning `bool`, once
`SteamAPICall_t`),
<https://partner.steamgames.com/doc/api/ISteamUtils> (38 functions),
<https://partner.steamgames.com/doc/api/ISteamUser> (32 functions),
<https://partner.steamgames.com/doc/api/ISteamRemoteStorage> (59
functions), <https://partner.steamgames.com/doc/api/ISteamScreenshots>
(9 functions) and <https://partner.steamgames.com/doc/api/ISteamFriends>
(for position 0 only, as in loop iteration 9a). None of the pages gives
interface versions or positions. `k_EResultOK` = 1 is from
<https://partner.steamgames.com/doc/api/steam_api>, as in loop iteration 9.

### `STEAMUGC_INTERFACE_VERSION020` (VPet-Simulator)

- **Recorded** (`observe-23624`, all low 32 bits):
  - 2: 36 calls in the first 13 s, every one with `rdx` 0, `r8` 2 and `r9`
    the game's own app ID; results 1, 2, 3, … (each new).
  - 4: directly after each 2, `rdx` (and `r8`, a leftover) the handle 2
    just returned; the result a 64-bit value with upper bits set, which the
    game then passes to `SteamUtils010` 11 and 13 (below).
  - 5, 12, 9, 77 for handle 1 only (the other queries' items fall past the
    logging limit): per index `r8` = 0, 1, 2, … 49 one call of 5 (`r9` a
    stack address; the result's lowest byte 1, its upper bytes those of
    `r9`, as when only `al` is set), then 13 calls of 12 with `r9` = 0, 1,
    … 12 (lowest result byte 1), then 9 (`r9` a heap address, result 1),
    then 77 with `rdx` a 32-bit number different for each index, `r8` a
    stack address, `r9` the same heap address as 9, result 0.
  - Nothing else of this interface is called, in particular nothing between
    2 and 4.
- **Every function of the page against the shapes:**

  | Functions (page) | Shape on the page | Fits |
  | --- | --- | --- |
  | `CreateQueryAllUGCRequest` | `EUGCQuery`, `EUGCMatchingUGCType`, creator app ID, consumer app ID, page; `UGCQueryHandle_t` | 2: 0 = `k_EUGCQuery_RankedByVote`, 2 = `k_EUGCMatchingUGCType_Items_ReadyToUse`, `r9` the app ID; "up to 50 results" per page (`kNumUGCResultsPerPage`) fits an index of at most 49 |
  | `CreateQueryUserUGCRequest` | `AccountID_t`, list, matching type, sort order, two app IDs, page; handle | not 2: its third argument (`r9`) is an `EUGCMatchingUGCType` (0 to 12 or ~0), not an app ID |
  | `CreateQueryUGCDetailsRequest` | array of item IDs, count; handle | not 2 if U5 matches: with `r8` = 2 IDs it would give at most 2 results, but a query gives indexes above 2 (also, `rdx` 0 would be a null array and `r9` a leftover equal to the app ID in all 36 calls) |
  | `StartItemUpdate` | app ID, item ID; `UGCUpdateHandle_t` | not 2: `rdx` is 0, not an app ID |
  | `SendQueryUGCRequest` | query handle; `SteamAPICall_t` | 4: the only function taking a query handle and returning a call handle; the item-ID functions that also return a call handle (below) fit the shape if `rdx` were an item ID, and are told apart by the call result (T13 in experiment 26) |
  | `GetQueryUGCResult`, `GetQueryUGCPreviewURL`, `GetQueryUGCMetadata`, `GetQueryUGCChildren` | handle, index, pointer (a size on the stack); `bool` | 5 and 9 both; which is which needs the bytes behind `r9` (H5, H9). Metadata and children are returned only when `SetReturnMetadata` / `SetReturnChildren` were called before `SendQueryUGCRequest` (page: "This must be set before you send a UGC Query handle"), and no call comes between 2 and 4 |
  | `GetQueryUGCContentDescriptors` | handle, index, pointer, count; `uint32` | not 5: a `uint32` result would clear the upper 32 bits (the assumption of experiment 24), 5's result keeps those of `r9`; not 9 if H9 matches (it writes descriptor IDs, not text) |
  | `GetQueryUGCStatistic` | handle, index, `EItemStatistic`, `uint64 *` (stack); `bool` | 12: `r9` runs over exactly the 13 values of `EItemStatistic` (0 to 12 on the page), all true |
  | `GetQueryUGCTag`, `GetQueryUGCTagDisplayName`, `GetQueryUGCKeyValueTag`, `GetQueryUGCAdditionalPreview`, `GetSupportedGameVersionData` | handle, index, sub-index, …; `bool` | 12 by shape; ruled out by U12 in experiment 26: every fully logged item gets exactly the 13 calls 0 to 12, all true, which would need exactly 13 tags (or previews, versions) for every item; their counts (`GetQueryUGCNumTags`, `GetQueryUGCNumKeyValueTags`, `GetQueryUGCNumAdditionalPreviews`, `GetNumSupportedGameVersions`) are never asked for |
  | `GetQueryUGCNumTags`, `GetQueryUGCNumAdditionalPreviews`, `GetQueryUGCNumKeyValueTags`, `GetNumSupportedGameVersions` | handle, index; `uint32` | none: 5, 9 and 12 have a third argument that changes or is a pointer |
  | the query setters `AddExcludedTag`, `AddRequiredKeyValueTag`, `AddRequiredTag`, `AddRequiredTagGroup`, `SetAllowCachedResponse`, `SetAdminQuery`, `SetCloudFileNameFilter`, `SetLanguage`, `SetMatchAnyTag`, `SetRankedByTrendDays`, `SetReturnAdditionalPreviews`, `SetReturnChildren`, `SetReturnKeyValueTags`, `SetReturnLongDescription`, `SetReturnMetadata`, `SetReturnOnlyIDs`, `SetReturnPlaytimeStats`, `SetReturnTotalOnly`, `SetSearchText`, and `ReleaseQueryUGCRequest` | query handle and one value or none; `bool` | none: no call between 2 and 4; 5, 9 and 12 take an index and a third argument |
  | the update functions `AddItemKeyValueTag`, `AddItemPreviewFile`, `AddItemPreviewVideo`, `RemoveItemKeyValueTags`, `RemoveItemPreview`, `AddContentDescriptor`, `RemoveContentDescriptor`, `SetRequiredGameVersions`, `SetItemContent`, `SetItemDescription`, `SetItemMetadata`, `SetItemPreview`, `SetItemTags`, `SetItemTitle`, `SetItemUpdateLanguage`, `SetItemVisibility`, `UpdateItemPreviewFile`, `UpdateItemPreviewVideo`, `GetItemUpdateProgress`, `SubmitItemUpdate` | an update handle from `StartItemUpdate` first | none: no update handle is created |
  | `AddAppDependency`, `AddDependency`, `DeleteItem`, `DownloadItem`, `GetAppDependencies` (both), `GetItemDownloadInfo`, `GetItemInstallInfo`, `GetItemState`, `GetUserItemVote`, `RemoveAppDependency`, `RemoveDependency`, `RequestUGCDetails`, `SetUserItemVote`, `SubscribeItem`, `UnsubscribeItem`, `MarkDownloadedItemAsUnused` | a `PublishedFileId_t` first | 77, if H5 shows that its `rdx` is the item ID of the `SteamUGCDetails_t`: result 0 fits `GetItemInstallInfo` (false: "The workshop item is not installed"; its `char *` in `r9` fits the buffer 9 also writes), `GetItemDownloadInfo` (false), `GetItemState` (0, `r8`/`r9` leftovers), `DownloadItem`, `MarkDownloadedItemAsUnused` and the `bool` `GetAppDependencies` (false), and the call-handle functions only if 0 is `k_uAPICallInvalid` (the page names the constant, not its value) |
  | `AddItemToFavorites`, `RemoveItemFromFavorites`, `CreateItem` | an app ID first | none (`rdx` of 77 differs per item) |
  | `SetItemsDisabledLocally`, `SetSubscriptionsLoadOrder`, `StartPlaytimeTracking`, `StopPlaytimeTracking`, `GetSubscribedItems`, `GetDownloadedItems` | an array first | none |
  | `GetNumSubscribedItems`, `GetNumDownloadedItems`, `StopPlaytimeTrackingForAllItems`, `SuspendDownloads`, `ShowWorkshopEULA`, `GetWorkshopEULAStatus`, `BInitWorkshopForGameServer` | one simple argument or none | none of VPet's positions; Pixel Puzzles' 74, below |

- **Candidates:** 2 `CreateQueryAllUGCRequest`, 4 `SendQueryUGCRequest`,
  5 and 9 `GetQueryUGCResult` and `GetQueryUGCPreviewURL` (or metadata or
  children), 12 `GetQueryUGCStatistic`, 77 a function taking a
  `PublishedFileId_t` that returned false or 0.

### `STEAMUGC_INTERFACE_VERSION020` position 74 (Pixel Puzzles)

One call 68 ms after start, directly after the interface was asked for:
`rdx` 1, `r8` and `r9` values that are not addresses, result 0. Of the
page's functions it fits `GetNumSubscribedItems(true)` (0 items),
`SuspendDownloads(true)` (no result; a leftover 0), `GetNumDownloadedItems`
(0), `ShowWorkshopEULA` (false), `StopPlaytimeTrackingForAllItems` and
`GetWorkshopEULAStatus` (if 0 is the invalid call handle), and every
function in the table above that takes a handle or item ID and returns
false for 1, which no call created. No candidate stands out, and the call
is the game's only one of this interface, so nothing later in the log
tells them apart. **No candidate, no experiment.** The number of
subscribed items is account data, so no read is planned either.

### `SteamUtils010` positions 11 and 13 (VPet-Simulator)

- **Recorded:** 11 with `rdx` a call handle returned by
  `STEAMUGC_INTERFACE_VERSION020` 4, `r8` a stack address, `r9` changing
  (20 different values in 50 calls); results 0, then 1. Directly after the
  11 that returned 1, one call of 13 with the same call handle, `r8` a heap
  address, `r9` the same value in all 36 calls; result 1. No 11 with that
  handle follows.
- **Every function of the page:** three take a `SteamAPICall_t`:
  `IsAPICallCompleted(handle, bool *pbFailed)` (`bool`, "true if the API
  Call is valid and has completed"), `GetAPICallResult(handle, void
  *pCallback, int cubCallback, int iCallbackExpected, bool *pbFailed)`
  (`bool`; "it copies the callback into pCallback") and
  `GetAPICallFailureReason(handle)` (`ESteamAPICallFailure`: -1 none, 0
  Steam gone, 1 network failure, 2 invalid handle, 3 mismatched callback).
  The other 35 (`BOverlayNeedsPresent`, `CheckFileSignature`,
  `FilterText`, `GetAppID`, `GetConnectedUniverse`, `GetCSERIPPort`,
  `GetCurrentBatteryPower`, `GetEnteredGamepadTextInput`,
  `GetEnteredGamepadTextLength`, `GetImageRGBA`, `GetImageSize`,
  `GetIPCCallCount`, `GetIPCountry`, `GetSecondsSinceAppActive`,
  `GetSecondsSinceComputerActive`, `GetServerRealTime`,
  `GetSteamHardwareDefaultConfig`, `GetSteamUILanguage`, `InitFilterText`,
  `IsOverlayEnabled`, `IsRunningOnSteamHardware`, `IsRunningUnderProton`,
  `IsSteamChinaLauncher`, `IsSteamInBigPictureMode`, `IsSteamRunningInVR`,
  `IsSteamRunningOnSteamDeck`, `IsVRHeadsetStreamingEnabled`,
  `SetGameLauncherMode`, `SetOverlayNotificationInset`,
  `SetOverlayNotificationPosition`, `SetVRHeadsetStreamingEnabled`,
  `SetWarningMessageHook`, `ShowGamepadTextInput`,
  `ShowFloatingGamepadTextInput`, `StartVRDashboard`) take no call handle;
  positions 5, 6, 9 and 14 are already confirmed as four of them.
- **Fits:** 11 `IsAPICallCompleted` (polled until true), 13
  `GetAPICallResult` (once, after completion, with one size for one call
  result type). Swapped, `GetAPICallResult` would get a different
  `cubCallback` for the same call result type in nearly every call.
- **Residual judgement (for the review):** the 35 functions without a call
  handle are ruled out only because `rdx` is exactly the call handle the
  game got a moment before, which makes it an argument, not a leftover.
  `GetAPICallFailureReason` for 11 is ruled out only by the sequence (0,
  0, 1 as "Steam gone, Steam gone, network failure" followed by a
  successful fetch is not credible), not by a value. So 11 can only be
  **narrowed**. 13 is decided by reading the call result (T13; ADR 0056
  allows the read): only `GetAPICallResult` copies it.

### `SteamUser023` position 12 (VPet-Simulator)

- **Recorded:** once, 90 ms after start; `rdx` a stack address, `r8` a
  32-bit value above 0x10000000, `r9` a heap address; the result a number
  from 11025 to 48000 (not written here, as in experiment 18), equal to
  the value `SteamUser020` position 12 returned in Cave Crawlers' run of
  experiment 18.
- **Every function of the page, by shape** (the list of experiment 18,
  re-read for version 023): the `bool` functions (`BIsBehindNAT`,
  `BIsPhoneIdentifying`, `BIsPhoneRequiringVerification`,
  `BIsPhoneVerified`, `BIsTwoFactorEnabled`, `BLoggedOn`,
  `BSetDurationControlOnlineState`, `GetEncryptedAppTicket`,
  `GetUserDataFolder`) are ruled out by the value (not 0 or 1);
  `GetHSteamUser` by comparing with the user handle; `GetGameBadgeLevel`
  by the page's limits (5 and 1); `GetSteamID` by the upper 32 bits being
  zero and the range; the call-handle functions (`GetDurationControl`,
  `RequestEncryptedAppTicket`, `RequestStoreAuthURL`) because the call
  handles in this same log have upper bits set. `GetVoiceOptimalSampleRate`
  ("the native sample rate of the Steam voice decoder"; `DecompressVoice`:
  "The decoder supports any sample rate from 11025 to 48000") fits.
- **Residual judgement (for the review):** as in experiment 18 for
  `GetPlayerSteamLevel`, the enum results (`BeginAuthSession`,
  `DecompressVoice`, `GetAvailableVoice`, `GetVoice`,
  `UserHasLicenseForApp`), `InitiateGameConnection` and the functions
  without a result (`AdvertiseGame`, `CancelAuthTicket`,
  `EndAuthSession`, `StartVoiceRecording`, `StopVoiceRecording`,
  `TerminateGameConnection`, `TrackAppUsageEvent`). New for 023, because
  `rdx` is a valid address here: `GetAuthSessionTicket(pTicket,
  cbMaxTicket, pcbTicket, …)` and `GetAuthTicketForWebApi` return an
  `HAuthTicket`. They are ruled out only because a ticket handle equal to
  the decoder rate another game got is not credible, and because `r8`
  would be a ticket buffer of more than 256 MB (the page: "Typically a
  buffer size of 1024 will be sufficient"). Nothing is read: a read near a
  ticket function is outside ADR 0043. So a match records 12 as
  **narrowed**, like 020.

### `STEAMREMOTESTORAGE_INTERFACE_VERSION016` positions 0, 18 and 19 (VPet-Simulator)

- **Recorded:** every 600 s (the first time 612 s after start), on a new
  thread each time: 18 (no argument used; result N), then for i = 0 … N-1
  one call of 19 (`rdx` = i, `r8` a stack address, `r9` small; the result
  an address), with 18 called again before each 19 and once more at the
  end, then one call of 0 (`rdx` a text, a different one in each of the 19
  calls, `r8` a heap address, `r9` a size of about 4 KB; result 1). N was
  0 before the first 0 call and grew by one after each, as far as the log
  shows (the logging limit cuts 18 and 19 after the ninth sequence). These
  are the game's own saves through the official client, like the stats
  stores of experiment 25.
- **Every function of the page against the shapes:**

  | Functions (page) | Shape on the page | Fits |
  | --- | --- | --- |
  | `FileWrite` | file, data, `int32` size; `bool` ("Creates a new file, writes the bytes to the file") | 0 |
  | `FileWriteAsync` | file, data, `uint32` size; `SteamAPICall_t` | 0 by its arguments; ruled out under an assumption that experiment 26 checks in the same log: this client's call handles have non-zero upper 32 bits (U4), while 0 returns 1 with upper bits zero (R0) |
  | `FileRead` | file, buffer, size; `int32` bytes read | 0 by its arguments; ruled out by R18 and H19 (no new file) and by the result 1 with a size of about 4 KB |
  | `FileReadAsync` | file, offset, size; call handle | not 0: `r8` is an address, not an offset |
  | `FileDelete`, `FileExists`, `FileForget`, `FilePersisted`, `GetFileSize`, `GetFileTimestamp`, `GetSyncPlatforms`, `FileShare`, `FileWriteStreamOpen` | a file name only | 0 by the text; ruled out by R18 and H19 (none creates a file of size `r9`) |
  | `SetSyncPlatforms` | file, `ERemoteStoragePlatform`; `bool` | 0 by the text; ruled out by R18 and H19 |
  | `PublishWorkshopFile`, `PublishVideo`, `UGCDownloadToLocation` | two texts, an enum or a handle first | not 0: `r8` is not a text, or `rdx` is a text where they take an enum or handle |
  | `GetFileCount` | none; `int32` ("Used for enumeration with `GetFileNameAndSize`") | 18 |
  | `GetCachedUGCCount`, `GetLocalFileChangeCount` | none; `int32` | 18 by shape; not ruled out by any prediction, only by judgement: the page's example bounds the `GetFileNameAndSize` loop with `GetFileCount`, and local file changes are changes Steam made ("have already been made to local files"), not the game's writes; so 18 can only be narrowed |
  | `BeginFileWriteBatch`, `EndFileWriteBatch`, `IsCloudEnabledForAccount`, `IsCloudEnabledForApp`, `GetQuota` | none or two pointers; `bool` | not 18: results above 1 |
  | `GetFileNameAndSize` | `int` index, `int32 *` size; `const char *` | 19 |
  | `GetLocalFileChange` | index, two enum pointers; `const char *` | not 19: its third argument is a pointer and `r9` was small in every call; and H19 (it writes an enum, not a size) |
  | `GetCachedUGCHandle` | `int32`; `UGCHandle_t` | 19 by its first argument; ruled out by H19 (it writes nothing at `r8`) |
  | `SetCloudEnabledForApp`, `FileWriteStreamCancel`, `FileWriteStreamClose`, `FileWriteStreamWriteChunk`, `FileReadAsyncComplete`, `GetUGCDetails`, `GetUGCDownloadProgress`, `UGCDownload`, `UGCRead`, `CommitPublishedFileUpdate`, `CreatePublishedFileUpdateRequest`, `DeletePublishedFile`, `EnumeratePublishedFilesByUserAction`, `EnumeratePublishedWorkshopFiles`, `EnumerateUserPublishedFiles`, `EnumerateUserSharedWorkshopFiles`, `EnumerateUserSubscribedFiles`, `GetPublishedFileDetails`, `GetPublishedItemVoteDetails`, `GetUserPublishedItemVoteDetails`, `SetUserPublishedFileAction`, `SubscribePublishedFile`, `UnsubscribePublishedFile`, `UpdatePublishedFileDescription`, `UpdatePublishedFileFile`, `UpdatePublishedFilePreviewFile`, `UpdatePublishedFileSetChangeDescription`, `UpdatePublishedFileTags`, `UpdatePublishedFileTitle`, `UpdatePublishedFileVisibility`, `UpdateUserPublishedItemVote` | a bool, a stream, UGC or published-file handle, an enum, a start index or a Steam ID first | none: no such handle was handed out, 0's `rdx` is a text, and 18 and 19 are explained above |

- **Candidates:** 0 `FileWrite`, 18 `GetFileCount`, 19
  `GetFileNameAndSize`.

### `STEAMSCREENSHOTS_INTERFACE_VERSION003` position 3 (HoloCure, Pixel Puzzles)

- **Recorded:** once, at start (73 ms in HoloCure's reference run, 68 ms in
  Pixel Puzzles), directly after the interface was asked for; `rdx` with
  lowest byte 1, `r8` and `r9` not addresses; the result an address in a
  program module (lowest byte neither 0 nor 1, upper bits set). No other
  position of the interface is called.
- **Every function of the page:** `IsScreenshotsHooked`, `SetLocation`,
  `TagPublishedFile`, `TagUser` return `bool` (ruled out: the lowest
  result byte is not 0 or 1); `AddScreenshotToLibrary`,
  `AddVRScreenshotToLibrary`, `WriteScreenshot` return a `ScreenshotHandle`
  (ruled out by the upper 32 bits, under the assumption of experiment 24
  on 32-bit results; their first argument would also be a pointer, which
  `rdx` is not); `HookScreenshots(bool bHook)` and `TriggerScreenshot()`
  return nothing, so the result is a leftover. `HookScreenshots` fits
  `rdx` (true: "the ScreenshotRequested_t callback will be sent if the
  user presses the hotkey"); `TriggerScreenshot` ignores `rdx` and
  "Triggers a ScreenshotReady_t callback" (not hooked: "when the screenshot
  has been saved and added to the library").
- **Candidate:** `HookScreenshots` (true) or `TriggerScreenshot`.
- **Residual judgement (for the review):** the page gives no callback
  numbers, so `TriggerScreenshot` can only be argued against by the absence
  of a callback number that games without this interface never get (D
  below), assuming the screenshot callback would arrive within 10 s and has
  a number of its own. That is why a match records **narrowed**, not
  confirmed.

### `SteamFriends017` position 0 (VPet-Simulator)

Four calls in VPet, no argument used as a text, the result a heap address
(four different ones), three of them directly before or after
`SetRichPresence` (43). This fits both candidates of loop iteration 9a
(`GetPersonaName`, `ClearRichPresence`) and tells them apart no better
than the five reference games: the result text would, but for
`GetPersonaName` it is the account's persona name, which ADR 0043 keeps
out of `READS`. ADR 0056 now lets `rebornd` compare the persona name in a
shadow session and log only match or mismatch; that needs a new shadow
entry in the proxy and in `rebornd` (code in `crates/`), so it is left to
a later plan. **No experiment here.**

### Experiment 26 (planned 2026-11-22, before the runs)

**Needs READS** (`crates/shim-observe`; added by the main session before
the run, not by this plan's branch):

- `("STEAMUGC_INTERFACE_VERSION020", 5, Read::OutputBytes("r9"))` (ADR
  0053): per the page the candidates write a `SteamUGCDetails_t` (its first
  fields: item ID, `EResult`, file type; the owner's Steam ID comes far
  behind, after the title and description arrays), a preview URL,
  developer metadata or child item IDs. Public Workshop data; no candidate
  hands back a ticket, token, password or account identifier.
- `("STEAMUGC_INTERFACE_VERSION020", 9, Read::OutputBytes("r9"))` (ADR
  0053): the same candidates, the same reason.
- `("STEAMREMOTESTORAGE_INTERFACE_VERSION016", 19, Read::OutputBytes("r8"))`
  (ADR 0053): the candidates write a file size (`GetFileNameAndSize`), an
  enum (`GetLocalFileChange`) or nothing (`GetCachedUGCHandle`). No account
  data.
- `("SteamUtils010", 13, Read::OutputBytes("r8"))` (ADR 0056 decision 1:
  the proxy may read call results): the first 16 bytes of the call result
  `GetAPICallResult` copies. In VPet that is a `SteamUGCQueryCompleted_t`
  (query handle, `EResult`, result count). Other games' call results at
  this position may name a user; as ADR 0056 says, such values never go
  into `docs/shim/`, only match or mismatch.

The raw logs, with the Workshop item IDs, preview URLs and save file
names they hold, stay on the recorder's computer.

**Run:** VPet-Simulator (1920960) with `tools/shim/run.sh 1920960`, after
the four READS entries are in the proxy.

- The official client shows its launch-options dialog first; the main
  session chooses "VPet spielen" there, as in experiment 25 (ADR 0049's
  clause for the Play button of a game the test account owns).
- No input in the game.
- VPet saves every 600 s (the first time at about 612 s in experiment
  25), and R18 and H19 need two complete save sequences, so the game runs
  about 27 minutes (two saves, at about 10 and 20 minutes, plus margin).
  Then the main session asks the maintainer to close VPet from the
  notification area (a close request leaves it running there; no forced
  kill, ADR 0044), and runs the script after it exited.
- Only calls up to 1 800 000 ms (30 minutes) after the proxy loaded are
  evidence; the script leaves later ones out, so a late close does not
  change the result.
- The saves are the game's own (`FileWrite` through the official client),
  as in experiment 25; nothing is written on Reborn's initiative.

**Risk, accepted beforehand:** two fully logged save sequences may not
happen:

- the test account's VPet cloud already holds the files of experiment 25
  (about 20), so N starts near 20, and two sequences take about 2N + 3
  logged calls of 18 out of the 50 the proxy logs; with N above 23 the
  second sequence falls past the logging limit;
- VPet may enumerate its cloud files at start (a sequence before the first
  save, which then has a different shape), or rotate its backups (delete
  old saves, so N does not grow by one); the experiment 25 log shows
  neither, but it started with no cloud files.

In each of these cases R18 or H19 mismatch, and 0, 18 and 19 stay
candidates. The outcome is recorded as it is; the logging limit is not
raised and the run is not repeated with other settings for this plan.

**Predictions** (`tools/shim/experiments/026_vpet_workshop_cloud.py`, one
log; U = `STEAMUGC_INTERFACE_VERSION020`, T = `SteamUtils010`, S =
`SteamUser023`, R = `STEAMREMOTESTORAGE_INTERFACE_VERSION016`; only calls
up to 1 800 000 ms, and of those only up to the 50th of each position):

- U2: U 2 is called; every call has `rdx` in 0..21 (`EUGCQuery`), `r8` in
  0..12 (`EUGCMatchingUGCType`), the low 32 bits of `r9` the game's app ID,
  and a new, non-zero result with upper 32 bits zero.
- U4: every U 4 passes the result h of the latest U 2 before it, with no
  other U call in between; every result has non-zero upper 32 bits; no U
  call other than this one U 4 passes h before the first U 5 with h.
- T: for every call handle A from U 4 (up to the logging limit of T 11 and
  T 13): T 11 and T 13 with A come after that U 4, T 13 exactly once,
  after a T 11 with A that returned 1, and no T 11 with A after it; T 11
  results are 0 or 1, T 13 results 1; T 13 has one `r9`, at least 16, T 11
  at least two different ones.
- T13: after every checked T 13, at `r8`: bytes 0..8 are the handle h the
  U 4 that returned A was given (`m_handle`), bytes 8..12 are 1
  (`m_eResult`), bytes 12..16 (`m_unNumResultsReturned`) are at most 50 and
  at least the number of indexes U 5 is called with for h; in at least one
  call result they are above 16.
- U5: every U 5 and U 9 passes a U 2 handle whose query a checked T 13
  already fetched, and an index running 0, 1, 2, … per handle, at most 49;
  lowest result byte 1. For at least one handle the largest U 5 index is
  greater than `r8` of the U 2 that returned it.
- H5: after every U 5, bytes 8..12 at `r9` are 1 (`m_eResult`) and bytes
  0..8 (`m_nPublishedFileId`) equal `rdx` of the next U 77 for the same
  item; at least one such pair.
- H9: after every U 9, bytes 0..4 at `r9` are the text `http`.
- U12: every U 12 passes a U 2 handle, an index and a value in 0..12 in
  `r9`, lowest result byte 1; every fully logged item (all groups of calls
  per handle and index, except a last one that holds the 50th logged call)
  has exactly the 13 calls with `r9` 0, 1, … 12 in order; at least one such
  item.
- U77: every U 77 returns a lowest byte 0 and has the `r9` of the latest
  U 9.
- S12: S 12 is called once; the result is from 11025 to 48000 with upper
  32 bits zero, not the user handle, and equal to `SteamUser020` position
  12's result in `observe-52912.log` (Cave Crawlers, experiment 18; read
  from the log folder as a reference; a missing file is a mismatch). No
  value is printed.
- R0: R 0 is called at least twice; each call has a text in `rdx` (a new
  one each time; compared, never printed), `r8` an address, 0 < `r9` <
  0x80000000, and a result with lowest byte 1 and upper 32 bits zero.
- R18: a save sequence is the R 18 and R 19 calls since the previous R 0
  (or the start) up to an R 0; it is fully logged if that R 0 is logged
  and comes before the 50th logged call of R 18 and of R 19. **Every**
  fully logged sequence has at least one R 18, the same N from all of
  them, and R 19 with 0 … N-1 in order; one that does not is a mismatch.
  At least two fully logged sequences follow each other, and N grows by
  one from each to the next.
- H19: for every such pair, one R 19 of the later sequence leaves the size
  `r9` of the R 0 that ended the earlier sequence in the first four bytes
  at `r8`; every R 19 of those sequences was read.

The script prints match or MISMATCH per prediction and "experiment 26:
match" only when all of them match. It rejects a log given twice, maps
the log to its game through `starts.log` (`observelog.app_of`), needs the
VPet log and rejects a log whose start (`observelog.start_of`) is earlier
than the plan commit (`PLAN_COMMITTED`, the local committer time of the
final plan commit on `loop/plan-13a`, set in a follow-up commit:
2026-11-22 19:14:46, commit `212f413` (`a4fb521` before the rebase, the
same committer time); the first plan time 18:57:22,
commit `80afe13`, is superseded). It prints only positions, counts and
match/MISMATCH.

**What a match confirms** (fixed now, before the run), for these
interface versions:

- U2 and U5: 2 `CreateQueryAllUGCRequest`. `CreateQueryUserUGCRequest`
  and `StartItemUpdate` are ruled out by the arguments (table),
  `CreateQueryUGCDetailsRequest` by U5 (more results than the 2 IDs it
  would have been given).
- U4, T, T13, U5 and H5: 4 `SendQueryUGCRequest`. The functions with the
  same shape (one item ID in, a call handle out: `SubscribeItem`,
  `UnsubscribeItem`, `DeleteItem`, `GetUserItemVote`, `RequestUGCDetails`,
  the call-handle `GetAppDependencies`; app ID and item ID in:
  `AddItemToFavorites`, `RemoveItemFromFavorites`) are ruled out because
  their call results, per the structs on the pages, do not start with the
  handle given, `k_EResultOK` and a count from 17 to 50
  (`RemoteStorageSubscribePublishedFileResult_t`,
  `RemoteStorageUnsubscribePublishedFileResult_t`, `DeleteItemResult_t` and
  `GetAppDependenciesResult_t` start with `EResult`; `GetUserItemVoteResult_t`
  and `UserFavoriteItemsListChanged_t` with an item ID, `EResult` and
  `bool` fields; `SteamUGCRequestUGCDetailsResult_t` with a
  `SteamUGCDetails_t`, whose bytes 12..16 are a file type of at most 16,
  `k_EWorkshopFileTypeMax`), and because nothing but this call is done with
  the handle before its 50 items are read (U4, U5).
- U5 and H5: 5 `GetQueryUGCResult` (it writes the item ID and `EResult` at
  the start of a `SteamUGCDetails_t`; the text and ID functions do not).
- U5, H5 and H9: 9 `GetQueryUGCPreviewURL` (it writes text starting with
  `http`; `GetQueryUGCResult` is 5; children are item IDs, not text; and
  metadata was not requested before the query was sent, which the page
  requires).
- U12: 12 `GetQueryUGCStatistic`: every fully logged item has exactly the
  13 `EItemStatistic` values, all true; the tag, key-value, preview and
  game-version functions would need exactly 13 entries for every item.
- T and T13: 13 `GetAPICallResult` (the only function of the page that
  copies the call result to the address it gets).
- R0, R18 and H19: 0 `FileWrite`, 19 `GetFileNameAndSize`. For 0, the file
  name functions, `SetSyncPlatforms` and `FileRead` are ruled out by R18
  and H19 (a new file of size `r9` appears); `FileWriteAsync` under an
  assumption checked in the same log: this client's call handles have
  non-zero upper 32 bits (U4 checks every `SendQueryUGCRequest` result),
  while R 0 returns 1 with upper bits zero (R0).

**What stays a candidate**, even with a match:

- 18: "narrowed: `GetFileCount` (experiment 26)". `GetCachedUGCCount` and
  `GetLocalFileChangeCount` have the same shape, and no prediction rules
  them out; only the page's example loop and the meaning of "local file
  changes" speak against them.
- 11: "narrowed: `IsAPICallCompleted` (experiment 26)" (residual judgement
  above: `GetAPICallFailureReason` is ruled out only by the sequence).
- 77: "narrowed: `GetItemInstallInfo`, `GetItemDownloadInfo`,
  `GetItemState` or another item-ID function returning false or 0
  (experiment 26)".
- S12: "narrowed: `GetVoiceOptimalSampleRate` (experiment 26)", as for
  `SteamUser020`.
- A prediction that mismatches leaves the positions it is named for above
  as candidates; the others are decided as listed.

### Experiment 27 (planned 2026-11-22, before the runs)

No `READS` or `PAYLOAD_LISTED` entry needed.

**Runs:** HoloCure - Save the Fans! (2420510) and Pixel Puzzles Ultimate
Jigsaw Puzzles (351030), one fresh log each with `tools/shim/run.sh`, each
to its first screen and a close request, no input. Pixel Puzzles did not
exit on the close request in experiment 25; the main session then asks the
maintainer to close it (no forced kill, ADR 0044).

**Predictions** (`tools/shim/experiments/027_screenshots_hook.py`, per
game, X = `STEAMSCREENSHOTS_INTERFACE_VERSION003`):

- A: X 3 is called exactly once; no other X position is called.
- B: its `rdx` has lowest byte 1.
- C: its result has a lowest byte other than 0 and 1 and non-zero upper 32
  bits.
- D: every callback number of a `Steam_BGetCallback` `wrote` line from the
  time of the call line of X 3 to 10 000 ms after it also occurs in a
  reference log of `tools/shim/games.json` (the M4 games and the extra
  entries) whose game never calls X (numbers outside that set are printed;
  callback numbers are not account data).

The script rejects a log given twice, maps each log to its game through
`starts.log`, needs one log of each game and rejects a log whose start is
earlier than `PLAN_COMMITTED` (the same time as for experiment 26).
"experiment 27: match" only when both games match A to D.

**What a match confirms:** nothing. A full match records X 3 as
**"narrowed: `HookScreenshots` (experiment 27)"**: A to C rule out the
seven functions with a result, D speaks against `TriggerScreenshot` only
under the residual judgement above. Any mismatch, of D or of A to C,
leaves the candidate unchanged: "`HookScreenshots` or
`TriggerScreenshot`". A new callback number in D is not taken as evidence
for `TriggerScreenshot`, because its number is not known from the page.

**Already seen** (experiments 26 and 27): run with the plan time not yet
set, on the experiment 25 logs (`observe-23624`, `observe-51312`).
Experiment 26: U2, U4, T, U5, U12, U77, S12, R0 and R18 match (two save
sequences fall within the first 30 minutes there); T13, H5, H9 and H19
mismatch (not logged: no `READS` entry yet). Experiment 27: A to D match
for Pixel Puzzles; HoloCure's reference run has no `starts.log` line, so
the script cannot take it. The predictions were written from these logs,
so they are not the test; only fresh runs after the plan commit are.

**Result of experiment 27** (agent runs by the main session after the
plan time 19:14:46; logs recorded by `run.sh`: `observe-63496` HoloCure,
`observe-55924` Pixel Puzzles Ultimate; Pixel Puzzles did not exit on the
close request and was closed by the maintainer with Alt+F4, no forced
kill): **match**, checked by the script.

```text
baseline: 20 reference logs without STEAMSCREENSHOTS_INTERFACE_VERSION003, 18 callback numbers
observe-63496.log (HoloCure - Save the Fans!) A: 1 calls of position 3, other positions [] -> match
observe-63496.log (HoloCure - Save the Fans!) B: lowest rdx byte 1 -> match
observe-63496.log (HoloCure - Save the Fans!) C: result neither a bool nor a 32-bit value -> match
observe-63496.log (HoloCure - Save the Fans!) D: callback numbers in the 10000 ms after the call not in the baseline: [] -> match
observe-63496.log (HoloCure - Save the Fans!): match
observe-55924.log (Pixel Puzzles Ultimate Jigsaw Puzzles) A: 1 calls of position 3, other positions [] -> match
observe-55924.log (Pixel Puzzles Ultimate Jigsaw Puzzles) B: lowest rdx byte 1 -> match
observe-55924.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C: result neither a bool nor a 32-bit value -> match
observe-55924.log (Pixel Puzzles Ultimate Jigsaw Puzzles) D: callback numbers in the 10000 ms after the call not in the baseline: [] -> match
observe-55924.log (Pixel Puzzles Ultimate Jigsaw Puzzles): match
experiment 27: match
```

As fixed beforehand, a match only narrows:
`STEAMSCREENSHOTS_INTERFACE_VERSION003` position 3 is recorded as
"narrowed: `HookScreenshots` (experiment 27)"; `TriggerScreenshot` is
argued against, not ruled out (the page gives no callback numbers).

**Result of experiment 26** (agent run by the main session after the
plan time 19:14:46; log `observe-44048` recorded by `run.sh`): **match**,
checked by the script. The official client showed its launch-options
dialog; the maintainer chose "VPet spielen" there themselves (the plan had
the main session do it; same button, so the run is unaffected). VPet did
not exit on the close request (it stays in the tray); the maintainer
closed it from its tray icon, no forced kill.

```text
observe-44048.log (VPet-Simulator) U2: 36 calls, arguments in the page's ranges and r9 the app ID, distinct handles -> match
observe-44048.log (VPet-Simulator) U4: 36 calls, 0 not sending the latest new handle as a 64-bit call, 0 other uses of a handle before its first 5 -> match
observe-44048.log (VPet-Simulator) T: 36 call handles (20 past the logging limit), 0 out of order, results 0/1 and 1: True/True, one size at 13: True, sizes at 11: 19 -> match
observe-44048.log (VPet-Simulator) T13: 16 call results, 0 not read, 0 without the handle, result 1 and a fitting count, 16 with a count above 16 -> match
observe-44048.log (VPet-Simulator) U5: 50 and 50 calls, 0 not on a completed query in index order or not true, 1 handles with more results than the r8 of their 2 -> match
observe-44048.log (VPet-Simulator) H5: 0 calls not read, 50 pairs with a following 77, 0 not matching -> match
observe-44048.log (VPet-Simulator) H9: 50 calls, 0 not read, 50 starting with the text http -> match
observe-44048.log (VPet-Simulator) U12: 50 calls, 0 out of range or not true, 3 of 3 fully logged items with exactly the 13 statistics -> match
observe-44048.log (VPet-Simulator) U77: 50 calls, 0 not false or not with the 9 buffer -> match
observe-44048.log (VPet-Simulator) S12: 1 calls, one value in the decoder's range equal to the reference run's (reference found: True) -> match
observe-44048.log (VPet-Simulator) R0: 2 calls, a new text, a buffer, a size and true in each -> match
observe-44048.log (VPet-Simulator) R18: 2 sequences, 2 fully logged, 0 of them out of shape, 1 following pairs, count +1 in each: True -> match
observe-44048.log (VPet-Simulator) H19: 1 pairs, 0 calls of 19 not read, 0 without the written size -> match
observe-44048.log (VPet-Simulator): match
experiment 26: match
```

As fixed beforehand, a match confirms, for these interface versions:
`STEAMUGC_INTERFACE_VERSION020` 2 `CreateQueryAllUGCRequest`, 4
`SendQueryUGCRequest`, 5 `GetQueryUGCResult`, 9 `GetQueryUGCPreviewURL`,
12 `GetQueryUGCStatistic`; `SteamUtils010` 13 `GetAPICallResult`;
`STEAMREMOTESTORAGE_INTERFACE_VERSION016` 0 `FileWrite`, 19
`GetFileNameAndSize`. Recorded as narrowed: `…VERSION016` 18
`GetFileCount`, `SteamUtils010` 11 `IsAPICallCompleted`, `STEAMUGC…020`
77 (an item-ID function returning false or 0) and `SteamUser023` 12
`GetVoiceOptimalSampleRate` (all "experiment 26").

## Shadow comparison for `SteamFriends017` position 0 (ADR 0056, planned, not run)

Position 0 was narrowed to `GetPersonaName` or `ClearRichPresence`
("Positions 0 and 44" above); experiment 33 matched and confirmed it as
`GetPersonaName` (experiment 33, under A1). ADR 0056 (decision 2) lets a shadow
comparison tell them apart; this section records the tool, **no run has
been made**, and no result is claimed.

- **What the proxy does** (`crates/shim-observe/src/proxy.rs`,
  `Shadow::PersonaName`): after the official client's call returns, on the
  game's thread, it reads the NUL-terminated bytes `rax` points to (at
  most 1024, in one readable memory region), hashes them with SHA-256 and
  drops them. Only the digest goes to `rebornd` over the shadow session
  (`ComparePersonaName`, `crates/shim-protocol`). The game always gets the
  official client's result.
- **What `rebornd` does** (`apps/rebornd/src/shim_server.rs`): only on a
  shadow session, it compares the digest with the SHA-256 of the
  account's persona name and answers only `matches`. The name comes from
  `CMsgClientAccountInfo` (EMsg 768, `persona_name`), which Valve sends
  unasked around logon (node-steam-user `components/account.js`,
  `ClientAccountInfo` handler); Reborn sends no request for it
  (`crates/cm/src/account_info.rs`, `Session::persona_name`). If it has
  not arrived, `rebornd` waits up to 5 seconds once per Valve session, on a
  task of its own so other questions on the connection are answered
  meanwhile, and refuses the answer if the shadow session ended during
  the wait. The messages are protocol 0.3; the proxy does not send them
  to a 0.2 `rebornd` (it logs why instead).
- **What is logged:** `shadow match`, `shadow mismatch`, `shadow mismatch
  (no text at the result)`, or `shadow: no Reborn answer (<reason>)`.
  Never the text or its digest: the call line of this position leaves out
  register texts, the return line shows only the address, and `READS`
  does not list it. A digest of a short name could be reversed by
  guessing, so it is treated like the name.
- **Reading a result:** a match means the returned text is the account's
  persona name, which fits `GetPersonaName` only (`ClearRichPresence`
  returns nothing, so `rax` would be a leftover). A mismatch does not
  confirm `ClearRichPresence` by itself: it could also mean Reborn's name
  differs (for example renamed during the run). An experiment plan with
  predictions is committed before the first run, as for every experiment.
- **Open before a run:** a recorded, redacted fixture of
  `CMsgClientAccountInfo` (`reborn-cli friends --record` now writes
  `account_info.bin` with the name replaced by `Player 1`), recorded by a
  person on the test account.
  Recorded since: `crates/cm/tests/data/account_info.bin` (2026-11-22,
  test account, `crates/cm/tests/data/README.md`).
- **First run:** experiment 33, match (end of this file).

## Top rows of the gap list (loop iteration 15a)

`python tools/shim/coverage.py` on `main` (2026-11-22, then 205 positions,
130 confirmed, before ADR 0056 added the extra games) put these unknown
positions first: `SteamClient020`/`021` 22,
`SteamUtils010` 34, `STEAMUSERSTATS_INTERFACE_VERSION013` 37,
`SteamClient023` 21, `SteamGameServer012` 0 and `SteamUtils009` 16. No
open pull request (`gh pr list`: #37, #39, #40, #41, #44 to #47) and no
section above plans any of them. The recordings are the reference runs of
`coverage.md` and every later `run.sh` log in the recorder's data folder
(raw logs stay there). Pages read on 2026-11-22:
<https://partner.steamgames.com/doc/api/ISteamClient> (31 functions),
<https://partner.steamgames.com/doc/api/ISteamUtils> (38 functions),
<https://partner.steamgames.com/doc/api/ISteamGameServer> (44 functions;
its constant `STEAMGAMESERVER_INTERFACE_VERSION` is the text
`SteamGameServer012`, the one both games ask for) and, for the call-result
structs, <https://partner.steamgames.com/doc/api/ISteamUserStats>.
Argument registers follow the Microsoft x64 convention (`rcx` the object,
then `rdx`, `r8`, `r9`, then the stack above 32 bytes of shadow space,
<https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention>), as
in experiment 7.

### `SteamClient020`/`021` 22 and `SteamClient023` 21: still no candidate

- **Recorded** (41 logs since iteration 5): one call each, about 100 ms
  after start, before any getter; `rdx` an address (heap or module
  range), `r8` 0x18, a heap address or 0x7ffffffffffffffc, `r9` varying;
  `rax` 0x7ffcead24550 in every log, the same value as `SteamUtils009` 16
  below (a void function's leftover look).
- **Page:** the void functions are `ReleaseUser` (pipe, user: `rdx` is
  an address, not a small handle), `SetLocalIPBinding` (`uint32`,
  `uint16`: `r8` is not always a port) and `SetWarningMessageHook`,
  already the candidate for 020/021 34 and 023 30, called in the same
  runs. Every other function returns a handle, a `bool`, a count or an
  object, or takes a text. Same result as iteration 5: **no candidate**;
  the new recordings change nothing.

### `SteamUtils010` 34: candidates, no separating experiment

- **Recorded:** Please, Touch The Artwork 2 (5 logs): 33 calls from about
  130 ms, about 30 ms apart (the proxy sees calls through the stand-in
  only until call 33 hands the game the real object), `rdx` a stack
  address, `r8` 1, `r9` 0xe; The Thief, the Witch, the Toad, and the
  Mushroom. (1 log): once, `rdx` and `r9` module addresses, `r8`
  0x15b970; HoloCure (4 logs): once after 1.3 to 3.1 s, `rdx` 1, `r8`
  0x7ffffffffffffffc, `r9` 0xd or 0x1d. Result 0 at every call.
- **Fit:** the arguments differ between games and look like leftovers, so
  the call most likely takes none. Every no-argument function of the page
  that can be false or 0 fits: `BOverlayNeedsPresent` (the page asks for
  polling about 33 times a second, which matches the interval in Please,
  Touch The Artwork 2 but is not proof), `IsOverlayEnabled` (false for a
  few seconds while the overlay loads), `IsSteamInBigPictureMode`,
  `IsSteamRunningInVR`, `IsVRHeadsetStreamingEnabled`,
  `IsSteamChinaLauncher`, `IsRunningUnderProton`,
  `IsSteamRunningOnSteamDeck`, `InitFilterText`, the counters
  `GetIPCCallCount`, `GetSecondsSinceAppActive`,
  `GetSecondsSinceComputerActive` and `GetEnteredGamepadTextLength`, the
  enums `IsRunningOnSteamHardware` and `GetSteamHardwareDefaultConfig`,
  and the void `StartVRDashboard`; HoloCure's `rdx` 1 also fits the
  one-argument void setters (`SetGameLauncherMode`,
  `SetVRHeadsetStreamingEnabled`, `SetOverlayNotificationPosition`).
- **No experiment:** on this computer all of them give 0 or false; only a
  change of client settings (overlay, Big Picture, VR) would separate
  them, and no proxy read helps a call without arguments. Left as not
  known.

### `STEAMUSERSTATS_INTERFACE_VERSION013` 37: narrowed by recorded call results

- **Recorded:** Bongo Cat (4 logs): once, after position 15
  (`RequestUserStats`), `rdx` 1, `r8` 0; Coin Maker Simulator (3 logs):
  every 15 s, `rdx` 0. The result is a 64-bit value that the game then
  passes to `Steam_GetAPICallResult` with `r9` 16 (result 1); in the two
  logs with 703 payloads (one per game, experiment 22) every finished
  position-37 call has callback 1112 and size 16. No call has a text argument.
  In Coin Maker, position 39 follows each result with a stat name and a
  stack address.
- **Fit:** of the page's `SteamAPICall_t` functions, those whose
  call-result struct has 16 bytes under natural alignment (which
  experiment 21 found for `UserStatsReceived_t`, 24 bytes) are
  `RequestGlobalStats` (`int` days, at most 60;
  `GlobalStatsReceived_t`: `uint64` game ID, `EResult`),
  `RequestGlobalAchievementPercentages` (no argument;
  `GlobalAchievementPercentagesReady_t`, the same two fields),
  `FindLeaderboard` and `FindOrCreateLeaderboard` (a name first;
  `LeaderboardFindResult_t`: handle, `uint8`) and `AttachLeaderboardUGC`
  (two handles; `LeaderboardUGCSet_t`: `EResult`, handle).
  `UserStatsReceived_t` (24), `LeaderboardScoresDownloaded_t` (24),
  `LeaderboardScoreUploaded_t` (32) and `NumberOfCurrentPlayers_t` (8) do
  not have 16 bytes, and no call has the name the two leaderboard finders
  take. Recorded as **narrowed: `RequestGlobalStats`,
  `RequestGlobalAchievementPercentages` or `AttachLeaderboardUGC`**, no
  experiment yet. Separating them needs the call-result bytes of
  `Steam_GetAPICallResult` (a game ID first for the two global calls, a
  result code first for `AttachLeaderboardUGC`; ADR 0056 decision 1 allows
  the read, but the proxy has no read for entry points yet), and the two
  global calls share one layout; left to a later plan.

### `SteamUtils009` 16: candidate `SetWarningMessageHook`

- **Recorded** (Gravitas, `SteamClient018`, 8 logs; Dark Deception,
  `SteamClient019`, 11 logs; every run the same): Gravitas calls it twice,
  once on each `SteamUtils009` object (pipe 1 at about 75 ms right after
  `GetAppID`, pipe 2 at about 135 ms), with the same `rdx`; Dark
  Deception does the same and then calls it a third time on the pipe-1
  object with another `rdx`. `rdx` lies where Windows loads program
  modules (upper bits 0x7ff6 or 0x7ff7), with the same low 16 bits in
  every run of a game (0x4760 in Gravitas; 0xe150, then 0xee50 in Dark
  Deception) and no text behind it; `r8` a heap address or
  0x7ffffffffffffffc, `r9` 0x1a, 2 or 0xd. `rax` is 0x7ffcead24550 at
  every call.
- **Every function of the page against the recorded shape:**

  | Functions (page) | Shape | Ruled out by |
  | --- | --- | --- |
  | `SetWarningMessageHook` | a function pointer; void | fits (U1 to U3) |
  | `SetGameLauncherMode`, `SetVRHeadsetStreamingEnabled` (`bool`), `SetOverlayNotificationPosition` (enum), `SetOverlayNotificationInset` (two `int`), `GetImageSize`, `GetImageRGBA` (`int` first), `FilterText`, `ShowGamepadTextInput`, `ShowFloatingGamepadTextInput` (enum first) | a 32-bit or smaller first argument | U1 under A1 (`rdx` has non-zero upper bits) |
  | `CheckFileSignature` | a file name; call handle | U1 (no text at `rdx`) |
  | `GetAPICallResult`, `IsAPICallCompleted`, `GetAPICallFailureReason` | a call handle; `bool` or enum | U3 under A1 |
  | `GetCSERIPPort`, `GetEnteredGamepadTextInput` | output pointers; `bool` | U3 under A1 |
  | `BOverlayNeedsPresent`, `InitFilterText`, `IsOverlayEnabled`, `IsRunningUnderProton`, `IsSteamChinaLauncher`, `IsSteamInBigPictureMode`, `IsSteamRunningInVR`, `IsSteamRunningOnSteamDeck`, `IsVRHeadsetStreamingEnabled` (`bool`); `GetConnectedUniverse`, `GetSteamHardwareDefaultConfig`, `IsRunningOnSteamHardware` (enum); `GetEnteredGamepadTextLength`, `GetIPCCallCount`, `GetSecondsSinceAppActive`, `GetSecondsSinceComputerActive`, `GetServerRealTime` (`uint32`) | no arguments; 32-bit or smaller result | U3 under A1; also U2 under A2 |
  | `GetAppID`, `GetCurrentBatteryPower` | no arguments | confirmed at positions 9 and 14 (experiment 15) |
  | `GetIPCountry`, `GetSteamUILanguage` (a text), `StartVRDashboard` (void) | no arguments | U2 under A2 only |

- Dark Deception's second hook on the pipe-1 object fits the page: a hook
  set later replaces the earlier one.

### `SteamGameServer012` 0: candidate `InitGameServer`

- **Recorded** (the same 19 logs): the first call on the
  `SteamGameServer012` object, right after `SteamClient018`/`019` 7
  (narrowed: `SetLocalIPBinding`, here with port 7778), 3
  (`CreateLocalUser`), 6 (`GetISteamGameServer`) and `GetAppID` on the
  pipe-2 `SteamUtils009` object: `rdx` 0, `r8` 0x1e61 (7777), `r9` 0x6987
  (27015) in every run of both games; result 1, except 0 in Gravitas's
  reference run `observe-496`. The only later call on the object is 7
  (Dark Deception) or 8 (Gravitas) at close.
- **Fit:** the page's `InitGameServer` takes an IP (`uint32`; the page
  names `INADDR_ANY` for all local addresses), the game port, the query
  port, server flags, the app ID of the game the server is for and a
  version text, and returns true if the server could bind the given
  address and ports. It is the only function on the page with more than
  four parameters (the next largest, `GetNextOutgoingPacket`,
  `HandleIncomingPacket` and `SendUserConnectAndAuthenticate`, have
  four), so its fifth to seventh arguments (counting `rcx`: flags, app
  ID, version text) are on the stack, which the recordings do not show
  yet.
- **Every other function of the page:** `BUpdateUserData`,
  `SendUserConnectAndAuthenticate`, `SetKeyValue` (a pointer in `r8`),
  `GetNextOutgoingPacket` and `GetAuthSessionTicket` (a pointer in `r9`)
  would have a value below 0x10000 where a pointer goes (the lowest 64 KiB
  are never mapped, as the proxy already assumes for texts); `GetSteamID`
  and `CreateUnauthenticatedUserConnection` return a `CSteamID`, which
  under the x64 convention comes back through a hidden pointer in `rdx`
  (here 0). For all 43, including `HandleIncomingPacket` (null data with
  7777 bytes), `RequestUserGroupStatus`, `BeginAuthSession`,
  `UserHasLicenseForApp`, the no-argument `BLoggedOn`, `BSecure`,
  `WasRestartRequested` and `GetPublicIP`, and the void setters, stack
  slots 6 and 7 are not arguments (for `HandleIncomingPacket`,
  `GetNextOutgoingPacket` and `SendUserConnectAndAuthenticate` slot 5 is
  their fourth page parameter; for the others slot 5 is not an argument
  either): G2 rules them out under A3.

### Experiment 31 (planned 2026-11-22, before the runs)

**Needs READS** (`crates/shim-observe`, ADR 0053 and 0058), added on this
plan's branch with the two read kinds of ADR 0058:

- `("SteamUtils009", 16, Read::Executable("rdx"))`: after the return the
  proxy logs `after rdx: executable (outside steamclient64)` (or `in
  steamclient64`, or `not executable`). Only the page protection is asked
  for (`VirtualQuery`); no byte at the address is read. The candidate
  passes a function pointer; a yes or no about page protection carries no
  account data.
- `("SteamGameServer012", 0, Read::StackAppIdAndText)`: the proxy logs
  only `stack: slot 6 low 32 bits <number>, slot 7 text yes|no` (`not
  readable` for a slot outside readable memory), taken as the call
  started. Slot 5, the value of slot 7 and any text are never logged;
  addresses found on the stack are never followed for logging (slot 7 is
  looked at only to answer yes or no, with `VirtualQuery`, the region's
  end and `checked_add` bounding every step). For the candidate, slot 6 is
  the app ID. If the meaning were another, slot 6 could be leftover stack,
  at worst the low half of the account's Steam ID: the script only
  compares it with the app ID and prints match or mismatch, and no value
  goes into `docs/shim/`. The first version of this plan read slots 5 to 7
  in full and the text behind them; the review pass rejected that, and the
  maintainer chose this narrowed read (ADR 0058). Raw logs stay local.

**Assumptions:** A1, a `bool`, 8-, 16- or 32-bit argument or result
arrives with the upper 32 bits of its register zero, a `bool` as 0 or 1 in
the lowest byte (as in experiments 23 and 24; about the compiled code, not
from the pages). A2, a register the game did not set for the call does not
point into executable memory outside `steamclient64` at every call of
every run. A3, stack slots that are not arguments of the call do not hold
the game's app ID in slot 6 and a pointer to a text in slot 7 at the first
call of every run of both games.

**Predictions** (`tools/shim/experiments/031_hook_and_game_server.py`),
per game:

- U1: `SteamUtils009` 16 is called at least once; at every call `rdx` has
  non-zero upper 32 bits and no text behind it.
- U2: at every call the proxy logged `after rdx: executable (outside
  steamclient64)`.
- U3: every call returned, with non-zero upper 32 bits of `rax` and a
  lowest byte other than 0 and 1.
- G1: the first `SteamGameServer012` call is position 0, called exactly
  once; `rdx` has low 32 bits 0, `r8` and `r9` lie in 1..=0xffff and
  differ.
- G2: its stack line has slot 6 (low 32 bits) equal to the app ID
  `run.sh` started (`starts.log`) and `slot 7 text yes`.
- G3: its result is 0 or 1.

If U1 to U3 match in both games, `SteamUtils009` 16 is confirmed as
`SetWarningMessageHook` (under A1 and A2); if G1 to G3 match in both,
`SteamGameServer012` 0 is confirmed as `InitGameServer` (under A3). A
mismatch leaves the candidate as it is, with the mismatch noted here; a
mismatch of only U2 leaves "`SetWarningMessageHook`, `StartVRDashboard`,
`GetIPCountry` or `GetSteamUILanguage`".

The confirmations rest on these assumptions, so the entries must carry
them: `meanings.md`, `status.json` and the shim's comments will say
"`SetWarningMessageHook` (experiment 31, under A1 and A2)" and
"`InitGameServer` (experiment 31, under A3)".

Checked before the plan time on two earlier logs (Gravitas
`observe-59640`, Dark Deception `observe-62168`, script with the plan
time disabled): U1, U3, G1 and G3 match; U2 and G2 mismatch, as expected
without the new reads.

**Runs:** `tools/shim/run.sh 1067310` (Gravitas) and `tools/shim/run.sh
332950` (Dark Deception), one run each with the default wait (40 s after
Steam loaded, then the normal close request); both games closed normally
in every earlier `run.sh` run. Both calls happen in the first 200 ms, so a
longer run adds nothing. No input in the games is needed. The proxy must
be rebuilt from this branch first (`cargo build -p reborn-shim-observe`).
The script needs one log per game, started after the plan commit.

**Result of experiment 31** (agent runs by the main session after the
plan time 20:53:50, proxy built from the plan branch; logs recorded by
`run.sh`: `observe-59048` Gravitas, `observe-64816` Dark Deception; both
closed normally): **match**, checked by the script.

```text
observe-59048.log (Gravitas) U1: 2 calls of position 16, 0 with a small, missing or text rdx -> match
observe-59048.log (Gravitas) U2: 0 calls without the line 'after rdx: executable (outside steamclient64)' -> match
observe-59048.log (Gravitas) U3: 0 calls without a result of the leftover shape -> match
observe-59048.log (Gravitas) G1: 2 SteamGameServer012 calls, first is position 0: True, 1 calls of position 0 -> match
observe-59048.log (Gravitas) G2: slot 6 is the app ID: True, slot 7 points to a text: True -> match
observe-59048.log (Gravitas) G3: result 1 -> match
observe-64816.log (Dark Deception) U1: 3 calls of position 16, 0 with a small, missing or text rdx -> match
observe-64816.log (Dark Deception) U2: 0 calls without the line 'after rdx: executable (outside steamclient64)' -> match
observe-64816.log (Dark Deception) U3: 0 calls without a result of the leftover shape -> match
observe-64816.log (Dark Deception) G1: 2 SteamGameServer012 calls, first is position 0: True, 1 calls of position 0 -> match
observe-64816.log (Dark Deception) G2: slot 6 is the app ID: True, slot 7 points to a text: True -> match
observe-64816.log (Dark Deception) G3: result 1 -> match
experiment 31: match
```

As fixed beforehand: `SteamUtils009` 16 is confirmed as
"`SetWarningMessageHook` (experiment 31, under A1 and A2)" and
`SteamGameServer012` 0 as "`InitGameServer` (experiment 31, under A3)".

Now in the shim (`crates/shim/src/objects.rs`, `set_warning_message_hook`):
`SteamUtils009` 16 accepts the hook and returns nothing, as this
experiment confirmed (the game reads no result, U3). Not calling the hook
and not storing it is Reborn's choice, not a recorded behaviour: the shim
has no warning messages to pass on, and no recording shows what a hook
call would carry. No shadow-mode entry: there is no result to compare.
`SteamUtils010` 16 was never recorded and stays a stop.
`SteamGameServer012` 0 is not in the shim: the shim has no
`SteamGameServer…` object and no objects for the game server pipe
(experiment 24).

## Inventory results, remote storage and UGC rows (loop iteration 17a)

`python tools/shim/coverage.py` on `main` (2026-11-23, after #52 merged: 220 positions,
150 confirmed, 70 open). The top unknown rows (`STEAMUSERSTATS_INTERFACE_VERSION013`
3 and 1, `SteamClient020`/`021` 22, `SteamUtils010` 34, `SteamClient023`
21) were looked at in loop iterations 15a and 16a above; no new
recordings of them since. Experiment 33 (#52, merged: `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 15
and 1, `SteamFriends017` 0) and the open #53 (ADR 0059) do not work on
the rows below.
The recordings are the reference runs of `coverage.md` and every later
`run.sh` log in the recorder's data folder (raw logs stay there):
Cave Crawlers 15 logs, Bongo Cat 4, Cartapli 6, HoloCure 4. Pages read on
2026-11-23: <https://partner.steamgames.com/doc/api/ISteamInventory> (33
function headings, 36 signatures with the `SetProperty` overloads, 6
callbacks),
<https://partner.steamgames.com/doc/api/ISteamRemoteStorage> (59
functions, deprecated ones included) and
<https://partner.steamgames.com/doc/api/ISteamUGC> (in two parts; every
function up to `GetWorkshopEULAStatus`). The page order is alphabetical,
not the order of positions. Argument registers as in experiment 7
(Microsoft x64 convention). Values below 0x10000 are called small; a value
with non-zero upper 32 bits is called wide.

### `STEAMINVENTORY_INTERFACE_V003`: what is recorded

- **Cave Crawlers** (the same start in all 15 logs; the reference run
  also called 6 again at about 12 s): at about 1.1 s position 6
  (`rdx` a stack address; it writes a small handle there, experiment 14),
  then 21 with `rdx` 0, `r8` a stack address and `r9` small, result 0,
  then 20 with `rdx` 0xf, `r8` the same heap address position 6 had in
  `r8` and `r9` small, result 1. About 0.2 s later a 4702 callback (size
  1), and in the same millisecond two calls of 21: `rdx` 0, then `rdx` a
  heap address, both with the same stack address in `r8` and a heap
  address in `r9`, both result 1. Then a 4700 (size 8), a 4701 (size 4) and
  a 4700 again, then position 1 with the handle of 6.
- **Bongo Cat** (4 logs): at about 0.77 s, in this order: 11 (`rdx` a
  stack address, `r8` 8, `r9` an address in a module, result 1), 13 (`rdx`
  a stack address, `r8` a heap address, `r9` 2, result 1), 6 (writes a
  small handle), 26 (`rdx` 0x18, `r8` small, `r9` the same module address,
  a 64-bit result with wide upper bits). A 4702 at about 1 s, then a 4701
  and a 4700 (about 1.24 s), followed by 3 and 1 with the handle of 6; at
  about 1.39 s two more 4700s and, for two other small handles, 3, 1, 1, 3,
  5 each. Position 2 is called about 50 times with a handle, `r8` 0 and,
  in some calls, a property-like name in `r9` (`accountid`, `itemid`,
  `quantity`). If the game keeps running past about 60 s it calls 17 and
  18 once a minute, each followed by 3, 1 and 5 for one handle. In the one
  log with 703 payloads (`observe-42296`), the result of 26 came back in
  one 703 with size 8 (loop iteration 10a already noted the `r9` 8 of its
  `Steam_GetAPICallResult`).
- **Callbacks on the page**, fields as listed: `SteamInventoryResultReady_t`
  (`m_handle` `SteamInventoryResult_t`, `m_result` `EResult`),
  `SteamInventoryFullUpdate_t` (`m_handle`),
  `SteamInventoryDefinitionUpdate_t` (no fields),
  `SteamInventoryEligiblePromoItemDefIDs_t` (`EResult`, `CSteamID`, `int`,
  `bool`), `SteamInventoryStartPurchaseResult_t` (`EResult`, `uint64`,
  `uint64`), `SteamInventoryRequestPricesResult_t` (`EResult`,
  `m_rgchCurrency` given as `char`). Under A2 of experiment 32, with the
  handle and the `EResult` as 32 bits (A1): 8, 4, 1 (an empty struct),
  17 to 24, 20 to 24 and 5 to 8 bytes. So 4700 (size 8) and 4701 (size 4)
  are the only recorded numbers whose sizes fit `SteamInventoryResultReady_t`
  and `SteamInventoryFullUpdate_t`, and 4702 (size 1) fits only the struct
  with no fields; these are candidates by size, nothing more, until their
  bytes are seen. The page says of `SteamInventoryFullUpdate_t`:
  "Triggered when GetAllItems successfully returns a result which is newer
  / fresher than the last known result", and "The regular
  SteamInventoryResultReady_t callback will still be triggered immediately
  afterwards".

### Position 6: `GetAllItems`, separated by callback 4701

Experiment 14 left four candidates that write "a new result handle"
through `SteamInventoryResult_t *pResultHandle` and return true:
`GetAllItems`, `GrantPromoItems`, `TriggerItemDrop` and `AddPromoItem`.
Of these, the page ties `SteamInventoryFullUpdate_t` to `GetAllItems`
only. If the 4701 payload holds the handle position 6 wrote, and is
followed by a 4700 for the same handle, position 6 is `GetAllItems`
(under A6 below). Needs 4700 and 4701 in `PAYLOAD_LISTED`.

### Position 21 (Cave Crawlers): candidate `GetItemDefinitionIDs`

Shape: two pointer-sized arguments, `rdx` NULL in the first two calls and
a buffer in the third, `r8` the same stack address throughout; false
before the 4702, true after it. The page: `GetItemDefinitionIDs(
SteamItemDef_t *pItemDefIDs, uint32 *punItemDefIDsArraySize )` returns
false "if item definitions have not been loaded from the server", "If
`pItemDefIDs` is NULL then this will return the number of elements the
array needs to hold", and it should be called "in response to a
SteamInventoryDefinitionUpdate_t callback".

| Functions (page) | Ruled out by |
| --- | --- |
| `GetItemDefinitionIDs` | fits (C3, C4) |
| `GetResultItems`, `SerializeResult`, `GetResultItemProperty`, `GetResultStatus`, `GetResultTimestamp`, `CheckResultSteamID`, `DestroyResult` (a result handle first) | C4: the buffer `rdx` is wide (A1) |
| `GetItemPrice`, `GetItemDefinitionProperty` (an item definition first) | C4: wide `rdx` (A1) |
| `GetItemsWithPrices( pArrayItemDefs, pPrices, uint32 unArrayLength )` | C4: a wide `r9` (A1) |
| `GetEligiblePromoItemDefinitionIDs( CSteamID, pItemDefIDs, punItemDefIDsArraySize )` | C4: a non-zero `r9` below 0x10000 is no size pointer (A3) |
| the `pResultHandle` functions that return true always for a user (`AddPromoItem`, `AddPromoItems`, `ConsumeItem`, `DeserializeResult`, `GenerateItems`, `GetAllItems`, `GetItemsByID`, `GrantPromoItems`, `TransferItemQuantity`, `TriggerItemDrop`) | C3: the first call returns false; also C1 (no new result, A4) |
| `ExchangeItems`, `SubmitUpdateProperties` (also write a result handle) | C1: no 4700 for a handle position 6 did not write (A4) |
| `LoadItemDefinitions` (always true) | C3 (a false result) |
| `GetNumItemsWithPrices` (`uint32`), `SendItemDropHeartbeat`, `StartUpdateProperties`, `RequestPrices`, `RequestEligiblePromoItemDefinitionsIDs`, `StartPurchase`, `RemoveProperty`, `SetProperty` | C3: its result follows the 4702 (0 before, 1 after); for the handle-returning ones also not a call handle (A1); `RemoveProperty` and `SetProperty` need a name text at `r9`, and none was logged |

The last row rests on C3: a function whose page result does not depend on
loaded definitions would have to turn from 0 to 1 exactly at the 4702 in
every run. That is a timing argument, stated as such.

### Position 26 (Bongo Cat): candidate `RequestPrices`

A 64-bit result that comes back in a 703 of size 8. The page's
`SteamAPICall_t` functions are `RequestPrices()`,
`RequestEligiblePromoItemDefinitionsIDs( CSteamID )` and `StartPurchase(
pArrayItemDefs, punArrayQuantity, unArrayLength )`; their call results
are 5 to 8, 17 to 24 and 20 to 24 bytes (A2), so B2's size 8 leaves
`RequestPrices`. `StartUpdateProperties()` returns a
`SteamInventoryUpdateHandle_t`, not a call handle, and
`SendItemDropHeartbeat()` returns nothing (A5, with B1: no other call
returned the value). Every function with arguments: `rdx` 0x18 is no
pointer (A3) for those with a pointer first and no handle or item
definition worth a 64-bit result for the others (they return `bool`,
`uint32`, `EResult` or nothing; A1). `RequestPrices` "Returns a
SteamAPICall_t" with the call result `SteamInventoryRequestPricesResult_t`.

### Other inventory positions: candidates, no experiment

- **5** (Bongo Cat: a handle the game has just read in `rdx`, a result that
  looks like an address and is the same in every call, also returned by
  17): the page's functions that return nothing are `DestroyResult(
  resultHandle )` and `SendItemDropHeartbeat()`; `StartUpdateProperties()`
  returns a 64-bit handle. Every other function returns a `bool`, `uint32`
  or `EResult` (ruled out by the wide result, A1) or a call handle (no 703
  for it in `observe-42296`). Candidates: `DestroyResult`,
  `SendItemDropHeartbeat` or `StartUpdateProperties`. Nothing the proxy may
  read tells a void function from another.
- **11** (`rdx` a stack address, `r8` 8, `r9` a module address, result
  1): with a pointer first and a small second argument, `AddPromoItem` and
  `TriggerItemDrop`; with one argument (`r8` a leftover) `GrantPromoItems`;
  with none, `LoadItemDefinitions`, `GetNumItemsWithPrices`,
  `StartUpdateProperties` or `SendItemDropHeartbeat`. `GetAllItems` is
  position 6. The other functions need a pointer at `r8` or a handle in
  `rdx` (A1, A3). Telling the grant functions apart would need the
  server's answer; left alone.
- **13** (`rdx` a stack address, `r8` a heap address, `r9` 2, result 1):
  `AddPromoItems( pResultHandle, pArrayItemDefs, 2 )`, `GetItemsByID(
  pResultHandle, pInstanceIDs, 2 )`, `GetItemsWithPrices( pArrayItemDefs,
  pPrices, 2 )`, or a one- or no-argument call with leftovers
  (`GrantPromoItems`, `LoadItemDefinitions` and the others of 11).
  `ExchangeItems` returns false for a generate length other than 1 (the
  page) and `GenerateItems` would need a pointer at `r9`.
- **20** (Cave Crawlers: `rdx` 0xf, `r8` a leftover heap address, `r9`
  small, result 1): `LoadItemDefinitions()` ("always return true",
  triggers the 4702) fits, but Bongo Cat gets a 4702 without calling 20,
  so the 4702 after it does not separate it from `GetNumItemsWithPrices`,
  `StartUpdateProperties`, `SendItemDropHeartbeat`, `GetResultStatus(15)`,
  `GetItemPrice(15, …)` or `CheckResultSteamID(15, …)`. No separating
  read; left as a candidate.
- **2** (Bongo Cat; shape of `GetResultItemProperty( resultHandle,
  unItemIndex, pchPropertyName, pchValueBuffer, punValueBufferSizeOut )`):
  not planned. A read of what it writes could hand back an account ID (its
  `r9` text `accountid`), which is account data. Deferred: the
  conservative choice, decided by the agent under the maintainer's
  delegation of 2026-11-23 (ADR 0060); loop iteration 16a first raised it.
- **1** stays `GetResultItems` or `SerializeResult`; this plan adds
  nothing for it. 17 and 18 are not in the reference runs and are not
  planned.

### `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 21 and 22 (Cave Crawlers): no separating experiment

- **Recorded** (15 logs, the same order every time): at about 1.1 s,
  directly after position 13 (candidate `FileExists`, `FilePersisted` or
  `FileForget`) with the save name, 21 with `rdx` 0xf, `r8` a heap address
  and `r9` small, result 1; then 22 with `rdx` 0xf, `r8` the heap address
  later seen in `r8` of `STEAMINVENTORY_INTERFACE_V003` 6 and 20 (a
  leftover) and `r9` small, result 1; then 15 (`GetFileSize`) and 1
  (`FileRead`). `rdx` 0xf also comes in the inventory's 20, so it looks
  like a leftover too.
- **Fit:** the page's functions without parameters that return `bool` or
  `int32`: `IsCloudEnabledForAccount`, `IsCloudEnabledForApp`,
  `BeginFileWriteBatch`, `EndFileWriteBatch`, `GetFileCount`,
  `GetLocalFileChangeCount`, `GetCachedUGCCount`; with a small handle or
  index first and nothing that must point somewhere: `FileWriteStreamClose`,
  `FileWriteStreamCancel`, `FileWriteStreamWriteChunk` (`r8` a buffer),
  `UGCRead` (`r8` a buffer), `GetCachedUGCHandle` (a 64-bit handle back).
  `GetFileNameAndSize` and `GetLocalFileChange` return texts (a result of
  1 is no address); `GetQuota` needs a pointer at `rdx`; the
  `SteamAPICall_t` functions return wide values (experiment 23, C);
  functions with a file name first need a text at `rdx`.
- Nothing the proxy may read separates them: the results are 1, no
  argument is an output pointer, and telling the two cloud switches apart
  would mean changing the account's or the app's cloud setting. Left as
  not known.

### `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 22 (Cartapli): no separating experiment

- **Recorded** (6 logs): one call at about 95 ms, `rdx` 0x18, `r8` small
  and not the same in every log, `r9` an address in a module (the same pattern
  as leftovers in other interfaces), result 0.
- **Fit:** every no-parameter function above that can return 0 or false
  (`GetFileCount` is narrowed for position 18, experiment 26, so not this
  one), and the handle functions with a small first argument returning
  false or 0. No output pointer to read; left as not known.

### `STEAMUGC_INTERFACE_VERSION016` 67 (HoloCure): no separating experiment

- **Recorded** (4 logs, the same values): one call at about 0.1 s, `rdx`
  1, `r8` 0x7ffffffffffffffc, `r9` 0x1d, result 0.
- **Fit:** `GetNumSubscribedItems( bool )` and `GetNumDownloadedItems()`
  (0 items), `SuspendDownloads( bool )` (void), and the many functions with
  a query handle, update handle or `PublishedFileId_t` 1 first that return
  false or 0 for an unknown handle or item (`GetItemState`, `DownloadItem`,
  `MarkDownloadedItemAsUnused`, `ReleaseQueryUGCRequest`, the `Set…`
  query functions, and others). `r8` is no pointer in any process (it is
  not a canonical user address), so no read could add anything. Left as
  not known.

### Experiment 34 (planned 2026-11-23, before the runs)

**Needs `PAYLOAD_LISTED`** (`crates/shim-observe`, ADR 0050 and 0054),
added on this plan's branch: 4700 and 4701 (the first 64 bytes of their
payloads, which are 8 and 4 bytes). Why no candidate can carry a ticket, a
token, a password or a Steam ID: by size and position these are the
page's `SteamInventoryResultReady_t` (a result handle and an `EResult`)
and `SteamInventoryFullUpdate_t` (a result handle). If they were another
callback, 8 and 4 bytes are too few for a ticket, a token or a password,
but an 8-byte payload could hold a 64-bit Steam ID (possibly another
user's) and a 4-byte one an account ID. The listed bytes stay in the
local log, the script prints only match or mismatch, and `docs/shim/`
quotes no payload value. Listing them anyway was decided by the agent
under the maintainer's delegation of 2026-11-23 (ADR 0060). No
`READS` entry is added; the handle position 6 writes is read since
experiment 14, and 703 is listed since experiment 22.

**Assumptions:** A1 and A2 as in experiment 32. A3: a pointer a function
writes through is NULL or an address of at least 0x10000. A4: every
inventory result a call creates gets a 4700 while the game runs (the page:
it "is fired whenever an inventory result transitions from
k_EResultPending to any other completed state"). A5: a call handle in a
703 is the `SteamAPICall_t` of the call that created it; a leftover `rax`
of a void function or an update handle is not one, at least when no other
logged call returned that value. A6: 4701 fires only after `GetAllItems`,
as the page says of `SteamInventoryFullUpdate_t`. A7: 4700 and 4701 are
inventory callbacks, 4700 `SteamInventoryResultReady_t` and 4701
`SteamInventoryFullUpdate_t`. No page gives callback numbers; only the
sizes and the match of bytes 0..4 with a handle tie them to the
inventory, and a small handle value could match by chance. Bongo Cat,
where the 4701 has to pick the handle of 6 out of three live handles, is
the stronger evidence; Cave Crawlers has only one.

**Predictions** (`tools/shim/experiments/034_inventory_results.py`), by
group, each decided by its own game's log:

- Both groups (CC: Cave Crawlers, BC: Bongo Cat):
  - H1: position 6 is called; every call returns 1 and writes a small
    handle at `rdx`.
  - H2: at least one 4701; each has size 4, its bytes 0..4 are a handle a
    call of 6 wrote before it, and the next callback header is a 4700 for
    the same handle.
  - H3: every 4700 has size 8, and its bytes 0..4 are a handle the game
    then passes to position 1 or 3 (low 32 bits of `rdx`).
- Group CC:
  - C1: every 4700 is for a handle position 6 wrote.
  - C2: at least one 4702, each of size 1.
  - C3: position 21 is called before the first 4702 and after it; every
    call before returns exactly 0, every call after exactly 1; after the
    first 4702 a call with `rdx` 0 is followed directly by a call of 21
    with a non-zero `rdx` and the same `r8`.
  - C4: every non-zero `rdx` of 21 is wide; some call has a wide `r9`,
    and some call a non-zero `r9` below 0x10000.
- Group BC:
  - B1: position 26 is called; every result is wide and returned by no
    other logged call.
  - B2: for each result of 26 exactly one 703 has bytes 0..8 equal to it;
    all of them have size 8 and one number, which is not 1101.

**What a match confirms:** H1 to H3 matched in both games:
`STEAMINVENTORY_INTERFACE_V003` 6 `GetAllItems` (experiment 34, under A6),
callback 4701 `SteamInventoryFullUpdate_t` and 4700
`SteamInventoryResultReady_t` (under A7; handle at bytes 0..4; bytes 4..8, the
`EResult`, recorded, not predicted). CC matched: 21
`GetItemDefinitionIDs` (experiment 34, under A1, A3 and A4), and 4702 as
a candidate `SteamInventoryDefinitionUpdate_t` (by size only). BC
matched: 26 `RequestPrices` (experiment 34, under A1, A2 and A5). A group
that mismatches leaves its candidates as they are; the other group is
not affected. A mismatch of H2 in one game only is recorded as it is and
confirms nothing about 6.

Checked before the plan time on earlier logs (script functions called
directly, plan time and `starts.log` check bypassed): Cave Crawlers
`observe-58500` and `observe-752`: H1, C2, C3 and C4 match; H2, H3 and C1
mismatch (no 4700 or 4701 payloads yet, as expected). Bongo Cat
`observe-42296`: H1, B1 and B2 match, H2 and H3 mismatch (no payloads);
`observe-51224` and `observe-47280` (from before 703 payloads were
logged): H1 and B1 match, B2 mismatches. The predictions were written
from these logs, so they are not the test; only fresh runs after the plan
commit are.

**Runs:** one run each, started after the plan commit, with the proxy
built from this branch (`cargo build -p reborn-shim-observe`; a proxy
built from another branch has no 4700 or 4701 payloads):

- `tools/shim/run.sh 2143030` (Cave Crawlers). Its inventory calls and
  callbacks come by about 1.7 s.
- `tools/shim/run.sh 3419430` (Bongo Cat). Its calls and callbacks come by
  about 1.4 s.

Keep the default wait (40 s after Steam loaded): it is enough, and a
longer run lets Bongo Cat start its own 17 and 18 at about 60 s. No input in either
game; both closed on the close request in experiment 14. No inventory
call is asked for: whatever Bongo Cat's 11 and 13 do at start and, if it
still runs at about 60 s, its 17 and 18 are the game's own calls,
recorded in all four earlier runs (red line 4). The script needs one log per game; a game whose run fails
can be run again later, and only its group waits.

**Result of experiment 34** (agent runs by the main session after the
plan time 02:31:23, proxy built from the plan branch; logs recorded by
`run.sh`: `observe-45060` Cave Crawlers, `observe-27548` Bongo Cat; both
closed normally, no input): **mismatch** overall, checked by the script.

```text
observe-45060.log (Cave Crawlers) H1: 1 calls of 6, all true with a small handle written: True -> match
observe-45060.log (Cave Crawlers) H2: 1 of 1 callbacks 4701 with size 4, a handle of 6 and a 4700 for it next -> match
observe-45060.log (Cave Crawlers) H3: 1 of 2 callbacks 4700 with size 8 and a handle read later by 1 or 3 -> MISMATCH
observe-45060.log (Cave Crawlers) C1: 1 of 2 callbacks 4700 for a handle of 6 -> MISMATCH
observe-45060.log (Cave Crawlers) C2: 1 callbacks 4702, all size 1: True -> match
observe-45060.log (Cave Crawlers) C3: 1 calls of 21 before the first 4702 (all false: True), 2 after (all true: True), NULL-then-buffer pair: True -> match
observe-45060.log (Cave Crawlers) C4: buffers wide: True, a wide r9: True, a small non-zero r9: True -> match
observe-45060.log (Cave Crawlers) group CC: MISMATCH
observe-27548.log (Bongo Cat) H1: 1 calls of 6, all true with a small handle written: True -> match
observe-27548.log (Bongo Cat) H2: 1 of 1 callbacks 4701 with size 4, a handle of 6 and a 4700 for it next -> match
observe-27548.log (Bongo Cat) H3: 4 of 4 callbacks 4700 with size 8 and a handle read later by 1 or 3 -> match
observe-27548.log (Bongo Cat) B1: 1 calls of 26, all with a 64-bit result no other call returned: True -> match
observe-27548.log (Bongo Cat) B2: 1 callbacks 703 for 1 results of 26 (one each: True), all size 8: True, numbers: 1, not 1101: True -> match
observe-27548.log (Bongo Cat) group BC: match
experiment 34: MISMATCH
```

As fixed beforehand: group BC matched, so `STEAMINVENTORY_INTERFACE_V003`
26 is confirmed as `RequestPrices` (experiment 34, under A1, A2 and A5).
Group CC mismatched (H3 and C1: in Cave Crawlers one of two 4700
callbacks did not carry the handle of 6 and was not read later by 1 or
3), so 21 stays a candidate (`GetItemDefinitionIDs`) and 4702 stays a
candidate by size. H3 did not match in both games, so 6 `GetAllItems`
and the callbacks 4700 and 4701 stay candidates as well. The first of the
two 4700 callbacks in Cave Crawlers is not explained by this plan; finding its source needs
a new plan.

## Achievement names and leaderboards (loop iteration 16a)

`python tools/shim/coverage.py` on the experiment 31 branch
(`loop/plan-15a`, 2026-11-22: 220 positions, 140 confirmed, 80 open). The
top unknown rows `SteamClient020`/`021` 22, `SteamClient023` 21 (no
candidate), `SteamUtils010` 34 (no separating experiment) and the
narrowed `STEAMUSERSTATS_INTERFACE_VERSION013` 37 are handled in loop
iteration 15a above; no open pull request (`gh pr list`: #39, #46 to #49)
works on the rows below. The recordings are the reference runs of
`coverage.md` and every later `run.sh` log in the recorder's data folder
(raw logs stay there). Page read on 2026-11-22, in two parts (its text is
longer than one read): <https://partner.steamgames.com/doc/api/ISteamUserStats>
(every function with its overloads, the call-result structs, the
leaderboard enums and constants). Argument registers as in experiment 7
(Microsoft x64 convention).

The page's text-returning functions are `GetAchievementName( uint32
iAchievement )` ("an empty string" for an invalid index),
`GetAchievementDisplayAttribute( const char *pchName, const char *pchKey
)` and `GetLeaderboardName( SteamLeaderboard_t hSteamLeaderboard )` ("an
empty string if the handle is invalid"). Its `SteamAPICall_t` functions
and their call results are listed in loop iteration 10a (G). Fields of the
leaderboard call results, from the page: `LeaderboardFindResult_t`
(`SteamLeaderboard_t`, `uint8`), `LeaderboardScoresDownloaded_t`
(`SteamLeaderboard_t`, `SteamLeaderboardEntries_t`, `int`),
`LeaderboardScoreUploaded_t` (`uint8`, `SteamLeaderboard_t`, `int32`,
`uint8`, `int`, `int`), `LeaderboardUGCSet_t` (`EResult`,
`SteamLeaderboard_t`). Enums on the page: `ELeaderboardSortMethod` 0 to 2,
`ELeaderboardDisplayType` 0 to 3, `ELeaderboardDataRequest` 0 to 3,
`ELeaderboardUploadScoreMethod` 0 to 2.

Struct sizes below take the two handle types as 64 bits (as experiment 22
did for `SteamAPICall_t`; derived from recorded values, not from the
page) and use A2 of experiment 32: a size between the sum of the fields
and the natural-alignment size. That gives `LeaderboardFindResult_t` 9 to
16 bytes, `LeaderboardUGCSet_t`, `GlobalStatsReceived_t` and
`GlobalAchievementPercentagesReady_t` 12 to 16, `UserStatsReceived_t` and
`LeaderboardScoresDownloaded_t` 20 to 24, `LeaderboardScoreUploaded_t`
22 to 32, `NumberOfCurrentPlayers_t` 5 to 8. Only
`LeaderboardScoreUploaded_t` can have 32 bytes.

### `…VERSION011` 14 and 15 (Outcore) and `…VERSION012` 14 and 15 (One's Own Exile): candidates `GetNumAchievements` and `GetAchievementName`

- **Recorded:** Outcore: Desktop Adventure (`…VERSION011`, 2 logs, the
  same both times): position 0 twice, then 14 and 15 alternating from
  about 105 ms, 30 calls of 14 and 29 of 15, ending with 14. Every call of
  14 returned 29 (upper 32 bits zero; `rdx` a stack address with no text,
  `r8` a stack address at the first call, then 0x2a or 0x18). The calls
  of 15 had `rdx` 0, 1, ..., 28 in order and returned an address. One's
  Own Exile (`…VERSION012`, 3 logs): position 0, then 14 once (result 16;
  `rdx` 1, `r8` and `r9` stack addresses), then 15 and 6 alternating 16
  times: 15 with `rdx` and `r8` both 0, 1, ..., 15, returning an address;
  6 with an achievement-like name as text in `rdx` (candidates in loop
  iteration 7). In both games no call of the interface before 14 except
  position 0 (confirmed `RequestCurrentStats`), and no 703 callback before
  the first 15. One's Own Exile also calls position 10 (narrowed:
  `StoreStats` or `ResetAllStats`, experiment 13) once, at about 88 to
  97 s, in all three logs, on its own without input; the plan adds
  nothing to that.
- **Position 14, every function of the page against the recorded shape**
  (a value 16 or 29, no text argument, nothing asynchronous before it):

  | Functions (page) | Ruled out by |
  | --- | --- |
  | `GetNumAchievements()` | fits (N1, N2) |
  | `GetTrophySpaceRequiredBeforeInstall()` (`uint64`) | A3 only: the game takes the value as the number of names it asks for |
  | `GetAchievementName( uint32 )` (a text) | N1: a result of 16 or 29 lies below 0x10000, so it is no text address |
  | `GetLeaderboardName( SteamLeaderboard_t )` (a text) | N0: no leaderboard handle exists yet; also N1 (no text address) |
  | `RequestCurrentStats`, `StoreStats`, `GetUserStatsData`, `ResetAllStats`, `SetUserStatsData` (`bool`) | N1 under A1 (value at least 4) |
  | `GetNumberOfCurrentPlayers`, `RequestGlobalAchievementPercentages` and the other `SteamAPICall_t` functions | N1: upper 32 bits zero, while every recorded call handle used them (experiment 23, C); N0: no 703 for it |
  | `GetLeaderboardEntryCount`, `GetLeaderboardSortMethod`, `GetLeaderboardDisplayType`, `GetDownloadedLeaderboardEntry` (a leaderboard or entries handle first) | N0: no find or download call result exists yet; for the two enums also N1 (value above 3) |
  | `GetMostAchievedAchievementInfo` (buffer, `uint32` length, ...) | Outcore: `r8` has non-zero upper 32 bits at the first call (A1); One's Own Exile: `rdx` 1 is no buffer address |
  | `GetNextMostAchievedAchievementInfo` (`int`, buffer, `uint32`, ...) | Outcore: `rdx` wide (A1); One's Own Exile: `r9` wide (A1) |
  | every function with a name first (`GetAchievementIcon`, `GetGlobalStatHistory`, `GetStat`, `SetStat`, the achievement functions, `FindLeaderboard`, ...) and the `GetUser…` functions (a name in `r8`) | no text at `rdx` or `r8` |

- **Position 15** (a small index, an address back):

  | Functions (page) | Ruled out by |
  | --- | --- |
  | `GetAchievementName( uint32 )` | fits (N2 to N4) |
  | `GetLeaderboardName( SteamLeaderboard_t )` | N0: no leaderboard handle exists yet |
  | `GetAchievementDisplayAttribute` (two names) | `rdx` below 0x10000 is no text address |
  | every function returning a number, `bool`, enum or handle | N3: a text at the result in every call; N4 (One's Own Exile): the text is the name the game passes on to position 6 |

### `…VERSION012` 23 and 29 (Fallout Shelter): candidates `FindLeaderboard` and `DownloadLeaderboardEntriesForUsers`

- **Recorded** (4 logs, the same order every time): 13 calls of 23 at
  about 96 ms, each with a name as text in `rdx` (leaderboard-like names);
  `r8` and `r9` vary, `r8` with non-zero upper 32 bits in several calls;
  each returns a 64-bit value. From about 420 ms, 13 calls of 29, each
  with a different small `rdx` (upper 32 bits zero), a heap address in
  `r8` and 4 in `r9`; each returns a 64-bit value. In the one log with
  703 payloads (`observe-12404`, experiment 22's runs) each of the 26
  results comes back in a 703: the 13 of 23 with size 16 and one number,
  the 13 of 29 with size 24 and another number, not 1101.
- **Position 23:** a text first and a call handle back fit only the
  page's `FindLeaderboard( const char * )` and `FindOrCreateLeaderboard(
  const char *, ELeaderboardSortMethod, ELeaderboardDisplayType )`. F1
  rules out the second without A1: in at least one call the low 32 bits
  of `r8`, where its enum would be, are none of the page's
  `ELeaderboardSortMethod` values (0 to 2); under A1 the non-zero upper 32
  bits rule it out as well. Every other function with a name first returns a `bool`, an
  `int`, an `int32` or a text, not a call handle that comes back in a 703
  (F1, F2).
- **Position 29:** a 64-bit result that comes back in a 703 with size 24
  fits, by size (A2), `RequestUserStats`, `DownloadLeaderboardEntries`,
  `DownloadLeaderboardEntriesForUsers` and `UploadLeaderboardScore`. D2
  rules out `RequestUserStats` (its call result is 1101, experiments 21
  and 22); D1 rules out `DownloadLeaderboardEntries` and
  `UploadLeaderboardScore` without A1: their second parameter is an enum
  (`ELeaderboardDataRequest` 0 to 3, `ELeaderboardUploadScoreMethod` 0 to
  2), and the low 32 bits of `r8` are none of those values in every call
  (under A1 the wide `r8` rules them out as well). `AttachLeaderboardUGC`, `RequestGlobalStats`,
  `RequestGlobalAchievementPercentages`, the two finders and
  `GetNumberOfCurrentPlayers` have at most 16 bytes. `r9` 4 is in the
  page's range for `cUsers` ("A maximum of 100 users").
- The array at `r8` holds Steam IDs if the candidate is right. Nothing is
  read there and no read is added: that would be account data (ADR 0043).

### `…VERSION013` 22, 30 and 23 (Pixel Puzzles): candidates `FindLeaderboard`, `UploadLeaderboardScore` and `GetLeaderboardName`

- **Recorded** (2 logs, the same both times): at about 730 ms two calls
  of 22, each with a name as text in `rdx`, `r8` 0xffffffffffffffff, a
  64-bit result; each result comes back in a 703 with size 16 and the
  same number as Fallout Shelter's 23 (and Coin Maker Simulator's 22). At
  about 1.54 s two calls of 30 with small handles in `rdx`, `r8` 1, `r9`
  2, each a 64-bit result that comes back in a 703 with size 32. At about
  2.18 s two calls of 23, `rdx` the same two handles, `r8` 0, `r9` the
  result of a call of 30 (a leftover, by its look), each returning an
  address.
- **Position 22:** as `…VERSION012` 23 above: `FindLeaderboard` or
  `FindOrCreateLeaderboard`; F1 rules out the second without A1 (the low
  32 bits of `r8`, 0xffffffff, are no `ELeaderboardSortMethod` value, 0 to
  2; under A1 the non-zero upper 32 bits as well). Coin Maker Simulator's
  `r8` 4 at this position is also outside those values.
- **Position 30:** of the page's call results only
  `LeaderboardScoreUploaded_t` can have 32 bytes (A2), so of the
  `SteamAPICall_t` functions only `UploadLeaderboardScore(
  SteamLeaderboard_t, ELeaderboardUploadScoreMethod, int32 nScore, const
  int32 *pScoreDetails, int cScoreDetailsCount )` fits U2; `r8` 1 is the
  page's `KeepBest` value. The game uploads this score itself at start,
  without input, in both earlier runs; the experiment adds nothing (red
  line 4).
- **Position 23** (a leaderboard handle in `rdx`, an address back with
  upper 32 bits zero):

  | Functions (page) | Ruled out by |
  | --- | --- |
  | `GetLeaderboardName( SteamLeaderboard_t )` | fits (T1) |
  | `GetLeaderboardEntryCount` (`int`), `GetLeaderboardSortMethod`, `GetLeaderboardDisplayType` (enums) | T1: a text at the result, the name of a find call |
  | `SteamAPICall_t` functions with a leaderboard handle first: `AttachLeaderboardUGC`, `DownloadLeaderboardEntries`, `DownloadLeaderboardEntriesForUsers`, `UploadLeaderboardScore` | T1 (a text at the result); the result's upper 32 bits are zero, while every recorded call handle used them (experiment 23, C) |
  | `GetAchievementName( uint32 )` | the handle's low 32 bits as index get "an empty string", which the proxy's text rule (2 characters or more) does not log (T1) |
  | `GetAchievementDisplayAttribute` | needs a text at `rdx` |

### Rows looked at and not planned here

- `…VERSION012` 2 (Fallout Shelter: a stat name and a stack address,
  result 1, right after position 6 returned 0 for the same name) and
  `…VERSION013` 1 and 39 (a name and a stack address, result 1): the
  page's read-by-name functions (`GetStat` for `int32` and for `float`,
  `GetAchievement`, `GetGlobalStat` for `int64` and `double`,
  `GetAchievementAchievedPercent`) all fit; output bytes would not
  separate them while the values are 0 (0 looks the same in all of them).
  Left as not known.
- `…VERSION013` 3 (Bongo Cat, Pixel Puzzles: a name, a small number in
  `r8`, result 1, before `StoreStats`) and 8 (a name and two stack
  addresses, result 1): `SetStat` (both overloads; a `float` would come
  in `xmm2`, leaving `r8` a leftover), `SetAchievement`,
  `ClearAchievement`, `IndicateAchievementProgress` and
  `UpdateAvgRateStat` fit 3; `GetAchievementAndUnlockTime` and
  `UpdateAvgRateStat` (its two numbers in `xmm` registers) fit 8, and
  nothing the proxy may read separates them while the values are 0. Telling
  the writes at 3 apart would mean looking at what they change on the
  account; left alone (red line 4: plans only watch what games do).
- `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 21 and 22, `…VERSION016` 22,
  `STEAMUGC_INTERFACE_VERSION016` 67 and the `STEAMINVENTORY_INTERFACE_V003`
  rows: recordings looked at, pages not read in this iteration; left for
  a later one. For the maintainer: Bongo Cat calls
  `STEAMINVENTORY_INTERFACE_V003` 2 about 50 times with the same handle
  and, in some calls, the text `accountid` in `r9`. A read of what that
  call writes could hand back an account identifier, which ADR 0043, 0053
  and 0058 do not allow; it needs its own decision.

### Experiment 32 (planned 2026-11-22, before the runs)

**Needs READS** (`crates/shim-observe`, ADR 0043 and 0053), added on this
plan's branch, all three of the kind `result text` (the text `rax` points
to, 2 to 64 printable characters, `VirtualQuery` first; nothing else):

- `("STEAMUSERSTATS_INTERFACE_VERSION011", 15, Read::ResultText)`;
- `("STEAMUSERSTATS_INTERFACE_VERSION012", 15, Read::ResultText)`;
- `("STEAMUSERSTATS_INTERFACE_VERSION013", 23, Read::ResultText)`.

Why no candidate can hand back a ticket, a token, a password or an
account identifier: the only text-returning functions on the
`ISteamUserStats` page are `GetAchievementName`,
`GetAchievementDisplayAttribute` and `GetLeaderboardName`, which return
the game's public achievement data and leaderboard names; a function
returning a number gives "result: no text" or, at worst, a short printable
text at some address, which the script compares but never prints. Raw
logs stay local; `docs/shim/` quotes no name, handle or callback number
from these runs. `PAYLOAD_LISTED` already has 703 (experiment 22), and
nothing is read at `r8` of `…VERSION012` 29.

**Assumptions:** A1 as in experiment 31 (a `bool`, an enum or an 8- to
32-bit argument or result arrives with the upper 32 bits of its register
zero). A2: the size in a 703 payload is the size of the call result
(experiment 22, F), and a struct's size lies between the sum of its
fields and its size under natural alignment. A3: a value a game takes as
the end of the indices it passes to a function that returns a name is
the number of those names (this is what tells `GetNumAchievements` from
`GetTrophySpaceRequiredBeforeInstall`, which has the same shape).

**Predictions**
(`tools/shim/experiments/032_achievement_names_and_leaderboards.py`), by
group, each decided by its own game's log:

- Groups N011 (Outcore, `…VERSION011`) and N012 (One's Own Exile,
  `…VERSION012`):
  - N0: before the first call of 14 the interface was called only at
    position 0, and no 703 is logged before the first call of 15.
  - N1: 14 is called at least once; every call returns the same N, with
    4 <= N <= 49 and upper 32 bits zero.
  - N2: 15 is called exactly N times, with `rdx` (low 32 bits) 0, 1, ...,
    N-1 in call order.
  - N3: every call of 15 has a result text; the N texts differ.
  - N4 (N012 only): every call of 15 is followed, as the next call on the
    interface, by a call of 6 whose `rdx` text equals that result text.
- Groups L012 (Fallout Shelter: find 23, download 29) and L013 (Pixel
  Puzzles: find 22, upload 30, name 23):
  - F1: the find position is called; every call has a text at `rdx` and a
    result with non-zero upper 32 bits; at least one has non-zero upper 32
    bits in `r8`, and at least one has low 32 bits of `r8` outside 0 to 2
    (`ELeaderboardSortMethod`).
  - F2: at least one 703 has bytes 0..8 equal to a find result; all such
    703s have size 16 and one number.
  - D1 (L012): 29 is called; every call has non-zero upper 32 bits in
    `r8` and in its result, and low 32 bits of `r8` outside 0 to 3
    (`ELeaderboardDataRequest`) and 0 to 2
    (`ELeaderboardUploadScoreMethod`).
  - D2 (L012): at least one 703 for a result of 29; all have size 24 and
    one number, which is neither 1101 nor F2's number.
  - U1 (L013): 30 is called; every call's `rdx` is used again (by a call
    of 23 or of 30) and its result has non-zero upper 32 bits.
  - U2 (L013): at least one 703 for a result of 30; all have size 32 and
    one number, which is not F2's.
  - T1 (L013): 23 is called; every call has a result text equal to the
    `rdx` text of a call of 22 made before it, and its `rdx` equals the
    `rdx` of a call of 30.

**What a match confirms:** N011 matched: `…VERSION011` 14
`GetNumAchievements` (under A1 and A3) and 15 `GetAchievementName`. N012
matched: the same for `…VERSION012` 14 and 15. L012 matched:
`…VERSION012` 23 `FindLeaderboard` and 29
`DownloadLeaderboardEntriesForUsers` (under A2). L013 matched:
`…VERSION013` 22 `FindLeaderboard`, 30
`UploadLeaderboardScore` (under A2) and 23 `GetLeaderboardName`. The
entries in `meanings.md`, `status.json` and later shim comments carry
these assumptions. A group that mismatches leaves its candidates as they
are, with the mismatch noted here; the other groups are not affected.

Checked before the plan time on earlier logs (script functions called
directly, plan time and `starts.log` check bypassed): Outcore
`observe-49168` and `observe-47724`, One's Own Exile `observe-51644` and
`observe-612`: N0 to N2 match, N3 and N4 mismatch (no `READS` entry yet,
as expected). Fallout Shelter `observe-12404`: L012 matches (no new read
needed); `observe-29128`, `observe-43972` and `observe-45648` (from before
703 payloads were logged): F1 and D1 match, F2 and D2 mismatch. Pixel
Puzzles `observe-55924` and `observe-51312`: F1, F2, U1 and U2 match, T1
mismatches (no `READS` entry yet). The predictions were written from
these logs, so they are not the test; only fresh runs after the plan
commit are.

**Runs:** one run each, started after the plan commit, with the proxy
built from this branch (`cargo build -p reborn-shim-observe`):

- `tools/shim/run.sh 1275670` (Outcore: Desktop Adventure). The official
  client showed a launch-option window for it before (experiment 7: the
  agent chose the default option and Play, ADR 0049; experiment 10: the
  window was answered too late and the run timed out), so it must be
  answered promptly.
- `tools/shim/run.sh 3086720` (One's Own Exile).
- `tools/shim/run.sh 588430` (Fallout Shelter).
- `tools/shim/run.sh 351030` (Pixel Puzzles Ultimate). In experiment 27
  it did not exit on the close request and the maintainer closed it with
  Alt+F4; never a forced kill (ADR 0044).

The default wait (40 s after Steam loaded) is enough: the calls come in
the first 0.5 s (Outcore, One's Own Exile, Fallout Shelter) or by about
2.2 s (Pixel Puzzles, its 703s by about 2 s). No input in any game; no
stat, achievement or leaderboard write is asked for (Pixel Puzzles'
upload at start is the game's own, recorded in both earlier runs). The
script needs one log per game; a game whose run fails can be run again
later, and only its group waits.

**Result of experiment 32** (agent runs by the main session after the
plan time 21:44:12, proxy built from the plan branch; logs recorded by
`run.sh`: `observe-12100` Fallout Shelter, `observe-56900` One's Own
Exile, `observe-64880` Outcore, `observe-51836` Pixel Puzzles Ultimate;
all four closed normally; the maintainer was at the computer for Outcore
and Pixel Puzzles): **match** in all four groups, checked by the script.

```text
observe-12100.log (Fallout Shelter) F1: 13 calls of 23, all with a text and a 64-bit result: True, one with a wide r8: True, one with r8 no sort method: True -> match
observe-12100.log (Fallout Shelter) F2: 13 callbacks 703 for a find result, all size 16: True, numbers: 1 -> match
observe-12100.log (Fallout Shelter) D1: 13 calls of 29, all with a wide r8 that is no data request or upload method, and a 64-bit result: True -> match
observe-12100.log (Fallout Shelter) D2: 13 callbacks 703 for a 29 result, all size 24: True, numbers: 1, other than 1101 and F2's: True -> match
observe-12100.log (Fallout Shelter) group L012: match
observe-56900.log (One's Own Exile) N0: positions before the first 14: [0], 0 callbacks 703 before the first 15 -> match
observe-56900.log (One's Own Exile) N1: 1 calls of 14, one value: True, value in 4..=49: True -> match
observe-56900.log (One's Own Exile) N2: 16 calls of 15, indices 0..N-1 in order: True -> match
observe-56900.log (One's Own Exile) N3: 16 of 16 calls with a result text, all different: True -> match
observe-56900.log (One's Own Exile) N4: 16 of 16 calls of 15 followed by a 6 with the same name -> match
observe-56900.log (One's Own Exile) group N012: match
observe-64880.log (Outcore: Desktop Adventure) N0: positions before the first 14: [0], 0 callbacks 703 before the first 15 -> match
observe-64880.log (Outcore: Desktop Adventure) N1: 30 calls of 14, one value: True, value in 4..=49: True -> match
observe-64880.log (Outcore: Desktop Adventure) N2: 29 calls of 15, indices 0..N-1 in order: True -> match
observe-64880.log (Outcore: Desktop Adventure) N3: 29 of 29 calls with a result text, all different: True -> match
observe-64880.log (Outcore: Desktop Adventure) group N011: match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) F1: 2 calls of 22, all with a text and a 64-bit result: True, one with a wide r8: True, one with r8 no sort method: True -> match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) F2: 2 callbacks 703 for a find result, all size 16: True, numbers: 1 -> match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) U1: 2 calls of 30, handle used again and 64-bit result: True -> match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) U2: 2 callbacks 703 for a 30 result, all size 32: True, other than F2's: True -> match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) T1: 2 of 2 calls of 23 with a find name as result and a used handle -> match
observe-51836.log (Pixel Puzzles Ultimate Jigsaw Puzzles) group L013: match
experiment 32: match
```

As fixed beforehand: `STEAMUSERSTATS_INTERFACE_VERSION011` and `…012` 14
`GetNumAchievements` (experiment 32, under A1 and A3) and 15
`GetAchievementName` (experiment 32); `…012` 23 `FindLeaderboard`
(experiment 32) and 29 `DownloadLeaderboardEntriesForUsers` (experiment
32, under A2); `…013` 22 `FindLeaderboard` (experiment 32), 30
`UploadLeaderboardScore` (experiment 32, under A2) and 23
`GetLeaderboardName` (experiment 32).

## First live runs of the cloud read and persona name shadows (loop iteration 16b)

Two shadows are merged and have never run against a game: the cloud reads
(`STEAMREMOTESTORAGE_INTERFACE_VERSION014` 15 and 1, PR #47, "Shadow mode
for positions 15 and 1" near the top of this file) and the persona name
(`SteamFriends017` 0, PR #45, "Shadow comparison for `SteamFriends017`
position 0"). Experiment 33 is their first live run. No game was run for
this plan.

### Experiment 33 (planned 2026-11-22, before the runs)

**Games, from the recordings** (every log in `tools/shim/games.json` and
the later `run.sh` logs, scanned with `observelog.calls` on 2026-11-22):

- **Cloud part: Cave Crawlers (2143030).** It is the only recorded game
  that calls `014` 15 or 1. In both its runs (reference `observe-21180`,
  experiment 30 `observe-52568`) it called 15 and then 1 once each, about
  1.1 s after the start, then position 0 (`FileWrite`, not shadowed) about
  2.5 s after the start and again later.
- **Persona part: Dark Deception (332950) and A Park Full of Cats
  (2610090).** `SteamFriends017` 0 is recorded in Paper Lily, An Arcade
  Full of Cats, Dark Deception, UNBEATABLE, A Park Full of Cats and
  VPet-Simulator. Dark Deception called it twice in each of its three
  later runs (`observe-60764`, `observe-62168`, `observe-64816`: about
  1.3 s and 12.5 s after the start), A Park Full of Cats once at about
  70 ms (`observe-62092`). Both closed normally in every `run.sh` run and
  were already used for shadow runs (`BIsSubscribed`, experiment 30).
  VPet-Simulator is left out (long runs, closed from the tray by the
  maintainer).

**Status of the positions before the run.** `014` 15 (`GetFileSize`) and
1 (`FileRead`) are confirmed (experiment 1); the cloud part tests
Reborn's answer, not the meaning. `SteamFriends017` 0 is narrowed to
`GetPersonaName` or `ClearRichPresence` ("Positions 0 and 44", loop
iteration 9a: the only two of the page's 74 functions without an
argument that fit a heap address as result); the persona part tests the
meaning and Reborn's answer together.

**Conditions for the runs.** As for experiment 30: `rebornd` signed in to
the test account with the stored login while the official client runs and
stays signed in to the same account (the maintainer allowed such shadow
runs on 2026-11-22, ADR 0055 stage 1). The redacted fixture of
`CMsgClientAccountInfo` that the persona section asked for before a run
is recorded (`crates/cm/tests/data/account_info.bin`). One counted run
per game. Each arm makes `rebornd` fill a shadow cloud folder for that
game (one app info, one listing, bounded downloads; reads only, at most
one fill a minute); for Dark Deception and A Park Full of Cats this is a
side effect, not compared. The fills of all three games count against
the one-fill-a-minute limit (`FILL_COOLDOWN`).

**One status change of the account.** After `rebornd` signs in,
`watch_friends` (`apps/rebornd/src/daemon.rs`) sends one
`set_persona_state` to online, because Reborn's own-status setting
(`%APPDATA%\Reborn\config\own-status`) holds `online`. This is the
only change to the account during the runs; the maintainer accepted it on
2026-11-23. The same happened in experiment 30 without being in its plan
(noted there).

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`):

1. Check: the official client runs and is signed in to the test account;
   no game runs; `target/debug/reborn-observe.exe status` says not armed.
2. Build: `cargo build -p rebornd -p reborn-cli -p reborn-shim-observe`.
3. Start `rebornd` in the background with its output in a local file
   outside the repository (for example `target/debug/rebornd.exe >
   <scratch>/rebornd-033.log 2>&1`); this log stays on the computer and
   is never quoted beyond the lines named here (it can name the account).
4. Sign `rebornd` in with the stored login: `target/debug/reborn-cli.exe
   daemon library > /dev/null` (the list is account data; it is not
   shown), then `target/debug/reborn-cli.exe daemon status` must say
   `signed in`. Nothing is typed: no password, no code.
5. `tools/shim/run.sh 2143030 60` (Cave Crawlers). `run.sh` itself arms
   with `reborn-observe arm --proxy … --app 2143030`, starts the game
   through the official client, waits 60 s after Steam loaded, asks the
   game to close normally, waits up to two minutes and disarms. **Do not
   run `reborn-observe arm --app` by hand before `run.sh`:** that would
   register and fill once, and `run.sh`'s own arm within the next minute
   would replace the registration while the fill is in its cooldown
   (`FILL_COOLDOWN`, `apps/rebornd/src/shim_shadow.rs`), leaving cloud
   reads without a shadow folder. After the run, `rebornd`'s log must have
   the line `shadow mode: shadow cloud folder filled` for app 2143030
   with `failed=0`; only that and the error kinds are looked at, no
   counts or names go into `docs/shim/`.
6. `tools/shim/run.sh 332950 60` (Dark Deception), then
   `tools/shim/run.sh 2610090 60` (A Park Full of Cats). `run.sh` keeps
   the one-minute gap itself (ADR 0052), which also keeps each arm's fill
   out of the previous fill's cooldown. The 60 s wait (default 40) leaves
   room for the shadow worker, which handles the stats (up to 30 s),
   ownership, persona and cloud comparisons of a game one after another.

For **every** game of steps 5 and 6:

- **Before the run counts:** the arm output `run.sh` shows must contain
  `rebornd: shadow session registered for app <id>.` If it says that
  `rebornd` refused the shadow session instead, the run does not count;
  it may be repeated once after the cause is gone, without any sign-in
  retry loop (a refusal for `not_signed_in` is a stop, below).
- **After each `run.sh`, before the next start:** take a screenshot with
  `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1
  -Out <scratch>/033-<id>.png` and look at it for dialogs of the official
  client (it stays local: it may show the account, ADR 0044); check
  `rebornd`'s log for `connection to Steam lost`, `signed out` and
  `reconnecting failed`; and run `target/debug/reborn-cli.exe daemon
  status`, which must still say `signed in`. Any of these failing is a
  stop (below); the next game is not started.
7. `target/debug/reborn-cli.exe daemon shutdown`;
   `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`).
8. Check `rebornd`'s log once more for the three lines of the per-run
   check (there must be none), then run
   `python tools/shim/experiments/033_cloud_and_persona_shadow.py` with the
   three logs `run.sh` named (`log observe-<pid>.log`), full paths.

Each run takes about two to three minutes (Cave Crawlers took about 2.5
minutes in experiment 30 with the default wait); the three runs with
their gaps take about ten minutes.

**Stop rule** (ADR 0055 "Two sign-ins at once", ADR 0044, LOOP.md "Stop
and ask the maintainer"):

- If `rebornd` or `reborn-cli` asks for Steam Guard, a code, a mobile
  confirmation or a password, or the sign-in fails: stop, no retry, shut
  `rebornd` down, no game is started; the maintainer decides.
- If either client is logged off or kicked during the runs (the official
  client shows itself offline or signed out, or a dialog about another
  sign-in; `rebornd`'s log shows `connection to Steam lost`, `signed out`
  or `reconnecting failed`): no further start; the running game is left to
  `run.sh`'s normal close request and two-minute wait, `run.sh` disarms,
  `rebornd` is shut down, the run does not count, and neither client is
  signed in again by the agent.
- Any dialog of the official client (for example a cloud conflict, which
  Cave Crawlers could raise): stop and leave it for the maintainer.
- A game that does not close within two minutes of the close request
  (`run.sh` prints `STILL RUNNING`) is reported and left running; it is
  never force-killed (ADR 0044).

A run that a stop ends, a game that does not start, or a Cave Crawlers run
whose `rebornd` log lacks the `shadow cloud folder filled` line with
`failed=0` does not count and may be repeated once with this plan, after
the cause is gone. A run that completed counts, whatever it shows; it is
not repeated to get another result. A repeat (or any run after a game
that exited early) may come less than a minute after the previous fill
started; its arm then hits the fill cooldown and `rebornd` logs `a shadow
cloud fill started less than a minute ago`. For Cave Crawlers that run
does not count (no `shadow cloud folder filled` line); wait a minute after
the previous arm before repeating it.

**What the proxy writes** (`crates/shim-observe/src/proxy.rs`, the step-4
return line, then the ADR 0046 block and `answer_asks`; `daemon.rs`,
`compare_file_size`, `compare_file_read`, `compare_persona_name`), for a
logged call `<n>` on thread `<t>`: the call line `… ThreadId(<t>)
<Interface>#<pos> call <n> …`, the result line `… return <n> rax hidden
(account data)` (cloud reads) or `… return <n> rax=0x…` (`017` 0), and
later, with the same prefix, the shadow line `… return <n> <note>`, where
`<note>` is `shadow match`, `shadow mismatch`, `shadow mismatch (<why>)`
(persona name only, for example no text at the result), `shadow: no
Reborn answer (<why>)`, `shadow: skipped, <why>`, `shadow: no app ID
given` or `shadow: no worker thread`.

**Predictions** (`tools/shim/experiments/033_cloud_and_persona_shadow.py`),
per game:

- A: the log has at least one call with a result line of each expected
  position (Cave Crawlers: `014` 15 and `014` 1; Dark Deception and A
  Park Full of Cats: `017` 0);
- B: every call of `014` 15, `014` 1 or `017` 0 in the log has a result
  line, and exactly one shadow line with the same position, call number
  and thread after it; no shadow line of these positions is without its
  call;
- C: every such shadow line says exactly `shadow match`.

All three games must match ("experiment 33: match"); the script also
prints a verdict per part ("cloud part", "persona part"), because the
parts confirm different things. It rejects a log given twice, logs not
recorded by `run.sh` for these games (`observelog.app_of`), more than
one log per game, and logs whose start (`observelog.start_of`) is earlier
than the plan commit (`PLAN_COMMITTED`, set in a follow-up commit; while
it is unset every log is rejected). It prints only counts, the kind of
each note and match or MISMATCH: no file names, sizes, digests, addresses,
registers or reason texts.

Checked before the plan time on three earlier logs (Cave Crawlers
`observe-52568`, Dark Deception `observe-64816`, A Park Full of Cats
`observe-62092`, recorded before the two shadows were in the proxy;
script with the plan time disabled): A matches in all three, B and C
mismatch (no shadow lines), as expected. A made-up log with all notes
`shadow match` gives match; one `shadow: no Reborn answer` gives a
MISMATCH of C.

**What a match of the cloud part confirms** (Reborn's answer, ADR 0055
stage 1, "compared by size and SHA-1 only"): in Cave Crawlers, for the
file the game reads at start, the size `rebornd` reads in its shadow
folder (filled from Valve's cloud listing and SHA-1-checked downloads at
arm time) equals the official `GetFileSize` result, and the bytes it
reads have the same count and SHA-1 as those the official `FileRead`
put into the game's buffer. **What stays open:** it is one game, and no
other recorded game calls these positions, so LOOP.md step 7's three
games for answer mode are not reached; a missing file is never compared
(the official answer for one is not recorded); `FileWrite` (position 0)
is never shadowed (ADR 0055 stage 3); positions 13, 21 and 22 stay
candidates; answer mode for the game needs ADR 0055 stage 2 (every
account-data call of the game matched in shadow mode, and the
maintainer's OK).

**What a match of the persona part confirms** (ADR 0056 decision 2, ADR
0051): in both games, at every logged call, the official result points
to a text whose SHA-256 equals that of the account's persona name as
`rebornd` has it from `CMsgClientAccountInfo`. Of the two candidates only
`GetPersonaName` returns a text; `ClearRichPresence` returns nothing, so
its `rax` would be a leftover. Assumption **A1**: a leftover `rax` of a
function without a result does not point to a NUL-terminated copy of the
account's persona name at every call in both games (about the compiled
code, not from the page). The specific way A1 could fail: a function
without a result whose code last touched the local user's own persona
record (for example while clearing that user's rich presence) and left
`rax` pointing into it, at the name. With A1, a full match of the persona part
confirms `SteamFriends017` 0 as "`GetPersonaName` (experiment 33, under
A1)", and `meanings.md`, `status.json` and the shim's comments carry
that tag; it also shows that Reborn's persona name agrees with the
official one in two games. **What stays open:** position 44 stays
narrowed (not covered); the shim cannot answer `GetPersonaName` yet: the
shim protocol has only `ComparePersonaName`, and handing the name itself
to a shim needs a new message and a decision about account data (ADR
0055's table has no persona entry), so it waits for the maintainer;
answer mode in the proxy needs a third game (for example An Arcade Full
of Cats).

**How a mismatch is recorded.** Each part is judged on its own, with the
script's output quoted here and nothing changed in the shim, the proxy or
`rebornd` to make it match without a new plan.

- Cloud part: a `shadow mismatch` is recorded as such. A local save that
  differs from the cloud version at arm time (for example one not yet
  uploaded) is one possible cause, written down as a possibility, not a
  finding; telling it apart needs a new plan. `014` 15 and 1 stay
  confirmed (experiment 1); only Reborn's answer is in question.
- Persona part: a `shadow mismatch` does not confirm `ClearRichPresence`
  (Reborn's name could differ, for example after a rename during the
  run); `shadow mismatch (no text at the result)` is recorded as a hint
  towards `ClearRichPresence`, not a confirmation. The position stays
  narrowed.
- `shadow: no Reborn answer`, `shadow: skipped`, `shadow: no app ID
  given`, `shadow: no worker thread` or a missing shadow line (for example the game exited first)
  means the call was not compared: recorded as "not compared" with the
  kind of note, a MISMATCH of B or C, and no conclusion either way.

**Result of experiment 33** (agent runs by the main session after the
plan time 01:37:21 with binaries built from the plan branch; `rebornd`
signed in with the stored login next to the official client, no prompt;
logs recorded by `run.sh`: `observe-58500` Cave Crawlers, `observe-59752`
Dark Deception, `observe-16904` A Park Full of Cats, where the maintainer
clicked once to reach the title screen; every arm said "shadow session
registered", the Cave Crawlers fill line had `failed=0`, no
logoff, kick or reconnect line in `rebornd`'s log, `daemon status` signed
in after every run, no dialog in the official client on the local
screenshots (deleted afterwards); all three games closed normally):
**match** in both parts, checked by the script. The plan commit 312e112
(01:37:21, pushed at 01:38:43, before the runs) became 6bafcdb when the
branch was rebased onto `main` after #51; `PLAN_COMMITTED` keeps its
time. In A Park Full of Cats the single `017` 0 call came about 70 ms
after the proxy loaded, long before the maintainer's click, so the click
does not touch the compared call.

```text
observe-58500.log (Cave Crawlers) A: calls with a result line {'014 #15': 1, '014 #1': 1} -> match
observe-58500.log (Cave Crawlers) B: 2 of 2 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-58500.log (Cave Crawlers) C: shadow notes [014 #1 match: 1, 014 #15 match: 1] -> match
observe-58500.log (Cave Crawlers): match
observe-59752.log (Dark Deception) A: calls with a result line {'017 #0': 2} -> match
observe-59752.log (Dark Deception) B: 2 of 2 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-59752.log (Dark Deception) C: shadow notes [017 #0 match: 2] -> match
observe-59752.log (Dark Deception): match
observe-16904.log (A Park Full of Cats) A: calls with a result line {'017 #0': 1} -> match
observe-16904.log (A Park Full of Cats) B: 1 of 1 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-16904.log (A Park Full of Cats) C: shadow notes [017 #0 match: 1] -> match
observe-16904.log (A Park Full of Cats): match
cloud part: match
persona part: match
experiment 33: match
```

As fixed beforehand: the cloud part shows Reborn's answers for `014` 15
and 1 agree with the official client in Cave Crawlers (one game; answer
mode stays out of reach). The persona part confirms `SteamFriends017` 0
as "`GetPersonaName` (experiment 33, under A1)".
## Shadow comparison for achievement count and names (ADR 0059 decision 2, not run)

`STEAMUSERSTATS_INTERFACE_VERSION011` and `…012` positions 14
(`GetNumAchievements`) and 15 (`GetAchievementName`) are confirmed
(experiment 32). ADR 0059 (decision 2) compares them in shadow mode with
Reborn's list; this section records the tool. **No run has been made**,
and no result is claimed.

- **What the proxy does** (`crates/shim-observe/src/proxy.rs`,
  `Shadow::AchievementCount` and `Shadow::AchievementName`; comparison
  and queue in `crates/shim-observe/src/daemon.rs`): after the official
  client's call returns, on the game's thread, it keeps for position 14
  the low 32 bits of `rax` (the page's `uint32`), and for position 15 the
  index the game passed (the low 32 bits of `rdx` as the call started,
  the page's `uint32 iAchievement`) and the SHA-256 of the NUL-terminated
  bytes `rax` points to (at most 1024, in one readable memory region,
  read in place; the copy is zeroed and dropped). The game always gets
  the official client's result.
- **Why it waits:** the official client answers these calls within about
  25 ms of the game's `RequestCurrentStats`, while Reborn's list comes
  with `StatsReceived` about 300 ms later (ADR 0059, "A timing
  observation"). So the official answers wait in a bounded queue in the
  proxy (`AchievementQueue`, at most 256 answers, digests and the start
  of the log line only; more are logged as skipped). The first answer
  wakes the worker thread once; it sends `RequestStats` on the shadow
  session (or uses the `StatsReceived` it already read for callback
  0x44d), waits for the event (at most 30 s, as for 0x44d), then compares
  everything that waits, including answers that arrived during the wait.
  `rebornd` answers every `RequestStats` of a run from one
  `ClientGetUserStats` (`apps/rebornd/src/shim_stats.rs`), so the
  comparison adds no Valve request.
- **Reborn's side:** the internal names in `StatsReceived`
  (`achievement_names[].name`), in Reborn's order: every `bits` entry of
  every stat, stats and bits each in schema order
  (`reborn_cm::achievements::UserStats::achievements`,
  `docs/protocol/achievements.md`). The proxy hashes them as it reads the
  event and keeps only the digests (at most 10,000; a longer list is not
  compared), the text zeroed best effort. `RequestStats` and
  `StatsReceived` are protocol 0.2, so there is no new message and no
  version gate.
- **Compared:** position 14: the official count with the length of
  Reborn's list. Position 15: the official digest at index *i* with the
  digest of Reborn's *i*-th name; for an index beyond Reborn's list with
  the digest of the empty text, which the public page names as
  `GetAchievementName`'s answer for an invalid index (loop iteration 16a
  above).
- **Index mapping, not sourced:** that the game's index *i* is Reborn's
  *i*-th achievement in schema order has **no source** (the page says
  only "an index between 0 and `GetNumAchievements`"), nor that the
  official count includes the same entries as Reborn's list. The
  comparison is what tests both: a mismatch is a valid finding about
  Reborn's order or count, not a fault of the tool, and is recorded as
  such.
- **What is logged:** `shadow match`, `shadow mismatch`, `shadow mismatch
  (no text at the result)`, `shadow: no Reborn answer (<reason>)`,
  `shadow: no app ID given` or `shadow: skipped, <reason>`. Never a name
  or a digest: the call lines of positions 14 and 15 leave out register
  texts, the return line of 15 shows only the address, and position 15
  is no longer a `READS` result text (experiment 32 read it; that
  experiment is done). The count stays visible in the return line of 14
  (public schema data; ADR 0055's logs give counts).
- **Limits:** as every shadow, only for logged calls (the first 50 calls
  of a position, then every 10,000th), so a game with more than 50
  achievements has its later indices not compared.
- **Before answer mode:** a third game that calls these positions is
  recorded (ADR 0059, decision 3), and the shadow comparison matches in
  three games (LOOP step 7). An experiment plan with predictions is
  committed before the first run.

## First live runs of the achievement-name shadow (loop iteration 17b)

PR #56 added the shadow comparison of ADR 0059 decision 2 for
`STEAMUSERSTATS_INTERFACE_VERSION011` and `…012` position 14
(`GetNumAchievements`, confirmed under A1 and A3) and position 15
(`GetAchievementName`, confirmed), both from experiment 32. It has never
run against a game (the tool is described in "Shadow comparison for
achievement count and names" above). Experiment 35 is its first live run, and it looks for
the third game ADR 0059 decision 3 asks for before answer mode. No game
was run for this plan.

### Experiment 35 (planned 2026-11-23, before the runs)

**Games from the recordings** (every `observe-*.log` in Reborn's data
folder, 150 files, scanned on 2026-11-23 for calls of `…011`/`…012` 14 or
15): only Outcore: Desktop Adventure (1275670, `…011`; `observe-49168`,
`observe-47724`, `observe-64880`) and One's Own Exile (3086720, `…012`;
`observe-51644`, `observe-612`, `observe-56900`, and the earlier
`observe-47612`, which `starts.log` does not name). Every other recorded
game that asks for a stats interface either uses `…013`, whose positions
14 and 15 have other meanings and are not compared, or never calls 14 or
15 (Gravitas, UNBEATABLE [white label], Cave Crawlers and Dark Deception
on `…011`; An Arcade Full of Cats, HoloCure, Please, Touch The Artwork 2,
A Park Full of Cats and Fallout Shelter on `…012`). **No recorded game is
a third.**

**Owned games not recorded.** The test account's installed games (by the
`LastOwner` field of the local app manifests, compared with that of a
known test-account game; no Steam ID read out) are all either recorded,
32-bit (Super Jigsaw Puzzle: Generations, Coloring Pixels, Life is
Strange, Higurashi, Katawa Shoujo, SCP – Containment Breach, Travellin
Cats in Paris, Cube Escape: Paradox; M5), How Fish Is Made (no Steam
library loaded up to its menu, `m4-games.md`) or Spacewar (480, Valve's
test app, no game to record). None is a candidate.

**Candidates, free games to add** (decided by the agent under the
maintainer's delegation of 2026-11-23, ADR 0060; ADR 0044 and 0052 allow
adding free games an experiment planned here needs). From
`recording-candidates.md`, the games whose store pages list **Steam
Achievements**, without an EULA, third-party account or anti-cheat named,
re-read on 2026-11-23 (one fetch each):

| App | Name | Store page, 2026-11-23 | Min. disk |
| --- | --- | --- | --- |
| 742500 | Nonogram - Master's Legacy | free to play (paid DLC); released 2018-11-08; Single-player, Steam Achievements, Steam Workshop, Steam Cloud; no EULA, account or anti-cheat named; 64-bit not stated | not stated |
| 444930 | Zaccaria Pinball | free to play (paid DLC and tables); Early Access 2016-06-16, released 2025-10-16; Single-player, Online PvP, Steam Achievements ("at least 45" in Story Mode), Steam Cloud, Steam Leaderboards; no EULA, account or anti-cheat named; 64-bit required | 3 GB |
| 2093940 | vivid/stasis | free; Early Access 2023-03-07, released 2025-07-05; Single-player, Steam Achievements, Steam Cloud, Steam Leaderboards; no EULA, account or anti-cheat named; 64-bit required | 4 GB |

Left out: Jigsaw Puzzle Dreams (1653970; its page lists no
achievements), Picross Touch and Simutrans (EULA: the agent never
accepts an agreement, ADR 0060), Classic Marathon (its page lists
achievements, but online co-op and PvP; kept for a later plan if none of
the three is a third). A listed achievement feature makes a stats
interface likely, not calls of 14 and 15 at start, and not version
`…011` or `…012`; that shows only in the log. The older Nonogram build is
the likeliest of the three for an older interface version; this is a
guess, not a source.

This plan names the three games, so their free licenses may be added to
the test account for this experiment (3 of the 50 a day, ADR 0052),
each after checking price and size once more on the store page right
before adding it, through the store page's button or the install dialog
(ADR 0044). Ownership stays real (red line 3); the account owns none of
their paid DLC. Each is installed through `steam://install/<app id>` with
the default folder only if the client shows at most 10 GB. A game that
turns out 32-bit is not run; it is noted for M5 (step 2 says how this is
checked).

**Status of the positions before the run.** 14 and 15 on `…011` and
`…012` are confirmed (experiment 32). The runs test **Reborn's list**,
not the meanings.

**Conditions for the runs.** As for experiment 33: `rebornd` signed in
to the test account with the stored login while the official client runs
and stays signed in to the same account (ADR 0055 stage 1). One counted
run per game. Each arm makes `rebornd` fill a shadow cloud folder for
that game (side effect, not compared; at most one fill a minute,
`FILL_COOLDOWN`). For the comparison the proxy's worker sends one
`RequestStats` per game run (or reuses the one of a 0x44d comparison);
`rebornd` answers it from one `ClientGetUserStats` for the run's app
(`apps/rebornd/src/shim_stats.rs`): one Valve request per run (red line
8). No stat, achievement or leaderboard write is asked for by Reborn; a
write a game makes by itself goes through the official client, as in
experiment 32. The one status change of experiment 33 (`watch_friends`
sets the own status to online after sign-in) happens again; accepted
there.

**Input** (ADR 0049, 0060 decision 3):

- Outcore: only its launch-option window in the official client, which
  comes before the game loads Steam: leave the default option selected
  and click Play.
- Candidates: input only in a launcher that appears **before** the game
  has loaded Steam (no `[S_API]` line yet, so `dbwin.ps1` has not printed
  the game's process ID). Once the game has loaded Steam, no input at
  all: no title screen, no menu, no dialog.
- One's Own Exile: none.

**Prompts from the game or from Windows** (an in-game EULA, consent or
privacy screen, a sign-in to any account, a store or purchase prompt, a
UAC or firewall prompt, a redistributable installer): no click; the
prompt is left as it is, and `run.sh`'s close request ends the run as
usual. That run counts as recorded (for a candidate, as checked or "not a
third game", whatever its log shows) and is never repeated to get past
the prompt. A UAC or firewall prompt still open after the run is left for
the maintainer, and no further game is started while it is open.

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`):

1. Check: the official client runs and is signed in to the test account;
   no game runs; `target/debug/reborn-observe.exe status` says not armed.
2. Candidates: for each of 742500, 444930, 2093940, read its store page
   once (price free, size as above), add the free license with the store
   page's button, then `steam://install/<app id>` with the default
   folder. If the official client shows any agreement, payment or
   account dialog while adding or installing, that candidate is
   **dropped**: the dialog is not accepted and is left alone, and no
   further step (no other candidate, no run) starts while a dialog of
   the official client stays open. After the download, find the
   executable Steam launches for the game (the launch entry of the app
   info as the official client shows it under the game's properties, or,
   if that is not visible, the only `.exe` the game folder has at its
   top) and search the whole game folder recursively for
   `steam_api64.dll` and `steam_api.dll`. A game whose launched
   executable is 32-bit or whose folder has only `steam_api.dll` is
   dropped (M5). If a kept game still leaves no proxy log, `run.sh` says
   `no S_API line seen` and names no log: that is a rejection of the
   game for this experiment (noted, not a crash) and not repeated.
3. Build: `cargo build -p rebornd -p reborn-cli -p reborn-shim-observe`.
4. Start `rebornd` in the background with its output in a local file
   outside the repository (for example `target/debug/rebornd.exe >
   <scratch>/rebornd-035.log 2>&1`); this log stays on the computer and is
   never quoted beyond the lines named here.
5. Sign `rebornd` in with the stored login: `target/debug/reborn-cli.exe
   daemon library > /dev/null` (not shown). Then
   `target/debug/reborn-cli.exe daemon status | grep -c ', signed in,'`
   must print `1`. The status line names the account, so it is not
   printed or pasted; only this count is looked at. (`not signed in yet
   (login stored)` also contains "signed in", so a plain search for
   "signed in" is not enough.) Nothing is typed: no password, no code.
6. `tools/shim/run.sh 1275670 60` (Outcore), started in the background,
   so that the agent can answer the launch-option window in time (it
   came before Steam loaded in experiments 7, 10 and 32; in experiment 10
   it was answered too late). The agent takes a local screenshot, leaves
   the default option selected and clicks Play. **Do not run
   `reborn-observe arm --app` by hand before `run.sh`** (experiment 33,
   step 5). The second argument, 60, is the wait in seconds after the
   game loaded Steam (the `[S_API]` line), before the close request.
7. `tools/shim/run.sh 3086720 60` (One's Own Exile), in the foreground.
8. `tools/shim/run.sh <app id> 60` for each candidate that step 2 kept,
   in the order 742500, 444930, 2093940, started in the background so a
   launcher before Steam loads can be answered (input rule above).

`run.sh` keeps the one-minute gap itself (ADR 0052). The 60 s wait leaves
room for the shadow worker: the calls come in the first 0.5 s (Outcore,
One's Own Exile, experiment 32), and the worker waits up to 30 s
(`STATS_WAIT`) for `rebornd`'s `StatsReceived`, after any 0x44d
comparison of the same game.

For **every** game of steps 6 to 8:

- **Before the run counts:** the arm output `run.sh` shows must contain
  `rebornd: shadow session registered for app <id>.` If `rebornd`
  refused instead, the run does not count; it may be repeated once after
  the cause is gone, without any sign-in retry loop (a refusal for
  `not_signed_in` is a stop, below).
- **After each `run.sh`, before the next start:** take a screenshot with
  `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1
  -Out <scratch>/035-<id>.png`, look at it for dialogs of the official
  client, of the game or of Windows, and **delete it** once looked at (it
  stays local and may show the account, ADR 0044); check `rebornd`'s log
  for `connection to Steam lost`, `signed out` and `reconnecting failed`;
  run the status check of step 5, which must still print `1`. Any of
  these failing is a stop (below).
9. `target/debug/reborn-cli.exe daemon shutdown`;
   `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`).
10. Check `rebornd`'s log once more for the three lines of the per-run
    check (there must be none), then run
    `python tools/shim/experiments/035_achievement_name_shadow.py` with
    the logs `run.sh` named (`log observe-<pid>.log`), full paths, one
    per game run.

**How long.** Each run takes about two to three minutes: up to 65 s for
the gap, the launch, 60 s after Steam loaded, and the close (Outcore
and One's Own Exile closed normally in experiment 32; a game that does
not close adds up to two minutes and the forced end below). The two
known games take about six minutes, all five about 15 minutes of runs.
Adding and installing the candidates comes before, and depends on the
download (about 7 GB for Zaccaria Pinball and vivid/stasis together
at most, by their pages).

**Stop rule** (ADR 0055 "Two sign-ins at once", ADR 0044 as amended by
ADR 0060, LOOP.md "Stop and ask the maintainer"):

- If `rebornd` or `reborn-cli` asks for Steam Guard, a code, a mobile
  confirmation or a password, or the sign-in fails: stop, no retry, shut
  `rebornd` down, no game is started.
- If either client is logged off or kicked during the runs (the official
  client shows itself offline or signed out, or a dialog about another
  sign-in; `rebornd`'s log shows `connection to Steam lost`, `signed out`
  or `reconnecting failed`): no further start; the running game is left
  to `run.sh`'s close request and two-minute wait, `run.sh` disarms,
  `rebornd` is shut down, the run does not count, and neither client is
  signed in again by the agent.
- A dialog of the official client other than Outcore's launch-option
  window (for example a cloud conflict, an agreement, a purchase): stop,
  nothing is accepted; the dialog is left as it is.
- If Valve shows a rate limit or a warning: no further start (ADR 0052).
- A game still running two minutes after the close request (`run.sh`
  prints `STILL RUNNING after 2 minutes`; since this plan its branch
  without an `[S_API]` line waits the same two minutes as its normal
  branch, instead of 10 s): before ending it, the agent checks that two
  minutes have passed since the close request, that the process ID still
  exists, and that its executable path is the game's (`Get-Process -Id
  <pid>` with its `Path` under the game's `steamapps\common` folder). Only
  then it ends that one process with `taskkill /F /PID <pid>` (ADR 0060
  decision 4; never the official client, `rebornd` or any other process),
  notes it in the result, and goes on. Its log counts if it has the
  calls.

A run that a stop ends, or a game that does not start, does not count
and may be repeated once with this plan after the cause is gone. A run
that completed counts, whatever it shows; it is not repeated to get
another result.

**What the proxy writes** (`crates/shim-observe/src/proxy.rs`,
`observe_return`, `achievement_shadow`, `answer_asks`; `daemon.rs`,
`compare_achievement`), for a logged call `<n>` on thread `<t>`: the call
line `… ThreadId(<t>) <Interface>#<pos> call <n> …` (register texts
hidden; `rdx` holds the index at 15), the result line `… return <n>
rax=0x…`, and later, from the worker once Reborn's list is there, the
shadow line with the same prefix, `… return <n> <note>`, where `<note>` is
`shadow match`, `shadow mismatch`, `shadow mismatch (no text at the
result)` (position 15), `shadow: no Reborn answer (<why>)`, `shadow:
skipped, <why>`, `shadow: no app ID given` or `shadow: no worker thread`.
No name and no digest is ever logged.

**Predictions** (`tools/shim/experiments/035_achievement_name_shadow.py`),
per log:

- S (survey, no verdict): the `STEAMUSERSTATS` versions the game called
  and the number of calls of each of `…011`/`…012` 14 and 15.
- A: at least one call with a result line of 14 **and** one of 15 on the
  same version (Outcore on `…011`, One's Own Exile on `…012`; a candidate
  on either). A candidate that fails A is "not a third game": with no
  call of the four positions it gets no verdict; with some (14 only, or
  14 and 15 on different versions) its B and C are still checked, as
  findings.
- B: every call of the four positions in the log has a result line and
  exactly one shadow line with the same position, call number and
  thread after it; no shadow line of these positions is without its call.
- C: every such shadow line says exactly `shadow match`.
- K (coverage, no verdict): "distinct indices compared *k* of *N*": *k*
  distinct indices of 15 (low 32 bits of `rdx` at the call, public
  schema positions) whose call got `shadow match` or `shadow mismatch`,
  *N* the official count from 14 (low 32 bits of its result; "N not one
  value" when the calls of 14 disagree).

"experiment 35: match" needs both known games and every candidate that
called the positions to match (A to C for known games, B and C for
candidates). "ADR 0059 decision 3: reached" needs, in addition, at least
one candidate that matched A, B and C. The script rejects a log given
twice, logs not recorded by `run.sh` for these games
(`observelog.app_of`), more than one log per game, a missing known game,
and logs whose start (`observelog.start_of`) is earlier than the plan
commit (`PLAN_COMMITTED`, set in a follow-up commit; while it is unset
every log is rejected). It prints only counts, versions, the kind of each
note and match or MISMATCH. `--self-check` runs nine made-up logs through
A to C and K (among them a candidate with 14 only and one with 14 and 15
on different versions, both "not a third game", and a `skipped, worker
busy` note) and must print "self-check: match".

**What a match confirms.** In each matching game, for the *k* indices
the game asked for (K): the official `GetNumAchievements` equals the
length of Reborn's list (`reborn_cm::achievements::UserStats::achievements`:
every `bits` entry of every stat, in schema order), and the official
`GetAchievementName(i)` equals Reborn's *i*-th API name at each of those
*k* indices. Where *k* equals *N*, that is Reborn's whole list and its
order for that game; where *k* is smaller (a game that asks for only some
indices, or the proxy's limit below), the claim is only for the indices
compared. These are the two unknowns ADR 0059 names ("index *i* is
Reborn's *i*-th achievement", "the official count equals Reborn's"), for
these games. It confirms nothing new about the meanings of 14 and 15
(already confirmed), and nothing about the display names
(`GetAchievementDisplayAttribute` is not compared).

**What stays open.** Answer mode for 14 and 15 needs the shim's
`STEAMUSERSTATS` object (none exists, ADR 0059 "What the shim has
today"), `RequestCurrentStats` sending `RequestStats`, 0x44d delivery and
the launch-time fetch with its 2 s wait (decision 1); a shadow match does
not test any of them, and in particular not whether Reborn's list arrives
within the 25 ms the official client takes. Without a matching candidate,
decision 3's third game stays open and a new plan picks more candidates
(for example Classic Marathon). An index the games never ask for stays
uncompared, and so does every call after a position's first 50 logged
calls (the proxy's logging limit): a candidate with more than 50
achievements has its later indices not compared, and the script sees
only the logged calls.

**How a mismatch is recorded.** The script's output is quoted here, and
nothing in the shim, the proxy or `rebornd` is changed to make it match
without a new plan.

- `shadow mismatch` at 14: "the official count differs from the length
  of Reborn's list in <game>". This is a finding about Reborn's list
  **or** the tool (for example achievements outside the stats' `bits`,
  hidden ones the official client leaves out, or a fault in reading the
  result); which one, a new plan tells apart. The 15 lines are then read
  with that in mind.
- 15 lines that say `shadow mismatch`: the **index finding**: "the
  official name at *i* differs from Reborn's *i*-th", recorded with the
  number of such calls (the script's "finding" line) and K. Possible
  causes, as possibilities only and not as findings: another order than
  Reborn's schema order, other contents of the list, a stale schema on
  one side, or a different encoding of the same name. It is a valid
  result of the experiment; a new plan explains it (for example by
  comparing the sets without order, still by digest).
- `shadow mismatch (no text at the result)`: the official result pointed
  to no readable text; recorded as such, no conclusion about Reborn.
- `shadow: no Reborn answer`, `shadow: skipped` (for example `skipped,
  worker busy`: the worker's queue holds at most 16 asks, `MAX_ASKS`, and
  a game that makes many other shadowed calls at start, such as DLC
  ownership checks in Zaccaria Pinball with its many DLC, may fill it),
  `shadow: no app ID given`, `shadow: no worker thread` or a missing
  shadow line (for example the game exited first): the call was not
  compared; recorded as "not compared" with the kind of note, a MISMATCH
  of B or C, and no conclusion either way.

**Already checked** (before the plan time, script with the plan time and
the `starts.log` check bypassed in a scratch copy): on the experiment 32
logs `observe-64880` (Outcore) and `observe-56900` (One's Own Exile),
recorded before the shadow existed, S shows the expected calls
(Outcore 30 calls of `…011` 14 and 29 of 15; One's Own Exile 1 of `…012`
14 and 16 of 15), A matches, B and C mismatch (no shadow lines), as
expected. Copies of both with a `shadow match` line after every result
line, and a third copy given as a candidate, give "experiment 35: match"
and "ADR 0059 decision 3: reached", with K "distinct indices compared 29
of 29" (Outcore) and "16 of 16" (One's Own Exile); one `shadow mismatch`
on a 15 line
gives a MISMATCH of C and a finding line; a candidate log with only
`…013` calls gives "not a third game"; a log given twice is rejected.
The copies were made in a scratch folder and deleted. After the review,
`--self-check` prints "self-check: match".

**Result of experiment 35** (agent runs by the main session after the
plan time 03:50:43 with binaries built from the plan branch; `rebornd`
signed in with the stored login, no prompt; logs recorded by `run.sh`:
`observe-63908` Outcore (the agent left the default launch option and
clicked Play), `observe-54644` One's Own Exile, `observe-19540` Zaccaria
Pinball; every arm said "shadow session registered", no logoff, kick,
reconnect, WARN or ERROR line in `rebornd`'s log, `daemon status` signed
in after every run, screenshots looked at and deleted). Candidates:
Nonogram - Master's Legacy was dropped as 32-bit (only `steam_api.dll`);
vivid/stasis was dropped because its install failed with a connection
time-out dialog in the official client. **Deviation:** the agent closed
that dialog, against the plan's "left alone" and ADR 0044's limit on
clicks in the official client; it was an error notice only, nothing was
accepted. Zaccaria Pinball installed, but the official client reported
that it could not be started (error code 51). The game process did start
under the proxy (two `CreateInterface` calls and their returns are
logged, then no interface method calls), so whether the proxy caused
error 51 is unknown. Under the plan this run **does not count**; it is
not repeated because the cause is not known, so "after the cause is
gone" cannot be met. The script lists it as "not a third game". The
error 51 notice is an official-client dialog; the agent closed it too
(same deviation, an error notice only).
**MISMATCH**, checked by the script.

```text
observe-63908.log (Outcore: Desktop Adventure) S: versions ['011'], calls {'011 #14': 30, '011 #15': 29}
observe-63908.log (Outcore: Desktop Adventure) A: calls with a result line {'011 #14': 30, '011 #15': 29} -> match
observe-63908.log (Outcore: Desktop Adventure) B: 59 of 59 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-63908.log (Outcore: Desktop Adventure) C: shadow notes [011 #14 match: 30, 011 #15 match: 3, 011 #15 mismatch: 26] -> MISMATCH
observe-63908.log (Outcore: Desktop Adventure) K: distinct indices compared 29 of 29
observe-63908.log (Outcore: Desktop Adventure) finding: 0 count mismatches (14); 26 calls where the official name at i differs from Reborn's i-th (15); 0 with no official text
observe-63908.log (Outcore: Desktop Adventure): MISMATCH
observe-54644.log (One's Own Exile) S: versions ['012'], calls {'012 #14': 1, '012 #15': 16}
observe-54644.log (One's Own Exile) A: calls with a result line {'012 #14': 1, '012 #15': 16} -> match
observe-54644.log (One's Own Exile) B: 17 of 17 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-54644.log (One's Own Exile) C: shadow notes [012 #14 match: 1, 012 #15 match: 1, 012 #15 mismatch: 15] -> MISMATCH
observe-54644.log (One's Own Exile) K: distinct indices compared 16 of 16
observe-54644.log (One's Own Exile) finding: 0 count mismatches (14); 15 calls where the official name at i differs from Reborn's i-th (15); 0 with no official text
observe-54644.log (One's Own Exile): MISMATCH
observe-19540.log (Zaccaria Pinball) S: versions [], calls {}
observe-19540.log (Zaccaria Pinball) A: no call of 011/012 14 or 15 -> not a third game
experiment 35: MISMATCH
ADR 0059 decision 3: not reached (0 of 0 checked candidates are a third game)
```

As fixed beforehand: in both known games the count (14) matched, every
call got exactly one shadow line, and all indices were compared (K 29 of
29 and 16 of 16). Most 15 calls mismatched: this is the **index
finding**, "the official name at *i* differs from Reborn's *i*-th", in
26 of 29 calls in Outcore and 15 of 16 in One's Own Exile. Possible
causes, as possibilities only: another order than Reborn's schema order,
other contents, a stale schema on one side, or a different encoding of
the same name. A new plan explains it (for example by comparing the sets
without order, still by digest). ADR 0059 decision 3 (a third game) was
not reached. Nothing in the shim, the proxy or `rebornd` is changed.

## Why the achievement names differ (loop iteration 18a)

Experiment 35 found that the official `GetNumAchievements` equals the
length of Reborn's list in Outcore and One's Own Exile. The official
`GetAchievementName(i)`, however, differed from Reborn's *i*-th API name
in 26 of 29 calls (Outcore) and 15 of 16 (One's Own Exile). The cause is
open. Experiment 36 surveys it with the lines ADR 0061 adds to the
shadow. No game was run for this plan.

### The survey in the shadow (ADR 0061, PR #58)

- **What the proxy keeps** (`crates/shim-observe/src/daemon.rs`,
  `NameDigests`, `normalised`, `AchievementSurvey`; `proxy.rs`,
  `answer_asks`): for each official name, the SHA-256 of the text as it
  is and of its normalised form (read as UTF-8, trimmed with `str::trim`,
  lowercased with `str::to_lowercase`). Reborn's names get the same two
  digests. The survey keeps the latest official count and the first
  digests of each index below 50 (the proxy's logging limit) the game
  asked for.
- **When it writes:** once per process, when the game has asked for
  every index below the latest official count and Reborn's list is
  there. The worker writes three lines right after the per-call note of
  the call that completed the list, with that call's prefix:

  ```text
  <prefix> shadow set: official N (distinct d, no text k), Reborn M (distinct e); shared s, official-only o, Reborn-only r
  <prefix> shadow set normalised: shared s, official-only o, Reborn-only r
  <prefix> shadow map: 0:j 1:j … (N-1):j
  ```

  The set counts are over distinct digests. *j* is the first index in
  Reborn's list with the same exact digest, `none` if there is none, or
  `notext` if the official result pointed to no text.
- **When there is no survey,** one line says why instead, once per
  process: `shadow survey: not surveyed, <why>`. The reasons are a
  skipped official answer, no Reborn list when the official list is
  complete, or an official count above 50 (only the first 50 calls of a
  position are shadowed, so such a list never completes). Outcore (29)
  and One's Own Exile (16) are within the limit.
- **Schema lines (ADR 0062, PR #61):** right after the map, with the
  same prefix, two more lines from protocol 0.4 on:

  ```text
  <prefix> shadow schema: 0:stat/bit 1:stat/bit … (M-1):stat/bit
  <prefix> shadow schema summary: stats K, ascending by stat then bit: yes|no
  ```

  The first gives, for each of Reborn's indices *j*, the stat ID and bit
  of that entry in the schema; the second the number of distinct stats
  and whether Reborn's own (schema document) order is strictly ascending
  by stat, then bit. Or one line `shadow schema: not logged, <why>` (no
  positions from `rebornd`, for example a daemon below 0.4; a list
  longer than 50; and, as a guard that the code cannot reach today,
  positions that do not fit the list). The `j:stat/bit`
  pairs stay local like the map; the summary may be quoted.
- **Never logged:** a name or a digest.
- **The pairs stay local** (ADR 0061, "Where each part may go"). The
  official order is the open question. If it depended on the account
  (for example unlocked achievements first), the map would encode the
  test account's unlock state. So the `i:j` pairs stay in the local log
  and the script's terminal output, and are never quoted here, in a
  commit or in a pull request, until an experiment shows the order does
  not depend on the account. The set counts, the reading and the mapping
  pattern (counts and yes/no only) may be quoted.

### Experiment 36 (planned 2026-11-23, before the runs)

**Games:** Outcore: Desktop Adventure (1275670, `…011`) and One's Own
Exile (3086720, `…012`), the two recorded games that call 14 and 15
(experiment 35: no recorded game is a third). No candidates this time.

**Status of the positions before the run.** 14 and 15 on `…011` and
`…012` are confirmed (experiment 32). The run surveys **Reborn's list**
against the official one, not the meanings.

**Predictions are open.** This is a survey. The script checks that the
tool worked (A to C) and then reads the result with a table fixed here,
before the runs.

**Conditions for the runs.** As for experiment 35: `rebornd` is signed in
to the test account with the stored login while the official client runs
and stays signed in to the same account (ADR 0055 stage 1). One counted
run per game. Each arm makes `rebornd` fill a shadow cloud folder for
that game (a side effect, not compared; at most one fill a minute,
`FILL_COOLDOWN`). The proxy's worker sends one `RequestStats` per game
run, or reuses the one of a 0x44d comparison. `rebornd` answers it from
one `ClientGetUserStats` for the run's app: one Valve request per run
(red line 8). The survey adds no request and no message. Reborn asks for
no write of stats, achievements or leaderboards. A write a game makes by
itself goes through the official client, as in experiment 32. The one
status change of experiment 33 happens again (`watch_friends` sets the
own status to online after sign-in); it was accepted there.

**Input** (ADR 0049, 0060 decision 3):

- **Outcore:** only its launch-option window in the official client,
  which comes before the game loads Steam. The agent leaves the default
  option selected and clicks Play.
- **One's Own Exile:** none.

**Prompts from the game or from Windows** (an in-game EULA, consent or
privacy screen, a sign-in to any account, a store or purchase prompt, a
UAC or firewall prompt, a redistributable installer): no click. The
prompt is left as it is, and `run.sh`'s close request ends the run as
usual. That run counts as recorded and is never repeated to get past the
prompt. A UAC or firewall prompt still open after the run is left for
the maintainer, and no further game is started while it is open.

**Error notices in the official client** (for example "could not be
started" with an error code, or a connection time-out): **left alone**.
Experiment 35 closed two such notices, against its plan. This plan does
not repeat that. If an open notice blocks a further run (it covers the
launch, or `run.sh` cannot start the game), that is a stop (below).

**Steps for the main session.** Run them in a normal terminal, not the
desktop app, on this plan's branch at the commit that sets
`PLAN_COMMITTED`. That branch holds PR #58's survey, so the proxy built
in step 2 writes the survey lines.

1. **Check:** the official client runs and is signed in to the test
   account; no game runs; `target/debug/reborn-observe.exe status` says
   not armed.
2. **Build:** `cargo build -p rebornd -p reborn-cli -p reborn-shim-observe`.
3. **Start `rebornd`** in the background, with its output in a local
   file outside the repository (for example `target/debug/rebornd.exe >
   <scratch>/rebornd-036.log 2>&1`). This log stays on the computer and is
   never quoted beyond the lines named here.
4. **Sign `rebornd` in** with the stored login:
   `target/debug/reborn-cli.exe daemon library > /dev/null` (not shown).
   Then `target/debug/reborn-cli.exe daemon status | grep -c ', signed
   in,'` must print `1`. The status line names the account, so it is not
   printed or pasted; only this count is looked at. (`not signed in yet
   (login stored)` also contains "signed in", so a plain search for
   "signed in" is not enough.) Nothing is typed: no password, no code.
5. **Outcore:** start `tools/shim/run.sh 1275670 60` in the background,
   so that the agent can answer the launch-option window in time (it
   came before Steam loaded in experiments 7, 10, 32 and 35; in
   experiment 10 it was answered too late). The agent takes a local
   screenshot, leaves the default option selected and clicks Play. **Do
   not run `reborn-observe arm --app` by hand before `run.sh`**
   (experiment 33, step 5). The second argument, 60, is the wait in
   seconds after the game loaded Steam (the `[S_API]` line), before the
   close request.
6. **One's Own Exile:** `tools/shim/run.sh 3086720 60`, in the
   foreground.

`run.sh` keeps the one-minute gap itself (ADR 0052). The 60 s wait
leaves room for the shadow worker. The calls come in the first 0.5 s
(experiments 32 and 35), and the worker waits up to 30 s (`STATS_WAIT`)
for `rebornd`'s `StatsReceived`. In experiment 35 every call got its
shadow line within the run.

For **both** games of steps 5 and 6:

- **Before the run counts:** the arm output `run.sh` shows must contain
  `rebornd: shadow session registered for app <id>.` If `rebornd`
  refused instead, the run does not count. It may be repeated once after
  the cause is gone, without any sign-in retry loop (a refusal for
  `not_signed_in` is a stop, below).
- **After each `run.sh`, before the next start:**
  - Take a screenshot with `powershell -NoProfile -ExecutionPolicy Bypass
    -File tools/shim/shot.ps1 -Out <scratch>/036-<id>.png` and look at it
    for dialogs of the official client, of the game or of Windows. Then
    **delete it**; it stays local and may show the account (ADR 0044).
  - Check `rebornd`'s log for `connection to Steam lost`, `signed out`
    and `reconnecting failed`.
  - Run the status check of step 4; it must still print `1`.

  Any of these failing is a stop (below).

7. **Shut down:** `target/debug/reborn-cli.exe daemon shutdown`. Then
   `target/debug/reborn-observe.exe status` must say not armed (if
   `run.sh` ended early, run `reborn-observe disarm`).
8. **Evaluate:** check `rebornd`'s log once more for the three lines of
   the per-run check (there must be none). Then run `python
   tools/shim/experiments/036_achievement_list_survey.py` with the two
   logs `run.sh` named (`log observe-<pid>.log`), as full paths.

**How long.** Each run takes about two to three minutes: up to 65 s for
the gap, the launch, 60 s after Steam loaded, and the close (both games
closed normally in experiments 32 and 35). A game that does not close
adds up to two minutes and the forced end below. About six minutes in
all.

**Stop rule** (ADR 0055 "Two sign-ins at once", ADR 0044 as amended by
ADR 0060, LOOP.md "Stop and ask the maintainer"):

- **A sign-in prompt or a failed sign-in:** if `rebornd` or `reborn-cli`
  asks for Steam Guard, a code, a mobile confirmation or a password, or
  the sign-in fails: stop. No retry; shut `rebornd` down; no game is
  started.
- **A logoff or a kick:** if either client is logged off or kicked during
  the runs (the official client shows itself offline or signed out, or a
  dialog about another sign-in; `rebornd`'s log shows `connection to
  Steam lost`, `signed out` or `reconnecting failed`): no further start.
  The running game is left to `run.sh`'s close request and two-minute
  wait. `run.sh` disarms, and `rebornd` is shut down. The run does not
  count, and the agent signs neither client in again.
- **Another dialog of the official client:** any dialog other than
  Outcore's launch-option window (for example a cloud conflict, an
  agreement or a purchase): stop. Nothing is accepted, and the dialog is
  left as it is. An error notice that does not block the next run is
  noted and left open. One that blocks it is a stop.
- **A rate limit or warning from Valve:** no further start (ADR 0052).
- **A game still running two minutes after the close request** (`run.sh`
  prints `STILL RUNNING after 2 minutes`): before ending it, the agent
  checks three things. Two minutes have passed since the close request.
  The process ID still exists. Its executable path is the game's
  (`Get-Process -Id <pid>` with its `Path` under the game's
  `steamapps\common` folder). Only then does it end that one process
  with `taskkill /F /PID <pid>` (ADR 0060 decision 4; never the official
  client, `rebornd` or any other process). It notes the forced end in
  the result and goes on. Its log counts if it has the calls and the
  survey lines.

A run that a stop ends, or a game that does not start, does not count.
It may be repeated once with this plan after the cause is gone. A run
that completed counts, whatever it shows. It is not repeated to get
another result.

**What the proxy writes,** for a logged call `<n>` on thread `<t>`: the
call line, the result line and the per-call shadow note, as in
experiment 35. Then, once per process after the note of the call that
completed the list, the three survey lines above, with the same prefix.

**Predictions** (`tools/shim/experiments/036_achievement_list_survey.py`),
per log. Preconditions, which say whether the tool worked:

- **S** (survey, no verdict): the `STEAMUSERSTATS` versions called, the
  calls per position, and the kinds of the per-call notes.
- **A:** at least one call of 14 and one of 15 on the game's version
  (Outcore `…011`, One's Own Exile `…012`), each with a result line.
- **B:** exactly one `shadow set:`, one `shadow set normalised:` and one
  `shadow map:` line, and no `shadow survey: not surveyed` line. Each carries the prefix of a call of the four
  positions, on that call's thread, after its result line. *N* in the
  set line equals the official count from 14 (one value), and the map
  has the pairs 0 to *N*-1 in order.
- **C:** the map agrees with the per-call notes. For each index with
  exactly one note, and that note `shadow match` or `shadow mismatch`,
  the note is `shadow match` exactly when the map gives *j* = *i*.

**Reading table**, fixed here, for a log that matched A to C (first row
that applies):

| Condition | Reading |
| --- | --- |
| no text *k* > 0 | "not read (no text)" |
| exact set: shared = *N* = *M*, official-only = Reborn-only = 0, *d* = *e* = *N*; map is the identity | "same order (contradicts experiment 35)" |
| exact set as in the row above; map is not the identity | "order differs" |
| normalised set: shared = *N* = *M*, official-only = Reborn-only = 0 | "encoding/case" |
| otherwise | "contents differ" |

Names that collapse into one after normalising (two names on one side
with the same normalised form) make the normalised shared count smaller
than *N*. They fall through to "contents differ".

For "order differs" the script prints the **mapping pattern** as a
finding: the number of fixed points, reversal (*j* = *N*-1-*i*) yes or
no, rotation (*j* = *i* + *r* mod *N* for some *r*) yes or no, and the
number of cycles. For every log that matched A to C it also prints the
set counts and, marked "local only", the index pairs `i:j`. The result
quotes the set counts, the reading and the pattern. It does **not**
quote the pairs (ADR 0061).

**Overall:** "experiment 36: survey complete" when both games have an
accepted log and both matched A to C. Otherwise the script prints
"experiment 36: MISMATCH (survey incomplete)", and no reading is
recorded for the game that failed. The script rejects a log given twice,
a log not recorded by `run.sh` for these games (`observelog.app_of`),
more than one log per game, a missing game, and logs whose start
(`observelog.start_of`) is earlier than the plan commit
(`PLAN_COMMITTED`, set in a follow-up commit; while it is unset, every
log is rejected). It prints only counts, versions, the kinds of notes,
readings, the pattern and (local only) the index pairs. `--self-check`
runs eleven made-up logs through A to C and the reading table: one for
each reading, one where names collapse after normalising ("contents
differ"), and five that must fail (among them a "not surveyed" line
instead of the survey). It also checks the pattern of a reversal. It must print "self-check:
match".

**What a reading means, and what it does not.**

- **"order differs":** the official client returns the same names as
  Reborn's list, in another order. The mapping pattern is a **finding**,
  not a rule. Any order Reborn later adopts for `GetAchievementName`
  needs a source (a public page, an allowed reference) or an observation,
  and a planned experiment that predicts the official order for a game
  before it is run. Never memory (ADR 0061, AGENTS.md section 4). A
  candidate rule is checked against these pairs before any experiment;
  the survey gives the pairs for that, on the recorder's computer.
- **"encoding/case":** the same names up to letter case or surrounding
  white space. A new plan finds out which side differs and how. The
  survey does not say which.
- **"contents differ":** at least one official name is not in Reborn's
  list even after normalising, and the official-only and Reborn-only
  counts say how many. Possible causes, as possibilities only: a stale
  schema on one side, names outside the stats' `bits`, or an encoding
  that trimming and lowercasing does not undo. A new plan tells them
  apart.
- **"not read (no text)":** some official results pointed to no text; no
  conclusion.
- **"same order (contradicts experiment 35)":** the survey's map
  disagrees with experiment 35's per-call notes. C already checks that
  map and notes agree within one run, so this would mean the official
  list changed between the runs. Recorded as such, and a new plan looks
  at it.

The two games may get different readings. Each is recorded for its own
game. Nothing in the shim, the proxy or `rebornd` is changed because of
the result without a new plan.

**Already checked** (before the plan time; logs read only on this
computer, nothing quoted but the lines below):

- **On the experiment 35 logs** `observe-63908` (Outcore) and
  `observe-54644` (One's Own Exile), recorded before the survey existed,
  through `check()` with the plan time and the `starts.log` check
  bypassed: S shows the same calls as experiment 35 (Outcore 30 of 14
  and 29 of 15, notes 3 match and 26 mismatch; One's Own Exile 1 of 14
  and 16 of 15, 1 match and 15 mismatch), and A matches. B mismatches,
  since there are no survey lines.
- **On a copy of the Outcore log** in memory, with three made-up survey
  lines (all 29 shared, a made-up map keeping the three matching indices
  fixed and permuting the rest) inserted after the last per-call note:
  A to C match, and the reading is "order differs" with the pattern "3
  fixed points of 29, reversal: no, rotation: no, 4 cycles". The copy
  was never written to disk.
- **Self-check:** `--self-check` prints "self-check: match".

**Result of experiment 36** (agent runs by the main session after the
plan time 04:35:23 with binaries built from the plan branch; `rebornd`
signed in with the stored login, no prompt; logs recorded by `run.sh`:
`observe-60728` Outcore (the agent left the default launch option and
clicked Play), `observe-52844` One's Own Exile; both arms said "shadow
session registered", no logoff, kick, reconnect, WARN or ERROR line in
`rebornd`'s log, `daemon status` signed in after each run, both games
closed normally; the screenshot after the second run showed only another
window in front of the official client, so no client dialog could be
seen there; it was deleted at once): **survey complete**, checked by the
script. The two lines with the `i:j` pairs are left out below, as ADR
0061 requires (local only).

```text
observe-60728.log (Outcore: Desktop Adventure) S: versions ['011'], calls {'011 #14': 30, '011 #15': 29}, per-call notes [011 #14 match: 30, 011 #15 match: 3, 011 #15 mismatch: 26], 0 notes without a call
observe-60728.log (Outcore: Desktop Adventure) A: calls with a result line {'011 #14': 30, '011 #15': 29} -> match
observe-60728.log (Outcore: Desktop Adventure) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 29, N in the set line: 29 -> match
observe-60728.log (Outcore: Desktop Adventure) C: 29 indices with one per-call note checked against the map, 0 disagree -> match
observe-60728.log (Outcore: Desktop Adventure) set: official 29 (distinct 29, no text 0), Reborn 29 (distinct 29); shared 29, official-only 0, Reborn-only 0
observe-60728.log (Outcore: Desktop Adventure) set normalised: shared 29, official-only 0, Reborn-only 0
observe-60728.log (Outcore: Desktop Adventure) reading: order differs
observe-60728.log (Outcore: Desktop Adventure) finding: mapping pattern: 3 fixed points of 29, reversal: no, rotation: no, 5 cycles
observe-60728.log (Outcore: Desktop Adventure): match
observe-52844.log (One's Own Exile) S: versions ['012'], calls {'012 #14': 1, '012 #15': 16}, per-call notes [012 #14 match: 1, 012 #15 match: 1, 012 #15 mismatch: 15], 0 notes without a call
observe-52844.log (One's Own Exile) A: calls with a result line {'012 #14': 1, '012 #15': 16} -> match
observe-52844.log (One's Own Exile) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 16, N in the set line: 16 -> match
observe-52844.log (One's Own Exile) C: 16 indices with one per-call note checked against the map, 0 disagree -> match
observe-52844.log (One's Own Exile) set: official 16 (distinct 16, no text 0), Reborn 16 (distinct 16); shared 16, official-only 0, Reborn-only 0
observe-52844.log (One's Own Exile) set normalised: shared 16, official-only 0, Reborn-only 0
observe-52844.log (One's Own Exile) reading: order differs
observe-52844.log (One's Own Exile) finding: mapping pattern: 1 fixed points of 16, reversal: no, rotation: no, 3 cycles
observe-52844.log (One's Own Exile): match
experiment 36: survey complete
readings: Outcore: Desktop Adventure: order differs, One's Own Exile: order differs
```

As fixed beforehand: in both games every official name is in Reborn's
list and the other way round, also after normalising, so the contents
and the spelling are the same and the **order differs** (Outcore: 3
fixed points of 29, 5 cycles; One's Own Exile: 1 fixed point of 16, 3
cycles; neither a reversal nor a rotation). This explains experiment
35's index finding. No order rule is taken from this: any rule Reborn
adopts needs a source or an observation plus its own planned experiment
(ADR 0061), and whether the official order depends on the account stays
open.

### Is the official order documented? (source search, 2026-11-23)

Experiment 36 found the same names in another order. Before any order
rule can be planned, a source is needed (ADR 0061, AGENTS.md section 4).
A search of the allowed references found **none** that says in which
order the official `GetAchievementName(i)` indexes the achievements, or
how a client builds that list from the schema. Nothing was run, and no
game, Valve server or official client file was touched.

- **Valve, `partner.steamgames.com/doc/api/ISteamUserStats`,**
  `GetAchievementName` and `GetNumAchievements`: the index is "between
  0 and GetNumAchievements", and the count is of the achievements
  "defined in the App Admin panel". No order is given. The only orders
  Valve's pages name are by completion rate
  (`GetNextMostAchievedAchievementInfo`; `doc/features/achievements`,
  "most completed to least completed"), which is global data, not the
  index order.
- **SteamKit2** (`SteamRE/SteamKit`, default branch): achievements and
  user stats appear only in the generated messages
  (`SteamKit2/Base/Generated/SteamMsgClientServerUserStats.cs`); no code
  reads the schema.
- **node-steam-user** (`DoctorMcKay/node-steam-user`): only the protobuf
  definitions (`protobufs/steammessages_clientserver_userstats.proto`);
  no file under `components/` and nothing in `README.md` handles stats
  or achievements.
- **ValvePython/steam:** only the protobufs
  (`protobufs/steammessages_clientserver_userstats.proto` and the
  generated `_pb2.py`); no schema code.
- **Goldberg emulator fork, public docs only** (`Detanup01/gbe_fork`
  `post_build/README.release.md` and `CHANGELOG.md`; the code and the
  `sdk/` folder were not opened, red line 6): `achievements.json` is
  described, its order is not. An emulator's order would not show the
  official client's order anyway.
- **Steam Achievement Manager** (zlib, already the schema source above),
  `SAM.Game/Manager.cs` lines 241, 326 and 334: it walks `stats`, then
  each `bits` object, in document order, as Reborn does, and never sorts.
  It never calls `GetAchievementName`, so it says nothing about the
  official index.

Community forum posts that state an order were not taken: they are not
an allowed source.

**No local check was made.** There is no sourced rule to check. The
schemas of Outcore (1275670) and One's Own Exile (3086720) are not on
this computer in Reborn's data (the only recorded schema,
`crates/cm/tests/data/user_stats.bin`, is app 3419430), so even an
unsourced structural rule could not be tested against the local pairs
without a new Valve request, which this search did not make.

**What could settle it** (each needs its own plan; none changes the
account):

1. **Account dependence first (ADR 0061's open question).** Run the
   survey for the same game on two test accounts with different unlock
   states (ADR 0044), and compare only whether the two maps are equal,
   for example by the SHA-256 of each map line, computed on the
   recorder's computer. Equal maps for different unlock states would
   speak against an account-dependent order; different maps would show
   that the order is account data, and the pairs then stay local for
   good.
2. **Schema structure next to the map.** An ADR 0061 amendment could
   let the proxy log, next to the map, schema data only: for each of
   Reborn's indices the stat ID and bit number (not the name), or just
   yes or no for whether document order equals ascending stat ID then
   bit. Candidate rules derived from the schema could then be checked
   locally without a new Valve request. Such a check is a finding, not
   a rule, until a planned experiment predicts a game's order before it
   is run.
3. **A third game** with more than one achievement stat, or with
   `bits` keys out of numeric order in the document, would separate
   rules that agree on the two surveyed games.

### Experiment 37 (planned 2026-12-01, before the runs; loop iteration 18b)

Option 2 of the list above, as ADR 0062 decides it: the survey also logs
each of Reborn's entries' schema stat ID and bit, so candidate order
rules that use the schema alone can be checked against the official
order, per game. No rule here comes from a source; each is a candidate
to be tested (ADR 0061, "Rules for using the result"). The experiment 36
logs have no schema lines, so the check needs new runs.

**Games:** Outcore: Desktop Adventure (1275670, `…011`) and One's Own
Exile (3086720, `…012`), as in experiment 36.

**Candidate rules** (each a sort key over Reborn's entries; ties keep
Reborn's order; a rule holds for a game when the official order equals
Reborn's entries sorted by it):

| Label | Sort key |
| --- | --- |
| R1 "schema document order" | Reborn's own order (control; experiment 36 says no) |
| R2 "ascending stat, then bit" | (stat ID, bit) as numbers |
| R3 "descending stat, then bit" | stat ID descending, then bit descending (the full reversal of R2) |
| R4 "ascending bit, then stat" | (bit, stat ID) as numbers |
| R5 "ascending stat, then bit as text" | stat ID as a number, bit as its decimal text (`"10"` before `"2"`) |
| R6 "stat as text, then bit as text" | both as decimal text |

R5 and R6 are there because the schema keys are text in the document;
a client that sorts them as text would give such an order. The script
compares the canonical decimal text of the parsed numbers (`"2"`, never
`"02"`), not the raw key text.

**Predictions are open** (a survey of rules). The script
(`tools/shim/experiments/037_achievement_order_rules.py`) checks per log:

- **A to C:** as experiment 36 (its functions are reused).
- **D:** exactly one `shadow schema:` line with pairs and one `shadow
  schema summary:` line, no `shadow schema: not logged` line, both with
  the map's prefix and after it; the schema line has the indices 0 to
  M-1 in order (M from the set line); the summary's K and yes/no agree
  with the schema line; and the set reading is "order differs" or the
  identity with full overlap (every official index maps to a Reborn
  index), since the rules need that.
- **E (no verdict):** for each rule, holds yes or no, and for no how many
  of the N indices differ.

**Overall:** "experiment 37: survey complete" when both games have an
accepted log that matches A to D; otherwise "experiment 37: MISMATCH
(survey incomplete)". Then the rules that hold in both games.

**Reading, fixed before the runs:**

- **One rule holds in both games:** a candidate rule. It is not used by
  the shim or `rebornd` until its own planned experiment predicts the
  official order of a game before that game is run (ADR 0062). The pairs
  stay local.
- **Several rules hold in both games:** the two games cannot separate
  them (for example one stat with bits in numeric order). A third game
  (option 3 above) is needed.
- **A rule holds in one game only, or none holds:** no schema-only rule
  of this list explains the order. Recorded as such; the account
  question (option 1) comes next.

**Conditions, input, prompts, error notices, steps, timing and stop
rule:** as for experiment 36, with these differences:

- the binaries (`rebornd`, `reborn-cli`, `reborn-shim-observe`) are built
  from this plan's branch at the commit that sets `PLAN_COMMITTED`, so
  `rebornd` speaks protocol 0.4 and the proxy writes the schema lines;
- local files are named `037` instead of `036` (`rebornd-037.log`,
  `037-<id>.png`);
- step 8 runs `python
  tools/shim/experiments/037_achievement_order_rules.py` with the two
  logs as full paths, once without `--local` (that output may be quoted)
  and, if needed for a reading, once with `--local` (that output stays
  in the terminal).

One counted run per game, one `ClientGetUserStats` per run as in
experiment 36 (red line 8). No write of stats, achievements or
leaderboards is asked for, and nothing is unlocked (red line 4).

**What is quoted afterwards:** the script's output without `--local`:
S, A to D, the summary lines (stats K, ascending yes/no), the per-rule
yes/no with counts, and the overall line. Never the `i:j` or
`j:stat/bit` pairs (ADR 0061, 0062).

**Result of experiment 37** (agent runs by the main session after the
plan time 01:34:49 with binaries built from the plan branch, commit
`0c0a2a1`; that commit only adds the `datetime` import the plan-time
commit needed, the plan and predictions are those of `93dbe8f`.
`rebornd` signed in with the stored login, no prompt; logs recorded by
`run.sh`: `observe-57832` Outcore (the agent brought the launch-option
window to the front, left the default option and clicked Play),
`observe-50000` One's Own Exile; both arms said "shadow session
registered", no `connection to Steam lost`, `signed out` or
`reconnecting failed` line in `rebornd`'s log, `daemon status` signed in
after each run, both games closed normally, no dialog on the
screenshots, which were deleted at once): **survey complete**, checked
by the script, output without `--local`:

```text
observe-57832.log (Outcore: Desktop Adventure) S: versions ['011'], calls {'011 #14': 30, '011 #15': 29}, per-call notes [011 #14 match: 30, 011 #15 match: 3, 011 #15 mismatch: 26], 0 notes without a call
observe-57832.log (Outcore: Desktop Adventure) A: calls with a result line {'011 #14': 30, '011 #15': 29} -> match
observe-57832.log (Outcore: Desktop Adventure) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 29, N in the set line: 29 -> match
observe-57832.log (Outcore: Desktop Adventure) C: 29 indices with one per-call note checked against the map, 0 disagree -> match
observe-57832.log (Outcore: Desktop Adventure) set: official 29 (distinct 29, no text 0), Reborn 29 (distinct 29); shared 29, official-only 0, Reborn-only 0
observe-57832.log (Outcore: Desktop Adventure) reading: order differs
observe-57832.log (Outcore: Desktop Adventure) finding: mapping pattern: 3 fixed points of 29, reversal: no, rotation: no, 5 cycles
observe-57832.log (Outcore: Desktop Adventure) D: schema lines {'pairs': 1, 'summary': 1}, 0 without a prefix, set reading: order differs, M 29 -> match
observe-57832.log (Outcore: Desktop Adventure) schema summary: stats 1, ascending by stat then bit: yes
observe-57832.log (Outcore: Desktop Adventure) E R1 "schema document order": holds: no (26 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure) E R2 "ascending stat, then bit": holds: no (26 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure) E R3 "descending stat, then bit": holds: no (28 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure) E R4 "ascending bit, then stat": holds: no (26 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure) E R5 "ascending stat, then bit as text": holds: no (29 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure) E R6 "stat as text, then bit as text": holds: no (29 of 29 indices differ)
observe-57832.log (Outcore: Desktop Adventure): match
observe-50000.log (One's Own Exile) S: versions ['012'], calls {'012 #14': 1, '012 #15': 16}, per-call notes [012 #14 match: 1, 012 #15 match: 1, 012 #15 mismatch: 15], 0 notes without a call
observe-50000.log (One's Own Exile) A: calls with a result line {'012 #14': 1, '012 #15': 16} -> match
observe-50000.log (One's Own Exile) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 16, N in the set line: 16 -> match
observe-50000.log (One's Own Exile) C: 16 indices with one per-call note checked against the map, 0 disagree -> match
observe-50000.log (One's Own Exile) set: official 16 (distinct 16, no text 0), Reborn 16 (distinct 16); shared 16, official-only 0, Reborn-only 0
observe-50000.log (One's Own Exile) reading: order differs
observe-50000.log (One's Own Exile) finding: mapping pattern: 1 fixed points of 16, reversal: no, rotation: no, 3 cycles
observe-50000.log (One's Own Exile) D: schema lines {'pairs': 1, 'summary': 1}, 0 without a prefix, set reading: order differs, M 16 -> match
observe-50000.log (One's Own Exile) schema summary: stats 1, ascending by stat then bit: yes
observe-50000.log (One's Own Exile) E R1 "schema document order": holds: no (15 of 16 indices differ)
observe-50000.log (One's Own Exile) E R2 "ascending stat, then bit": holds: no (15 of 16 indices differ)
observe-50000.log (One's Own Exile) E R3 "descending stat, then bit": holds: no (13 of 16 indices differ)
observe-50000.log (One's Own Exile) E R4 "ascending bit, then stat": holds: no (15 of 16 indices differ)
observe-50000.log (One's Own Exile) E R5 "ascending stat, then bit as text": holds: no (15 of 16 indices differ)
observe-50000.log (One's Own Exile) E R6 "stat as text, then bit as text": holds: no (15 of 16 indices differ)
observe-50000.log (One's Own Exile): match
experiment 37: survey complete
rules holding in both games: none
```

(The script's `set normalised` lines and its notes about held-back pair
lines are left out above; the normalised counts are again 29 and 16
shared, 0 and 0.) The survey of experiment 36 repeated unchanged: same
counts and the same mapping pattern in both games.

**Reading, as fixed beforehand: none holds.** In both games every
achievement sits in one stat and Reborn's (schema document) order is
already ascending by bit, so R1, R2, R4 and R5 or R6 coincide or nearly
coincide, and none of them, nor the full reversal R3, gives the official
order. No order built from the stat ID and bit alone explains it. What
the official client sorts by is still unknown; as possibilities only,
not tested: the names or display names, or the account's unlock state.
Option 1 above (whether the order depends on the account) comes next;
nothing in the shim, the proxy or `rebornd` changes because of this
result.

**Result of experiment 37, repeated with both clients on the test account
(valid).** The first result above does not count: its runs had the
official client signed in to another account (see "Effect on experiment
37" under experiment 38). Agent runs by the main session on 2026-12-01,
after the plan time 2026-12-01 02:38:39 that both scripts now hold
(commit a3d12e1, "Freshness cutoff moved" under experiment 38). Before
every run, `check_account.py` (called by `run.sh`) printed ok: the
official client and `rebornd` were signed in to the same test account.

- **Deviation, binaries:** built from `main` at the merge commit 1996c8e
  (PR #70) instead of this plan's branch. `main` holds everything this
  plan needs (the schema survey lines of PR #61, in protocol 0.5) plus
  the Steam ID shadow of PR #70; the survey lines and the script are
  those of the plan, so the predictions are not affected.
- **`rebornd`:** its own instance after experiment 38's had been shut
  down (log `rebornd-037.log`, local), signed in with the stored login,
  no prompt; the status check of experiment 38's step 4 printed `1`
  before and after every run; no `connection to Steam lost`, `signed out`
  or `reconnecting failed` line in its log; shut down after the runs;
  `reborn-observe status` said not armed.
- **Outcore (1275670):** the game's launch-option window had to be
  answered ("Play Outcore", the default). Two starts, at 02:58:43 and
  03:00:45, did **not** count: no log was recorded. `run.sh` printed its
  capture only after the 60 s capture, so the agent waited too long to
  see the window, and `shot.ps1` saves screenshots at half the screen
  size while `click.ps1` takes full-size coordinates, so the first click
  missed. That late click then started Outcore without the proxy (the
  official DLL, no proxy log); the agent closed it normally (`taskkill`
  without `/F`, exited in about 10 s). After the second start the agent
  cancelled the dialog, which was still open. The third start, 03:02:27,
  counted: `observe-62208`. The plan allows one repeat of a game that
  does not start; Outcore was started a third time, a deviation recorded
  here. Neither earlier start produced a log, so no result was set
  aside. Both tooling causes are fixed in the same pull request
  (`run.sh` also writes the capture to `run-live.txt` while it runs;
  `docs/shim/tools/README.md` notes the factor 2).
- **One's Own Exile (3086720):** `observe-25120` (start 03:05:39),
  normal.
- No dialog on the screenshots after the runs; they were deleted at once.

Script output without `--local`, as printed:

```text
observe-62208.log (Outcore: Desktop Adventure) S: versions ['011'], calls {'011 #14': 30, '011 #15': 29}, per-call notes [011 #14 match: 30, 011 #15 match: 3, 011 #15 mismatch: 26], 0 notes without a call
observe-62208.log (Outcore: Desktop Adventure) A: calls with a result line {'011 #14': 30, '011 #15': 29} -> match
observe-62208.log (Outcore: Desktop Adventure) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 29, N in the set line: 29 -> match
observe-62208.log (Outcore: Desktop Adventure) C: 29 indices with one per-call note checked against the map, 0 disagree -> match
observe-62208.log (Outcore: Desktop Adventure) set: official 29 (distinct 29, no text 0), Reborn 29 (distinct 29); shared 29, official-only 0, Reborn-only 0
observe-62208.log (Outcore: Desktop Adventure) set normalised: shared 29, official-only 0, Reborn-only 0
observe-62208.log (Outcore: Desktop Adventure) reading: order differs
observe-62208.log (Outcore: Desktop Adventure) finding: mapping pattern: 3 fixed points of 29, reversal: no, rotation: no, 5 cycles
observe-62208.log (Outcore: Desktop Adventure) (1 line(s) of experiment 36 with index pairs held back; --local shows them)
observe-62208.log (Outcore: Desktop Adventure) D: schema lines {'pairs': 1, 'summary': 1}, 0 without a prefix, set reading: order differs, M 29 -> match
observe-62208.log (Outcore: Desktop Adventure) schema summary: stats 1, ascending by stat then bit: yes
observe-62208.log (Outcore: Desktop Adventure) E R1 "schema document order": holds: no (26 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure) E R2 "ascending stat, then bit": holds: no (26 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure) E R3 "descending stat, then bit": holds: no (28 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure) E R4 "ascending bit, then stat": holds: no (26 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure) E R5 "ascending stat, then bit as text": holds: no (29 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure) E R6 "stat as text, then bit as text": holds: no (29 of 29 indices differ)
observe-62208.log (Outcore: Desktop Adventure): match
observe-25120.log (One's Own Exile) S: versions ['012'], calls {'012 #14': 1, '012 #15': 16}, per-call notes [012 #14 match: 1, 012 #15 match: 1, 012 #15 mismatch: 15], 0 notes without a call
observe-25120.log (One's Own Exile) A: calls with a result line {'012 #14': 1, '012 #15': 16} -> match
observe-25120.log (One's Own Exile) B: survey lines {'map': 1, 'normalised': 1, 'set': 1}, all after their call's result on its thread: True, official count from 14: 16, N in the set line: 16 -> match
observe-25120.log (One's Own Exile) C: 16 indices with one per-call note checked against the map, 0 disagree -> match
observe-25120.log (One's Own Exile) set: official 16 (distinct 16, no text 0), Reborn 16 (distinct 16); shared 16, official-only 0, Reborn-only 0
observe-25120.log (One's Own Exile) set normalised: shared 16, official-only 0, Reborn-only 0
observe-25120.log (One's Own Exile) reading: order differs
observe-25120.log (One's Own Exile) finding: mapping pattern: 1 fixed points of 16, reversal: no, rotation: no, 3 cycles
observe-25120.log (One's Own Exile) (1 line(s) of experiment 36 with index pairs held back; --local shows them)
observe-25120.log (One's Own Exile) D: schema lines {'pairs': 1, 'summary': 1}, 0 without a prefix, set reading: order differs, M 16 -> match
observe-25120.log (One's Own Exile) schema summary: stats 1, ascending by stat then bit: yes
observe-25120.log (One's Own Exile) E R1 "schema document order": holds: no (15 of 16 indices differ)
observe-25120.log (One's Own Exile) E R2 "ascending stat, then bit": holds: no (15 of 16 indices differ)
observe-25120.log (One's Own Exile) E R3 "descending stat, then bit": holds: no (13 of 16 indices differ)
observe-25120.log (One's Own Exile) E R4 "ascending bit, then stat": holds: no (15 of 16 indices differ)
observe-25120.log (One's Own Exile) E R5 "ascending stat, then bit as text": holds: no (15 of 16 indices differ)
observe-25120.log (One's Own Exile) E R6 "stat as text, then bit as text": holds: no (15 of 16 indices differ)
observe-25120.log (One's Own Exile): match
experiment 37: survey complete
rules holding in both games: none
```

**Reading, as fixed beforehand: none holds.** No rule of R1 to R6 holds
in both games, and none holds in either game. The counts and the mapping
patterns are those of the first run (29 and 16 shared names, 3 fixed
points in 5 cycles and 1 fixed point in 3 cycles). With both clients on
the test account, the official order again differs from Reborn's and
from every schema-only rule of the list, so the account difference of
the first run is **ruled out as the explanation** of that result. As
the plan fixes it: no schema-only rule of this list explains the order,
recorded as such. What the official client orders by stays unknown and
needs a new source or a new plan; the plan names the account question
(option 1 above: does the order differ between two test accounts with
different unlock states) as the next one. This repeat used one account,
so it does not answer that question. The pairs stay local (ADR 0061,
0062), and nothing in the shim, the proxy or `rebornd` changes because
of this result.

## The account's Steam ID: `SteamUser` position 2 and callback 0x44d (loop iteration 19)

Two open questions need the same comparison with the account's own Steam
ID, which ADR 0043 and 0053 left to their own ADR: whether `SteamUser020`
to `023` position 2 is `GetSteamID` (the top `SteamUser` row of
`gaps.md`, 13 games on `023` alone), and whether bytes 12..20 of callback
0x44d are the account's Steam ID (experiment 21's review finding, ADR
0055 stage 0), which the shim must know before it writes 0x44d. ADR 0063
(decided by the agent under the maintainer's delegation, ADR 0060) lets
a shadow comparison answer both, by SHA-256 only. No game was run for
this plan; the recordings below were read with
`tools/shim/observelog.py`, and only shapes and counts are written here.

### `SteamUser020` to `023` position 2: the recorded shape

Every `observe-*.log` in Reborn's data folder (2026-12-01):

- 554 calls in 140 logs of all 22 recorded games, on `SteamUser020`,
  `021`, `022` and `023`;
- in **every** call `rax` at the return equals `rdx` at the call, an
  8-byte aligned address on the game's stack that differs between call
  sites;
- the first call 53 to 105 ms after the proxy loaded, right after the
  game got the `SteamUser` object (`SteamClient0xx` position 5, 30 or 32
  just before); more calls later in some games (Dark Deception 5 to 7 per
  run, at about 65 ms, 1.3 s and in two runs about 12 s; Gravitas 4, the
  last at 1.7 to 3.4 s; A Park Full of Cats 2 within 5 ms; Fallout
  Shelter 15);
- in 3 calls (Pixel Puzzles) the proxy's ASCII rule found a printable
  text at `rdx` **before** the call: leftover stack bytes, which the call
  then overwrites (the text is not quoted).

The shape is that of a hidden return pointer: Microsoft's x64 calling
convention describes returning a value through an address the caller
passes and giving that address back in `rax`
(<https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention>).
Why an 8-byte class would be returned this way is not taken from any
source; the reading rests on the 554 recorded calls alone, and a wrong
reading can only turn a match into a mismatch.

### Every function of the page against the recorded shape

<https://partner.steamgames.com/doc/api/ISteamUser>, re-read on
2026-12-01 (one fetch; its constant names `SteamUser019`, which no
recorded game asked for; as always the page gives meanings, never
positions). 32 functions:

- **Returns a class through the caller's address:** `GetSteamID`
  (`CSteamID`, "the Steam ID of the account currently logged into the
  Steam client"). The only one.
- **Return a number, `bool`, enum or handle in `rax`** (24), which would
  have to equal the stack address the caller passed in all 554 calls:
  `BeginAuthSession`, `BIsBehindNAT`, `BIsPhoneIdentifying`,
  `BIsPhoneRequiringVerification`, `BIsPhoneVerified`,
  `BIsTwoFactorEnabled`, `BLoggedOn`, `BSetDurationControlOnlineState`,
  `DecompressVoice`, `GetAuthSessionTicket`, `GetAuthTicketForWebApi`,
  `GetAvailableVoice`, `GetDurationControl`, `GetEncryptedAppTicket`,
  `GetGameBadgeLevel`, `GetHSteamUser`, `GetPlayerSteamLevel`,
  `GetUserDataFolder`, `GetVoice`, `GetVoiceOptimalSampleRate`,
  `InitiateGameConnection`, `RequestEncryptedAppTicket`,
  `RequestStoreAuthURL`, `UserHasLicenseForApp`. None of them writes a
  Steam ID into a buffer the caller passes.
- **Return nothing, so `rax` is a leftover** (7): `AdvertiseGame`,
  `CancelAuthTicket`, `EndAuthSession`, `StartVoiceRecording`,
  `StopVoiceRecording`, `TerminateGameConnection`, `TrackAppUsageEvent`.
  `AdvertiseGame` and `EndAuthSession` take a `CSteamID` first; a Steam
  ID argument arrived as a value in `rdx` at
  `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 (`RequestUserStats`,
  above), not as a stack address, but how these two get theirs is not
  recorded.

Only the bytes at the returned address after the call tell `GetSteamID`
from the functions without a result: for `GetSteamID` they are the
account's Steam ID.

### Callback 0x44d: what is recorded about bytes 4..8, 12..20 and 20..24

ADR 0050 logs the first 64 payload bytes of 0x44d in the local log. In
the 41 local logs that have them (45 callbacks, 12 games, every one of
size 24): bytes 4..8 are **zero in all 45**; bytes 12..20 are the same 8
bytes in all of them (experiment 21's prediction B, now in more games);
bytes 20..24 are not zero in 13 logs and zero in the others, and vary
between runs of one game (Dark Deception not zero in 8 of 9 runs,
Gravitas zero in 6 of 6, A Park Full of Cats zero in 2 of 2, Cave
Crawlers not zero in 1 of 7). In the four Outcore runs with two 0x44d
each, both callbacks had zero there. No value is quoted.

### Experiment 38 (planned 2026-12-01, before the runs)

**Tool** (ADR 0063; `crates/shim-observe/src/proxy.rs`, `Shadow::SteamId`,
`steam_id_digest_at`, `callback_steam_id_at`; `daemon.rs`,
`compare_steam_id`, `ShadowLink::steam_id`; `apps/rebornd/src/shim_server.rs`,
`steam_id_answer`; shim protocol 0.5, `CompareSteamId`):

- for a logged call of `SteamUser020`..`023` position 2, right after the
  official client returns and on the game's thread, the proxy checks
  that `rax` is the `rdx` the call started with, and only then reads the
  8 bytes there (`VirtualQuery` first), hashes them with SHA-256 and
  zeroes the copy;
- for every 0x44d that `Steam_BGetCallback` delivers, it does the same
  with payload bytes 12..20 (the stats shadow of experiment 30 is
  unchanged and still does not read them);
- the shadow worker sends the digest on the read-only shadow session;
  `rebornd` compares it with the SHA-256 of the 8 little-endian bytes of
  its Valve session's Steam ID (`reborn_cm::Session::steam_id`, no request
  to Valve) and answers only `matches`. A `rebornd` older than protocol
  0.5 is not asked.

**Games** (from the recordings; each calls position 2 **and** got
exactly one 0x44d in every recorded run; all closed normally in their
`run.sh` runs of experiments 30 and 33):

| Game | App | Version | Position 2 calls per run | 0x44d |
| --- | --- | --- | --- | --- |
| Dark Deception | 332950 | `SteamUser020` | 5 to 7 | one, at about 0.4 s |
| Gravitas | 1067310 | `SteamUser020` | 4 | one, at about 0.5 s |
| A Park Full of Cats | 2610090 | `SteamUser023` | 2 | one, at about 0.4 s |

A Park Full of Cats replaces Cave Crawlers (also both, on `020`) so that
`SteamUser023`, the version most games call, is covered; Cave Crawlers'
arm would also fill a shadow cloud folder that this experiment does not
need. `SteamUser021` (HoloCure, Baldi's Basics, Paper Lily) and `022`
(The Thief, the Witch, the Toad, and the Mushroom.) are compared by the
same code but not run here; a later plan can add them.

**Status before the run.** `SteamUser020`..`023` position 2: candidate
`GetSteamID`. 0x44d: confirmed `UserStatsReceived_t` (experiment 21);
bytes 12..20 read as the user's Steam ID but not compared; bytes 4..8
never checked; bytes 20..24 unexplained.

**Conditions for the runs.** As for experiments 33 and 35: `rebornd`,
built from this plan's branch (protocol 0.5), signed in to the test
account with the stored login while the official client runs and stays
signed in to the same account (ADR 0055 stage 1). One counted run per
game. Each arm fills a shadow cloud folder for the game (side effect,
not compared; at most one fill a minute, `FILL_COOLDOWN`). Valve
requests Reborn adds per run: one `ClientGetUserStats` for the stats
shadow of 0x44d (as in experiment 30); the Steam ID comparison adds none.
The one status change of experiment 33 (`watch_friends` sets the own
status to online after sign-in) happens again; accepted there. Nothing is
written to the account.

**Input** (ADR 0049, 0060 decision 3): none. Every compared call comes
before the title screen (position 2 within 0.1 s, 0x44d within 0.5 s;
Dark Deception's later position 2 calls at about 1.3 s and 12 s come
without input in the recordings). A game that waits at a title screen or
a dialog is left there; `run.sh`'s close request ends the run.

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`):

1. Check: the official client runs and is signed in to the test account;
   no game runs; `target/debug/reborn-observe.exe status` says not armed.
2. Build: `cargo build -p rebornd -p reborn-cli -p reborn-shim-observe`.
3. Start `rebornd` in the background with its output in a local file
   outside the repository (for example `target/debug/rebornd.exe >
   <scratch>/rebornd-038.log 2>&1`); this log stays on the computer and is
   never quoted beyond the lines named here.
4. Sign `rebornd` in with the stored login: `target/debug/reborn-cli.exe
   daemon library > /dev/null` (not shown). Then
   `target/debug/reborn-cli.exe daemon status | grep -c ', signed in,'`
   must print `1` (the status line names the account; only the count is
   looked at). Nothing is typed: no password, no code.
5. `tools/shim/run.sh 332950 60` (Dark Deception), then
   `tools/shim/run.sh 1067310 60` (Gravitas), then
   `tools/shim/run.sh 2610090 60` (A Park Full of Cats), each in the
   foreground. **Do not run `reborn-observe arm --app` by hand before
   `run.sh`** (experiment 33, step 5). `run.sh` keeps the one-minute gap
   itself (ADR 0052).

For **every** game of step 5:

- **Before the run counts:** the arm output `run.sh` shows must contain
  `rebornd: shadow session registered for app <id>.` If `rebornd`
  refused instead, the run does not count; it may be repeated once after
  the cause is gone, without any sign-in retry loop (a refusal for
  `not_signed_in` is a stop, below).
- **After each `run.sh`, before the next start:** take a screenshot with
  `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1
  -Out <scratch>/038-<id>.png`, look at it for dialogs of the official
  client, of the game or of Windows, and **delete it** once looked at (it
  may show the account, ADR 0044); check `rebornd`'s log for `connection
  to Steam lost`, `signed out` and `reconnecting failed`; run the status
  check of step 4, which must still print `1`. Any of these failing is a
  stop (below).

6. `target/debug/reborn-cli.exe daemon shutdown`;
   `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`).
7. Check `rebornd`'s log once more for the three lines of the per-run
   check (there must be none), then run
   `python tools/shim/experiments/038_steam_id_shadow.py` with the three
   logs `run.sh` named (`log observe-<pid>.log`), full paths.

**How long.** Each run takes about two to three minutes (gap, launch,
60 s after Steam loaded, close); the three runs about eight minutes.
The 60 s wait leaves room for the shadow worker: it handles a game's
comparisons one after another, and the stats shadow of 0x44d may wait up
to 30 s (`STATS_WAIT`) for `rebornd`'s `StatsReceived`, while the other
asks queue (at most 16, `MAX_ASKS`; Dark Deception's recordings give 12
shadowed asks in its first 15 s: 7 of position 2, 2 of `SteamFriends017`
0, 1 `BIsSubscribed` and 2 for its 0x44d).

**Stop rule** (ADR 0055 "Two sign-ins at once", ADR 0044 as amended by
ADR 0060, LOOP.md "Stop and ask the maintainer"):

- If `rebornd` or `reborn-cli` asks for Steam Guard, a code, a mobile
  confirmation or a password, or the sign-in fails: stop, no retry, shut
  `rebornd` down, no game is started.
- If either client is logged off or kicked during the runs (the official
  client shows itself offline or signed out, or a dialog about another
  sign-in; `rebornd`'s log shows `connection to Steam lost`, `signed out`
  or `reconnecting failed`): no further start; the running game is left
  to `run.sh`'s close request and two-minute wait, `run.sh` disarms,
  `rebornd` is shut down, the run does not count, and neither client is
  signed in again by the agent.
- Any dialog of the official client (a cloud conflict, an agreement, a
  purchase): stop, nothing is accepted, the dialog is left as it is.
- If Valve shows a rate limit or a warning: no further start (ADR 0052).
- A game still running two minutes after the close request (`run.sh`
  prints `STILL RUNNING after 2 minutes`): the agent checks that two
  minutes have passed since the close request, that the process ID still
  exists and that its executable path is the game's (`Get-Process -Id
  <pid>`, `Path` under the game's `steamapps\common` folder), then ends
  that one process with `taskkill /F /PID <pid>` (ADR 0060 decision 4;
  never the official client, `rebornd` or any other process), notes it
  in the result and goes on. Its log counts if it has the calls.

A run that a stop ends, or a game that does not start, does not count
and may be repeated once with this plan after the cause is gone. A run
that completed counts, whatever it shows; it is not repeated to get
another result.

**What the proxy writes**, for a logged call `<n>` of position 2 on
thread `<t>`: the call line `… ThreadId(<t>) SteamUser02x#2 call <n> …
rdx=0x… (r8, r9, xmm hidden: Steam ID)`, the result line `…
SteamUser02x#2 return <n> rax=0x… xmm0 hidden (Steam ID)`, and later, from the worker, the shadow line `…
SteamUser02x#2 return <n> <note>`. For a 0x44d delivered by
`Steam_BGetCallback` call `<n>`: the step-4b/4d line `… Steam_BGetCallback
return <n> wrote rdx->[…] … payload: size 24 sha256 … first […]` (as
before), the stats shadow line `… return <n> callback 0x44d <note>`
(experiment 30, not judged here), and the new line `… return <n> callback
0x44d bytes 12..20 <note>`. `<note>` is `shadow match`, `shadow
mismatch`, `shadow mismatch (result is not the address rdx held)`,
`shadow mismatch (no 8 readable bytes at the result)`, `shadow mismatch
(payload shorter than 20 bytes)`, `shadow mismatch (bytes 12..20 not
readable)`, `shadow: no Reborn answer (<why>)`, `shadow: skipped,
<why>`, `shadow: no app ID given` or `shadow: no worker thread`. No
Steam ID, digest or byte of one is ever logged by these lines.

**Predictions** (`tools/shim/experiments/038_steam_id_shadow.py`), per
game:

- S (survey, no verdict): the `SteamUser` versions with calls of
  position 2, and their counts;
- A1: at least one call of position 2 on the game's version (above) with
  a result line;
- R: every call of position 2 with a result line returned the address
  `rdx` held at the call (from the logged registers; the shape of all
  554 recorded calls);
- B1: every such call has exactly one shadow line after its result line,
  on the same thread; no shadow line of position 2 is without its call;
  every call line has a result line;
- C1: every such shadow line says exactly `shadow match`;
- A2: at least one 0x44d with a payload of size 24;
- B2: every 0x44d has exactly one `callback 0x44d bytes 12..20` line with
  the same thread and call number; none is without its 0x44d;
- C2: every such line says exactly `shadow match`;
- G: bytes 4..8 of every 0x44d payload are zero (read by the script from
  the step-4d line, which already logs them locally, ADR 0050), so that
  bytes 0..8 read as one 64-bit number equal the app ID in 0..4;
- Z (survey, no verdict): bytes 20..24 per 0x44d, `zero` or `not zero`,
  and with more than one 0x44d in a run, whether all are equal.

"SteamUser part" is A1, R, B1 and C1; "0x44d part" is A2, B2, C2 and G;
"experiment 38: match" needs both parts to match in all three games. The
script rejects a log given twice, logs not recorded by `run.sh` for
these games (`observelog.app_of`), more than one log per game, a missing
game, and logs whose start (`observelog.start_of`) is earlier than the
plan commit (`PLAN_COMMITTED`, set in a follow-up commit; while it is
unset every log is rejected). It prints only counts, versions, the kind
of each note, `zero` / `not zero` / `equal`, and match or MISMATCH: no
register value, payload byte, digest or reason text. `--self-check` runs
twelve made-up logs through the predictions (among them a result that is
not `rdx`, a `rebornd` older than 0.5, a missing shadow line, a 0x44d
without its line, non-zero bytes 4..8 and two 0x44d with different bytes
20..24) and must print "self-check: match".

**Already checked** (before the plan time, a scratch copy of the script
with the plan time set to 2000 and the copy deleted afterwards): on the
earlier logs `observe-62168` (Dark Deception), `observe-59640`
(Gravitas) and `observe-16904` (A Park Full of Cats), recorded before
the tool existed, S shows `SteamUser020` 7 and 4 calls and `SteamUser023`
2; A1, R, A2 and G match in all three; B1, C1, B2 and C2 mismatch (no
shadow lines), as expected; Z shows `not zero` for Dark Deception and
`zero` for the other two. `--self-check` prints "self-check: match".

**What a match confirms.**

- **SteamUser part:** in three games, on `SteamUser020` (two games) and
  `023` (one), every logged call of position 2 returned the address it
  was passed in `rdx`, and right after the return the 8 bytes there were
  the account's Steam ID, as `rebornd` has it from its own Valve session.
  Of the page's 32 functions only `GetSteamID` returns the account's
  Steam ID. The 24 functions with a result in `rax` are ruled out by R
  together with C1 (none of them writes a Steam ID where the caller
  points; a result equal to the caller's stack address in every call is
  not their documented result). The 7 functions without a result are
  ruled out only under **A1**: *the 8 bytes at the address are what the
  call wrote, not a Steam ID the game had already stored in that stack
  slot, and `rax` is not left equal to `rdx` by a function without a
  result at every call.* A1 is about the compiled code, not from the
  page. The specific way it could fail: the game keeps its own Steam ID
  on the stack (for example from an earlier call), then calls
  `AdvertiseGame` or `EndAuthSession` with a pointer to that copy, and
  the function leaves the pointer in `rax`. Against it, not a proof: in
  the recordings the first call of position 2 of a run comes before any
  0x44d (about 0.4 s) and before any other call of position 2, so the
  game had no Steam ID from those to keep. With A1, `SteamUser020` and `SteamUser023` position 2 are
  confirmed as "`GetSteamID` (experiment 38, under A1)", and
  `meanings.md`, `status.json` and the shim's comments carry that tag.
  `021` and `022` stay candidates until they are run.
- **0x44d part:** in three games, for the 0x44d answering the game's own
  `RequestCurrentStats`, bytes 12..20 are the account's own Steam ID and
  bytes 4..8 are zero. Together with experiment 21 that fixes what the
  shim writes into bytes 0..20 of a 0x44d for the game's own stats: the
  app ID, four zero bytes, the `EResult` and the account's Steam ID.
- **Assumption A2** (both parts): the 8 bytes of a Steam ID lie in
  memory as a little-endian 64-bit number. It is not sourced (the page
  does not describe `CSteamID`'s layout), but if it is wrong the
  comparison gives a mismatch, never a match, so it cannot produce a
  false confirmation.

**What stays open.**

- Bytes 20..24 of 0x44d: Z only collects data (zero or not, equal or
  not within a run); what the shim writes there is decided later with
  that data, not here.
- A 0x44d for another user (an answer to `RequestUserStats`, experiment
  22) is not compared; the three games ask only for their own stats.
- Answering `GetSteamID` in the shim, and writing bytes 12..20, needs the
  account's Steam ID in the shim session: an amendment of ADR 0055 (ADR
  0063, "Not decided here"). Answer mode in the proxy: never (ADR 0046).
- `SteamUser021` and `022` position 2: same code, no run in this plan.

**How a mismatch is recorded.** The script's output is quoted here, and
nothing in the shim, the proxy or `rebornd` is changed to make it match
without a new plan.

- `shadow mismatch` at position 2: the 8 bytes are not the account's
  Steam ID as `rebornd` has it (or not in little-endian order, A2). Not a
  confirmation of anything; the position stays a candidate, and a new
  plan looks at why.
- `shadow mismatch (result is not the address rdx held)`, or a MISMATCH
  of R: the recorded shape did not hold in this run; recorded as a
  finding against the hidden-return-pointer reading.
- `shadow mismatch` on a `bytes 12..20` line: bytes 12..20 are not the
  account's Steam ID in that callback; experiment 21's reading of them
  stays unconfirmed and the shim does not write them.
- A MISMATCH of G: bytes 4..8 are not zero in that callback, recorded as
  "not zero" (no value); the shim does not write 0x44d until it is
  explained.
- `shadow: no Reborn answer` (for example "rebornd speaks protocol 0.4"
  when an older `rebornd` ran), `shadow: skipped` (for example `worker
  busy`), `shadow: no app ID given`, `shadow: no worker thread` or a
  missing shadow line: the call was not compared; recorded as "not
  compared" with the kind of note, a MISMATCH of B or C, and no
  conclusion either way.

**What may be quoted** (ADR 0063): the script's output, the kinds and
counts of the notes, and `zero` / `not zero` / `equal`. Never a Steam ID,
an account ID, a digest, a register value or payload byte that may be
one, the leftover text at `rdx`, or the account's name; raw logs,
`rebornd`'s log and screenshots stay on the recorder's computer.

**Result of experiment 38: not valid, a precondition was not met.**
Agent run by the main session after the plan time 02:15:52, binaries
from the plan branch, `rebornd` signed in with the stored login, no
prompt. Only the first game ran: `observe-12448` Dark Deception (arm said
"shadow session registered"; no logoff, kick or reconnect line; `daemon
status` signed in afterwards). The game crashed while closing (Unreal
crash reporter, access violation, `IsRequestingExit` true at 117 s; the
crashing stack runs through the game and `steam_api64`, no proxy or
`steamclient64` frame); the report was not sent. Script output:

```text
observe-12448.log (Dark Deception) S: calls of position 2 {'SteamUser020': 5}
observe-12448.log (Dark Deception) A1: 5 calls of SteamUser020 #2 with a result line -> match
observe-12448.log (Dark Deception) R: 5 of 5 calls returned the address rdx held -> match
observe-12448.log (Dark Deception) B1: 5 of 5 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-12448.log (Dark Deception) C1: shadow notes {'mismatch': 5} -> MISMATCH
observe-12448.log (Dark Deception) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-12448.log (Dark Deception) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-12448.log (Dark Deception) C2: bytes 12..20 notes {'mismatch': 1} -> MISMATCH
observe-12448.log (Dark Deception) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-12448.log (Dark Deception) Z: bytes 20..24 per callback ['not zero']; all equal: n/a (fewer than two)
experiment 38: MISMATCH
```

**Why both comparisons mismatched.** After the run, a local check that
printed only yes or no (no ID, no account number) found that the
official client was **not signed in to the test account**: its active
account (`HKCU\Software\Valve\Steam\ActiveProcess`, `ActiveUser`) is not
the `reborn_dev*` entry of `config\loginusers.vdf`, and it is not the
account of Reborn's shadow cloud folder (`shadow-cloud/<account ID>`,
filled by `rebornd` with the stored test login). The 0x44d bytes 12..20
have the form of an individual Steam ID (universe 1, instance 1) whose
account number **is** the official client's active account. So the
official client and `rebornd` were signed in to different accounts, and
the Steam ID shadow did what it should: it said mismatch. Step 1 of the
plan ("signed in to the test account") was checked only as "the official
client runs", not which account; that was the agent's error.

**Reading:** no conclusion about the meaning. The run does not count for
experiment 38 (its precondition failed), the other two games were not
started, and experiment 38 is repeated with the same plan once the
official client is signed in to the test account (a sign-in, so the
maintainer does it). The shape findings above (R 5 of 5, G zero) are
recorded as observations only.

**Effect on experiment 37** (`observe-57832`, `observe-50000`): those runs
most likely had the same condition (the official client on another
account than the test account). This is inferred, not verified: the
account was checked only after experiment 38's run, and the maintainer
did not switch accounts in between. Its survey compares the official client's list with
Reborn's list from the test account's schema; the counts matched, so
both schemas held the same achievements, but the official **order** came
from another account. Since whether the order depends on the account is
the open question (ADR 0061, 0062), experiment 37's "none holds" stays
recorded but is not taken as evidence about the order until it is
repeated with both clients on the test account.

**Account check for every run from now on.** `tools/shim/check_account.py`
(called by `run.sh` before anything is armed or logged) stops a run
unless `steam.exe` runs and the account signed in last in the official
client's `config\loginusers.vdf` (newest `timestamp`) is the test account
and the account of Reborn's shadow cloud folder. It prints only yes or
no. The registry value `ActiveUser` is not used: inside the Claude
desktop app it showed a stale value after the maintainer switched
accounts. After the maintainer signed the official client in to the
test account (2026-12-01), the check printed "the test account, same as
Reborn's -> ok". Experiments 37 and 38 are repeated with their plans;
the runs above do not count, since their precondition failed.

**Freshness cutoff moved (review of PR #70).** The review pass found that
`observe-12448` (and experiment 37's `observe-57832`, `observe-50000`)
started after the old `PLAN_COMMITTED` times and would still pass the
scripts' freshness check, although their precondition failed. Both
scripts (`037_achievement_order_rules.py`, `038_steam_id_shadow.py`) now
hold `PLAN_COMMITTED` = 2026-12-01 02:38:39, the commit (a3d12e1) that
makes `check_account.py` fail closed: it now also stops when Reborn's
shadow cloud folder does not hold exactly one account, or `LOCALAPPDATA`
is unset. The plans' predictions are unchanged; a later cutoff only
rejects more logs. The `reborn_dev` prefix in `check_account.py` stays:
it names the kind of account (a secondary test account, AGENTS.md
section 6), not a person; decided by the agent under ADR 0060.

**Result of experiment 38 (repeat, valid): match**

Agent runs by the main session on 2026-12-01, after the plan time
2026-12-01 02:38:39 that the script now holds (commit a3d12e1, "Freshness
cutoff moved" above), with the same plan. Before every run,
`check_account.py` (called by `run.sh`) printed ok: the official client
and `rebornd` were signed in to the same test account.

- **Deviation, binaries:** built from `main` at the merge commit 1996c8e
  (PR #70) instead of this plan's branch. `main` is a superset of the
  plan branch: protocol 0.5, the schema survey lines of PR #61 and the
  Steam ID shadow of PR #70. The compared code is that of the plan, so the
  predictions are not affected.
- **`rebornd`:** its own instance (log `rebornd-038.log`, local), signed
  in with the stored login, no prompt; the status check of step 4 printed
  `1` before and after every run; no `connection to Steam lost`, `signed
  out` or `reconnecting failed` line in its log; shut down after the three
  runs (step 6); `reborn-observe status` said not armed.
- **Dark Deception (332950):** `observe-67144` (start 02:49:59); the game
  closed normally about 10 s after the close request. The crash at close
  of the first run (`observe-12448`) did not recur.
- **Gravitas (1067310):** `observe-51924` (start 02:53:12); the capture
  showed no `[S_API]` line, so `run.sh` found the log through the game's
  processes; the game closed normally.
- **A Park Full of Cats (2610090):** `observe-24432` (start 02:55:25),
  normal.
- No dialog on the screenshot after any run; each was deleted at once.

Script output (`038_steam_id_shadow.py`, the three logs), as printed:

```text
observe-67144.log (Dark Deception) S: calls of position 2 {'SteamUser020': 7}
observe-67144.log (Dark Deception) A1: 7 calls of SteamUser020 #2 with a result line -> match
observe-67144.log (Dark Deception) R: 7 of 7 calls returned the address rdx held -> match
observe-67144.log (Dark Deception) B1: 7 of 7 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-67144.log (Dark Deception) C1: shadow notes {'match': 7} -> match
observe-67144.log (Dark Deception) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-67144.log (Dark Deception) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-67144.log (Dark Deception) C2: bytes 12..20 notes {'match': 1} -> match
observe-67144.log (Dark Deception) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-67144.log (Dark Deception) Z: bytes 20..24 per callback ['zero']; all equal: n/a (fewer than two)
observe-67144.log (Dark Deception): SteamUser part match, 0x44d part match
observe-51924.log (Gravitas) S: calls of position 2 {'SteamUser020': 4}
observe-51924.log (Gravitas) A1: 4 calls of SteamUser020 #2 with a result line -> match
observe-51924.log (Gravitas) R: 4 of 4 calls returned the address rdx held -> match
observe-51924.log (Gravitas) B1: 4 of 4 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-51924.log (Gravitas) C1: shadow notes {'match': 4} -> match
observe-51924.log (Gravitas) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-51924.log (Gravitas) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-51924.log (Gravitas) C2: bytes 12..20 notes {'match': 1} -> match
observe-51924.log (Gravitas) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-51924.log (Gravitas) Z: bytes 20..24 per callback ['not zero']; all equal: n/a (fewer than two)
observe-51924.log (Gravitas): SteamUser part match, 0x44d part match
observe-24432.log (A Park Full of Cats) S: calls of position 2 {'SteamUser023': 2}
observe-24432.log (A Park Full of Cats) A1: 2 calls of SteamUser023 #2 with a result line -> match
observe-24432.log (A Park Full of Cats) R: 2 of 2 calls returned the address rdx held -> match
observe-24432.log (A Park Full of Cats) B1: 2 of 2 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-24432.log (A Park Full of Cats) C1: shadow notes {'match': 2} -> match
observe-24432.log (A Park Full of Cats) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-24432.log (A Park Full of Cats) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-24432.log (A Park Full of Cats) C2: bytes 12..20 notes {'match': 1} -> match
observe-24432.log (A Park Full of Cats) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-24432.log (A Park Full of Cats) Z: bytes 20..24 per callback ['zero']; all equal: n/a (fewer than two)
observe-24432.log (A Park Full of Cats): SteamUser part match, 0x44d part match
SteamUser part: match
0x44d part: match
experiment 38: match
```

**Reading, as fixed beforehand.**

- **SteamUser part: match in all three games.** On `SteamUser020`
  (Dark Deception 7 calls, Gravitas 4) and `SteamUser023` (A Park Full of
  Cats 2), every logged call of position 2 returned the address `rdx`
  held, and right after the return the 8 bytes there were the account's
  Steam ID as `rebornd` has it from its own Valve session. Of the page's
  32 functions only `GetSteamID` returns the account's Steam ID; the 24
  with a result in `rax` are ruled out by R together with C1. The 7
  without a result are ruled out only under **assumption A1**: *the 8
  bytes at the address are what the call wrote, not a Steam ID the game
  had already stored in that stack slot, and `rax` is not left equal to
  `rdx` by a function without a result at every call.* A1 is about the
  compiled code and comes from no page. With A1, **`SteamUser020` and
  `SteamUser023` position 2 are confirmed as "`GetSteamID` (experiment
  38, under A1)"** (`status.json` carries that tag). `SteamUser021` and
  `022` position 2 were not run and stay candidates `GetSteamID`, as the
  plan says.
- **0x44d part: match in all three games.** In the 0x44d answering the
  game's own `RequestCurrentStats`, **bytes 12..20 are the account's own
  Steam ID and bytes 4..8 are zero** (confirmed). Together with
  experiment 21 that fixes bytes 0..20 of a 0x44d for the game's own
  stats: the app ID, four zero bytes, the `EResult` and the account's
  Steam ID.
- **Assumption A2** (the 8 bytes are a little-endian 64-bit number) is
  not sourced, but a wrong A2 could only have given a mismatch, so it
  cannot have produced this match.
- **Survey Z (no verdict):** bytes 20..24 were zero in Dark Deception
  and A Park Full of Cats and not zero in Gravitas, one 0x44d per run, so
  no comparison within a run. Next to the earlier recordings (Dark
  Deception not zero in 8 of 9 runs, Gravitas zero in 6 of 6), both
  values now occur in both games. What the shim writes there stays open.
- The first run's mismatch (`observe-12448`) stays not counted; the
  match with both clients on one account agrees with the account
  difference found there.

**What stays open,** as the plan lists it: bytes 20..24 of 0x44d; a
0x44d for another user (not compared); answering `GetSteamID` in the
shim and writing bytes 12..20, which needs the account's Steam ID in the
shim session, an amendment of ADR 0055 (ADR 0063, "Not decided here");
answer mode in the proxy, never (ADR 0046); `SteamUser021` and `022`
position 2, no run yet.

## `SteamInput006` position 6: candidate `GetConnectedControllers` (loop iteration 23)

The `SteamInput006` row of `gaps.md`: position 6, called by three games,
candidate `GetConnectedControllers` since the first survey (positions 0
`Init` and 3 `RunFrame` are confirmed, experiments 13 and 16). No game
was run for this plan; the recordings below were read with
`tools/shim/observelog.py`, and only shapes and counts are written here.

### The recorded shape

Every `observe-*.log` in Reborn's data folder with a call of position 6
(2026-12-01): 21 logs, by their call pattern all of Baldi's Basics
Classic Remastered (1712830),
Chronigma (4051150) and HoloCure - Save the Fans! (2420510), the three
games of the `gaps.md` row (their reference logs in `games.json` and
the runs of experiments 12 and 13 among them).

- **When:** Baldi's Basics calls it **once**, right after `Init` and its
  first own `RunFrame` (`rdx` 1), about 117 ms after the proxy loaded,
  and never again (1 call in each of 10 logs). Chronigma calls it
  once per frame after `RunFrame` (52 to 65 logged calls per run);
  HoloCure twice in a row after each `RunFrame` with `rdx` 1 (50 or 51
  logged calls per run). The proxy logs calls 1 to 50 and every 10000th.
- **`rdx`:** always an address-like value (upper 32 bits non-zero): one
  heap address per run in Baldi's Basics and Chronigma; in HoloCure two
  addresses close to the stack address `Init` saw in `r9`, alternating
  between the two calls of a frame, while `r8` and `r9` stay the same.
  The proxy's text rule (2 to 64 printable ASCII characters and a NUL)
  never found a text at `rdx`.
- **`r8`, `r9`:** leftovers (HoloCure: the values of the `RunFrame` call
  before it, `r9` 0).
- **Result:** `rax` exactly 0 in all 637 calls.
- **Other controller calls:** these games call no `SteamInput006`
  position other than 0, 3 and 6 and no `SteamController008` position
  other than 2 (confirmed `RunFrame`); no other `SteamInput` or
  `SteamController` version. So no call of these runs ever returned or
  wrote a controller, action set or action handle.
- **No controller** was connected in any of these runs, as far as known.

### Every function of the page against the recorded shape

<https://partner.steamgames.com/doc/api/ISteamInput>, read on 2026-12-01
(its constants name `SteamInput007`; `STEAM_INPUT_MAX_COUNT` is 16,
`STEAM_INPUT_HANDLE_ALL_CONTROLLERS` is UINT64_MAX, and `InputHandle_t`
and the action handle types are `uint64`). The page lists 48 functions.
`GetConnectedControllers(InputHandle_t *handlesOut)` "Enumerates currently
connected Steam Input enabled devices by filling handlesOut with
controller handles"; `handlesOut` "must point to a STEAM_INPUT_MAX_COUNT
sized array of InputHandle_t"; it returns "The number of handles written
to `handlesOut`". With no controller that is 0, which is what was
recorded, and the array may well stay untouched.

The others, grouped by what rules them out (assumptions A1 to A6 below):

- **First argument a bool, int, uint32 or enum** (A1; `rdx` is 64-bit):
  `BWaitForData`, `GetControllerForGamepadIndex`,
  `GetGlyphForActionOrigin_Legacy`, `GetGlyphForXboxOrigin`,
  `GetGlyphPNGForActionOrigin`, `GetGlyphSVGForActionOrigin`,
  `GetStringForActionOrigin`, `GetStringForXboxOrigin`,
  `TranslateActionOrigin` (9).
- **A struct result** (A2: returned through `rdx`, `rax` would equal
  `rdx`, not 0; if returned in a register, `rdx` is the handle, see the
  next group): `GetAnalogActionData`, `GetDigitalActionData`,
  `GetMotionData` (3).
- **First argument a handle** (A3: no call gave the game one, and `rdx`
  is not UINT64_MAX): `ActivateActionSet`, `ActivateActionSetLayer`,
  `DeactivateActionSetLayer`, `DeactivateAllActionSetLayers`,
  `GetActiveActionSetLayers`, `GetAnalogActionOrigins`,
  `GetCurrentActionSet`, `GetDigitalActionOrigins`,
  `GetGamepadIndexForController`, `GetInputTypeForHandle`,
  `GetStringForAnalogActionName`, `GetStringForDigitalActionName`,
  `Legacy_TriggerHapticPulse`, `Legacy_TriggerRepeatedHapticPulse`,
  `SetDualSenseTriggerEffect`, `SetLEDColor`, `ShowBindingPanel`,
  `StopAnalogActionMomentum`, `TriggerSimpleHapticEvent`,
  `TriggerVibration`, `TriggerVibrationExtended`,
  `GetActionOriginFromXboxOrigin`, `GetDeviceBindingRevision`,
  `GetRemotePlaySessionID` (24).
- **A name text** (A4; needs the new read, prediction P5):
  `GetActionSetHandle`, `GetAnalogActionHandle`,
  `GetDigitalActionHandle` (3).
- **Set-up or tear-down, not called every frame** (A5):
  `Shutdown`, `EnableDeviceCallbacks`, `EnableActionEventCallbacks`,
  `SetInputActionManifestFilePath` (4).
- **Other positions** (A6): `Init`, `RunFrame` (2).
- **Left, not separable without a controller:**
  `GetConnectedControllers`, `BNewDataAvailable` (no argument, returns
  true or false: "Returns true if new data has been received since the
  last time action data was accessed") and
  `GetSessionInputConfigurationSettings` (no argument, returns a `uint16`
  bitmask). For the two without arguments `rdx` would be a leftover, and
  0 fits "no new data" and "no configuration type" just as well as "no
  controller".

So this experiment can at best **narrow** position 6 to these three. What
would separate them is a run with a controller connected: a count from 1
to 16 with as many non-zero handles at `rdx`, against true or false or a
bitmask with nothing written. That needs the maintainer to connect a
controller and is left to a later plan.

### Experiment 42 (planned 2026-12-01, before the runs)

**Needs `READS`** (`crates/shim-observe`, ADR 0043 and 0053), added on
this plan's branch: `("SteamInput006", 6, Read::OutputBytes("rdx"))`, the
first 16 bytes at the address `rdx` held, read after the return, only for
logged calls. Why no candidate can hand back a ticket, a token, a
password or an account identifier: `GetConnectedControllers` writes
controller handles ("Consistently identifies a controller", the page),
and the two other candidates left take no argument and write nothing.
For those two `rdx` would be the game's own memory, so the bytes stay in
the local log, the script prints only counts and yes or no about them,
and `docs/shim/` quotes no byte. Decided by the agent under ADR 0053 and
the maintainer's delegation (ADR 0060); the review pass checks the entry.
No `PAYLOAD_LISTED` change, no protocol change.

**Assumptions:**

- A1: a bool, 8-, 16- or 32-bit argument (an enum included) arrives with
  the upper 32 bits of its register zero (experiments 23, 24, 31, 32).
  If wrong, a function with such a first argument could leave upper bits
  set and be ruled out by P3 although it is position 6.
- A2: a struct that is not returned in a register comes back through an
  address the caller passes in `rdx` (after the object in `rcx`), which
  is also returned in `rax` (Microsoft's x64 calling convention,
  <https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention>,
  as recorded for `SteamUser` position 2).
  If wrong (a struct comes back without its address in `rax`), the three
  struct functions are ruled out by P2 wrongly.
- A3: a game passes as a handle of this page only a value a call of
  `SteamInput…` or `SteamController…` returned or wrote earlier in the
  same run, or `STEAM_INPUT_HANDLE_ALL_CONTROLLERS`.
  If wrong (a handle kept from another run, made up or obtained another
  way), the 24 handle functions are ruled out by P3 and P4 wrongly.
- A4: a name a game passes to an action lookup is non-empty and starts
  with a printable ASCII character, and the lookup does not change it.
  If wrong (an empty name, or one in UTF-16 or another encoding), the
  three name lookups are ruled out by P5 wrongly.
- A5: `Init`, `Shutdown`, `EnableDeviceCallbacks`,
  `EnableActionEventCallbacks` and `SetInputActionManifestFilePath` are
  not called again and again during play; a position called at least 20
  times in a run with one `Init` is none of them.
  If wrong (a game calls one of them every frame), that function is
  ruled out by P1 wrongly.
- A6: one position is one function.
  If wrong (a position means different functions per game or per call),
  the confirmed positions 0 and 3 do not rule `Init` and `RunFrame` out
  of position 6, and the three games could be calling different
  functions.

**Predictions** (`tools/shim/experiments/042_connected_controllers.py`),
per log, for all three games:

- P1: position 6 has at least 1 logged call (Baldi's Basics) or at least
  20 (Chronigma, HoloCure); every call has a result line.
- P2: every call returns exactly 0 in the whole `rax`.
- P3: in every call `rdx` has non-zero upper 32 bits and is not
  UINT64_MAX.
- P4: the log calls no `SteamInput…` or `SteamController…` position
  other than `SteamInput006` 0, 3, 6 and `SteamController008` 2, and no
  `rdx` of position 6 equals a result an earlier call of those
  interfaces returned.
- P5: no call line of position 6 shows a text at `rdx`; every call has an
  `after rdx->[…]` note (readable memory) and its 16 bytes are not the
  start of a text (a printable ASCII byte first, then only printable
  bytes up to a NUL or to the end of the 16). With no controller
  connected, `GetConnectedControllers` may leave the array untouched, so
  the 16 bytes can be whatever the game had there before (HoloCure
  passes stack buffers), possibly a text. That gives a false mismatch,
  read as "the name lookups stay open": pessimistic, never a false
  match.

On the 21 existing logs (no read yet) P1 to P4 already hold and P5 fails
only for the missing `after rdx` notes; the runs are needed for P5 and
because LOOP.md step 4 accepts only logs started after the plan.

Recorded without a verdict: the number of distinct `rdx` values and how
many calls left 16 zero bytes. The script rejects a log given twice, a
log whose game in `starts.log` is not one of the three or is given
twice, and a log started before `PLAN_COMMITTED` (set in a follow-up
commit; `None` until then rejects every log); it needs one log per game.
`--self-check` runs made-up logs (4 that must match, 17 that must not,
the privacy and command-line checks).

**Plan time:** 2026-12-01 03:10:19, the local committer time (as
`run.sh` writes `starts.log`) of commit `d52e0db` on
`loop/plan-23-input-controllers`, the plan after review;
`PLAN_COMMITTED` holds it, and a log started earlier is rejected.

**Reading, fixed beforehand:** all three logs match → position 6 is
**narrowed to `GetConnectedControllers`, `BNewDataAvailable` or
`GetSessionInputConfigurationSettings` (experiment 42)**, not confirmed;
`status.json` keeps it a candidate and the shim answers nothing for it.
A mismatch in P2 or P3, or in P5 through memory at `rdx` that is not
readable, rules `GetConnectedControllers` out under the assumptions; a
text start at `rdx` (P5) leaves the name lookups open; a mismatch in P1
or P4 only means the run did not show what was needed.

**Runs** (main session, under LOOP.md step 5; not by this plan's agent):
one run each, started after the plan commit, with the proxy built from
this branch (`cargo build -p reborn-shim-observe`; a proxy from another
branch does not read `rdx`):

- `tools/shim/run.sh 1712830` (Baldi's Basics Classic Remastered);
- `tools/shim/run.sh 4051150` (Chronigma);
- `tools/shim/run.sh 2420510` (HoloCure - Save the Fans!).

The default wait is enough (all calls of interest come within the first
two seconds and 20 frames). No input in any game (no controller, no
keys); all three closed on the close request in experiments 12 and
13. No call is asked for; every compared call is the game's own.
No shadow entry is involved, so `rebornd` plays no part in the
predictions. Then
`python tools/shim/experiments/042_connected_controllers.py` with the
three logs as full paths; its output may be quoted (it holds no byte,
address or register value).

**Result of experiment 42: match (narrowed)**

Agent runs by the main session on 2026-12-01, after the plan time
2026-12-01 03:10:19 (commit `d52e0db`), with the proxy built from this
plan's branch (its Rust code unchanged since `a5cce93`; the script as of
`e3e19d3`). No `rebornd`, `tools/shim/run.sh <app id>` with the default
wait, no input in any game.

- **Baldi's Basics Classic Remastered (1712830):** `observe-34292`
  (start 03:47).
- **Chronigma (4051150):** `observe-63024` (start 03:50).
- **HoloCure - Save the Fans! (2420510):** `observe-3276` (start 03:53).
- All three loaded the proxy and closed normally after the close
  request.

Script output (`042_connected_controllers.py`, the three logs), as
printed:

```text
observe-34292.log (Baldi's Basics Classic Remastered) P1: 1 calls of SteamInput006 position 6 (at least 1), 1 with a result line -> match
observe-34292.log (Baldi's Basics Classic Remastered) P2: 1 of 1 calls return exactly 0 -> match
observe-34292.log (Baldi's Basics Classic Remastered) P3: 1 of 1 calls with a 64-bit address-like rdx (upper 32 bits non-zero, not UINT64_MAX) -> match
observe-34292.log (Baldi's Basics Classic Remastered) P4: other controller positions called: none; calls whose rdx an earlier result gave: 0 -> match
observe-34292.log (Baldi's Basics Classic Remastered) P5: rdx texts in call lines: 0; 1 of 1 calls with 16 readable bytes after the return; text starts among them: 0 -> match
observe-34292.log (Baldi's Basics Classic Remastered) recorded: 1 distinct rdx values, 1 of 1 calls left 16 zero bytes
observe-34292.log (Baldi's Basics Classic Remastered): match
observe-63024.log (Chronigma) P1: 65 calls of SteamInput006 position 6 (at least 20), 65 with a result line -> match
observe-63024.log (Chronigma) P2: 65 of 65 calls return exactly 0 -> match
observe-63024.log (Chronigma) P3: 65 of 65 calls with a 64-bit address-like rdx (upper 32 bits non-zero, not UINT64_MAX) -> match
observe-63024.log (Chronigma) P4: other controller positions called: none; calls whose rdx an earlier result gave: 0 -> match
observe-63024.log (Chronigma) P5: rdx texts in call lines: 0; 65 of 65 calls with 16 readable bytes after the return; text starts among them: 0 -> match
observe-63024.log (Chronigma) recorded: 1 distinct rdx values, 65 of 65 calls left 16 zero bytes
observe-63024.log (Chronigma): match
observe-3276.log (HoloCure - Save the Fans!) P1: 51 calls of SteamInput006 position 6 (at least 20), 51 with a result line -> match
observe-3276.log (HoloCure - Save the Fans!) P2: 51 of 51 calls return exactly 0 -> match
observe-3276.log (HoloCure - Save the Fans!) P3: 51 of 51 calls with a 64-bit address-like rdx (upper 32 bits non-zero, not UINT64_MAX) -> match
observe-3276.log (HoloCure - Save the Fans!) P4: other controller positions called: none; calls whose rdx an earlier result gave: 0 -> match
observe-3276.log (HoloCure - Save the Fans!) P5: rdx texts in call lines: 0; 51 of 51 calls with 16 readable bytes after the return; text starts among them: 0 -> match
observe-3276.log (HoloCure - Save the Fans!) recorded: 2 distinct rdx values, 51 of 51 calls left 16 zero bytes
observe-3276.log (HoloCure - Save the Fans!): match
experiment 42: match (narrowed to GetConnectedControllers, BNewDataAvailable or GetSessionInputConfigurationSettings)
```

**Reading** (fixed beforehand): all three logs match, so position 6 is
**narrowed to `GetConnectedControllers`, `BNewDataAvailable` or
`GetSessionInputConfigurationSettings` (experiment 42)**, not
confirmed. `status.json` keeps it a candidate with that text, and the
shim answers nothing for it. P5 held in all 117 calls: the 16 bytes at
`rdx` were readable and no text start, so the three name lookups are
ruled out under A4; every call left the 16 bytes zero (recorded without
a verdict).

**What stays open:** telling the three apart needs one run with a game
controller connected (a count of 1 to 16 with as many non-zero handles
at `rdx` for `GetConnectedControllers`, against true or false or a
bitmask with nothing written). That waits for the maintainer
(`digest.md`, "Waiting for the maintainer"); without a controller the
position stays narrowed.
## `…VERSION013` 1 and 3: a stat read and a stat write (loop iteration 20)

The two top unknown rows of `gaps.md` (2026-12-01):
`STEAMUSERSTATS_INTERFACE_VERSION013` position 3 (three games) and
position 1 (two games). Loop iteration 16a looked at both and left them
alone ("Rows looked at and not planned here"): every read-by-name
function fits 1, and 3 is a write that seemed to need a look at the
account to tell apart. The recordings show more than that note says: a
name read at 1 and then written at 3 with a number in `r8`, and the
number carried from one run to the next. That gives an experiment that
only watches what the games do (red line 4).

### What is recorded

Logs of `games.json` and the further `run.sh` runs of the same games
(`starts.log`). Values are left out here (a stat value of the test
account is account data); only their behaviour is described.

- **Position 3** (Bongo Cat 3419430, Pixel Puzzles 351030,
  VPet-Simulator 1920960): `rdx` a name as text, `r8` a number with upper
  32 bits zero (0 included), result 1 in every call. `r9` holds the
  length of the name plus one, a small constant or an address: a
  leftover by its look. Calls come in groups followed by position 9
  (confirmed `StoreStats`, experiments 23 and 25). VPet-Simulator calls
  it every 15 seconds with the same four names; the number given with
  one of them grows by the same step each time.
- **Position 1** (Bongo Cat, Pixel Puzzles): `rdx` a name as text, `r8`
  an address (in Bongo Cat with non-zero upper 32 bits), `r9` a leftover
  (in Pixel Puzzles small non-zero numbers), result 1 in every call. No
  text at `r8`.
- **The two together:**
  - Pixel Puzzles, at about 0.4 s, before any other call of a
    `STEAMUSERSTATS` interface: 1 with `players`, then 3 with `players`;
    the same for `a_players_1_1_26`, which is also given to position 22
    (`FindLeaderboard`). In the three earlier runs the number at 3 for
    `players` rose by exactly one from run to run.
  - Bongo Cat, in the maintainer's run (with input): again and again two
    calls of 1 with `PP_PR_2611`, then 3 with `PP_PR_2611` and a number
    one higher than at the 3 before, then 3 with `BongoTap`, `BongoBeat`
    and `BongoMinus`. At start, 1 reads those three names. The agent's
    last run set them once (at about 52 s) and called
    position 9 after it.
  - The `rdx` address of 1 and of the following 3 for the same name is
    the same, and in Pixel Puzzles it is also the name address position
    22 gets.

### Candidates (page read 2026-12-01)

Page: <https://partner.steamgames.com/doc/api/ISteamUserStats>, read on
2026-12-01 for this iteration (its text up to character 100000 of
106178; the function list and the descriptions used here lie in that
part). Quotes from it:

- `GetStat`: "Gets the current value of the a stat for the current
  user." and "The type passed to this function must match the type
  listed in the App Admin panel of the Steamworks website."
- `SetStat`: "Sets / updates the value of a given stat for the current
  user." and "This call only modifies Steam's in-memory state and is
  very cheap"; `nData`: "This must be an absolute value, it will not
  increment or decrement for you." Its return conditions also need the
  type to match.
- `GetGlobalStat`: "You must have called RequestGlobalStats and it needs
  to return successfully via its callback prior to calling this." (the
  same for `GetGlobalStatHistory`); `GetAchievementAchievedPercent`
  needs `RequestGlobalAchievementPercentages` the same way.
- `IndicateAchievementProgress`: "Calling this function will NOT set the
  progress or unlock the achievement"; it returns true only if, among
  others, `nCurProgress` is less than `nMaxProgress`.
- `UpdateAvgRateStat`: "The type must be AVGRATE in the Steamworks
  Partner backend."

**Position 1** (a name in `rdx`, an address in `r8`, result 0 or 1):

| Functions (page) | Ruled out by (experiment 39) |
| --- | --- |
| `GetStat( const char *pchName, int32 *pData )` | fits (C3) |
| `GetStat( const char *pchName, float *pData )` | C3: the four bytes equal the integer N >= 2; a `float` holding N has bits of at least 0x3f800000 |
| `GetAchievement( const char *pchName, bool *pbAchieved )` | C3: the lowest byte is N's lowest byte, at least 2, no flag of 0 or 1 |
| `GetAchievementAndUnlockTime` | P2: a non-zero `r9` below 0x10000 is no pointer (A3) |
| `GetGlobalStat` (`int64`, `double`), `GetGlobalStatHistory` (both), `GetAchievementAchievedPercent` | P1: no `STEAMUSERSTATS` call before the first call of 1, so no global request had returned (page) |
| `SetStat` (`int32`), `IndicateAchievementProgress` | B1: `r8` has non-zero upper 32 bits (A1) |
| `SetStat` (`float`), `SetAchievement`, `ClearAchievement`, `UpdateAvgRateStat`, `GetAchievementIcon` (nothing written at `r8`) | C3 with A8: what is at `r8` after the call is the value the previous run set |
| `FindLeaderboard`, `FindOrCreateLeaderboard` | C1: result 0 or 1, no call handle (A6) |
| `GetAchievementDisplayAttribute`, `GetUserStat` (both), `GetUserAchievement`, `GetUserAchievementAndUnlockTime` | C1: no text at `r8` (the first needs its key there, the others the name; `rdx` holds a name, not a Steam ID) |
| all functions without a name as their first argument (`GetAchievementName`, the leaderboard-handle functions, `GetMostAchievedAchievementInfo`, `GetNextMostAchievedAchievementInfo`, `GetUserStatsData`, `SetUserStatsData`, `RequestGlobalStats`, `RequestUserStats`, `ResetAllStats`, the no-argument functions and the rest) | C1: `rdx` holds a name, in Pixel Puzzles the same address the game gives `FindLeaderboard` (confirmed 22) as its name; B1 for those taking a 32-bit value second (A1) |

**Position 3** (a name in `rdx`, a number in `r8`, result 0 or 1):

| Functions (page) | Ruled out by (experiment 39) |
| --- | --- |
| `SetStat( const char *pchName, int32 nData )` | fits (C2, C3) |
| `SetStat( const char *pchName, float fData )`, `UpdateAvgRateStat` | C3 makes position 1 `GetStat(int32)` returning true for the same name, so the stat's type is `int32`; by the page's type rule both would return false, but 3 returns 1 |
| `SetAchievement`, `ClearAchievement`, `GetAchievementIcon` | C2 and C3 with A7: the stat took exactly the number 3 got, and no other call got the name |
| `IndicateAchievementProgress` | the page ("will NOT set the progress"), and C4: a call returning 1 with `r8` not below `r9` or a 64-bit `r9` (A1) |
| `GetStat` (both), `GetAchievement`, `GetAchievementAndUnlockTime`, `GetGlobalStat` (both), `GetGlobalStatHistory` (both), `GetAchievementAchievedPercent` | C4: a non-zero `r8` below 0x10000 is no pointer (A3) |
| `GetAchievementDisplayAttribute`, the `GetUser…` functions | C1: no text at `r8`; C4 (no pointer) |
| `FindLeaderboard`, `FindOrCreateLeaderboard` | C1: result 0 or 1, no call handle (A6) |
| all functions without a name as their first argument | C1: `rdx` holds a name, the same address as for position 1 with that name |

### Experiment 39 (planned 2026-12-01, before the runs; loop iteration 20)

**Idea:** what position 3 got in `r8` in one run (run A) must come back
from position 1 for the same name in the next run of the same game (run
B), if 3 is
`SetStat(int32)`, 1 is `GetStat(int32)` and the game stored the stats
(position 9) in between. Both games read these names in their first two
seconds, so no input is needed. The experiment changes nothing on the
account; the games write their own stats as they always do (red line 4).

**Needs READS** (`crates/shim-observe`, ADR 0043 and 0053), added on
this plan's branch, one entry:

- `("STEAMUSERSTATS_INTERFACE_VERSION013", 1, Read::OutputBytes("r8"))`:
  the first 16 bytes at the address in `r8` after position 1 returns.

Why no candidate can hand back a ticket, a token, a password or an
account identifier: the candidates for position 1 write the account's
value of a game stat (`GetStat`), an unlock flag (`GetAchievement`, with
an unlock time for `GetAchievementAndUnlockTime`), a global total or
history (`GetGlobalStat`, `GetGlobalStatHistory`) or a percentage
(`GetAchievementAchievedPercent`); the rest of the 16 bytes is the
game's own stack, as for `…VERSION011` position 6 (ADR 0043). The raw
logs stay local. The script prints only counts and match or mismatch,
never a value, a name or an address; `docs/shim/` quotes no stat value.

**Games** (both in `games.json`, both recorded before, no input):
Pixel Puzzles Ultimate Jigsaw Puzzles (351030, group PP) and Bongo Cat
(3419430, group BC). Two fresh `run.sh` runs each, run A and run B,
in this order: Pixel Puzzles A, Bongo Cat A, Pixel Puzzles B, Bongo Cat
B (`run.sh` keeps at least 1 minute between starts, and its account
check, `check_account.py`, runs before each). The logs of the two B
runs are given to the script. VPet-Simulator is not run: it never calls
position 1.

**The previous run** of a game (run A) is found in `starts.log`: the
game's last `log` line before run B's `start` line, with no other start
of the game between. Its log must still be in the proxy's folder, and it
must pass the freshness rule too: its start must be at or after
`PLAN_COMMITTED`. The older runs of these games (2026-11-23) were made
before `run.sh` checked which account the official client uses (commit
a3d12e1, 2026-12-01 02:38:39) and may come from another account, so they
cannot serve as run A.

**Linked names:** a name X is linked when, in both logs, no call other
than 013 positions 1 and 3 got X as a text, the previous log (run A)
has a call of 3 with X and the new log (run B) a call of 1 with X. N is
the low 32 bits of `r8` of the last call of 3 with X in the previous
log. In the logs of 2026-11-23 these were `players` in Pixel Puzzles
(`a_players_1_1_26` also goes to position 22) and `BongoTap`,
`BongoBeat` and `BongoMinus` in Bongo Cat (and `PP_PR_2611`, if it is
still read in December).

**Not decided, fixed now:** if run A of a game makes no call of 3 with
any name that run B gives position 1, that game's comparison is "not
decided" (C2 and C3 print "not decided"; the group is "not decided"
unless another check is a mismatch). "Not decided" is not a match. Bongo
Cat set its tap names in only one of its two agent runs of 2026-11-23
(at about 52 s), so this may happen there. A name that run A set and run
B read but that another position also got is not linked; if that leaves
no linked name, C2 is a mismatch as before.

**Assumptions:**

- A1: a `bool`, an enum or an 8- to 32-bit argument or result arrives
  with the upper 32 bits of its register zero (experiments 23, 24, 31,
  32).
- A3: a pointer a function writes through is NULL or an address of at
  least 0x10000 (experiment 34).
- A6: a `SteamAPICall_t` result has non-zero upper 32 bits (experiment
  23, C).
- A7: a stat of the account changes between two consecutive `run.sh`
  starts of a game only through calls that game makes in those runs (no
  play outside `run.sh`, no change on the server's side), and a position
  with fewer than 50 logged calls had all its calls logged.
- A8: game memory at `r8` that position 1 did not write does not happen
  to hold the value the previous run gave position 3 for that name.

**Predictions** (`tools/shim/experiments/039_stat_read_back.py`), each
group decided by its own game's new log and its previous run's log
(S = `STEAMUSERSTATS_INTERFACE_VERSION013`):

- C0: the previous run is found, started at or after `PLAN_COMMITTED`,
  and its log is readable; every position
  of every `STEAMUSERSTATS` interface has fewer than 50 logged calls in
  it.
- C1: S position 1 is called at least once; every call has an
  `after r8` note, a text at `rdx`, none at `r8`, and returns 0 or 1.
  Every call of S position 3 has a text at `rdx`, none at `r8`, `r8`
  with upper 32 bits zero, and returns 0 or 1.
- C2: at least one linked name (not decided, see above, if run A set
  none of the names run B reads). For each: the last call of 3 with X in
  the previous log has `r8` with upper 32 bits zero and a call of S
  position 9 after it; in the new log no call of 3 with X comes before
  the first call of 1 with X.
- C3: for every linked X, the first call of 1 with X in the new log
  returns 1 and the first four bytes of its `after r8` note, as a
  little-endian number, equal N. For at least one linked X,
  2 <= N < 0x800000 and N's lowest byte is at least 2.
- C4: at least one call of 3 returning 1 with 0 < `r8` < 0x10000 and
  with either non-zero upper 32 bits in `r9` or `r8`'s low 32 bits not
  below `r9`'s.
- Group PP only: P1: the first call of any `STEAMUSERSTATS` interface in
  the new log is a call of S position 1. P2: at least one call of S
  position 1 with 0 < `r9` < 0x10000.
- Group BC only: B1: at least one call of S position 1 with non-zero
  upper 32 bits in `r8`.

Each log given (a run B) must be a different file recorded by `run.sh`
in `starts.log` for one of the two games, one log per game, and both
must be given. Freshness (LOOP.md step 4): a log, or its previous run's
log (run A), whose start is earlier than `PLAN_COMMITTED` (the committer
time of the commit with the final plan text, set in a follow-up commit)
is rejected; while it is `None`, every log is. `--self-check` runs
made-up logs and a made-up `starts.log` through every check (20 cases,
among them "previous run before the plan" (rejected) and two "not
decided" cases, and the unset plan time).

**Plan time:** 2026-12-01 03:04:04, the local committer time of commit
c0b4db2 on `loop/plan-20-userstats013` (the plan after review). Runs A
and B of both games must start at or after it.

**Reading, fixed now:**

- Both groups match: position 1 is confirmed `GetStat( const char *,
  int32 * )` and position 3 `SetStat( const char *, int32 )`, each the
  `int32` overload (under A1, A3, A6, A7 and A8). Group PP rules out
  every other function for both positions; group BC repeats C0 to C4 in
  a second game and adds B1.
- C0 or C2 fails in a group (no fresh previous run, too many calls,
  nothing linked, not stored): that group says nothing about the
  meanings; it may be repeated with a new pair of fresh runs A and B.
- A group is not decided (run A set none of the names run B reads): that
  group says nothing about the meanings; it may be repeated with a new
  pair of fresh runs A and B. With PP matching and BC not decided, the
  positions become "narrowed: GetStat / SetStat (experiment 39)", not
  confirmed.
- PP matches and BC fails only in C3: the positions become "narrowed:
  GetStat / SetStat (experiment 39)", not confirmed. A7 may not hold for
  Bongo Cat (an idle game whose stats may change in ways these two runs
  do not show); a later pair of Bongo Cat runs decides.
- Any other mismatch: no status changes; the note of iteration 16a
  stands.

**Result of experiment 39: not decided** (agent runs by the main session
on 2026-12-01 after the plan time 03:04:04, binaries built from the plan
branch at 852baae, no `rebornd`). Each run was `tools/shim/run.sh <id>
90`. The plan fixed no wait; the agent chose 90 seconds for all four runs
before the runs, because Bongo Cat set its tap names at about 52 s in an
earlier run. The choice has no effect on the predictions. Runs, in the
plan's order:

- Pixel Puzzles run A, `observe-46088` (start 03:24:14): the game did
  not close within 2 minutes of the close request and was force-ended
  (`taskkill /F` of the game process only) under ADR 0060.
- Bongo Cat run A, first attempt (start 03:29:54): the game loaded the
  official `steamclient64.dll` ("PROXY NOT LOADED"), no log; most likely
  because the hung Pixel Puzzles was still running. Not counted. It was
  repeated after the force-end: `observe-51036` (start 03:33), normal
  close.
- Pixel Puzzles run B, `observe-55240` (start about 03:37): again did not
  close within 2 minutes; force-ended the same way.
- Bongo Cat run B, `observe-51464` (start about 03:43), normal close.

Script output (`039_stat_read_back.py` on the two B logs; no account
data):

```text
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C0: previous run found and fresh, 7 positions called in it, all with fewer than 50 logged calls: True -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C1: 15 calls of 1 (each with an after-r8 note, a name, no r8 text, a 0/1 result: True), 9 calls of 3 (each with a name, no r8 text, a 32-bit r8, a 0/1 result: True) -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C2: 1 linked names, each stored after its last set in the previous run and not set before its first read: True -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C3: 1 of 1 linked names read back as the value set in the previous run, 1 of them decisive -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) C4: 2 calls of 3 with a small non-zero r8, result 1 and r9 no greater 32-bit maximum -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) P1: first STEAMUSERSTATS call is a call of 1: True -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) P2: 15 calls of 1 with a small non-zero r9 -> match
observe-55240.log (Pixel Puzzles Ultimate Jigsaw Puzzles) group PP: match
observe-51464.log (Bongo Cat) C0: previous run found and fresh, 8 positions called in it, all with fewer than 50 logged calls: True -> match
observe-51464.log (Bongo Cat) C1: 8 calls of 1 (each with an after-r8 note, a name, no r8 text, a 0/1 result: True), 4 calls of 3 (each with a name, no r8 text, a 32-bit r8, a 0/1 result: True) -> match
observe-51464.log (Bongo Cat) C2: run A set none of the names run B reads at position 1 -> not decided
observe-51464.log (Bongo Cat) C3: nothing to compare -> not decided
observe-51464.log (Bongo Cat) C4: 1 calls of 3 with a small non-zero r8, result 1 and r9 no greater 32-bit maximum -> match
observe-51464.log (Bongo Cat) B1: 8 calls of 1 with a 64-bit r8 -> match
observe-51464.log (Bongo Cat) group BC: not decided
experiment 39: not decided
```

**Reading** (as fixed before the runs, "A group is not decided"): group
PP matches and group BC is not decided, since Bongo Cat's run A set none
of the names its run B read at position 1. Group BC says nothing about
the meanings. With PP matching and BC not decided, the plan makes
`STEAMUSERSTATS_INTERFACE_VERSION013` position 1 "narrowed: GetStat
(experiment 39)" and position 3 "narrowed: SetStat (experiment 39)",
**not confirmed**. Confirming them, the `int32` overloads included,
needs a second game that matches: group BC may be repeated with a new
pair of fresh runs A and B (the plan allows it), or a later plan adds
another game.

**Notes for a later plan:**

- Pixel Puzzles did not close within 2 minutes of the close request in
  both runs and needed a force-end each time. While it still ran, the
  next game started without the proxy. A later plan with Pixel Puzzles
  should expect the force-end, or use a shorter wait; `games.json` has
  no field for such a note, so it is recorded here.
- Bongo Cat sets its stat names (`BongoTap`, `BongoBeat`, `BongoMinus`)
  only in some runs: once in the two agent runs of 2026-11-23, not in
  run A here. A repeat of group BC may again end "not decided"; a plan
  could give it more time or input, or pick another game that reads and
  writes its stats at start every time.

**Repeat of the Bongo Cat group (2026-12-01): not decided.** The plan
allows repeating an undecided group with a new pair of fresh runs. The
main session did so with binaries built from the plan branch at 852baae
(plan time 03:04:04), each run `tools/shim/run.sh 3419430 90` (the same
90 s wait as the first round): run A `observe-47032` (start about
04:56), run B `observe-70060` (start about 05:00). Both loaded the proxy
and closed normally; there was no input. Script output for Bongo Cat
(`039_stat_read_back.py` on the Pixel Puzzles run B log `observe-55240`
and the new Bongo Cat run B log; the Pixel Puzzles lines are unchanged
from above; no account data):

```text
observe-70060.log (Bongo Cat) C0: previous run found and fresh, 8 positions called in it, all with fewer than 50 logged calls: True -> match
observe-70060.log (Bongo Cat) C1: 8 calls of 1 (each with an after-r8 note, a name, no r8 text, a 0/1 result: True), 4 calls of 3 (each with a name, no r8 text, a 32-bit r8, a 0/1 result: True) -> match
observe-70060.log (Bongo Cat) C2: run A set none of the names run B reads at position 1 -> not decided
observe-70060.log (Bongo Cat) C3: nothing to compare -> not decided
observe-70060.log (Bongo Cat) C4: 1 calls of 3 with a small non-zero r8, result 1 and r9 no greater 32-bit maximum -> match
observe-70060.log (Bongo Cat) B1: 8 calls of 1 with a 64-bit r8 -> match
observe-70060.log (Bongo Cat) group BC: not decided
experiment 39: not decided
```

**Reading:** group BC is again not decided, since run A set none of the
names run B read at position 1, and the experiment as a whole stays not
decided. `STEAMUSERSTATS_INTERFACE_VERSION013` positions 1 and 3 stay
"narrowed (experiment 39)", not confirmed. Bongo Cat sets its stat names only
in some runs (at about 52 s in one agent run of 2026-11-23, in neither
run A so far). The agent does not play to provoke
stat writes (red line 4), so group BC is not repeated again without a
new plan; confirming 1 and 3 needs a later plan with another game.

**Not planned:** `…VERSION013` 8 (Bongo Cat, a name and two stack
addresses) and 39 (Coin Maker Simulator); the READS entry here does not
cover them.

## `ISteamClient` warning hook (loop iteration 21)

`python tools/shim/coverage.py` on `main` (2026-12-01): the candidate rows
`SteamClient020` 34 (9 games), `SteamClient021` 32 (8 games),
`SteamClient023` 30 (3 games) and `SteamClient018`/`019` 34 (1 game each),
all "candidate `SetWarningMessageHook`" since iteration 5 and experiment 24
and never tested: the proxy did not check whether `rdx` is code.
Experiment 31 made that check (ADR 0058, `Read::Executable`) for
`SteamUtils009` 16 and confirmed `SetWarningMessageHook` there; this plan
does the same for the `ISteamClient` rows. Page read on 2026-12-01 (one
fetch): <https://partner.steamgames.com/doc/api/ISteamClient>. Argument
registers as in experiment 7 (Microsoft x64 convention); "wide" means
non-zero upper 32 bits.

### What is recorded

Every log in the recorder's data folder whose game asked for one of these
versions (142 logs: reference runs and every later `run.sh` run; raw logs
stay there):

| Version, position | Logs | Calls per log | First call | Later call |
| --- | --- | --- | --- | --- |
| `SteamClient018` 34 | 9 (Gravitas) | 1 | about 65 ms, right after 9 (`GetISteamUtils`), before 5 | none |
| `SteamClient019` 34 | 14 (Dark Deception) | 1 | the same | none |
| `SteamClient020` 34 | 53 | 2 in 46 logs, 1 in 7 (HoloCure, UNBEATABLE) | 54 to 103 ms, right after the first 12, before 5 | `rdx` 0; either about 2 ms later right after 5, or 30 to 70 ms later between two calls of 12 (then `r8` 1) |
| `SteamClient021` 32 | 48 | 2 in 19 logs (Bongo Cat, Chronigma, Fallout Shelter, VPet-Simulator), 1 in 29 | 53 to 102 ms, after 5 | `rdx` 0, at once (VPet-Simulator) or 30 to 45 ms later |
| `SteamClient023` 30 | 18 | 2 | 57 to 79 ms, after 5 | `rdx` 0, at once (Linsips) or 30 to 50 ms later (Cartapli, Coin Maker Simulator) |

- At every first call `rdx` lies where Windows loads program modules
  (upper bits 0x7ffd or 0x7ffe), with the same low 16 bits in every run of
  a game, and the same low 16 bits in different games that seem to ship
  the same `steam_api64` (for example 0x3820 in Cave Crawlers, Outcore and
  UNBEATABLE); so the address most likely lies in the game's
  `steam_api64`, not in `steamclient64` (whose objects lie at 0x7ffc...).
  This is an observation, not a prediction. The proxy logged no text
  behind `rdx`, `r8` or `r9` at any call. `r8` is wide at most first calls
  (a heap address); in The Thief, the Witch, the Toad, and the Mushroom.
  and Pixel Puzzles it is a 32-bit value above 0x10000.
- Every later call has `rdx` exactly 0.
- `rax` is 0 after every call in all 142 logs.
- No call of the game into a hook is visible: the proxy sees calls from the
  game into `steamclient64`, not the other way.

### Every function of the page against the recorded shape

The page lists 31 functions; 22 of them are interface accessors.

| Function (page) | Shape on the page | Ruled out by (experiment 40) |
| --- | --- | --- |
| `SetWarningMessageHook` | `SteamAPIWarningMessageHook_t` (a function); void; "Passing NULL unhooks" | fits W1 and W2 (a function first, NULL later) |
| `GetISteamApps`, `GetISteamController`, `GetISteamFriends`, `GetISteamGameServer`, `GetISteamGameServerStats`, `GetISteamGenericInterface`, `GetISteamHTMLSurface`, `GetISteamHTTP`, `GetISteamInventory`, `GetISteamMatchmaking`, `GetISteamMatchmakingServers`, `GetISteamMusic`, `GetISteamMusicRemote`, `GetISteamNetworking`, `GetISteamRemoteStorage`, `GetISteamScreenshots`, `GetISteamUGC`, `GetISteamUnifiedMessages`, `GetISteamUser`, `GetISteamUserStats`, `GetISteamVideo` | user, pipe, version text; interface pointer | W1 (no text at `r9`); `GetISteamGenericInterface` is also confirmed at 12 |
| `GetISteamUtils` | pipe, version text; pointer | W1 (no text at `r8`; `rdx` wide, not an `int32` pipe, A1); confirmed at 9 |
| `BReleaseSteamPipe`, `ConnectToGlobalUser` | pipe (`int32`); `bool`, `HSteamUser` | W1 under A1 (first `rdx` wide); confirmed at 1 and 2 |
| `ReleaseUser` | pipe, user (`int32`); void | W1 under A1; confirmed at 4 |
| `SetLocalIPBinding` | `uint32` IP, `uint16` port; void | W1 under A1 |
| `CreateLocalUser` | `HSteamPipe *`, `EAccountType`; `HSteamUser`; "Only used by game servers" | W3 under A1 (a wide `r8` is not an enum); also W2 (`HSteamPipe *` points to data, not code) |
| `CreateSteamPipe`, `BShutdownIfAllPipesClosed`, `GetIPCCallCount` | no arguments; `HSteamPipe`, `bool`, `uint32` | W2 under A2 (the game set `rdx` to executable memory outside `steamclient64`); the first two are also confirmed at 0 and 23 (22 for 023) |

The result separates nothing: every function that returns a value can
return 0 (false, a failed handle, a NULL pointer, no IPC calls), so no
prediction is made on `rax` (unlike experiment 31, where the leftover was
not 0).

**Candidate (unchanged):** `SetWarningMessageHook` for `SteamClient020`
34, `SteamClient021` 32 and `SteamClient023` 30; the later call with
`rdx` 0 fits the page's "Passing NULL unhooks".

### Experiment 40 (planned 2026-12-01, before the runs)

**Needs READS** (`crates/shim-observe`, ADR 0053 and 0058), added on this
plan's branch: `("SteamClient020", 34, Read::Executable("rdx"))`,
`("SteamClient021", 32, Read::Executable("rdx"))` and
`("SteamClient023", 30, Read::Executable("rdx"))`. After each call the
proxy logs `after rdx: executable (outside steamclient64)`, `after rdx:
executable (in steamclient64)` or `after rdx: not executable` (also for
`rdx` 0). Only the page protection is asked for (`VirtualQuery`); no byte
at the address is read. A yes or no about page protection carries no
account data. The read kind exists since ADR 0058 ("Later plans may use
both kinds for other calls under ADR 0053"), so no new ADR is needed; the
reserved number 0065 is not used. No change to `reborn-shim-protocol`.

**Assumptions** (as in experiment 31): A1, a `bool`, 8-, 16- or 32-bit
argument (a handle, an enum, a `uint16` port) arrives with the upper 32
bits of its register zero (about the compiled code, not from the page).
A2, a register the game did not set for the call does not point into
executable memory outside `steamclient64` at the first call of every run.
This experiment cannot detect a false A2: if a function without arguments
such as `GetIPCCallCount` were called while `rdx` still held a stale code
pointer into the game's `steam_api64`, W2 would match anyway; that is why
the confirmation is stated "under A1 and A2".

**Predictions** (`tools/shim/experiments/040_client_warning_hook.py`), per
game, with `V` its version and `N` its position:

- W0: the game asked for `V` (`observelog.first_steam_client`).
- W1: `V` position `N` is called at least once; the first call's `rdx` is
  wide; every call's `rdx` is 0 or wide; no call has a text at `rdx`, `r8`
  or `r9`.
- W2: the first call, and every call with a non-zero `rdx`, logged exactly
  `after rdx: executable (outside steamclient64)`; every call with `rdx` 0
  logged exactly `after rdx: not executable`.
- W3: at least one call has a wide `r8`.
- W4: every call returned (a result line); its value is not predicted.

If W0 to W4 match in all three games, `SteamClient020` 34,
`SteamClient021` 32 and `SteamClient023` 30 are confirmed as
"`SetWarningMessageHook` (experiment 40, under A1 and A2)";
`meanings.md`, `status.json` and any shim comment must carry that
wording. A mismatch leaves the candidate as it is, with the mismatch noted
here; a mismatch of only W2 leaves "narrowed: `SetWarningMessageHook` or
`GetIPCCallCount`" (`CreateSteamPipe` and `BShutdownIfAllPipesClosed`
already hold other positions, which also rests on the assumption that a
function has one position); a mismatch of only W3 leaves the candidate
as it is, with the mismatch noted here (no narrowing to `CreateLocalUser`:
W2 already excludes it, its first argument `HSteamPipe *` points to data,
not code).

The script rejects a log given twice, maps each log to its game through
`starts.log` (`observelog.app_of`), needs one log of each of the three
games and rejects a log whose start (`observelog.start_of`) is earlier
than the plan commit (`PLAN_COMMITTED`, the local committer time of the
final plan commit on `loop/plan-21-warning-hook`, set in a follow-up
commit: 2026-12-01 02:51:18, commit `c5385af`, the plan after review). It prints only positions,
counts and match/MISMATCH, no address, register value or text.
`--self-check` runs made-up logs through every point and through the log
checks (duplicate, missing game, unknown game, early or missing start,
unset plan time).

**Already seen** (script with the plan time lifted, on the last `run.sh`
log of each game: `observe-45060` Cave Crawlers, `observe-27548` Bongo
Cat, `observe-22200` Cartapli): W0, W1, W3 and W4 match in all three; W2
mismatches in all three, as expected without the new reads. The
predictions were written from these logs, so they are not the test; only
fresh runs after the plan commit are.

**Runs** (proxy rebuilt from this branch first, `cargo build -p
reborn-shim-observe`): `tools/shim/run.sh 2143030` (Cave Crawlers,
`SteamClient020`), `tools/shim/run.sh 3419430` (Bongo Cat,
`SteamClient021`) and `tools/shim/run.sh 4314560` (Cartapli : Fold Quest,
`SteamClient023`), one run each with the default wait and the normal close
request, at least one minute apart (ADR 0045, 0052). All calls of these
positions happen in the first 150 ms, so a longer run adds nothing; no
input in the games is needed. Each of the three made two calls (a
function, then NULL) in every earlier run, so the NULL branch of W2 is
likely exercised in each, though W2 does not require it.

**What stays open:**

- `SteamClient018` and `019` 34 (Gravitas 1067310, Dark Deception 332950):
  the same shape, one call each, never NULL. Not in this plan (at most
  three games); a later plan can add the same `READS` entries and run both
  games with these predictions. Even if 34 is confirmed there, 7
  ("narrowed: `SetLocalIPBinding` or `SetWarningMessageHook` with a null
  pointer", experiment 24) is left with `SetLocalIPBinding` only under the
  assumption that each function holds one position.
- Whether the game ever receives a message through the hook: the page says
  warnings are sent when running under a debugger and info messages only
  with `-debug_steamapi`, and the proxy does not see calls into the game.
  No recording shows what a hook call carries; a shim answer (accept and
  return nothing, as for `SteamUtils009` 16) would be Reborn's choice.

**Result of experiment 40: match** (agent runs by the main session on
2026-12-01 after the plan time 02:51:18, proxy built from the plan branch
at `27ecd4c`; logs recorded by `run.sh` with the default wait:
`observe-48464` Cave Crawlers (03:10), `observe-15652` Bongo Cat (03:12),
`observe-53416` Cartapli : Fold Quest (03:15); no `rebornd` (the arm said
it could not reach `rebornd` for a shadow session, which this plan does
not need); each game loaded the proxy and exited about 10 s after the
normal close request; no input), checked by the script:

```text
observe-48464.log (Cave Crawlers) W0: asked for SteamClient020, expected SteamClient020 -> match
observe-48464.log (Cave Crawlers) W1: 2 calls of position 34 (1 with rdx 0), first rdx wide: True, 0 with a missing or 32-bit non-zero rdx, 0 with a text -> match
observe-48464.log (Cave Crawlers) W2: first call executable outside steamclient64: True, 0 calls without the expected 'after rdx' line -> match
observe-48464.log (Cave Crawlers) W3: 2 calls with a wide r8 -> match
observe-48464.log (Cave Crawlers) W4: 0 calls without a result line -> match
observe-48464.log (Cave Crawlers): match
observe-15652.log (Bongo Cat) W0: asked for SteamClient021, expected SteamClient021 -> match
observe-15652.log (Bongo Cat) W1: 2 calls of position 32 (1 with rdx 0), first rdx wide: True, 0 with a missing or 32-bit non-zero rdx, 0 with a text -> match
observe-15652.log (Bongo Cat) W2: first call executable outside steamclient64: True, 0 calls without the expected 'after rdx' line -> match
observe-15652.log (Bongo Cat) W3: 1 calls with a wide r8 -> match
observe-15652.log (Bongo Cat) W4: 0 calls without a result line -> match
observe-15652.log (Bongo Cat): match
observe-53416.log (Cartapli : Fold Quest) W0: asked for SteamClient023, expected SteamClient023 -> match
observe-53416.log (Cartapli : Fold Quest) W1: 2 calls of position 30 (1 with rdx 0), first rdx wide: True, 0 with a missing or 32-bit non-zero rdx, 0 with a text -> match
observe-53416.log (Cartapli : Fold Quest) W2: first call executable outside steamclient64: True, 0 calls without the expected 'after rdx' line -> match
observe-53416.log (Cartapli : Fold Quest) W3: 1 calls with a wide r8 -> match
observe-53416.log (Cartapli : Fold Quest) W4: 0 calls without a result line -> match
observe-53416.log (Cartapli : Fold Quest): match
experiment 40: match
```

As fixed beforehand: `SteamClient020` 34, `SteamClient021` 32 and
`SteamClient023` 30 are confirmed as "`SetWarningMessageHook`
(experiment 40, under A1 and A2)". Per the table above: the getters are
ruled out by W1's text checks without an assumption; A1 rules out the
functions whose arguments are a pipe, user, IP, port or account type
(`BReleaseSteamPipe`, `ConnectToGlobalUser`, `ReleaseUser`,
`SetLocalIPBinding`, `CreateLocalUser`) through the wide `rdx` or `r8`;
and A2 rules out the functions without arguments (`CreateSteamPipe`,
`BShutdownIfAllPipesClosed`, `GetIPCCallCount`) by taking the executable
`rdx` as set by the game for this call. This experiment cannot detect a false A2: a stale code pointer
left in `rdx` before a call of `GetIPCCallCount` would match W2 as well.
In all three games the NULL branch of W2 was exercised (one call with
`rdx` 0 each, logged `after rdx: not executable`), which fits the page's
"Passing NULL unhooks". `SteamClient018` and `019` 34 stay candidates, as
the plan says (not in this experiment); 7 of 018 and 019 stays "narrowed".

Now in the shim (`crates/shim/src/objects.rs`,
`client_set_warning_message_hook`): the three positions accept the hook
pointer or NULL and return nothing; the hook is never called and not
stored. The page says warnings reach the hook under a debugger and info
messages only with `-debug_steamapi`; Reborn does not emulate that, which
is Reborn's choice, not a recorded behaviour (no recording shows what a
hook call carries). No proxy shadow entry: the function returns nothing,
so there is no result to compare.

## `STEAMAPPS_INTERFACE_VERSION008` positions 4 and 6 (experiment 41)

- **Page:** <https://partner.steamgames.com/doc/api/ISteamApps>, read
  again 2026-12-01 (one fetch); its constant is still
  `STEAMAPPS_INTERFACE_VERSION008`.
- **Recorded, position 4** (`observelog.py` over the logs of
  `games.json` and every other local log that has the call, 14 runs from
  2026-11-22 on): Linsips and Fallout Shelter call it exactly once per
  run, about 330 to 420 ms after start, on thread 1. `rdx` is `0x0` in
  the runs `starts.log` ties to Linsips and `0x18` in those it ties to
  Fallout Shelter (the other runs show one of the two patterns), `r8` a heap
  address, `r9` `0x12` or `0x1`: leftovers, not arguments a function
  could read through (A3 of experiment 34). The result was
  `0x7ffcead1e120` in all 14 runs of both games: an address inside
  `steamclient64.dll`'s image (the objects it hands out lie at
  `0x7ffceac3....`), the same in every process, so a constant or a
  static buffer of the DLL, not a per-call object. No `shape:` line
  follows, and no READS note so far.
- **Every function on the page, by the recorded shape** (no argument the
  function reads; a 64-bit result pointing into `steamclient64`):
  - return `bool`, `int` or `uint32` (upper 32 bits zero, A1 of
    experiment 34; ruled out by the result): `BGetDLCDataByIndex`,
    `BIsAppInstalled`, `BIsCybercafe`, `BIsDlcInstalled`, `BIsLowViolence`,
    `BIsSubscribed`, `BIsSubscribedApp`, `BIsSubscribedFromFamilySharing`,
    `BIsSubscribedFromFreeWeekend`, `BIsTimedTrial`, `BIsVACBanned`,
    `GetAppBuildId`, `GetAppInstallDir`, `GetCurrentBetaName`,
    `GetNumBetas`, `GetBetaInfo`, `SetActiveBeta`, `GetDLCCount`,
    `GetDlcDownloadProgress`, `GetEarliestPurchaseUnixTime`,
    `GetInstalledDepots`, `GetLaunchCommandLine`, `MarkContentCorrupt`;
  - return nothing (`InstallDLC`, `RequestAllProofOfPurchaseKeys`,
    `RequestAppProofOfPurchaseKey`, `SetGamePerformanceSetting`,
    `SetGameRenderResolution`, `UninstallDLC`): `rax` would be a
    leftover; ruled out by L2 below (a leftover that is the game's
    language text);
  - `GetAppOwner` (`CSteamID`) and `GetFileDetails(const char *)`
    (`SteamAPICall_t`): a Steam ID or call handle is no address that is
    the same in every run of two games, and `GetFileDetails` would read a
    file name at `0x18`; ruled out by the result and L2;
  - `GetLaunchQueryParam(const char *pchKey)` (`const char *`): the key
    would be read at `0x18` in Fallout Shelter; `run.sh` starts games
    without a `steam://run` query, so a value equal to the game's language
    setting is not expected; ruled out by L2;
  - `GetCurrentGameLanguage()` (`const char *`): "Gets the current
    language that the user has set", "Always returns one of the languages
    returned by GetAvailableGameLanguages";
  - `GetAvailableGameLanguages()` (`const char *`): "Gets a comma
    separated list of the languages the current app supports".
- **Telling the two apart:** the text. The official client keeps the
  language chosen per game in `steamapps/appmanifest_<app id>.acf`,
  `UserConfig` -> `language` (a local file). On 2026-12-01 the manifests
  of Fallout Shelter and Linsips name two different languages. The current
  language is one name equal to that setting in each game; the list
  holds a comma for a game with more than one language. The values are a
  client setting, not account data; the script and this file still print
  only yes/no.
- **New READS entry** (ADR 0053): `("STEAMAPPS_INTERFACE_VERSION008", 4,
  Read::ResultText)` in `crates/shim-observe`. Neither candidate (nor any
  function the shape leaves) can hand back a ticket, a token, a password
  or an account identifier; the read logs only 2 to 64 printable ASCII
  characters, so a list longer than 64 characters gives `result: no
  text`. Positions 0, 6 and 7 (ownership) are not read.

### Position 6: no experiment

- **Recorded:** only Plant Therapy, more often than noted above: 9 calls
  in the reference log, 50 and more in later runs, every one with `rdx`
  2505120 (the game's own app ID), `r8` `0x2`, `r9` a stack address, and
  result 1.
- **By shape:** `r8` `0x2` is no pointer, which rules out
  `GetAppInstallDir`, `GetInstalledDepots` and `GetDlcDownloadProgress`
  (A3). Left: `BIsSubscribedApp`, `BIsAppInstalled` and `BIsDlcInstalled`
  (one app ID, `bool`; the page says `BIsAppInstalled` "only works for
  base applications" and `BIsDlcInstalled` is for DLC),
  `GetEarliestPurchaseUnixTime` (a purchase time of 1 is not expected),
  and the `void` calls taking an app ID (`InstallDLC`, `UninstallDLC`,
  `RequestAppProofOfPurchaseKey`) with a leftover of 1.
- **Why no plan:** for the game's own app ID, owned and installed,
  "subscribed" and "installed" are both true. Separating them needs a
  call about an app owned but not installed, or installed but not owned;
  no game in `games.json` makes one. The answer is ownership data (red
  line 3, ADR 0055): nothing about it goes into the shim or the proxy's
  answers from this note. It stays a candidate until a recording asks
  about another app.

### Experiment 41 (planned 2026-12-01, before the runs)

One agent run (ADR 0044) of each game with `tools/shim/run.sh`, the
proxy built from this plan's branch (with the READS entry), each to its
first screen and closed normally: Fallout Shelter (588430), then, at
least one minute later (ADR 0045), Linsips (4301370). No input beyond
what reaching the first screen needs (ADR 0049); no language setting is
changed. Then `python tools/shim/experiments/041_apps_language.py
<log> <log>` with both logs.

**Assumptions:** A1 as in experiment 34 (a `bool`, 8-, 16- or 32-bit
result has the upper 32 bits of `rax` zero). A2: each game offers more
than one language, so its list would hold a comma; checked by the script
(L0), no longer by hand. A3: `UserConfig` -> `language` of the app
manifest is the language the official client starts the game in.

**Predictions** (per game; `A` = `STEAMAPPS_INTERFACE_VERSION008`):

- **L0.** The game's entry in the official client's local app info cache
  (`appcache/appinfo.vdf`, `common` -> `supported_languages`, counting the
  languages whose entry holds `supported` "true") lists at least two
  languages, and the manifest's `UserConfig` -> `language` is one of
  them. The script reads the cache itself (format 41, magic `0x07564429`,
  also called "v29" after its low byte: header, string table, one binary
  KeyValues entry per app; and the shard files of format 42, in case the
  official client splits the cache before the runs). Sources, in the
  script: SteamDatabase/SteamAppInfo `README.md` and
  `SteamAppInfoParser/AppInfo.cs`, ValveResourceFormat/ValveKeyValue
  `KV1BinaryReader.cs` (all MIT), and the value types of Reborn's
  `crates/formats/src/binary.rs`. It prints yes/no and counts only;
  `--l0` runs this check alone, without logs. On 2026-12-01, before the
  plan time, `--l0` gave a match for both games.
- **L1.** Position 4 is called at least once; every call returns a result
  with non-zero upper 32 bits and has exactly one READS note.
- **L2.** Every note is a text of lower-case letters `a`-`z` only (one
  language name, no comma), the same in every call of the log, and equal
  to `UserConfig` -> `language` in the game's app manifest.
- **L3** (both games). The two manifests name different languages, so no
  constant text can pass L2 in both.

**Reading, fixed beforehand:** L0 to L3 match: `GetCurrentGameLanguage`
is confirmed for position 4 (L0 makes A2 a scripted check: the list would
hold a comma in both games; every other function on the page is ruled out
above). L1 to L3 match but L0 mismatches in a game: the result stays
"narrowed" (to `GetCurrentGameLanguage`, or the list of a game with one
language), not confirmed, and the script says so. A text with a comma whose items include the manifest language:
`GetAvailableGameLanguages` (L2 mismatches; confirmed if it does so in
both games). `result: no text` in a game: not decided (a list longer than
64 characters); a narrower read would need its own plan. Anything else is
a mismatch for both candidates and is recorded as such.

The script rejects a log given twice, a log `starts.log` does not tie to
one of the two games (one log per game), and a log whose start is earlier
than `PLAN_COMMITTED` (left `None` until the final plan commit); it prints
only counts, yes/no and match or mismatch, never the text, the language
or addresses. `--self-check` runs it on made-up logs.

**Plan time:** 2026-12-01 03:01:06 (local committer time of commit
f6fd01a on `loop/plan-22-apps-language`, the plan after review);
`PLAN_COMMITTED` holds it, so only logs started later count.

**Result of experiment 41: match** (agent runs by the main session on
2026-12-01 after the plan time 03:01:06, proxy built from the plan branch
at ed8f384; logs recorded by `run.sh` with its default wait:
`observe-69620` Fallout Shelter at 03:18, `observe-20260` Linsips at
03:21; no `rebornd` needed; both loaded the proxy and closed after the
normal close request, after about 10 s and 5 s; no input, no language
setting changed). Checked by the script:

```text
observe-69620.log (Fallout Shelter) L0: app info read: True, 6 supported languages, manifest language found: True, among them: True -> match
observe-69620.log (Fallout Shelter) L1: 1 calls of 4, 1 returned, all results 64-bit: True, one note each: True -> match
observe-69620.log (Fallout Shelter) L2: 1 texts, 0 without text, one lower-case word each: True, all the same: True, manifest language found: True, equal to it: True, texts with a comma: 0 -> match
observe-69620.log (Fallout Shelter) reading: language name
observe-20260.log (Linsips) L0: app info read: True, 2 supported languages, manifest language found: True, among them: True -> match
observe-20260.log (Linsips) L1: 1 calls of 4, 1 returned, all results 64-bit: True, one note each: True -> match
observe-20260.log (Linsips) L2: 1 texts, 0 without text, one lower-case word each: True, all the same: True, manifest language found: True, equal to it: True, texts with a comma: 0 -> match
observe-20260.log (Linsips) reading: language name
L3: the two manifests name different languages: True -> match
reading: GetCurrentGameLanguage confirmed
experiment 41: match
```

As fixed beforehand: L0 to L3 matched in both games, so
`STEAMAPPS_INTERFACE_VERSION008` position 4 is confirmed as
`GetCurrentGameLanguage` (experiment 41, under A1 and A3; A2 is no longer
an assumption: L0 checked from the app info cache that both games offer
more than one language, 6 and 2, so their lists would hold a comma, and
no text had one). Every other function on the page was ruled out by the
recorded shape above, `GetAvailableGameLanguages` by L2 with L0, and a
constant text by L3 (the two manifests name different languages and
each game returned its own). Position 6 stays an observation note as
planned: no experiment, no shim answer, no shadow entry (ownership data,
ADR 0055).

**In the shim since 2026-12-01** (`crates/shim/src/objects.rs`,
`current_game_language`, `game_language`): position 4 returns a pointer
to a NUL-terminated language name that stays valid and the same for the
process lifetime (computed once, as the recorded result was the same
address in every call). The name is `UserConfig` -> `language` of the
app manifest (A3) of the library the game's executable lies in
(`<library>/steamapps/appmanifest_<app id>.acf` for an executable below
`<library>/steamapps/common/<installdir>/`; the manifest's `appid` must
be the session's app and its `installdir` the game's folder;
`reborn_formats::app_manifest::game_language`), and it must be one word
of `a`-`z` as L2 recorded. Without such a manifest or language, or with
another shape, the process stops with the reason: no recorded behaviour
says what the official client answers then, so no language is made up
(no "english" fallback). Manifests Reborn writes have an empty
`UserConfig`, so a game Reborn installed itself gets no answer until
Reborn keeps a language setting. `rebornd` is not asked: the shim
protocol has no language request. Shadow entry in the proxy
(`Shadow::GameLanguage`, the same steps for the app given by
`reborn-observe arm --app`, compared with the text the official client's
result points to; the log says only match, mismatch or why not); not
run yet.

## `…VERSION013` 5 and `…VERSION012` 6: what the call writes (loop iteration 24)

Two candidate rows of `gaps.md` (2026-12-01):
`STEAMUSERSTATS_INTERFACE_VERSION013` position 5 (three games) and
`STEAMUSERSTATS_INTERFACE_VERSION012` position 6 (two games), both with
the candidate of loop iteration 7 ("UserStats: reading a value by name"):
`GetAchievement`, `GetStat`, `GetGlobalStat` or
`GetAchievementAchievedPercent` (or a name-only write). That note ends
with "telling them apart needs the bytes written at `r8`". This plan adds
that read. It does not touch `…VERSION013` 1 and 3 (experiment 39, pull
request #74).

### What is recorded

Logs of `games.json` and the further `run.sh` runs of the same games
(`starts.log`). Names below are public achievement or stat API names of
the games (as in experiment 32); no value of the test account is given.

- **`…VERSION013` 5, Cartapli : Fold Quest (4314560)**, three runs
  (2026-11-22): 19 calls within about 4 ms at about 1.2 s, each with a
  different name as text in `rdx` (`CLEAR_TUTORIAL_ACHIEVEMENT`,
  `DECKED_OUT_ACHIEVEMENT`, ...), the same stack address in `r8` (non-zero
  upper 32 bits), `r9` the length of the name plus one; 12 results 1, 7
  results 0, the same names each time. The only `STEAMUSERSTATS` call
  before them is 013 15 (confirmed `RequestUserStats`); no other call
  gets these names.
- **`…VERSION013` 5, Bongo Cat (3419430)**: once with `PET_1`, result 1,
  directly followed by 013 8 with `PET_1` and two stack addresses in `r8`
  and `r9`. 013 37 (narrowed: `RequestGlobalStats`,
  `RequestGlobalAchievementPercentages` or `AttachLeaderboardUGC`) comes
  before it.
- **`…VERSION013` 5, Pixel Puzzles Ultimate Jigsaw Puzzles (351030)**: 13
  calls at about 9 to 11 s with names like
  `complete_pack_51_puzzle_2`, 7 results 1; `r8` is the same address that
  013 1 gets for its stat names between them.
- **`…VERSION012` 6, One's Own Exile (3086720)**, six runs: 16 calls at
  about 65 ms, after 012 0 (`RequestCurrentStats`) and 14
  (`GetNumAchievements`, result 16), each directly after a call of 012 15
  (`GetAchievementName`) with index 0 to 15. In a run before the
  achievement-name shadow (`observe-56900`, 2026-11-22), whose log still
  shows 15's result text, every one of the 16 names at 6 is the text 15
  had just returned for that index (`Adornments` and so on). `r8` is the
  same stack address in all 16 calls; `r9` is a heap address. Results:
  all 1, except in `observe-50000` (experiment 37, the official client
  signed in to another account), where all 16 were 0.
- **`…VERSION012` 6, Fallout Shelter (588430)**, four runs: 35 calls at
  about 0.4 s, all result 0, 27 with a stat-like name as text
  (`TotalNumberOfRoomsRushed` and so on), `r9` the length of the name
  plus one in those 27 calls and an address in the other 8. Each named
  call is directly followed by 012 2 with the same name, result 1.

### Candidates (page read 2026-12-01)

Page: <https://partner.steamgames.com/doc/api/ISteamUserStats>, read once
for this iteration. Its functions: `AttachLeaderboardUGC`,
`ClearAchievement`, `DownloadLeaderboardEntries`,
`DownloadLeaderboardEntriesForUsers`, `FindLeaderboard`,
`FindOrCreateLeaderboard`, `GetAchievement`,
`GetAchievementAchievedPercent`, `GetAchievementAndUnlockTime`,
`GetAchievementDisplayAttribute`, `GetAchievementIcon`,
`GetAchievementName`, `GetDownloadedLeaderboardEntry`, `GetGlobalStat`
(`int64`, `double`), `GetGlobalStatHistory` (`int64`, `double`),
`GetLeaderboardDisplayType`, `GetLeaderboardEntryCount`,
`GetLeaderboardName`, `GetLeaderboardSortMethod`,
`GetMostAchievedAchievementInfo`, `GetNextMostAchievedAchievementInfo`,
`GetNumAchievements`, `GetNumberOfCurrentPlayers`, `GetStat` (`int32`,
`float`), `GetTrophySpaceRequiredBeforeInstall`, `GetUserAchievement`,
`GetUserAchievementAndUnlockTime`, `GetUserStat` (`int32`, `float`),
`GetUserStatsData`, `IndicateAchievementProgress`, `RequestCurrentStats`,
`RequestGlobalAchievementPercentages`, `RequestGlobalStats`,
`RequestUserStats`, `ResetAllStats`, `SetAchievement`, `SetStat`
(`int32`, `float`), `SetUserStatsData`, `StoreStats`,
`UpdateAvgRateStat`, `UploadLeaderboardScore`. Quotes used here:

- `GetAchievement( const char *pchName, bool *pbAchieved )`: "Returns the
  unlock status of the achievement." and "If the call is successful then
  the unlock status is returned via the pbAchieved parameter."
- `GetStat( const char *pchName, int32 *pData )` and
  `GetStat( const char *pchName, float *pData )`: "The variable to return
  the stat value into."
- `GetGlobalStat`: "You must have called RequestGlobalStats and it needs
  to return successfully via its callback prior to calling this." (the
  same for `GetGlobalStatHistory`); `GetAchievementAchievedPercent`:
  "Returns true upon success; otherwise false if
  RequestGlobalAchievementPercentages has not been called"; the same
  request is needed before `GetMostAchievedAchievementInfo`, which
  "Returns -1 if RequestGlobalAchievementPercentages has not been
  called".
- `GetAchievementAndUnlockTime( const char *pchName, bool *pbAchieved,
  uint32 *punUnlockTime )`: the same flag as its second argument, an
  unlock time at its third.

Both positions have the same recorded shape (a name in `rdx`, an address
in `r8`, result 0 or 1), so one table serves both. C0 to C7 are the
checks of experiment 43 below.

| Functions (page) | Ruled out by (experiment 43) |
| --- | --- |
| `GetAchievement( const char *pchName, bool *pbAchieved )` | fits (C1 to C7) |
| `GetAchievementAndUnlockTime` | C7: a non-zero `r9` below 0x10000 is no pointer (A3); Cartapli for 013, Fallout Shelter for 012 |
| `GetStat` (`int32`, `float`) | C5: bytes 1..3 at `r8` differ between two runs for a name whose stat could not change in between (A7); a stored `int32` or `float` would be the same four bytes in both runs |
| `GetGlobalStat` (both), `GetGlobalStatHistory` (both), `GetAchievementAchievedPercent` | C2 (A11): result 1 although no `STEAMUSERSTATS` call before the first call of the position can have been `RequestGlobalStats` or `RequestGlobalAchievementPercentages` (all are confirmed other functions); the page requires that request first |
| `GetMostAchievedAchievementInfo`, `GetNextMostAchievedAchievementInfo` | C1: `r8` (the first's `uint32` buffer length) and `rdx` (the second's `int` iterator) have non-zero upper 32 bits (A1); and C2 (the same request, A11) |
| every other function on the page; none writes at the address in `r8` (`ClearAchievement`, `SetAchievement`, `GetAchievementIcon` and `FindLeaderboard` take only a name, so `r8` holds leftover data; `SetStat` (`float`) and `UpdateAvgRateStat` get their numbers in `xmm2` (and `xmm3`) under the Microsoft x64 calling convention, so `r8` holds leftover data there too, not a value; `SetStat` (`int32`) and `IndicateAchievementProgress` take a number in `r8`; `GetAchievementDisplayAttribute`, `GetUserAchievement`, `GetUserAchievementAndUnlockTime`, `GetUserStat` (both) and `DownloadLeaderboardEntriesForUsers` only read there; the rest take no argument there or a number) | C6: a 0 and later a 1 at the same address, with no other call between that got it, so a call of this position wrote the 1 (A10) |

### Experiment 43 (planned 2026-12-01, before the runs; loop iteration 24)

**Idea:** `GetAchievement` writes one byte, the unlock flag, 0 or 1, at
`r8` and leaves the next bytes alone; `GetStat` writes a four-byte value
that stays the same from one run to the next while the game does not set
it; the global readers fail without their request. Reading the 16 bytes
at `r8` after each call, in two runs of the same game, separates them.
Nothing on the account is changed; the games only start and close as
`run.sh` runs them (red line 4).

**Needs READS** (`crates/shim-observe`, ADR 0043 and 0053), added on this
plan's branch, two entries:

- `("STEAMUSERSTATS_INTERFACE_VERSION012", 6, Read::OutputBytes("r8"))`;
- `("STEAMUSERSTATS_INTERFACE_VERSION013", 5, Read::OutputBytes("r8"))`:
  the first 16 bytes at the address in `r8` after the call returns.

Why no candidate can hand back a ticket, a token, a password or an
account identifier: the candidates write the unlock flag of one of the
game's achievements (`GetAchievement`; `GetAchievementAndUnlockTime`
also an unlock time, elsewhere), the value of a game stat (`GetStat`), a
global total or history (`GetGlobalStat`, `GetGlobalStatHistory`) or a
percentage (`GetAchievementAchievedPercent`); the rest of the 16 bytes
is the game's own memory, as for `…VERSION011` 6 (ADR 0043, experiment
2). The raw logs stay local; the script prints only counts, yes/no and
match, not decided or MISMATCH, never a byte, a name or an address. An
unlock flag is account data: `docs/shim/` quotes none and no count of
set flags. One thing does follow from a quoted result: a C6 match means
that, at the time of that run, at least one of the achievements the game
asked about was locked and at least one unlocked for the test account
(a 0 and a 1 were read). Nothing beyond that follows from the quoted
output.

**Games and runs** (all in `games.json`, recorded before, no input
needed; the calls come in the first 0.1 to 1.3 s):

- Cartapli : Fold Quest (4314560), 013 position 5: two runs, A and B.
- One's Own Exile (3086720), 012 position 6: two runs, A and B.
- Fallout Shelter (588430), 012 position 6: one run (only C0, C1 and
  C7; its calls return 0, so it shows no flag).

Order: Cartapli A, One's Own Exile A, Fallout Shelter, Cartapli B, One's
Own Exile B (`run.sh` keeps at least 1 minute between starts, and its
account check, `check_account.py`, runs before each). Runs A and B of a
game must be consecutive starts of that game in `starts.log`. Bongo Cat
is not run (013 37 comes first, so C2 cannot hold), nor Pixel Puzzles
(013 1 gets the same address between the calls; at most three games).

**Assumptions:**

- A1: a `bool`, an enum or an 8- to 32-bit argument arrives with the
  upper 32 bits of its register zero (experiments 23, 24, 31, 32).
- A3: a pointer a function writes through is NULL or an address of at
  least 0x10000 (experiment 34).
- A7: between two consecutive `run.sh` starts of a game, the account's
  stats and achievements change only through calls that game makes in
  those runs, and only through a call that gets the stat's or
  achievement's name as text; a position with fewer than 50 logged calls
  had all its calls logged (`LOG_FIRST` in `proxy.rs`).
- A10: game code does not write the value 1 into the byte at the address
  it passes in `r8` between calls of the position (a caller may clear an
  output variable before a call, not set it); another call writes there
  only if it got that address in `rdx`, `r8` or `r9`.
- A11: the request the page requires before `GetGlobalStat`,
  `GetGlobalStatHistory`, `GetAchievementAchievedPercent` and
  `GetMostAchievedAchievementInfo` (`RequestGlobalStats` or
  `RequestGlobalAchievementPercentages`) is needed again in each game
  process: the official client keeps no global stats or percentages
  from an earlier process (or from its own window) that would let these
  functions succeed without a request in this process. The page does
  not say so either way; this is an assumption. If it is wrong, C2 rules
  out none of them: `GetGlobalStat` (`int64`) or
  `GetAchievementAchievedPercent` (`float`) could return 1 without a
  request here and write a total or a percentage at `r8`. C3 then holds
  only if the lowest byte of every such value happens to be 0 or 1
  (unlikely over 12 or 16 calls, not excluded), C5 can match because a
  global total changes between runs, and C6 can match on two names'
  values; a confirmation would then be wrong.

**Predictions** (`tools/shim/experiments/043_achievement_flag_reads.py`;
P is the game's position, CA Cartapli, OE One's Own Exile, FS Fallout
Shelter):

- C0 (every log): every position of every `STEAMUSERSTATS` interface has
  fewer than 50 logged calls. For runs A and B of a game: different start
  times and no other start of that game between them.
- C1 (CA, OE): P is called; every call has a text at `rdx` and an `rdx`
  with non-zero upper 32 bits, no text at `r8`, an `r8` of at least
  0x10000 with non-zero upper 32 bits, and returns 0 or 1; every call
  returning 1 has an `after r8` line with 16 bytes. (FS): P is called; at
  least one call has a text at `rdx`; every call has no text at `r8`, an
  `r8` as above, and returns 0 or 1.
- C2 (CA, OE; A11): every `STEAMUSERSTATS` call before the first call of
  P is 013 15 (CA), or 012 0, 14 or 15 (OE); at least one call of P
  returns 1.
- C3 (CA, OE): byte 0 after every call of P returning 1 is 0 or 1.
- C5 (CA, OE; runs A and B): a linked name is a name given to P in both
  runs and to no other logged call in either, whose first call of P
  returns 1 in both runs with 16 bytes after. At least one linked name;
  byte 0 equal in both runs for every linked name (else MISMATCH);
  **match** when, for at least one linked name, bytes 1..3 differ between
  the runs, **not decided** when they are equal for all.
- C6 (CA, OE; either run): **match** when, at one address in `r8`, a call
  of P returning 1 left byte 0 = 0 and a later call returning 1 left
  byte 0 = 1, with no call of another position or interface between them
  that got that address in `rdx`, `r8` or `r9`; else **not decided**.
- C7 (CA, FS): at least one call of P with 0 < `r9` < 0x10000.

Each log must be a different file recorded by `run.sh` in `starts.log`
for one of the three games, two logs each for CA and OE, one for FS.
Freshness (LOOP.md step 4): a log whose start is earlier than
`PLAN_COMMITTED` (the local committer time of the commit with the final
plan text, set in a follow-up commit after the review) is rejected;
while it is `None`, every log is. `--self-check` runs made-up logs and a
made-up `starts.log` in a temporary folder through every check and
through the log checks (the unset plan time, a log given twice, a log of
another game, a log started before the plan time, a missing game,
another start between runs A and B), each with its exact message line;
each case that changes one check asserts the exact lines of the checks
that fail or are not decided, and that no other check line does.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan
after review, as `run.sh` writes `starts.log`): 2026-12-01 03:45:13
(commit `b6a34c1` on `loop/plan-24-userstats-reads`). A log started
earlier is rejected.

**Reading, fixed now:**

- Every check of an interface's games matches: that position is
  confirmed `GetAchievement( const char *, bool * )` (under A1, A3, A7,
  A10 and A11): 013 5 by Cartapli, 012 6 by One's Own Exile and Fallout
  Shelter.
- Nothing is a MISMATCH but C5 is not decided: the position becomes
  "narrowed: GetAchievement or GetStat (experiment 43)" (if C6 matched).
- Nothing is a MISMATCH but C6 is not decided (for example when none of
  the game's achievements that the test account has unlocked comes after
  a locked one in the game's order): the position becomes "narrowed:
  GetAchievement or a function that writes nothing at r8 (experiment
  43)"; among those taking a name first, `SetAchievement`,
  `ClearAchievement`, `GetAchievementIcon`, `SetStat` (`float`),
  `UpdateAvgRateStat` and `FindLeaderboard( const char
  *pchLeaderboardName )` remain. `FindLeaderboard` returns a
  `SteamAPICall_t` handle; C1 accepts results 0 and 1, and nothing
  recorded or quoted from the page says which values a handle can take,
  so its result type does not rule it out. If C5 is not decided either,
  `GetStat` stays in that list too. A later pair of runs, after the test account
  has unlocked an achievement by normal play, can decide C6.
- C0 fails (a start between, too many calls): that game says nothing; it
  may be repeated with a new pair of runs.
- Any other MISMATCH: no status changes; the result is recorded with the
  checks that failed. A C3 MISMATCH (byte 0 neither 0 nor 1 after a call
  returning 1, with C1 matching) rules out `GetAchievement` for that
  position.

**What may be quoted** (ADR 0043, 0063): the script's output (counts,
yes/no, match / not decided / MISMATCH), with what a C6 match implies
(at least one locked and one unlocked achievement, see above). Never a
byte at `r8`, an unlock flag or how many are set, a stat value, an
address or a register value.

**Result of experiment 43: not decided** (agent runs by the main session
on 2026-12-01 after the plan time 03:45:13, proxy built from the plan
branch at 755db51; logs recorded by `run.sh` with its default wait, in
the plan's order: `observe-71196` Cartapli : Fold Quest A at 03:56,
`observe-70744` One's Own Exile A at 03:59, `observe-54624` Fallout
Shelter at 04:02, `observe-12384` Cartapli B at 04:05, `observe-56064`
One's Own Exile B at about 04:08; `run.sh`'s account check ran before
each start; no `rebornd` needed; all five loaded the proxy and closed
normally; no input). Checked by the script
(`043_achievement_flag_reads.py`, the five logs):

```text
observe-71196.log (Cartapli : Fold Quest) C0: at most 19 logged calls of one STEAMUSERSTATS position -> match
observe-71196.log (Cartapli : Fold Quest) C1: 19 of 19 calls of 013 #5 with a name, an output address and result 0 or 1; 12 of 12 returning 1 with 16 bytes after -> match
observe-71196.log (Cartapli : Fold Quest) C2: 1 STEAMUSERSTATS calls before the first, 0 of another position; 12 calls returning 1 -> match
observe-71196.log (Cartapli : Fold Quest) C3: byte 0 is 0 or 1 after 12 of 12 calls returning 1 -> match
observe-71196.log (Cartapli : Fold Quest) C6 (this run): a 0 and later a 1 at the same address: no
observe-71196.log (Cartapli : Fold Quest) C7: 19 calls with a small non-zero r9 (no pointer) -> match
observe-12384.log (Cartapli : Fold Quest) C0: at most 19 logged calls of one STEAMUSERSTATS position -> match
observe-12384.log (Cartapli : Fold Quest) C1: 19 of 19 calls of 013 #5 with a name, an output address and result 0 or 1; 12 of 12 returning 1 with 16 bytes after -> match
observe-12384.log (Cartapli : Fold Quest) C2: 1 STEAMUSERSTATS calls before the first, 0 of another position; 12 calls returning 1 -> match
observe-12384.log (Cartapli : Fold Quest) C3: byte 0 is 0 or 1 after 12 of 12 calls returning 1 -> match
observe-12384.log (Cartapli : Fold Quest) C6 (this run): a 0 and later a 1 at the same address: no
observe-12384.log (Cartapli : Fold Quest) C7: 19 calls with a small non-zero r9 (no pointer) -> match
Cartapli : Fold Quest runs A and B C0: starts differ: yes, other starts between: 0 -> match
Cartapli : Fold Quest runs A and B C5: 12 linked names, byte 0 differs between the runs for 0, bytes 1..3 differ (byte 0 equal) for 0 -> not decided
Cartapli : Fold Quest runs A and B C6: not decided
observe-70744.log (One's Own Exile) C0: at most 16 logged calls of one STEAMUSERSTATS position -> match
observe-70744.log (One's Own Exile) C1: 16 of 16 calls of 012 #6 with a name, an output address and result 0 or 1; 16 of 16 returning 1 with 16 bytes after -> match
observe-70744.log (One's Own Exile) C2: 3 STEAMUSERSTATS calls before the first, 0 of another position; 16 calls returning 1 -> match
observe-70744.log (One's Own Exile) C3: byte 0 is 0 or 1 after 16 of 16 calls returning 1 -> match
observe-70744.log (One's Own Exile) C6 (this run): a 0 and later a 1 at the same address: no
observe-56064.log (One's Own Exile) C0: at most 16 logged calls of one STEAMUSERSTATS position -> match
observe-56064.log (One's Own Exile) C1: 16 of 16 calls of 012 #6 with a name, an output address and result 0 or 1; 16 of 16 returning 1 with 16 bytes after -> match
observe-56064.log (One's Own Exile) C2: 3 STEAMUSERSTATS calls before the first, 0 of another position; 16 calls returning 1 -> match
observe-56064.log (One's Own Exile) C3: byte 0 is 0 or 1 after 16 of 16 calls returning 1 -> match
observe-56064.log (One's Own Exile) C6 (this run): a 0 and later a 1 at the same address: no
One's Own Exile runs A and B C0: starts differ: yes, other starts between: 0 -> match
One's Own Exile runs A and B C5: 16 linked names, byte 0 differs between the runs for 0, bytes 1..3 differ (byte 0 equal) for 16 -> match
One's Own Exile runs A and B C6: not decided
observe-54624.log (Fallout Shelter) C0: at most 35 logged calls of one STEAMUSERSTATS position -> match
observe-54624.log (Fallout Shelter) C1: 35 calls of 012 #6, 27 with a name, 35 with an output address and result 0 or 1 -> match
observe-54624.log (Fallout Shelter) C7: 27 calls with a small non-zero r9 (no pointer) -> match
STEAMUSERSTATS_INTERFACE_VERSION013 position 5: not decided
STEAMUSERSTATS_INTERFACE_VERSION012 position 6: not decided
experiment 43: not decided
```

**Reading, as fixed beforehand.** Nothing is a MISMATCH: C0 to C3 and C7
matched in every log they apply to, C0 also for both pairs of runs. C6
is not decided in either game, so neither position is confirmed. By the
plan's rule for an undecided C6:

- **`STEAMUSERSTATS_INTERFACE_VERSION012` 6** (One's Own Exile, Fallout
  Shelter): C5 matched for One's Own Exile (bytes 1..3 differed between
  the runs for 16 linked names, byte 0 equal), which rules out `GetStat`
  (`int32`, `float`) under A7. The position becomes "narrowed:
  GetAchievement or a function that writes nothing at r8 (experiment
  43)": `GetAchievement`, or among the functions taking a name first,
  `SetAchievement`, `ClearAchievement`, `GetAchievementIcon`, `SetStat`
  (`float`), `UpdateAvgRateStat` and `FindLeaderboard`.
- **`STEAMUSERSTATS_INTERFACE_VERSION013` 5** (Cartapli : Fold Quest): C5
  is not decided as well (bytes 1..3 equal for all 12 linked names), so
  `GetStat` stays in that list: "narrowed: GetAchievement, GetStat or a
  function that writes nothing at r8 (experiment 43)".
- For both positions, as the table above fixes:
  `GetAchievementAndUnlockTime` is ruled out by C7 (Cartapli for 013,
  Fallout Shelter for 012); the global readers (`GetGlobalStat`,
  `GetGlobalStatHistory`, `GetAchievementAchievedPercent`) by C2 under
  A11; `GetMostAchievedAchievementInfo` and
  `GetNextMostAchievedAchievementInfo` by C1 and C2.

Nothing is confirmed, and no status says `GetAchievement` alone. Since
C6 did not match, nothing about the test account's achievements follows
from this output. C6 can only match once the test account has an
achievement unlocked that comes after a locked one in the game's order;
the agent never unlocks achievements (red line 4), so this changes only
if the maintainer plays one of these games normally. A later pair of
runs could then decide C6, as the plan says.

## `STEAMREMOTESTORAGE_INTERFACE_VERSION014` and `016` position 13: no separating experiment (loop iteration 25)

Gap rows `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 13 (2 games) and
`STEAMREMOTESTORAGE_INTERFACE_VERSION014` 13 (1 game). Page re-read
2026-12-01: <https://partner.steamgames.com/doc/api/ISteamRemoteStorage>
(one read; the text up to the callbacks). Experiment number 44 was
reserved for this row and is **not used**: no experiment that only
observes the game's own calls can rule out the other candidates (below).
No game was run for this iteration.

### What is recorded

Every log of the recorder's data folder that has the position
(`tools/shim/observelog.py`; argument registers as in experiment 7):

- **Version 014, Cave Crawlers (2143030), 17 logs:** one call at about
  1 s, the first remote storage call of the run. `rdx` is the text
  `MainPlayerData.json`, `r8` an address on the game's stack (the same
  low bits in every log, the upper bits differ), `r9` a leftover
  (`0x8101010101010100` in 16 logs, 0x13 in one). The result is 1 in all
  17. Then, in the same millisecond or the next: 21, 22, 15 (`GetFileSize`)
  and 1 (`FileRead`) with the same name; in the 14 logs where the proxy
  shows their results, both return the file's size (in the other 3 it
  hides them as account data, ADR 0055); position 0 (`FileWrite`) with the
  same name about 1.3 s later.
- **Version 016, Bongo Cat (3419430), 8 logs, and Linsips (4301370), 10
  logs:** one call at 0.7 to 1.6 s with the text `presets.json` (Bongo
  Cat) or `progress.dat` (Linsips) in `rdx`; Bongo Cat's `r8` holds the
  first eight bytes of the name as a number and `r9` is 0, Linsips' `r8`
  is a heap address and `r9` is 0x40. The result is 0 in all 18. It is the
  only remote storage call in each of these 18 logs: neither game calls
  `GetFileSize`, `FileRead`, `FileWrite` or anything else of the
  interface afterwards.
- **The official client's cloud folders** (checked once at planning time,
  yes/no only, ADR 0043): it has a cloud folder for Cave Crawlers, holding
  `MainPlayerData.json`; it has **no folder at all** for Bongo Cat or
  Linsips (no `remote` folder, no file of either name).

### Every function on the page with the recorded shape

A file name as text in `rdx`. If `r8` is an argument, also the functions
with a file name and one more value. Three arguments need `r9` as a size
or offset: Cave Crawlers' leftover `0x8101010101010100` and Bongo Cat's
`r8` (text bytes, not an address) do not look like one, but Linsips' `r8`
(a heap address) and `r9` = 0x40 do: a data pointer and a 64-byte size.
So `FileWriteAsync( pchFile, pvData, cubData )` and
`FileReadAsync( pchFile, nOffset, cubToRead )` fit 016's shape too (the
last two rows; review of PR #79). `FileWrite` and `FileRead` are
positions 0 and 1 of both versions. For each, what the page says for a
file that exists and for one that does not:

| Function (page) | Exists | Missing | 014 (result 1, file exists) | 016 (result 0, no file) |
| --- | --- | --- | --- | --- |
| `FileExists` | true | false | fits | fits |
| `FilePersisted` | true if also in the cloud | false | fits | fits |
| `FileForget` | true if forgotten | false | fits | fits |
| `FileDelete` | true if deleted | false ("if the file did not exist") | ruled out: the game reads the file right after (`GetFileSize` and `FileRead` return its size in all 14 logs that show them) | fits |
| `GetFileSize` | the size | 0 ("Returns 0 if the file does not exist") | ruled out: position 15 of 014 | fits |
| `GetFileTimestamp` | Unix time of the last change | not said | ruled out: 1 is 1970, the file was written in 2026 (experiment 1) | not ruled out |
| `GetSyncPlatforms` | bit field; the page calls "all" (0xffffffff) the default | not said | not ruled out: 1 is the Windows bit, which needs an earlier `SetSyncPlatforms` that no recording shows (a hint, not a rule) | not ruled out |
| `FileShare` | a `SteamAPICall_t` | not said (the invalid value is not on this page) | ruled out: upper 32 bits zero, while every recorded call handle used them (experiment 23, C) | not ruled out |
| `FileWriteStreamOpen` | a stream handle; `k_UGCFileStreamHandleInvalid` (all bits set) only for an invalid name or a full quota | a new stream handle | not ruled out: a handle 1 (no write chunk or close follows, which the page does not forbid) | not ruled out: a handle 0 is not the invalid value |
| `SetSyncPlatforms( file, platforms )` (only if `r8` is an argument) | true ("if the file exists") | false | not ruled out | not ruled out |
| `FileWriteAsync( pchFile, pvData, cubData )` (only if `r8` and `r9` are arguments) | a `SteamAPICall_t`; "If the target file already exists, it is overwritten" | a `SteamAPICall_t`; it "Creates a new file and asynchronously writes the raw byte data to the Steam Cloud"; `k_uAPICallInvalid` only for a file over 100 MiB, `cubData` below 0, `pvData` NULL, an invalid path or name, or a full quota | ruled out: a call handle 1 has the upper 32 bits zero (as for `FileShare`) | likely ruled out, an inference: if the call had succeeded, the file would exist afterwards, and the official client has no folder for Linsips. This assumes a successful write leaves the file in that folder; the page does not say where the official client keeps it, and it does not give the value of `k_uAPICallInvalid`, so the recorded 0 cannot be compared with it |
| `FileReadAsync( pchFile, nOffset, cubToRead )` (only if `r8` and `r9` are arguments) | a `SteamAPICall_t` | `k_uAPICallInvalid` ("The file doesn't exist"); also for an invalid name, a size of 0 or less, a read past the end or a read already in progress | ruled out: a call handle 1 has the upper 32 bits zero (as for `FileShare`) | not ruled out: the file is missing, so the page predicts `k_uAPICallInvalid`; the page does not give its value (it only links to the steam_api page, not read here), so whether the recorded 0 is that value stays open |

The earlier notes on this position ("Position 13: candidates …" for 014,
loop iteration 7 for 016) listed only the functions that take a file name
alone and, for 014, only those returning true or false; the last six
rows above were not considered there. Lesson for the loop, again: a result
of 0 or 1 fits handles and bit fields too.

### Why no experiment separates them

- **016:** for a file that does not exist, every function above returns
  0 or false, `k_uAPICallInvalid` (`FileReadAsync`), or the page does
  not say what it returns; `FileWriteAsync` would create the file, which
  the official client does not have (the inference in the table). Both games ask
  for a file that the official client does not have, and neither ever
  writes it through the interface, so no run produces a file that
  exists. Only an existing file separates `FileExists`, `FilePersisted`,
  `FileForget`, `FileDelete` and `GetFileSize`; making one would mean
  writing to the account's cloud, which the experiment must not do (only
  the game's own calls are observed).
- **014:** the file exists both locally and in the cloud, so `FileExists`,
  `FilePersisted` and `FileForget` all return true. They differ only for a
  file that is local but not in the cloud: that needs a forgotten file or
  the cloud switched off for the account or the app, both changes of the
  account's state. A `FileForget` at every start would leave no trace a
  read could see: the page says the file "remains accessible from the
  API" (the reads after it succeed either way) and that `FileWrite` "will
  resynchronize it in the Cloud", which the game does 1.3 s later and at
  exit, so the cloud listing after a run is the same for all three.
  `GetSyncPlatforms`, `FileWriteStreamOpen` and `SetSyncPlatforms` would
  need an output or a later call to tell them apart; position 13 has
  none.
- **Cloud shadow (ADR 0055, 0056):** the proxy compares `GetFileSize` and
  `FileRead` with `rebornd`'s shadow folder; nothing compares existence. A
  new shadow entry for position 13 ("is the name in the shadow folder")
  would be cheap, but every candidate predicts the same answer (1 for
  Cave Crawlers' saved file, 0 for a name the cloud does not list), so it
  separates nothing. A READS note does not help either: no candidate
  writes through an argument.
- **The official client's own bookkeeping** of which files are kept in
  the cloud is not read: no public source describes its format, and
  reading it would be account data beyond yes/no.

### Status

- `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 13 stays a **candidate**:
  `FileExists`, `FilePersisted` or `FileForget`; also not ruled out by
  the page: `GetSyncPlatforms`, `FileWriteStreamOpen`, `SetSyncPlatforms`.
- `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 13 stays a **candidate**:
  any of the twelve functions in the table except `FileWriteAsync`
  (likely ruled out, an inference); the recordings alone rule none of
  them out.
- Not in the shim: no meaning is confirmed, and several candidates change
  what is stored or synced. An answer of 0 for a file Reborn's cloud does
  not list would match every candidate's result in Bongo Cat and Linsips,
  but the shim implements only confirmed meanings (ADR 0012), so it stays
  a stop.
- What would decide it, if it ever comes: a recorded game that calls the
  position with a file that is local but not in the cloud, or a game that
  writes the file itself and asks again later in the same run (for 016).
  Both rows are skipped by the loop until such a recording exists
  (`LOOP.md` step 1).

## Global stats request (loop iteration 27)

`gaps.md` on `main` (2026-12-01: 220 positions, 157 confirmed) lists
`STEAMUSERSTATS_INTERFACE_VERSION013` 37 (2 games) as "narrowed:
`RequestGlobalStats`, `RequestGlobalAchievementPercentages` or
`AttachLeaderboardUGC` (recorded call results; no experiment yet)", from
loop iteration 15a above. No open pull request (`gh pr list`: #74, #75,
#78 to #80) works on it; #74 and #78 plan other positions of the same
interface. The recordings are every `run.sh` log of the two games in the
recorder's data folder (raw logs stay there): Bongo Cat (3419430), 8 logs
with position 37, and Coin Maker Simulator Demo (5191630), 3 logs. Page
read on 2026-12-01 for this iteration, in two parts (its text is 106178
characters long): <https://partner.steamgames.com/doc/api/ISteamUserStats>.
Argument registers as in experiment 7 (Microsoft x64 convention).

### Recorded

- **Bongo Cat** (8 logs): one call per run, 240 to 290 ms after position
  15 (`RequestUserStats`) and right after the callback 0x44d that answers
  it; `rdx` 1 and `r8` 0 in every run, no register text. The result is a
  64-bit value h. In the four logs since experiment 22 the callback 703
  (`SteamAPICallCompleted_t`) for h names callback number 1112 and size
  16, and about 245 ms after the call the game passes h to
  `Steam_GetAPICallResult` with `r9` 16 (result 1). After that the game
  calls positions 1, 5, 8, 3 and 9 (`StoreStats`) with its own stat
  names; it never calls position 39 or another position Coin Maker calls
  after its results.
- **Coin Maker Simulator Demo** (3 logs, 22 calls): the run's first
  `STEAMUSERSTATS` call at about 720 ms, then one every 15 s; `rdx` 0 at
  every call, `r8` a heap address at the first call and 0 later, `r9`
  varying, no register text. 1 ms after the first call the game calls
  position 22 (`FindLeaderboard`, experiment 32) with a leaderboard name;
  its 16-byte result arrives after the first result of 37. Each result of
  37 has callback 703 with number 1112 and size 16 and a
  `Steam_GetAPICallResult` call with `r9` 16 (result 1); 0 to 3 ms later,
  position 39 follows with the same name in every call (a stat name of the
  game), a stack address in `r8` (the same address in every call of a
  run), `r9` 0 and result 1. The game calls no other `STEAMUSERSTATS`
  position and no other `STEAMUSERSTATS` version.

### Candidates (page read 2026-12-01)

From the page: `RequestGlobalStats( int nHistoryDays )` ("How many days
of day-by-day history to retrieve in addition to the overall totals. The
limit is 60."), call result `GlobalStatsReceived_t` (`uint64 m_nGameID`,
"the Game ID"; `EResult m_eResult`).
`RequestGlobalAchievementPercentages()` (no parameter), call result
`GlobalAchievementPercentagesReady_t` (`uint64 m_nGameID`; `EResult
m_eResult`). `AttachLeaderboardUGC( SteamLeaderboard_t hSteamLeaderboard,
UGCHandle_t hUGC )`, the handle "from FindLeaderboard or
FindOrCreateLeaderboard" (the page names calling one of them first),
call result `LeaderboardUGCSet_t` (`EResult m_eResult`;
`SteamLeaderboard_t m_hSteamLeaderboard`). `GetGlobalStat( const char
*pchStatName, int64 *pData )` and its `double` overload: "You must have
called RequestGlobalStats and it needs to return successfully via its
callback prior to calling this"; `GetAchievementAchievedPercent( const
char *pchName, float *pflPercent )` needs
`RequestGlobalAchievementPercentages` the same way and writes "a value
from 0 to 100"; `GetGlobalStatHistory( const char *pchStatName, int64
*pData, uint32 cubData )` returns the number of elements written, 0 on
failure. The page gives no callback numbers, so 1112 names no struct by
itself.

Packing: experiment 21 found 0x44d 4-byte packed, so natural alignment is
not assumed; sizes are the ranges of loop iteration 16a (between the sum
of the fields and the natural-alignment size, A2 of experiment 32). The
content checks below do not depend on the packing: under 4- or 8-byte
packing a global call result has the game ID in bytes 0 to 8 and the
result code in 8 to 12, and `LeaderboardUGCSet_t` has the result code in
bytes 0 to 4.

**Position 37: every `SteamAPICall_t` function of the page**

| Functions (page) | Ruled out by (experiment 44) |
| --- | --- |
| `RequestGlobalStats` | fits (C1, C2, C4, B1 to B3) |
| `RequestGlobalAchievementPercentages` | B1 to B3: position 39 is then `GetGlobalStat`, which needs `RequestGlobalStats`, and 37 and 22 are the only calls before it that return a call handle |
| `AttachLeaderboardUGC` | C2: bytes 0 to 8 of the call result are the game's own app ID in two games with different app IDs, where `LeaderboardUGCSet_t` has a result code; C3: in Coin Maker the first call of 37 is the run's first `STEAMUSERSTATS` call, before any `FindLeaderboard` or `FindOrCreateLeaderboard` |
| `RequestUserStats` | confirmed at position 15; its result has 24 bytes (experiment 21), and `rdx` 0 or 1 is no Steam ID |
| `FindLeaderboard`, `FindOrCreateLeaderboard` | C1: no name (no register text); `FindLeaderboard` is position 22 |
| `UploadLeaderboardScore` | confirmed at position 30; C1: size 16, outside 22 to 32 bytes for `LeaderboardScoreUploaded_t` |
| `DownloadLeaderboardEntries`, `DownloadLeaderboardEntriesForUsers`, `GetNumberOfCurrentPlayers` | C1: size 16, outside 20 to 24 bytes for `LeaderboardScoresDownloaded_t` and 5 to 8 for `NumberOfCurrentPlayers_t` |
| every function that does not return `SteamAPICall_t` | C1: each result has a callback 703 naming it |

**Position 39 (Coin Maker): every function of the page with a name
first** (a name at `rdx`; the list as for position 1 in experiment 39)

| Functions (page) | Ruled out by (experiment 44) |
| --- | --- |
| `GetGlobalStat` (`int64`, `double`) | fits (B1 to B3); the two overloads are not separated |
| `GetGlobalStatHistory` (both) | B1: `r9` (`cubData`) is 0, so no element fits, but the result is 1 |
| `GetAchievementAchievedPercent` | B2: bytes 0 to 4 are no `float` of 0 or 1e-7 to 100 |
| `GetAchievement`, `GetAchievementAndUnlockTime` | B2: byte 0 is neither 0 nor 1 |
| `GetStat` (`int32`, `float`) | B3 with W1 and B1: the value changed, but the user's own stat changes only through calls the run does not make (`SetStat` "Sets / updates the value of a given stat for the current user") |
| `SetStat` (`float`), `SetAchievement`, `ClearAchievement`, `UpdateAvgRateStat`, `GetAchievementIcon` (nothing written at `r8`) | B3, resting on W1: the bytes at `r8` changed between two calls of 39 with no other call getting that address. W1 is the load-bearing assumption for this row: nothing else rules these functions out |
| `SetStat` (`int32`), `IndicateAchievementProgress` | B1: `r8` has non-zero upper 32 bits (no 32-bit value, A1) |
| `GetAchievementDisplayAttribute`, `GetUserStat` (both), `GetUserAchievement`, `GetUserAchievementAndUnlockTime` | B1: no text at `r8`; `rdx` holds a name, not a Steam ID |
| `FindLeaderboard`, `FindOrCreateLeaderboard` | B1: result 1, no call handle |
| all functions without a name as their first argument | B1: a text at `rdx` |

W1 (below) carries the row for `SetStat` (`float`), `SetAchievement`,
`ClearAchievement`, `UpdateAvgRateStat` and `GetAchievementIcon`: these
write nothing at `r8`, so B3 rules them out only if a change of the bytes
at that stack address comes from 39. Failure mode: if 39 writes nothing,
the game's own code can reuse that stack slot between two calls of 39
(for its own locals or for calls that are not logged, which the proxy
cannot see) and change the bytes there; B3 would then report "match" for
a function that writes nothing, and the reading would confirm
`GetGlobalStat` wrongly. The plan accepts W1 as for C6 of experiment 43;
B2 (bytes that are neither a flag nor a percentage) does not depend on
it, but B2 alone rules none of these five out.

### Experiment 44 (planned 2026-12-01, before the runs; loop iteration 27)

Plan time: 2026-12-01 04:40:24 +0100 (local committer time of commit
`ab00d3b` on `loop/plan-27-userstats-37`, the plan after review;
`PLAN_COMMITTED` in the script). Logs started earlier are rejected.

Three agent runs (ADR 0044) with `tools/shim/run.sh`, the proxy built
from this plan's branch (with R1 and R2), in this order, each at least one
minute after the previous start (ADR 0045): Coin Maker Simulator Demo
(5191630) run A, Bongo Cat (3419430), Coin Maker run B; no other start of
Coin Maker between A and B. No input (ADR 0049 not needed): Coin Maker
calls 37 every 15 s by itself (8 and 9 times in the two 2026-11-22 logs
with `run.sh`'s default wait), Bongo Cat once at start. `rebornd` is not
needed. Then `python tools/shim/experiments/044_global_stats_result.py
<log> <log> <log>` with the three logs.

**New reads** (listed for the review pass of ADR 0051):

- **R1** (ADR 0056 decision 1, "the bytes a call writes into the game's
  buffer for call results"; the flat entry point does what
  `SteamUtils010` 13 does for experiment 26): after a logged
  `Steam_GetAPICallResult` whose size (low 32 bits of `r9`) is 16 and
  whose result's lowest byte is 1, the first 16 bytes at the address `r8`
  held (`after r8->[...]`; otherwise `after r8: not read, result not 1`).
  The three candidates' results hold a game ID or a leaderboard handle and
  a result code, no ticket, token or password. A 16-byte result of another
  call can stay in the local log; under ADR 0056 such values never go into
  `docs/shim/`, and the script prints only counts and match or mismatch.
  R1 is permanent, not limited to this experiment: once merged, the proxy
  reads the 16 bytes of every 16-byte `Steam_GetAPICallResult` result
  with result 1, in every game it runs under (ADR 0056 decision 1). The
  bytes stay in the local raw logs only; `docs/shim/` and fixtures get
  only counts and verdicts.
- **R2** (ADR 0053): `READS` entry
  `("STEAMUSERSTATS_INTERFACE_VERSION013", 39, Read::OutputBytes("r8"))`.
  Every function that fits the recorded shape (the table above) reads or
  writes a value by name (a stat, a global stat, an achievement flag or
  percentage); none hands back a ticket, a token, a password or an
  account identifier.

**Assumptions:** A1 as in experiment 34 (a `bool`, 8-, 16- or 32-bit
argument or result has the upper 32 bits of its register zero). W1: the
bytes at the stack address a game passes in `r8` to position 39 change
between two calls of 39 only through a write by 39 itself when no other
logged call got that address in between (as C6 of experiment 43). W2:
the game ID of a game started under its own app ID is that app ID as a
64-bit number (experiment 21 found the app ID in bytes 0 to 4 of 0x44d;
C2 also checks bytes 4 to 8). W3: every `STEAMUSERSTATS` call of the game
goes through the proxy's stand-ins (C0 checks the logging limit).

**Predictions** (P = 013 position 37; a complete result of a call of P
with result h: exactly one callback 703 for h with payload size 16 whose
first bytes name a callback number N and size 16, and a
`Steam_GetAPICallResult` with `rdx` h, size 16, result 1 and an R1 line):

- **C0** (every log). Every `STEAMUSERSTATS` position and
  `Steam_GetAPICallResult` have fewer than 50 logged calls. The two Coin
  Maker starts in `starts.log` differ, with no other start of the game
  between them.
- **C1** (every log). P is called; every call returns a value with
  non-zero upper 32 bits and has no register text; every call of P except
  at most the last of the log has a complete result; at least one does;
  one N per log.
- **C2** (every log). Bytes 0 to 8 of every R1 result are the log's app ID
  (little endian), bytes 8 to 12 a non-zero number below 0x10000.
- **C3** (every log). No `STEAMUSERSTATS` call before the first call of P
  has a register text.
- **C4** (every log). `rdx` of every call of P is at most 60.
- **B1** (Coin Maker, each run). Every `STEAMUSERSTATS` call is one of 013
  positions 22, 37 and 39. Position 39 is called at least 3 times; every
  call has a text at `rdx` (one text in the run), no text at `r8`, an
  `r8` of at least 0x10000 with non-zero upper 32 bits, `r9` 0, result 1
  and an R2 line; between the start of the log or the previous call of 39
  and each call of 39 lies the R1 line of a complete result of P.
- **B2** (Coin Maker, either run). A call of 39 whose R2 byte 0 is neither
  0 nor 1 and whose bytes 0 to 4, read as a little-endian `float`, are
  neither 0 nor between 1e-7 and 100: "match", else "not decided".
- **B3** (Coin Maker, either run). Two calls of 39 at one `r8` whose R2
  bytes 0 to 4 differ, with no logged call (method or entry point) between
  them that got that address in `rdx`, `r8` or `r9`: "match", else "not
  decided".
- **Across logs:** one callback number N in all three logs.

**Reading, fixed beforehand:** C0 to C4 match in every log with one N:
`AttachLeaderboardUGC` is ruled out (the script prints "ruled out: yes").
C0 to C4 and B1 to B3 all match: position 37 is confirmed as
`RequestGlobalStats` (under A1 and W1 to W3), callback 1112 as
`GlobalStatsReceived_t`, and position 39 as `GetGlobalStat` (overload not
separated). Only B2 or B3 (or both) not decided and nothing a mismatch:
"not decided"; 37 is recorded as narrowed to `RequestGlobalStats` or
`RequestGlobalAchievementPercentages` (experiment 44), 39 stays not known.
Any other check a mismatch: nothing is confirmed and the row stays as it
is; a C2 mismatch alone with bytes 8 to 16 equal to `rdx` would point to
`AttachLeaderboardUGC` and needs a new plan. B3 can stay "not decided" if
the game's global total does not change during a run; that is not a
mismatch.

The script rejects a log given twice, a log `starts.log` does not tie to
one of the two games (two Coin Maker logs, one Bongo Cat log), and a log
whose start is earlier than `PLAN_COMMITTED` (left `None` until the commit
that holds the plan after review); it prints only counts, yes/no and
match, not decided or MISMATCH, never a name, a byte, a handle or an
address. `--self-check` runs every check on made-up logs in a temporary
folder, among them a `LeaderboardUGCSet_t` layout, percentages, flags, an
unchanged value, an address another call got, a call result of 0 (R1
"not read"), 50 logged calls of one `STEAMUSERSTATS` position and of
`Steam_GetAPICallResult` (C0), a call of 39 with `r9` not 0 and one with
a text at `r8` (B1), and the exact lines for a duplicate log, a wrong
game, a log started too early and an unset plan time.

**Result of experiment 44: match** (agent runs by the main session on
2026-12-01 after the plan time 04:40:24, proxy built from the plan branch
at `579d9df`; logs recorded by `run.sh` with its default wait, in the
planned order: `observe-44984` Coin Maker Simulator Demo run A (04:42),
`observe-71896` Bongo Cat (04:45), `observe-54892` Coin Maker run B
(04:48); no `rebornd`; each game loaded the proxy and closed normally; no
input). Checked by the script:

```text
observe-44984.log (Coin Maker Simulator Demo) C0: at most 7 logged calls of one STEAMUSERSTATS position, 11 of Steam_GetAPICallResult -> match
observe-44984.log (Coin Maker Simulator Demo) C1: 7 calls of 37, 7 with a 64-bit result and no text, 7 complete results, 0 missing before the last call, 1 callback numbers -> match
observe-44984.log (Coin Maker Simulator Demo) C2: 7 of 7 results start with the app ID, 7 with a small non-zero result code after it -> match
observe-44984.log (Coin Maker Simulator Demo) C3: 0 STEAMUSERSTATS calls before the first call of 37, 0 with a text -> match
observe-44984.log (Coin Maker Simulator Demo) C4: 7 of 7 calls of 37 with rdx at most 60 -> match
observe-44984.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of another position, 7 calls of 39, 7 with a name, an output address, r9 0, result 1 and bytes after, one name: True, 7 after a new result of 37 -> match
observe-44984.log (Coin Maker Simulator Demo) B2 (this run): 7 calls of 39 with no flag and no percentage -> yes
observe-44984.log (Coin Maker Simulator Demo) B3 (this run): a changed value at the same address: yes
observe-54892.log (Coin Maker Simulator Demo) C0: at most 7 logged calls of one STEAMUSERSTATS position, 11 of Steam_GetAPICallResult -> match
observe-54892.log (Coin Maker Simulator Demo) C1: 7 calls of 37, 7 with a 64-bit result and no text, 7 complete results, 0 missing before the last call, 1 callback numbers -> match
observe-54892.log (Coin Maker Simulator Demo) C2: 7 of 7 results start with the app ID, 7 with a small non-zero result code after it -> match
observe-54892.log (Coin Maker Simulator Demo) C3: 0 STEAMUSERSTATS calls before the first call of 37, 0 with a text -> match
observe-54892.log (Coin Maker Simulator Demo) C4: 7 of 7 calls of 37 with rdx at most 60 -> match
observe-54892.log (Coin Maker Simulator Demo) B1: 0 STEAMUSERSTATS calls of another position, 7 calls of 39, 7 with a name, an output address, r9 0, result 1 and bytes after, one name: True, 7 after a new result of 37 -> match
observe-54892.log (Coin Maker Simulator Demo) B2 (this run): 7 calls of 39 with no flag and no percentage -> yes
observe-54892.log (Coin Maker Simulator Demo) B3 (this run): a changed value at the same address: yes
Coin Maker Simulator Demo B2: match
Coin Maker Simulator Demo B3: match
Coin Maker Simulator Demo runs A and B C0: starts differ: yes, other starts between: 0 -> match
observe-71896.log (Bongo Cat) C0: at most 8 logged calls of one STEAMUSERSTATS position, 6 of Steam_GetAPICallResult -> match
observe-71896.log (Bongo Cat) C1: 1 calls of 37, 1 with a 64-bit result and no text, 1 complete results, 0 missing before the last call, 1 callback numbers -> match
observe-71896.log (Bongo Cat) C2: 1 of 1 results start with the app ID, 1 with a small non-zero result code after it -> match
observe-71896.log (Bongo Cat) C3: 1 STEAMUSERSTATS calls before the first call of 37, 0 with a text -> match
observe-71896.log (Bongo Cat) C4: 1 of 1 calls of 37 with rdx at most 60 -> match
callback number: 1 distinct in all logs -> match
AttachLeaderboardUGC ruled out: yes
reading: RequestGlobalStats confirmed
experiment 44: match
```

As fixed beforehand: C0 to C4 matched in all three logs with one callback
number, so `AttachLeaderboardUGC` is ruled out; B1 to B3 matched in both
Coin Maker runs (B2 and B3 in each run), so
`STEAMUSERSTATS_INTERFACE_VERSION013` position 37 is confirmed as
`RequestGlobalStats` (experiment 44), callback 1112 as
`GlobalStatsReceived_t`, and 013 position 39 as `GetGlobalStat`, the
`int64` and `double` overloads not separated. All three rest on the
plan's assumptions: A1 (a `bool`, 8-, 16- or 32-bit argument or result
has the upper 32 bits of its register zero); W1 (the bytes at the stack
address passed in `r8` to 39 change between two calls of 39 only through
a write by 39 itself when no other logged call got that address); W2 (the
game ID of a game started under its own app ID is that app ID as a 64-bit
number); W3 (every `STEAMUSERSTATS` call goes through the proxy's
stand-ins; C0 checked the logging limit). W1 carries more than one row:
it alone rules out `SetStat` (`float`), `SetAchievement`,
`ClearAchievement`, `UpdateAvgRateStat` and `GetAchievementIcon` at 39,
and through 39 it also rules out `RequestGlobalAchievementPercentages`
at 37 (39 is `GetGlobalStat`, which needs `RequestGlobalStats`), so the
confirmation of 37 and of callback 1112 rests on W1 as well. Bongo Cat
calls 37 once and never 39, so B1 to B3 come from Coin Maker only; the
confirmation of 39 rests on one game. C4 fits the page's limit of 60
history days for the argument of 37. What the game reads at 39 stays in
the local logs (ADR 0056: `docs/shim/` gets counts and verdicts only).
A local check after the runs, printing no values, found that all 15
complete results (7, 1, 7) carry callback number 1112 with size 16; the
script itself only checks that the number is the same in every log.

**Shim answer (LOOP step 7): not implemented.** Answering 37 and 39 needs
the game's global stats from Valve, and `rebornd` has no global-stats
request (none in `crates/cm` or in the shim protocol); adding one is a
separate decision under red line 8 and the scope of ADR 0055, so the shim
has no answer for 37 and 39. Future work only, not part of this pull
request: a shadow entry in the proxy (ADR 0046) could compare, without
any Valve request, bytes 0 to 8 of each 16-byte `GlobalStatsReceived_t`
call result with the app ID Reborn knows for the run; the result code
and the values at 39 would need the `rebornd` request first.

## `SteamClient018` and `019` warning hook and position 7 (experiment 45)

The "What stays open" item of experiment 40. `docs/shim/coverage.md` and
`tools/shim/games.json` (2026-12-01): Gravitas (1067310) asks for
`SteamClient018`, Dark Deception (332950) for `SteamClient019`; both rows
34 are "candidate `SetWarningMessageHook`" and both rows 7 "narrowed:
`SetLocalIPBinding` or `SetWarningMessageHook(null)` (experiment 24)",
each game the only recorded one of its version. Page read again on
2026-12-01 (one fetch):
<https://partner.steamgames.com/doc/api/ISteamClient>; it lists the same
31 functions as for experiment 40, among them `void
SetWarningMessageHook( SteamAPIWarningMessageHook_t pFunction )`
("Function pointer to the callback function.", "Passing NULL will
unhook.") and `void SetLocalIPBinding( uint32 unIP, uint16 usPort )`
("Set the local IP and Port to bind to.", "This must be set before
calling CreateLocalUser!"). Argument registers as in experiment 7.

### What is recorded

As in the table of experiment 40 (9 Gravitas logs, 14 Dark Deception
logs): 34 is called exactly once per run, about 60 to 70 ms in, with
`rdx` in the module range (upper bits 0x7ffd or 0x7ffe) and a wide `r8`
(a heap address); `rax` 0; never with `rdx` 0. 7 is called once per run,
about 15 ms after 34 and right before 3 (`CreateLocalUser`, experiment
24), with `rdx` 0, `r8` 0x1e62 and `r9` a stack address; `rax` an address
in `steamclient64` (a leftover). Re-checked on the last `run.sh` log of
each game (`observe-51924` Gravitas, `observe-67144` Dark Deception, both
2026-12-01) with the script below, plan time lifted (see "Already seen").

### Every function of the page against the recorded shape of 34

The elimination of experiment 40 holds unchanged for these versions; it
needs no position confirmed elsewhere:

| Function (page) | Ruled out for 34 by (experiment 45) |
| --- | --- |
| `SetWarningMessageHook` | fits W1 and W2 (a function) |
| the 21 `GetISteam…` accessors with user, pipe, version text | W1 (no text at `r9`) |
| `GetISteamUtils` (pipe, text) | W1 (no text at `r8`; `rdx` wide, not an `int32` pipe, A1) |
| `BReleaseSteamPipe`, `ConnectToGlobalUser` (pipe), `ReleaseUser` (pipe, user), `SetLocalIPBinding` (`uint32`, `uint16`) | W1 under A1 (first `rdx` wide) |
| `CreateLocalUser` (`HSteamPipe *`, `EAccountType`) | W3 under A1 (a wide `r8` is not an enum); also W2 (`HSteamPipe *` points to data, not code) |
| `CreateSteamPipe`, `BShutdownIfAllPipesClosed`, `GetIPCCallCount` (no arguments) | W2 under A2 |

So a full match confirms 34 under A1 and A2 only, as in experiment 40.
The elimination holds only against the functions on the public page: the
page names no interface versions, and 018 and 019 contain functions that
are not on it (position 38 takes `SteamInput001` and returns an object,
experiment 24), so a function missing from the page is not ruled out, for
34 or for 7.

### Position 7: what experiment 45 can and cannot say

Nothing recorded at 7 separates `SetLocalIPBinding` from
`SetWarningMessageHook` with a null pointer: both return nothing, `rdx`
0 is a valid IP for the first and "Passing NULL will unhook" for the
second, a set `r8` and `r9` may be leftovers for a one-argument function,
and the order before 3 fits the page's note on `SetLocalIPBinding`
without ruling out the other. Confirming 34 as `SetWarningMessageHook`
leaves 7 with `SetLocalIPBinding` **only under two extra assumptions**:

- A3: each function of the page holds at most one position of a version
  (about the compiled interface, not from the page).
- A4: a function with a `uint32` result writes it to `eax`, which clears
  the upper 32 bits of `rax` (x64 zero-extends 32-bit register writes; an
  assumption about the compiled code, not from the page). This is the
  result assumption of experiment 24 (its table above, row
  `GetIPCCallCount`: "(7) has non-zero upper 32 bits, which a `uint32`
  result written to `eax` would clear").

With A3 and 34 confirmed, two functions of the page still fit 7 by its
arguments: `SetLocalIPBinding` and `GetIPCCallCount` (no arguments, so
`rdx` 0 and the set `r8` and `r9` are leftovers; it holds no other
position of 018 or 019, so A3 does not remove it). Only A4, with 7's
`rax` wide, rules out `GetIPCCallCount`.

Neither assumption is new in substance. Experiment 24 narrowed 7 to two
through both: through A3 for the other functions that fit `rdx` 0 by
shape but already hold other positions of 018 and 019 (for example
`ReleaseUser`, confirmed at 4, would take pipe 0 and user 0x1e62;
`CreateLocalUser`, confirmed at 3, a null pointer), which it did not
state; and through A4 for `GetIPCCallCount`, which it stated. Experiment
45 states both and applies A3 once more, to `SetWarningMessageHook`; W5
checks the wide `rax` that A4 needs on the fresh logs. Experiment 45 does
not test A3 or A4 and cannot.

**Reading, fixed before the runs:**

- W0 to W4 match in both games (every log check passing): `SteamClient018`
  34 and `SteamClient019` 34 are confirmed as "`SetWarningMessageHook`
  (experiment 45, under A1 and A2)".
- In addition W5 matches in both games: `SteamClient018` 7 and
  `SteamClient019` 7 are recorded as "`SetLocalIPBinding` (experiments 24
  and 45, under A1, A2, A3 and A4)". `meanings.md`, `status.json` and any
  shim comment must carry that wording, A3 and A4 included: it is a
  confirmation that rests on A3 and A4, not on a separating observation.
- W0 to W4 match but W5 does not (in either game): 34 is confirmed as
  above; 7 stays "narrowed: `SetLocalIPBinding` or
  `SetWarningMessageHook(null)` (experiment 24)", with the W5 mismatch
  noted here.
- Any of W0 to W4 mismatches: 34 stays a candidate and 7 stays narrowed,
  the mismatch noted here; a mismatch of only W2 leaves 34 "narrowed:
  `SetWarningMessageHook` or `GetIPCCallCount`" (as fixed for experiment
  40; `CreateSteamPipe` and `BShutdownIfAllPipesClosed` are confirmed at 0
  and 23 of these versions, which uses A3 as well).

The script prints the reading of 7 as its last line, so it follows from
the output and not from a later choice.

### Experiment 45 (planned 2026-12-01, before the runs)

**Needs READS** (`crates/shim-observe`, ADR 0053 and 0058), added on this
plan's branch: `("SteamClient018", 34, Read::Executable("rdx"))` and
`("SteamClient019", 34, Read::Executable("rdx"))`, with the test
`experiment_45_reads` (34 read; 7 and the confirmed positions not; 3
keeping its output bytes of experiment 24). As for experiment 40 only the
page protection at `rdx` is asked for (`VirtualQuery`); no byte is read,
no account data. No change to `reborn-shim-protocol`; no new ADR (the
read kind exists since ADR 0058).

**Assumptions:** A1 and A2 as in experiment 40; A3 and A4 above, only
for the reading of 7.

**Predictions** (`tools/shim/experiments/045_client_warning_hook_018_019.py`),
per game, `V` its version (`SteamClient018` Gravitas, `SteamClient019`
Dark Deception):

- W0: the game asked for `V` (`observelog.first_steam_client`).
- W1: `V` position 34 is called at least once; the first call's `rdx` is
  wide; every call's `rdx` is 0 or wide; no call has a text at `rdx`,
  `r8` or `r9`. (Every earlier run made exactly one call, never NULL; the
  count is printed, not predicted, so a later NULL call would still fit.)
- W2: the first call, and every call with a non-zero `rdx`, logged
  exactly `after rdx: executable (outside steamclient64)`; every call with
  `rdx` 0 logged exactly `after rdx: not executable`. With one call per
  run the NULL branch is most likely not exercised; W2 does not need it.
- W3: at least one call of 34 has a wide `r8`.
- W4: every call of 34 returned (a result line); its value is not
  predicted.
- W5 (for the reading of 7 only): `V` position 7 is called exactly once,
  with `rdx` 0 and `r8` at most 0xffff, returns with a wide `rax` (upper
  32 bits non-zero, what A4 needs to rule out `GetIPCCallCount`), and is
  on a log line before the first call of `V` position 3 (experiment 24's
  B, on the fresh logs).

The script rejects a log given twice, maps each log to its game through
`starts.log` (`observelog.app_of`), needs one log of each of the two
games and rejects a log whose start (`observelog.start_of`) is earlier
than the plan commit (`PLAN_COMMITTED`, the local committer time of the
final plan commit on `loop/plan-26-hook-018-019`, set in a follow-up
commit: 2026-12-01 04:20:21, commit `fdad68c`, the plan after review). It
prints only positions, counts, yes/no and match/MISMATCH, no address,
register value or text. `--self-check` writes made-up logs and
a made-up `starts.log` to a temporary folder (`LOCALAPPDATA` pointed
there and restored after) and runs `main` on them: the plan time unset, a
duplicate log, a wrong game, the same game twice, a start before the plan
time, a log missing from `starts.log`, one game only, and one case for
each way W0 to W5 can fail (W5 including a narrow `rax` at 7, after which
7 stays narrowed), each with the exact lines it must print and
no other MISMATCH line, plus both readings of 7.

**Already seen** (plan time lifted, on `observe-51924` Gravitas and
`observe-67144` Dark Deception): W0, W1, W3, W4 and W5 match in both (W5
re-checked with its `rax` condition after review); W2
mismatches in both ("1 calls without the expected 'after rdx' line"), as
expected without the new reads; the last line is "position 7: stays
narrowed …". The predictions were written from these logs, so they are
not the test; only fresh runs after the plan commit are.

**Runs** (proxy rebuilt from this branch first, `cargo build -p
reborn-shim-observe`): `tools/shim/run.sh 1067310` (Gravitas) and
`tools/shim/run.sh 332950` (Dark Deception), one run each with the
default wait and the normal close request, at least one minute apart (ADR
0045, 0052). The calls of 34, 7 and 3 happen in the first 150 ms, so no
input and no longer wait are needed; no `rebornd` session is needed.

**Conditions:**

- Gravitas writes no `[S_API]` debug line (seen in experiment 15's runs,
  above); `run.sh` then prints "no S_API line seen" and finds the log
  through the game's processes. That is expected and not a failed run, as
  long as `run.sh` writes the `log` line to `starts.log` (otherwise the
  script rejects the log).
- Dark Deception crashed once while closing (experiment 38,
  `observe-12448`: Unreal crash reporter, access violation, no proxy or
  `steamclient64` frame). A crash at close does not touch W0 to W5, which
  read only the first 150 ms; the crash report is not sent, and a game
  still running two minutes after the close request is handled under ADR
  0060 as before. A run in which the game stopped before 34 returned would
  show as a W4 mismatch and is reported, not silently replaced by a repeat.

**What stays open:**

- A3 and A4 themselves; no recording can show them, and the reading of 7
  says so.
- Whether the game ever receives a message through the hook (as for
  experiment 40).
- `SteamClient019` 38 (`SteamInput001` objects, no page function).

**Result of experiment 45: match** (agent runs by the main session on
2026-12-01 after the plan time 04:20:21, proxy built from the plan branch
at `13441bd`; logs recorded by `run.sh` with the default wait:
`observe-55572` Gravitas (about 04:21; no `[S_API]` line, as the
conditions expected, and `run.sh` found the log through the game's
processes), `observe-20376` Dark Deception (04:23); no `rebornd`; both
games closed normally after the close request, Dark Deception without a
crash; no input), checked by the script:

```text
observe-55572.log (Gravitas) W0: asked for SteamClient018, expected SteamClient018 -> match
observe-55572.log (Gravitas) W1: 1 calls of position 34 (0 with rdx 0), first rdx wide: yes, 0 with a missing or 32-bit non-zero rdx, 0 with a text -> match
observe-55572.log (Gravitas) W2: first call executable outside steamclient64: yes, 0 calls without the expected 'after rdx' line -> match
observe-55572.log (Gravitas) W3: 1 calls with a wide r8 -> match
observe-55572.log (Gravitas) W4: 0 calls without a result line -> match
observe-55572.log (Gravitas) W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: yes, rax wide: yes, before the first call of position 3: yes -> match
observe-55572.log (Gravitas) W0 to W4: match
observe-20376.log (Dark Deception) W0: asked for SteamClient019, expected SteamClient019 -> match
observe-20376.log (Dark Deception) W1: 1 calls of position 34 (0 with rdx 0), first rdx wide: yes, 0 with a missing or 32-bit non-zero rdx, 0 with a text -> match
observe-20376.log (Dark Deception) W2: first call executable outside steamclient64: yes, 0 calls without the expected 'after rdx' line -> match
observe-20376.log (Dark Deception) W3: 1 calls with a wide r8 -> match
observe-20376.log (Dark Deception) W4: 0 calls without a result line -> match
observe-20376.log (Dark Deception) W5: 1 calls of position 7, rdx 0 and r8 at most 0xffff: yes, rax wide: yes, before the first call of position 3: yes -> match
observe-20376.log (Dark Deception) W0 to W4: match
experiment 45: match
position 7: SetLocalIPBinding (experiments 24 and 45, under A1, A2, A3 and A4)
```

As fixed beforehand:

- W0 to W4 matched in both games, so `SteamClient018` 34 and
  `SteamClient019` 34 are confirmed as "`SetWarningMessageHook`
  (experiment 45, under A1 and A2)". As expected the NULL branch of W2
  was not exercised (one call per run, never NULL), and, as in experiment
  40, a false A2 (a stale code pointer left in `rdx` before a call
  without arguments) is not detectable here.
- W5 matched in both games as well, so `SteamClient018` 7 and
  `SteamClient019` 7 are recorded as "`SetLocalIPBinding` (experiments 24
  and 45, under A1, A2, A3 and A4)", each assumption doing this:
  - A1 and A2: 34 is the hook (above);
  - A3 (each function of the page holds at most one position of a
    version): with the hook at 34, `SetWarningMessageHook(null)` no longer
    fits 7, and neither do the functions confirmed at other positions of
    018 and 019;
  - A4 (a `uint32` result clears the upper 32 bits of `rax`): 7's wide
    `rax`, checked again by W5 on the fresh logs, rules out
    `GetIPCCallCount`.

  It is a confirmation that rests on A3 and A4, not on a separating
  observation; the script's last line says so.

Valve's page, read once more on 2026-12-01 for the shim answer (one
fetch), gives `void SetLocalIPBinding( uint32 unIP, uint16 usPort )` and
`void SetWarningMessageHook( SteamAPIWarningMessageHook_t pFunction )`:
neither has a result, so the wide `rax` at 7 is a leftover, as noted
above.

**In the shim since 2026-12-01** (`crates/shim/src/objects.rs`): 018 and
019 position 34 use `client_set_warning_message_hook`, the function of
experiment 40 (accepts the hook or NULL, returns nothing, never calls or
stores it; Reborn's choice). Position 7 is `set_local_ip_binding`: it
accepts the IP and port and returns nothing. Reborn does not bind sockets
for the game, and the shim has no game server connection to bind, so
ignoring the values is Reborn's choice, not a recorded behaviour (no
recording shows what the official client does with them). The order
before 3 (`CreateLocalUser`) is not checked: the page's "must be set
before" is a rule for the caller. No proxy shadow entry for either: both
return nothing, so there is no result to compare.

## `STEAMUSERSTATS_INTERFACE_VERSION012` position 10: `StoreStats` or `ResetAllStats` (loop iteration 28)

Row of `gaps.md`: position 10, 3 games, "narrowed: StoreStats or
ResetAllStats (experiment 13)".

### What is recorded (LOOP step 2)

All 29 proxy logs on the recorder's computer that hold a call of the
position (An Arcade Full of Cats 2368470, A Park Full of Cats 2610090,
One's Own Exile 3086720; 2026-11-22 to 2026-12-01), counted by hand from
the logs:

- Exactly one call per log, at close (about 88 to 118 s after the proxy
  started), returning `rax` 0x1. No text at any register. `rdx` is
  exactly 0x1 in all 29; `r9` is 0; `r8` a stack address (One's Own
  Exile) or a heap address (the two cat games).
- In all 29 logs, position 0 (confirmed `RequestCurrentStats`, no
  argument, experiment 13) also has `rdx` exactly 0x1. So 0x1 in `rdx` is
  what these games leave there before a call without arguments; it says
  nothing for or against a `bool`.
- The cat games make no other call of any `STEAMUSERSTATS` interface: only
  0 at start and 10 at close. One's Own Exile also calls 14, 15 and 6 at
  start (16 achievement names; experiments 32 and 43) and nothing in
  between. No game sets, clears or stores anything through another
  position before 10.
- Right after 10 (same millisecond) the game calls `SteamClient021`
  positions 4, 1 and 23 and the log ends. No `Steam_BGetCallback` line
  follows 10 in any of the 29 logs. Besides, the proxy logs only the
  first 50 calls of an entry point (`LOG_FIRST`), and the cat games pass
  that within about 1 s. So no callback after 10 is visible, and none can
  be with the current proxy.
- One's Own Exile, both logs with the READS entry of experiment 43
  (`observe-70744`, `observe-56064`): all 16 calls of 6 returned 1 with
  byte 0 = 0 at `r8`. The test account has no unlocked achievement of the
  game (if 6 is `GetAchievement`, experiment 43).

### Candidates (page read 2026-12-01)

Page: <https://partner.steamgames.com/doc/api/ISteamUserStats>, read on
2026-12-01 for this iteration (the function list and the entries used
here; the last 6178 of 106178 characters were not read). Quotes:

- `bool ResetAllStats( bool bAchievementsToo );` "Resets the current
  users stats and, optionally achievements." `bAchievementsToo`: "Also
  reset the user's achievements?" "This automatically calls StoreStats
  to persist the changes to the server." "This should typically only be
  used for testing purposes during development." No callback is listed
  for it.
- `bool StoreStats();` "Send the changed stats and achievements data to
  the server for permanent storage." It triggers `UserStatsStored_t`
  (and `UserAchievementStored_t` if an achievement was unlocked). The page
  also names `IndicateAchievementProgress` as a trigger of
  `UserStatsStored_t`.
- `uint64 GetTrophySpaceRequiredBeforeInstall();` "DEPRECATE ME."; no
  description.
- `GetUserStatsData( void *, uint32, uint32 * )` and
  `SetUserStatsData( const void *, uint32 )`, both `bool`: "DEPRECATE
  ME."

**Callbacks do not separate the two candidates:** `ResetAllStats` calls
`StoreStats`, so both would end in `UserStatsStored_t` (0x44e, experiment
23). ADR 0054 would let the agent list the callback numbers after 10, but
there are none to list (above).

**Every function on the page against the recorded shape** (one call at
close, no text, `rdx` 0x1, `r8` an address with non-zero upper 32 bits,
result 1 with upper 32 bits zero):

| Functions (page) | Ruled out by |
| --- | --- |
| `StoreStats()` | fits |
| `ResetAllStats( bool )` | fits (`rdx` 1 = true); D or R below |
| `GetTrophySpaceRequiredBeforeInstall()` (`uint64`) | **not ruled out**: no argument, and a result of 1 fits a `uint64`. Experiment 13 did not list it. Only a write effect (a value set before 10 that the next run reads back) or a `UserStatsStored_t` after 10 would rule it out; none of the three games shows either |
| `RequestCurrentStats()` | confirmed at position 0 (experiment 13); the page has one `RequestCurrentStats` |
| `GetNumAchievements()` | confirmed at position 14 (experiment 32); the page has one |
| `GetUserStatsData( void *, uint32, uint32 * )` | A3: `rdx` 1 is no buffer address; A1: `r8` (a `uint32`) has non-zero upper 32 bits |
| `SetUserStatsData( const void *, uint32 )` | the same (A3, A1) |
| every function with a name first (`GetStat`, `SetStat`, `GetAchievement…`, `SetAchievement`, `ClearAchievement`, `IndicateAchievementProgress`, `UpdateAvgRateStat`, `GetAchievementIcon`, `GetAchievementDisplayAttribute`, `GetGlobalStat…`, `GetAchievementAchievedPercent`, `FindLeaderboard`, `FindOrCreateLeaderboard`) | no text at `rdx` (1 is no address) |
| `GetUserStat…`, `GetUserAchievement…` (a Steam ID, then a name) | no text at `r8` |
| every `SteamAPICall_t` function (`RequestUserStats`, `RequestGlobalStats`, `RequestGlobalAchievementPercentages`, `GetNumberOfCurrentPlayers`, the leaderboard downloads and uploads, `AttachLeaderboardUGC`) | A6: result 1 has the upper 32 bits zero |
| `GetAchievementName( uint32 )` | result 1 is no text address |
| the leaderboard-handle functions (`GetLeaderboardName`, `…EntryCount`, `…SortMethod`, `…DisplayType`, `GetDownloadedLeaderboardEntry`) | no leaderboard was found in these games (no call of `FindLeaderboard`, confirmed 23) |
| `GetMostAchievedAchievementInfo` | A3: `rdx` 1 is no buffer |
| `GetNextMostAchievedAchievementInfo` | the page needs `RequestGlobalAchievementPercentages` first; no such call |

So position 10 is, by the recorded shape, `StoreStats`, `ResetAllStats`
or `GetTrophySpaceRequiredBeforeInstall`. Experiment 46 below can rule
out `ResetAllStats` at best. **It cannot confirm `StoreStats`** in these
three games: none of them sets a stat or an achievement before 10, and
none polls callbacks after it.

### Experiment 46 (planned 2026-12-01, before the runs; loop iteration 28)

**Idea:** if position 10 were `ResetAllStats` with `rdx` 1 as
`bAchievementsToo` = true, an achievement unlocked before it would be
locked in the next run (the page: reset, then `StoreStats` to the
server). This is experiment 39's cross-run read, with experiment 43's
READS entry for `…VERSION012` position 6. The experiment only reads what
the games do on their own; nothing is set, stored or reset by Reborn or
the agent (red line 4). If a game's position 10 does reset its
achievements, that is the game's own behaviour and is recorded as such.

**Precondition, fixed now:** before any run, pull request #78
(experiment 43's READS entry for `…VERSION012` position 6) is merged into
the checkout and the proxy is rebuilt from it. Besides that, the runs are
made only when
`python tools/shim/experiments/046_store_or_reset.py --ready <log>` says
"ready: yes" on the newest One's Own Exile log with the READS entry (at
least one call of 6 returned 1 with byte 0 = 1). On 2026-12-01 it says
"ready: no" for both such logs (16 of 16 flags 0). Until then the
experiment would end "not decided" and is not run (AGENTS.md red line
8). This plan asks for no play to unlock an achievement.

**Games and runs** (all in `games.json`, all close normally): One's Own
Exile (3086720) run A and run B, consecutive `run.sh` starts of that game
with no other start of it between; An Arcade Full of Cats (2368470) and
A Park Full of Cats (2610090) one run each. Each to its first screen and
closed normally by `run.sh`; no input (ADR 0049 is not used). The proxy
must hold experiment 43's READS entry for `…VERSION012` position 6 (pull
request #78, not on `main` at the time of this plan); no new READS entry,
no proxy change, no ADR.

**Assumptions:** A1, A3 and A6 as in experiment 39. A7 as in experiment
39, for achievements: an achievement of the account changes between two
consecutive `run.sh` starts of the game only through that game's calls.
A9: position 6 of `…VERSION012` writes the unlock flag at `r8` in byte 0
(`GetAchievement`; experiment 43 narrowed it to this or a function that
writes nothing at `r8`). A10: a reset that `ResetAllStats` sends with
`StoreStats` at close has reached the server before run B, at least one
minute later (ADR 0045), asks for the stats again (position 0).

**Predictions** (`tools/shim/experiments/046_store_or_reset.py`; P10 =
the calls of `…VERSION012` position 10, P6 those of 6):

- C0 (every log): every position of every `STEAMUSERSTATS` interface has
  fewer than 50 logged calls. One's Own Exile: the starts of runs A and B
  differ and no other start of the game lies between them.
- C1 (every log): P10 is called exactly once, at least 20 s after the
  proxy started, with no text at `rdx`, `r8` or `r9`, and returns exactly
  1. It is the last `STEAMUSERSTATS` call of the log, and every
  `STEAMUSERSTATS` call is of `…VERSION012` at one of the game's
  positions (cat games: 0 and 10; One's Own Exile: 0, 6, 14, 15 and 10).
- R (every log): `rdx` of P10 has a lowest byte other than 0 and 1, or
  non-zero upper 32 bits: "match" (no `bool`, so not `ResetAllStats`,
  under A1 and experiment 25's E); else "not decided". Expected "not
  decided" in all three games (`rdx` was 0x1 in all 29 logs).
- K (every log, survey, no verdict): logged `Steam_BGetCallback` calls
  after P10 and 0x44e callbacks in the log. Expected 0 and 0.
- D (One's Own Exile, runs A and B): linked names are names given to P6
  in both runs and to no other logged call, whose last call of P6 in run
  A and first in run B return 1 with an `after r8` note whose byte 0 is 0
  or 1. Decisive names: linked names with byte 0 = 1 in run A. D decides
  only if run A's P10 has `rdx` lowest byte 1 with upper 32 bits zero
  (as `ResetAllStats`: `bAchievementsToo` true) and at least one name is
  decisive: "match" if byte 0 is 1 in run B for every decisive name,
  "MISMATCH" if it is 0 for any. Otherwise "not decided". No linked name
  at all is a setup failure.

The script rejects a log given twice, a log `starts.log` does not tie to
one of the three games (two logs for One's Own Exile, one for each cat
game), and a log whose start is earlier than `PLAN_COMMITTED`;
it prints only counts, yes/no and match / not decided / MISMATCH, never a
name, a byte, an address or a register value. `--self-check` runs made-up
logs and a made-up `starts.log` in a temporary `LOCALAPPDATA` through
every check (23 cases, among them the duplicate, the wrong game, the
too-early log, the unset plan time, today's "nothing unlocked" case, a
reset seen and `--ready`), with exact expected lines.

**Plan time:** 2026-12-01 04:51:20, the local committer time of commit
7aedd2b on `loop/plan-28-userstats012-10` (the plan after the review
pass; the first plan time, 04:39:11 of commit 9919f38, is superseded);
`PLAN_COMMITTED` holds it. If a later review pass changes the plan text,
the plan time moves to that commit.

**Reading, fixed now:**

- C0 or C1 fails, a log is rejected, or no linked name: nothing changes.
- D or R match, nothing else fails, no D MISMATCH: `ResetAllStats` is
  ruled out (under A1, A7, A9, A10 for D). Position 10 becomes "narrowed:
  StoreStats or GetTrophySpaceRequiredBeforeInstall (experiment 46)",
  **not confirmed**.
- D MISMATCH, nothing else fails, R not a match: an achievement unlocked
  before position 10 read as locked in the next run. That rules out
  `StoreStats` and `GetTrophySpaceRequiredBeforeInstall` (neither changes
  stored data) under A7, A9 and A10; position 10 becomes "narrowed:
  ResetAllStats (experiment 46, under A9)", the game's own reset at close
  (red line 4: observed, not caused). Not confirmed while A9 is open.
- D MISMATCH and R match together: a contradiction; nothing changes.
- Otherwise ("not decided"): nothing changes.

**Correction proposed, not applied:** `status.json` and `gaps.md` say
"narrowed: StoreStats or ResetAllStats (experiment 13)", but
`GetTrophySpaceRequiredBeforeInstall` is not ruled out either (table
above). This plan does not change `status.json`; the evaluation or a
review pass decides.

**What would confirm `StoreStats`:** a game that calls this position after
setting a stat or an achievement that the next run reads back (experiment
39's idea; rules out the two functions that change nothing or reset), or
one that polls callbacks after the position, so that a `UserStatsStored_t`
(0x44e) can be seen (rules out `GetTrophySpaceRequiredBeforeInstall`).
None of the recorded `…VERSION012` games does either; a later plan
needs another game.

## `STEAMINVENTORY_INTERFACE_V003`: where each result handle comes from (loop iteration 29)

`python tools/shim/coverage.py` on `main` (2026-12-01, `c9d0d25`; no
change to `coverage.md` or `gaps.md`). Open inventory rows of `gaps.md`:
1 and 6 (candidates, 2 games), 5, 11, 13, 20 and 21 (candidates, 1 game)
and 2 (not known). No open pull request (`gh pr list`: #75, #78 to #82)
works on them. Planned here: **6, 1 and 21** (they meet in the result
handles and the callbacks 4700, 4701 and 4702), with **11 and 13** as a
by-product of the same reads and **20** recorded. Not planned: **5** (no
read tells a void function from another, loop iteration 17a) and **2**
(a read could hand back an account ID, deferred in loop iteration 17a;
unchanged).

Page read once, 2026-12-01:
<https://partner.steamgames.com/doc/api/ISteamInventory>. Used below:
the signatures of every function; "Returns a new result handle via
`pResultHandle`" for `AddPromoItem`, `AddPromoItems`, `ConsumeItem`,
`DeserializeResult`, `ExchangeItems`, `GenerateItems`, `GetAllItems`,
`GetItemsByID`, `GrantPromoItems`, `TransferItemQuantity`,
`TriggerItemDrop` and `SubmitUpdateProperties( handle, pResultHandle )`
(the only one with the handle pointer second); `GetResultItems`: "If
`pOutItemsArray` is NULL then this will return the number of elements
the array needs to hold", false "if the handle is invalid or not ready,
if the array is too small, or if the user has no items";
`SerializeResult`: a NULL buffer returns the required size, results
have "a built-in timestamp" and "a short signature which can't be
forged"; `GetItemsWithPrices` only "after a successful call to
RequestPrices"; `SteamInventoryResultReady_t` (`m_handle`, `m_result`),
fired when a result leaves `k_EResultPending`, "exactly one callback per
handle"; `SteamInventoryFullUpdate_t` (`m_handle`) only for
`GetAllItems`, with the ResultReady "immediately afterwards";
`SteamInventoryDefinitionUpdate_t` (no fields);
`k_SteamInventoryResultInvalid` is -1.

### What the recordings add since experiment 34

Logs looked at with `tools/shim/observelog.py` (raw logs stay on the
recorder's computer): Cave Crawlers `observe-31272`, `-58500`, `-45060`
and `-48464` (2026-12-01), Bongo Cat `observe-27548`, `-15652` and
`-51464` (2026-12-01, ran about 120 s).

- **Cave Crawlers' second 4700.** In the three older logs 6 wrote 7 and
  the extra 4700 carried 6; in `observe-48464` 6 wrote 0 and the extra
  4700 carried 1. It always comes within a millisecond of the 4702 and
  the two calls of 21 that follow it, before the 4701; the game never
  passes its handle to any call (no 1, 3 or 5 for it). The only
  inventory calls before it are 6, 21 and 20.
- **Handle values do not follow call order.** Bongo Cat calls 11, 13 and
  6 in that order; 6 wrote 2 in `observe-15652` (the other 4700s carried
  1 and 0), but 5 in `observe-27548` (the others 7 and 6), and 1 in
  `observe-51464` (the others 2 and 0). Values come back after the game
  frees a result (5): in `observe-51464` the handle of 6 came back for
  18 at about 60 s and for a second call of 6 at about 120 s. So which
  call made a result can only be read, not inferred from the order.
- **Bongo Cat passes handles with non-zero upper 32 bits** to 1, 3 and 5
  (`rdx` holds the handle in its low 32 bits and other bits above). A1
  of experiment 34 (32-bit arguments arrive with zero upper bits) does
  not hold for Bongo Cat; this plan compares low 32 bits there and uses
  A1 for Cave Crawlers only, where every recorded handle argument (1,
  20) had zero upper bits.
- **Order of callbacks.** In `observe-51464` the 4700s for the two
  handles not written by 6 came before the 4701; the 4701 was still
  followed directly by the 4700 for 6's handle (H2 of experiment 34).
- **Position 1** (`after r9`, first four bytes): Cave Crawlers calls it
  once for 6's handle with `r8` 0 and returns 1 with 0 at `r9`, and calls
  it no second time. Bongo Cat calls it for each handle twice, first with
  `r8` 0, then with a heap buffer; the number at `r9` is above 0x7e for
  6's handle and 1 for the other two, the same after both calls; for the
  result of 18 at 60 s it was 0, still with result 1. The page's "false
  ... if the user has no items" does not describe a true result with 0;
  noted as an observation for any later shim answer (Reborn must answer
  as the client does), not as a prediction.

### Candidates, every function on the page

**Position 6**: experiment 14 left `GetAllItems`, `GrantPromoItems`,
`TriggerItemDrop` and `AddPromoItem`, the functions that write "a new
result handle" through their first argument and fit one pointer argument
plus leftovers. Listing every function again: `ConsumeItem` and
`TransferItemQuantity` (only values after the handle pointer) fit the
shape too, as `r8` (4, 0x27, 0x2f in Bongo Cat, a heap address in Cave
Crawlers) and `r9` could be taken as an item ID and a quantity. The
other handle writers need a pointer to read where 6 had a small value in
Bongo Cat (A3; one position is one function in every game), and the rest of the page returns no handle through `rdx`. Only
`GetAllItems` is tied to `SteamInventoryFullUpdate_t` (A6), which rules
out all five others once H2 ties the 4701 to 6's handle.

**Position 1** (shape: a handle that got a 4700 in `rdx`'s low 32 bits,
`r8` NULL then a buffer, `r9` a stack address, result 1):

| Functions (page) | Ruled out by |
| --- | --- |
| `GetResultItems( resultHandle, pOutItemsArray, punOutItemsArraySize )` | fits (P1 to P5) |
| `SerializeResult( resultHandle, pOutBuffer, punOutBufferSize )` | P3: a size of at most 1 (AS) |
| `GetResultStatus`, `GetResultTimestamp` (confirmed as 3), `DestroyResult`, `CheckResultSteamID` (write nothing through `r9`) | P2: the call wrote at `r9` (A8) |
| `GetResultItemProperty( handle, index, pchPropertyName, … )` (`r9` an input text) | P2 (A8) |
| `GetItemDefinitionProperty( iDefinition, pchPropertyName, pchValueBuffer, … )` (writes a text at `r9`) | P5: the written first byte is no text; A9 (`rdx` is a handle) |
| `GetEligiblePromoItemDefinitionIDs( CSteamID, pItemDefIDs, punItemDefIDsArraySize )` | A9 (`rdx` is the handle the game just got, in every call: no Steam ID) |
| `GetItemPrice`, `GetItemDefinitionIDs`, `GetItemsWithPrices` and the rest | `rdx` is a handle (A9), not an item definition, a pointer or a Steam ID; the handle writers return no count at `r9` |

**Position 21** (Cave Crawlers): the table of loop iteration 17a, with
two rows changed, because the extra 4700 means C1 of experiment 34 ("no
other call created a result") is no longer used:

- `ExchangeItems` (writes a result handle): C4, a call with a non-zero
  `r9` below 0x10000, which is no `punArrayGenerateQuantity` pointer
  (A3).
- `SubmitUpdateProperties( handle, pResultHandle )` (writes a result
  handle at `r8`): C5. Two true calls with the same `r8` would leave two
  different new handles there (the first is still live: Cave Crawlers
  never calls 5); C5 predicts the same number after both.

Every other row stays as in loop iteration 17a (C3, C4 under A1 for Cave
Crawlers, A3). C5 adds what `GetItemDefinitionIDs` itself says: with
`pItemDefIDs` NULL it returns the number of definitions (at least 1 when
it returns true, as false means "none exist"), and the buffer call
leaves that number.

**Positions 11 and 13** (Bongo Cat): if B1 and B2 match, each writes a
result handle at `rdx` that gets exactly one 4700. With A3 extended to
pointers a function reads through (Bongo Cat's `r8` 8 to 0x38 at 11 is
no pointer; A1 does not hold there), that leaves for **11**:
`AddPromoItem`, `TriggerItemDrop`, `GrantPromoItems`, `ConsumeItem`,
`TransferItemQuantity`; for **13** (`r8` a heap address, `r9` 2):
`AddPromoItems`, `GetItemsByID`, `GrantPromoItems`, `AddPromoItem`,
`TriggerItemDrop`, `ConsumeItem`, `TransferItemQuantity`,
`DeserializeResult`. Ruled out for both: every function that writes no
handle at `rdx` (among them `LoadItemDefinitions`,
`GetNumItemsWithPrices`, `StartUpdateProperties`,
`SendItemDropHeartbeat`), `GetAllItems` (position 6), and for 13
`GetItemsWithPrices` (13 comes before `RequestPrices`, position 26, and
writes a handle, not definitions), `GenerateItems` and `ExchangeItems`
(`r9` 2 is no pointer, A3). 11 and 13 are different positions, so at
most one of them is `GrantPromoItems`. Recorded as narrowed, not
confirmed.

**Position 20** (Cave Crawlers, `rdx` 0xf, `r8` the heap address 6 had
in `r8`, `r9` small, result 1): recorded only (X). If it wrote the extra
4700's handle at `r8`, the only page function that writes a result
handle through its second argument is `SubmitUpdateProperties` (`rdx`
0xf is no pointer, A3), which would explain the extra 4700.

### Experiment 47 (planned 2026-12-01, before the runs)

**New reads** (`crates/shim-observe`, `READS`; ADR 0053 and the new ADR
0069, which adds `Read::OutputBytesAround`: the same 16 bytes at the
same address, read as the call starts and after it returns, logged as
`after <reg>->[…] before […]`):

- position 6 at `rdx` (was `after` only since experiment 14; changed in
  review): a result handle. H1 to H3 rest on the handle 6 wrote, and a
  handle 0 or 1 after the call at a stack address the game reuses could
  be left over from earlier, so 6 is read before the call too;
- position 1 at `r9` (was `after` only since experiment 14): a number of
  items (`GetResultItems`) or a buffer size (`SerializeResult`), or game
  memory for the functions that write nothing there;
- positions 11 and 13 at `rdx`: a result handle, or for
  `GetItemsWithPrices` public item definition IDs;
- position 20 at `r8`: a result handle (`SubmitUpdateProperties`), a
  price (`GetItemPrice`), or for the other candidates the game's own
  heap memory at an address it passed to 6 before;
- position 21 at `r8`: the number of the game's item definitions
  (`GetItemDefinitionIDs`, public game data) or a result handle
  (`SubmitUpdateProperties`).

No candidate writes a ticket, a token, a password or an account
identifier. Where a candidate writes nothing (20, and 1 for the
functions P2 rules out), the 16 bytes are the game's memory at an
address it passed, as with every earlier `OutputBytes` read; they stay
in the local log, the script uses only bytes 0..4 and prints only match
or mismatch, and `docs/shim/` quotes no value read. 4700 and 4701 are
listed since experiment 34; no new callback number.

**Assumptions:** A2, A6 and A7 as in experiment 34. A3 as there, extended
to pointers a function reads through. A1 for Cave Crawlers only (see
above). A8: memory behind a parameter the page gives as input only (a
const pointer or a value) is not changed by the call. A9: a value equal
to a result handle the game just got in a 4700, in every call (three
different handles in Bongo Cat), is that handle, not a `CSteamID` or an
item definition. AS: a serialized result set, which has "a built-in
timestamp" and "a short signature which can't be forged", is longer than
one byte.

**Terms:** the window is every call and callback header before the first
call of 17 or 18 (Bongo Cat starts them at about 60 s; not in the
reference runs). A call "wrote h" (6, 11, 13 and 20 alike): its
`after … before` note has both readings readable, their first four bytes
different, and the after reading's first four bytes h. For 6 this is
stricter than in experiments 14 and 34, which took the `after rdx`
reading alone (changed in review; no prediction changes otherwise). The
4700s "for h after a write" are those carrying h from the write up to
the next write of h by 6, 11, 13 or 20 (values are reused).

**Predictions** (`tools/shim/experiments/047_inventory_handle_sources.py`),
both games:

- H1: 6 is called; every call returns 1 and wrote a small handle.
- H2: at least one 4701; each has size 4, bytes 0..4 a handle a call of
  6 wrote before it, and the next callback header is a 4700 for it.
- H3: every 4700 has size 8 and payload bytes; every handle 6 wrote gets
  exactly one 4700 after the write and is read by 1 or 3 after it. (H3 of
  experiment 34 asked this of every 4700; the extra 4700 of Cave Crawlers
  is now handled by X, see below.)

Group CC (Cave Crawlers):

- C2, C3, C4: as in experiment 34.
- C5: in the NULL-then-buffer pair of C3 both calls have an `after r8 …
  before` note; the NULL call left N >= 1 at `r8`, the buffer call N too.
- X (recorded, not predicted): each 4700 for a handle 6 did not write is
  counted once, as "from 20" (only a call of 20 before it wrote that
  handle at `r8`), "from 21" (only a call of 21 did), "from 20 and 21"
  (both did) or "from no logged call"; and for position 1 whether every
  call returned 1 and left at most 1 at `r9`.

Group BC (Bongo Cat):

- B1: 11 and 13 are each called; every call returns 1 and wrote a small
  handle at `rdx`.
- B2: the handles of 6, 11 and 13 are pairwise different; every handle
  11 or 13 wrote gets exactly one 4700 after the write and is read by 1
  or 3 after it.
- B3: every 4700 carries a handle a call of 6, 11 or 13 wrote before it.
- P1: 1 is called; every call returns 1, has an `after r9 … before` note,
  and has in `rdx`'s low 32 bits a handle that got a 4700 at or before
  the call.
- P2: some call of 1 with `r8` 0 wrote at `r9` (first four bytes differ
  before and after).
- P3: some call of 1 with `r8` 0 that returned 1 left at most 1 at `r9`.
- P5: some call of 1 with `r8` 0 that wrote at `r9` left a first byte
  that is neither 0 nor printable ASCII (0x20 to 0x7e).

**Cave Crawlers' two-4700 pattern, fixed in advance:** no prediction
counts the extra 4700 for or against 6, 1 or 21. H3 asks for exactly one
4700 per handle of 6, so a second 4700 for 6's handle still mismatches;
a 4700 for another handle is classified by X only. If X says "from 20",
position 20 becomes the candidate `SubmitUpdateProperties` (experiment
47, X; a later plan has to predict it before it can be confirmed), and
the extra 4700 is the ResultReady of that result. If X says "from no
logged call", the source stays open and is written down as such; it
changes nothing decided here. "From 21" would contradict C5's reading of
21 and is reported as it is; but the count N that 21's NULL call writes
at `r8` can equal a small handle (handles are small numbers), which
gives a false "from 21". That is why X decides nothing, also not
against 21.

**What a match decides:**

- H1 to H3 in both games, B2 and B3: `STEAMINVENTORY_INTERFACE_V003` 6
  `GetAllItems` (experiment 47, under A6 and A7), callback 4701
  `SteamInventoryFullUpdate_t` and 4700 `SteamInventoryResultReady_t`
  (under A7: every 4700 in Bongo Cat tied to exactly one call that wrote
  its handle, the page's "exactly one callback per handle").
- P1, P2, P3 and P5: 1 `GetResultItems` (experiment 47, under A8, A9 and
  AS).
- C2 to C5: 21 `GetItemDefinitionIDs` (experiment 47, under A1 for Cave
  Crawlers and A3); 4702 stays a candidate
  `SteamInventoryDefinitionUpdate_t` by size.
- B1 and B2: 11 and 13 narrowed to the lists above.

Each of the four is decided by its own checks; a mismatch leaves that
row as it is and does not touch the others. A mismatch of a log check
(a log given twice, another game, a log started before the plan commit,
a game without a log) fails all four.

**Checked before the plan time** on earlier logs (script functions
called with the plan time set back; these logs predate the new reads):
Cave Crawlers `observe-48464` and `observe-45060`: H1, H2, H3, C2, C3 and
C4 matched with the first plan's "wrote" for 6 (the `after rdx` reading
alone), C5 mismatched (no `after r8 … before` notes yet), X counted one
4700 "from no logged call". Bongo Cat `observe-51464`, `observe-27548`
and `observe-15652`: H1 to H3 matched; B1 to B3 and P1 to P5 mismatched
(no `after … before` notes). With the stricter "wrote" of the review,
the same logs give H1 to H3 a mismatch in all five (they have no
`after rdx … before` note at 6, so 6 wrote nothing by that definition),
and X counts both 4700s of Cave Crawlers "from no logged call"; C2 to C4
still match. The predictions were written from these logs, so they are
not the test; only fresh runs after the plan commit are.
`--self-check` runs made-up logs through every check and the log checks.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 05:15:13 (commit
`2082576` on `loop/plan-29-inventory`). A log started earlier is
rejected.

**Runs** (proxy built from this branch: `cargo build -p
reborn-shim-observe`; a proxy from another branch has no `after …
before` notes), one each, started after the plan commit, no input:

- `tools/shim/run.sh 2143030` (Cave Crawlers): its inventory calls and
  callbacks come by about 1.7 s.
- `tools/shim/run.sh 3419430` (Bongo Cat): by about 1.5 s.

Keep the default wait (40 s after Steam loaded), so Bongo Cat does not
reach its own 17 and 18 at about 60 s (if it does, the window leaves
them out). No inventory call is asked for: Bongo Cat's 11 and 13 at
start are the game's own calls, recorded in every earlier run; the
experiment only reads what the game's calls write (red lines 3 to 5).
Item data of the account go into `docs/shim/` only as counts and yes or
no.

**Result of experiment 47: mixed (1 and 21 match; 6/4700/4701 and 11/13
mismatch)** (agent runs by the main session on 2026-12-01 after the plan
time 05:15:13, proxy built from the plan branch at `56944d7`; logs
recorded by `run.sh` with the default wait: `observe-66580` Cave
Crawlers (05:17), `observe-59980` Bongo Cat (05:19); no `rebornd`; both
games loaded the proxy and closed normally after the close request; no
input), checked by the script:

```text
observe-66580.log (Cave Crawlers): window is the whole log
observe-66580.log (Cave Crawlers) H1: 1 calls of 6, all true with a small handle written: yes -> match
observe-66580.log (Cave Crawlers) H2: 1 of 1 callbacks 4701 with size 4, a handle of 6 and a 4700 for it next -> match
observe-66580.log (Cave Crawlers) H3: 2 of 2 callbacks 4700 with size 8; 0 of 1 handles of 6 with exactly one 4700, read by 1 or 3 after it -> MISMATCH
observe-66580.log (Cave Crawlers) C2: 1 callbacks 4702, all size 1: yes -> match
observe-66580.log (Cave Crawlers) C3: 1 calls of 21 before the first 4702 (all false: yes), 2 after (all true: yes), NULL-then-buffer pair: yes -> match
observe-66580.log (Cave Crawlers) C4: buffers wide: yes, a wide r9: yes, a small non-zero r9: yes -> match
observe-66580.log (Cave Crawlers) C5: a count of at least 1 at r8 after the NULL call, the same after the buffer call: yes -> match
    X (recorded): 1 callbacks 4700 not for a handle of 6: 0 from 20, 0 from 21, 0 from 20 and 21, 1 from no logged call
    position 1 (recorded): 1 calls, all true: yes; at most 1 at r9 after 1 of 1 calls with r8 0
observe-59980.log (Bongo Cat): window ends at the first call of 17 or 18
observe-59980.log (Bongo Cat) H1: 1 calls of 6, all true with a small handle written: yes -> match
observe-59980.log (Bongo Cat) H2: 1 of 1 callbacks 4701 with size 4, a handle of 6 and a 4700 for it next -> match
observe-59980.log (Bongo Cat) H3: 3 of 3 callbacks 4700 with size 8; 1 of 1 handles of 6 with exactly one 4700, read by 1 or 3 after it -> match
observe-59980.log (Bongo Cat) B1: 1 of 1 calls of 11, 0 of 1 calls of 13 true with a small handle written at rdx -> MISMATCH
observe-59980.log (Bongo Cat) B2: handles of 6, 11 and 13 all different: no; 1 of 1 handles of 11 and 13 with exactly one 4700, read by 1 or 3 after it -> MISMATCH
observe-59980.log (Bongo Cat) B3: 2 of 3 callbacks 4700 for a handle 6, 11 or 13 wrote -> MISMATCH
observe-59980.log (Bongo Cat) P1: 6 of 6 calls of 1 true, with bytes before and after at r9, for a handle with a 4700 -> match
observe-59980.log (Bongo Cat) P2: 3 of 3 calls of 1 with r8 0 wrote at r9 -> match
observe-59980.log (Bongo Cat) P3: 2 of 3 calls of 1 with r8 0 left at most 1 at r9 -> match
observe-59980.log (Bongo Cat) P5: 3 of 3 writing calls of 1 left a first byte that is no text -> match
position 6 and callbacks 4700, 4701: MISMATCH
position 1: match
position 21: match
positions 11 and 13 (narrowed): MISMATCH
experiment 47: MISMATCH
```

The log checks passed (no log given twice, the right games, both logs
started after the plan time), so each of the four parts is decided by
its own checks, as the plan fixed ("a mismatch leaves that row as it is
and does not touch the others"). The overall "MISMATCH" line is the
script's summary of all four parts. Bongo Cat reached its own 17 or 18
within the default wait this time; the window left everything from that
call on out, as the plan fixed.

**Reading** (as fixed before the runs, per part):

- **6, 4700 and 4701:** H3 mismatched in Cave Crawlers, and B2 and B3 in
  Bongo Cat. `STEAMINVENTORY_INTERFACE_V003` 6 stays a candidate
  (`GetAllItems`, `GrantPromoItems`, `TriggerItemDrop` or
  `AddPromoItem`), and the callbacks 4700 and 4701 stay unconfirmed.
- **1:** P1, P2, P3 and P5 matched (Bongo Cat). The plan decides 1 by
  these checks alone, not by H1 to H3: **1 is confirmed as
  `GetResultItems`** (experiment 47, under A8, A9 and AS).
- **21:** C2, C3, C4 and C5 matched (Cave Crawlers). The plan decides 21
  by these checks alone: **21 is confirmed as `GetItemDefinitionIDs`**
  (experiment 47, under A1 for Cave Crawlers and A3). Callback 4702 stays
  a candidate `SteamInventoryDefinitionUpdate_t` by size, as the plan
  fixed.
- **11 and 13:** B1 and B2 mismatched. The rows stay as they are; the
  narrowed lists of this plan are not applied.

**What the mismatching lines show** (from the script lines and the
script's definitions only; no value read is quoted):

- Cave Crawlers H3: the log has two 4700s; X counts one of them as not
  for 6's handle, and H2 found the 4700 for 6's handle right after the
  4701, so 6's handle got exactly one 4700. The part of H3 that failed is
  therefore "read by 1 or 3 after it": no call of 1 or 3 had 6's handle
  in `rdx`'s low 32 bits at or after that 4700. The one call of 1 in the
  window (true, at most 1 at `r9`) came before that 4700 or carried
  another value. In `observe-48464` and `observe-45060`, before the plan,
  H3 matched with the first plan's "wrote", so there 1 or 3 read 6's
  handle after its 4700.
- Bongo Cat B1: 11's one call returned true and wrote a small handle; 13's
  one call did not meet "true with a small handle written at `rdx`".
- Bongo Cat B2: the line counts one handle of 11 and 13, and B1 found
  11's, so 13 wrote nothing by the plan's definition (the first four
  bytes at `rdx` the same before and after, or a side unreadable). With
  only two of the three positions writing, "all different" cannot hold;
  the line does not show two equal handles. 11's handle got exactly one
  4700 and was read by 1 or 3.
- Bongo Cat B3: of three 4700s, two carry a handle 6 or 11 wrote before
  them; the third carries a handle no call of 6, 11 or 13 wrote by the
  plan's definition. P1 still found every call of 1 for a handle with a
  4700.

**Notes for a later plan** (not conclusions):

- 13 may write its result handle to a stack slot that already held the
  same value, the case the plan named for 6 ("a handle 0 or 1 after the
  call at a stack address the game reuses could be left over from
  earlier"); the third 4700 of Bongo Cat would then be 13's. A plan could
  tie a 4700 to 13 by the value at `rdx` after the call when no other
  call wrote that value, fixed before the runs.
- 13 may also write no handle at `rdx` at all (a new candidate shape);
  then the candidates for 13 change (functions that return a handle
  elsewhere or none), and the third 4700 needs another source. A later
  plan has to list the page again for that shape.
- Cave Crawlers may call 1 before the ResultReady of 6's result arrives;
  a later H3 for Cave Crawlers could ask for a read by 1 or 3 after the
  write instead of after the 4700, decided before any run.
- The extra 4700 of Cave Crawlers stays "from no logged call" (X), as in
  the logs before the plan; 20 stays recorded only.

**LOOP step 7:** no shim answer and no shadow entry for 1 or 21.
`GetResultItems` hands the game the account's items, which is account
data from Valve's inventory service; `GetItemDefinitionIDs` returns false
until the definitions arrive (4702) and then the game's item definitions,
which also come from Valve's inventory service. Reborn cannot compute
either answer without an inventory request to Valve, which `rebornd`
does not make; that is a separate decision.

## `SteamUser021` and `022` position 2: experiment 38 on the remaining versions (experiment 48)

Experiment 38 (repeat, match) confirmed `SteamUser020` and `023` position
2 as "`GetSteamID` (experiment 38, under A1)". `SteamUser021` (3 games)
and `022` (1 game) position 2 are compared by the same proxy code
(`crates/shim-observe/src/proxy.rs`: the `Shadow::SteamId` rows for all
four versions, covered by the test
`the_steam_id_candidate_is_shadowed_never_read_as_text_and_never_answered`),
but no game on them was run with `rebornd` signed in, so `gaps.md` keeps
them as candidates. This plan runs experiment 38's predictions on them.
No game was run for it; recordings were read with
`tools/shim/observelog.py`, and only shapes and counts are written here.
No Rust code changes: the proxy already compares 021 and 022, and
`reborn-shim-protocol` stays as it is.

### What is recorded

Every `observe-*.log` in Reborn's data folder with a call of `SteamUser021`
or `022` position 2 (19 logs, 2026-12-01), mapped to the game by
`SteamUtils010` position 9 (`GetAppID`) where `starts.log` has no line:

| Game | App | Version | Logs | Position 2 per run | 0x44d per run |
| --- | --- | --- | --- | --- | --- |
| Baldi's Basics Classic Remastered | 1712830 | `SteamUser021` | 11 | 1, at 58 to 66 ms | one in 10 runs (412 to 475 ms); none in the reference run `observe-49756`, which made no `STEAMUSERSTATS` call at all |
| HoloCure - Save the Fans! | 2420510 | `SteamUser021` | 5 | 1, at 57 to 105 ms | one in every run (1.6 to 3.7 s) |
| Paper Lily - Chapter 1 | 2220360 | `SteamUser021` | 2 | 1 | none (no `STEAMUSERSTATS` call) |
| The Thief, the Witch, the Toad, and the Mushroom. | 2233770 | `SteamUser022` | 1 | 1, at 70 ms | one, at 1.3 s |

- In all 19 calls `rax` at the return equals `rdx` at the call, as in
  experiment 38's 554 calls.
- In every log the call right before the first call of position 2 is
  `SteamClient020` position 5 (the getter that hands out the `SteamUser`
  object), and position 2 comes before any 0x44d of the run; it is the
  only call of position 2 in each run.
- The three games with a 0x44d call `STEAMUSERSTATS_INTERFACE_VERSION012`
  position 0 (`RequestCurrentStats`) and no `RequestUserStats` for another
  user, so their 0x44d answers the game's own stats.
- The Baldi's Basics and HoloCure runs of experiment 42 (`observe-34292`,
  `observe-3276`, 2026-12-01, the current proxy, no `rebornd`) already
  carry a shadow line `shadow: no Reborn answer (…)` after the call of
  `SteamUser021` position 2 and after the 0x44d's bytes 12..20: the
  comparison is reached on 021, only the answer was missing. Both games
  closed normally after `run.sh`'s close request there.

### The page, read again

<https://partner.steamgames.com/doc/api/ISteamUser>, re-read on
2026-12-01 (one fetch; the page names `STEAMUSER_INTERFACE_VERSION`
"SteamUser019" and, as always, gives meanings, never positions): 32
functions, the same list as in experiment 38's section. Only `GetSteamID`
("`CSteamID GetSteamID();`", "Gets the Steam ID of the account currently
logged into the Steam client.") returns a class; 24 return a number,
`bool`, enum or handle (`BeginAuthSession`, `BIsBehindNAT`,
`BIsPhoneIdentifying`, `BIsPhoneRequiringVerification`,
`BIsPhoneVerified`, `BIsTwoFactorEnabled`, `BLoggedOn`,
`BSetDurationControlOnlineState`, `DecompressVoice`,
`GetAuthSessionTicket`, `GetAuthTicketForWebApi`, `GetAvailableVoice`,
`GetDurationControl`, `GetEncryptedAppTicket`, `GetGameBadgeLevel`,
`GetHSteamUser`, `GetPlayerSteamLevel`, `GetUserDataFolder`, `GetVoice`,
`GetVoiceOptimalSampleRate`, `InitiateGameConnection`,
`RequestEncryptedAppTicket`, `RequestStoreAuthURL`,
`UserHasLicenseForApp`); 7 return nothing (`AdvertiseGame`,
`CancelAuthTicket`, `EndAuthSession`, `StartVoiceRecording`,
`StopVoiceRecording`, `TerminateGameConnection`, `TrackAppUsageEvent`).
The elimination is experiment 38's, unchanged: R with C1 rules out the
24, A1 rules out the 7.

### Experiment 48 (planned 2026-12-01, before the runs)

Plan time: 2026-12-01 05:25:14 +0100 (local committer time of commit
`98aa2fb` on `loop/plan-30-steam-id-021-022`, the plan after review;
`PLAN_COMMITTED` in the script). Logs started earlier are rejected.

**Tool:** experiment 38's, unchanged (ADR 0063; `Shadow::SteamId`,
`steam_id_digest_at`, `callback_steam_id_at`; `compare_steam_id`;
`rebornd`'s `steam_id_answer`; `CompareSteamId`, shim protocol 0.5 or
later; `main` is at 0.6). Nothing is added or changed.

**Games** (at most three; together they cover both versions):

| Game | App | Version | Position 2 per run | 0x44d |
| --- | --- | --- | --- | --- |
| Baldi's Basics Classic Remastered | 1712830 | `SteamUser021` | 1 | usually one, at about 0.4 s (10 of 11 recorded runs) |
| HoloCure - Save the Fans! | 2420510 | `SteamUser021` | 1 | one, at 1.6 to 3.7 s |
| The Thief, the Witch, the Toad, and the Mushroom. | 2233770 | `SteamUser022` | 1 | one, at about 1.3 s |

The Thief, the Witch, the Toad, and the Mushroom. is the only recorded game
on `022`. Paper Lily (`021`) is left out: Baldi's Basics and HoloCure
cover `021` in two games, and both also get a 0x44d.

**The 0x44d part, decided in advance:** all three games deliver a 0x44d
for their own stats in their recorded runs (Baldi's Basics in 10 of 11),
so experiment 38's 0x44d
predictions (A2, B2, C2, G, survey Z) are kept. The proxy compares bytes
12..20 anyway in a shadow session, and the stats shadow's one
`ClientGetUserStats` per 0x44d (experiment 30) is sent whether or not it
is judged, so the part costs nothing more. It does **not** decide
`GetSteamID`: it is printed with its own verdict, as further evidence
for experiment 38's 0x44d reading in three more games.

**Status before the run.** `SteamUser021` and `022` position 2:
candidate `GetSteamID`. 0x44d bytes 12..20 and 4..8: confirmed
(experiment 38); bytes 20..24 unexplained.

**Conditions for the runs.** As for experiment 38: `rebornd`, built from
`main` at or after this plan's merge (protocol 0.5 or later), signed in
to the test account with the stored login while the official client runs
and stays signed in to the same account (ADR 0055 stage 1;
`tools/shim/check_account.py`, which `run.sh` calls before anything is
armed, must print ok before every run). One counted run per game. Each
arm fills a shadow cloud folder for the game (side effect, not compared;
at most one fill a minute, `FILL_COOLDOWN`). Valve requests Reborn adds
per run: one `ClientGetUserStats` for the stats shadow of the 0x44d; the
Steam ID comparison adds none. The status change of experiment 33
(`watch_friends` sets the own status to online after sign-in) happens
again; accepted there. Nothing is written to the account.

**Input** (ADR 0049, 0060 decision 3): none. Every compared call comes
before any title screen (position 2 within about 0.1 s, the 0x44d within
4 s). A game that waits at a title screen or a dialog is left there;
`run.sh`'s close request ends the run.

**Steps for the main session** (in a normal terminal, not the desktop
app; on `main` at or after the merge of this plan with `PLAN_COMMITTED`
set):

1. Check: the official client runs and is signed in to the test account
   (`python -I tools/shim/check_account.py` prints ok); no game runs;
   `target/debug/reborn-observe.exe status` says not armed.
   **Pre-run check for the 022 part:** read `StateFlags` from
   `C:\Program Files (x86)\Steam\steamapps\appmanifest_2233770.acf`
   (`grep '"StateFlags"'`; only that line is looked at). Only if it is `4`
   (the value in the manifests of the two other games on 2026-12-01) is
   The Thief, the Witch, the Toad, and the Mushroom. run in step 5.
   Otherwise (on 2026-12-01 it is `6`, with an update pending) the 022
   part is skipped this round: the agent starts no update, download or
   verification, in neither client; it adds to `digest.md` under "Waiting
   for the maintainer" a plain request to let the official client update
   the game; and the reading for `SteamUser022` this round is "not run".
   The 021 part (Baldi's Basics, HoloCure) is run and decided
   independently of it.
2. Build: `cargo build -p rebornd -p reborn-cli -p reborn-shim-observe`.
3. Start `rebornd` in the background with its output in a local file
   outside the repository (for example `target/debug/rebornd.exe >
   <scratch>/rebornd-048.log 2>&1`); this log stays on the computer and is
   never quoted beyond the lines named here.
4. Sign `rebornd` in with the stored login: `target/debug/reborn-cli.exe
   daemon library > /dev/null` (not shown). Then
   `target/debug/reborn-cli.exe daemon status | grep -c ', signed in,'`
   must print `1` (the status line names the account; only the count is
   looked at). Nothing is typed: no password, no code.
5. `tools/shim/run.sh 1712830 60` (Baldi's Basics Classic Remastered),
   then `tools/shim/run.sh 2420510 60` (HoloCure - Save the Fans!), then,
   only if the pre-run check of step 1 read `StateFlags` `4`,
   `tools/shim/run.sh 2233770 60` (The Thief, the Witch, the Toad, and the
   Mushroom.), each in the foreground. **Do not run `reborn-observe arm
   --app` by hand before `run.sh`** (experiment 33, step 5). `run.sh`
   keeps the one-minute gap itself (ADR 0052).

For **every** game of step 5:

- **Before the run counts:** `run.sh` printed no "not started" line (the
  account check), and the arm output it shows contains `rebornd: shadow
  session registered for app <id>.` If `rebornd` refused instead, the run
  does not count; it may be repeated once after the cause is gone,
  without any sign-in retry loop (a refusal for `not_signed_in` is a
  stop, below).
- **After each `run.sh`, before the next start:** take a screenshot with
  `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1
  -Out <scratch>/048-<id>.png`, look at it for dialogs of the official
  client, of the game or of Windows, and **delete it** once looked at (it
  may show the account, ADR 0044); check `rebornd`'s log for `connection
  to Steam lost`, `signed out` and `reconnecting failed`; run the status
  check of step 4, which must still print `1`. Any of these failing is a
  stop (below).

6. `target/debug/reborn-cli.exe daemon shutdown`;
   `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`).
7. Check `rebornd`'s log once more for the three lines of the per-run
   check (there must be none), then run
   `python tools/shim/experiments/048_steam_id_021_022.py` with the logs
   `run.sh` named (`log observe-<pid>.log`), full paths: three, or the two
   of Baldi's Basics and HoloCure when the 022 part was skipped.

**How long.** Each run takes about two to three minutes (gap, launch,
60 s after Steam loaded, close); the three runs about eight minutes. The
60 s leave room for the shadow worker, whose stats shadow of the 0x44d
may wait up to 30 s (`STATS_WAIT`).

**Stop rule:** experiment 38's, unchanged (ADR 0055 "Two sign-ins at
once", ADR 0044 as amended by ADR 0060, LOOP.md "Stop and ask the
maintainer"):

- `rebornd` or `reborn-cli` asks for Steam Guard, a code, a mobile
  confirmation or a password, or the sign-in fails: stop, no retry, shut
  `rebornd` down, no game is started.
- `check_account.py` does not print ok: stop; the agent does not sign
  either client in or switch accounts (a sign-in, so the maintainer does
  it).
- Either client is logged off or kicked during the runs (the official
  client shows itself offline or signed out, or a dialog about another
  sign-in; `rebornd`'s log shows `connection to Steam lost`, `signed out`
  or `reconnecting failed`): no further start; the running game is left
  to `run.sh`'s close request and two-minute wait, `run.sh` disarms,
  `rebornd` is shut down, the run does not count, and neither client is
  signed in again by the agent.
- Any dialog of the official client (a cloud conflict, an agreement, a
  purchase): stop, nothing is accepted, the dialog is left as it is.
- An update, a download or any dialog at the launch of a game (of the
  official client, of the game or of Windows): a stop for that game. The
  run does not count, nothing is accepted or clicked, and the agent starts
  no update; the other games are decided independently unless another
  stop applies.
- Valve shows a rate limit or a warning: no further start (ADR 0052).
- A game still running two minutes after the close request (`run.sh`
  prints `STILL RUNNING after 2 minutes`): the agent checks that two
  minutes have passed since the close request, that the process ID still
  exists and that its executable path is the game's (`Get-Process -Id
  <pid>`, `Path` under the game's `steamapps\common` folder), then ends
  that one process with `taskkill /F /PID <pid>` (ADR 0060 decision 4;
  never the official client, `rebornd` or any other process), notes it in
  the result and goes on. Its log counts if it has the calls.

A run that a stop ends, or a game that does not start, does not count and
may be repeated once with this plan after the cause is gone. A run that
completed counts, whatever it shows; it is not repeated to get another
result.

**What the proxy writes:** as in experiment 38 (call line with `rdx` and
`r8, r9, xmm hidden: Steam ID`, result line with `rax` and `xmm0 hidden`,
one shadow line per compared call; for a 0x44d the step-4d line, the
stats shadow line and the `callback 0x44d bytes 12..20 <note>` line). No
Steam ID, digest or byte of one is ever logged by these lines.

**Predictions** (`tools/shim/experiments/048_steam_id_021_022.py`),
experiment 38's, per game, with V the game's version above: S (survey),
A1 (at least one call of V position 2 with a result line), R (every call
of position 2 with a result line returned the address `rdx` held), B1
(each has exactly one shadow line after its result on the same thread;
no orphan shadow line; no call without a result line), C1 (every such
shadow line is exactly `shadow match`); A2 (at least one 0x44d with a
payload of size 24), B2 (each has exactly one `bytes 12..20` line; none
without its 0x44d), C2 (every such line is exactly `shadow match`), G
(bytes 4..8 of every 0x44d payload zero), Z (survey: bytes 20..24 zero
or not, equal or not). "SteamUser part" is A1, R, B1 and C1; "0x44d
part" is A2, B2, C2 and G.

**Log checks** (LOOP.md step 4): the script rejects a log given twice, a
log `run.sh` did not record in `starts.log` for one of the three games
(`observelog.app_of`), a second log of one game, and a log whose start
(`observelog.start_of`) is earlier than the plan commit
(`PLAN_COMMITTED`, set in a follow-up commit; while it is unset every log
is rejected). A rejected log blocks every confirmation. A missing game is
not a rejection, but its version cannot be confirmed. When no log of The
Thief, the Witch, the Toad, and the Mushroom. is given (and every log given
belongs to a known game), the script prints that `SteamUser022` was not
run this round ("`SteamUser022` position 2: not run (experiment 48), stays
candidate GetSteamID") and decides `SteamUser021` from the two other games
alone; its overall line is then "experiment 48 (SteamUser022 not run)". The script prints
only counts, versions, the kind of each note, `zero` / `not zero` /
`equal`, and match or MISMATCH: no register value, payload byte, digest
or reason text. `--self-check` runs made-up logs and a made-up
`starts.log` in a temporary folder (`LOCALAPPDATA` pointed there,
restored after) through `main` and checks the exact lines printed for 26
cases: plan time unset, all three matching, a duplicate log, a wrong
game, a game given twice, a log started too early, a log not in
`starts.log`, 022 not run with 021 matching, 022 not run with a 021
mismatch, 022 not run with a 021 game missing, a 021 game missing, two
calls on one game, and one
case per prediction (a wrong version, a result that is not `rdx`, a
Steam ID mismatch, a `rebornd` older than 0.5, a skipped comparison, a
missing shadow line, a shadow line on another thread, a call without a
result line, an orphan shadow line, a bytes 12..20 mismatch, a 0x44d
without its line, no 0x44d, non-zero bytes 4..8, two 0x44d with
different bytes 20..24). It prints "self-check: match".

**Already checked** (before the plan time, a scratch copy loaded with the
plan time set to 2000; nothing in the repository changed): on
`observe-34292` (Baldi's Basics) and `observe-3276` (HoloCure), recorded
by `run.sh` for experiment 42 without `rebornd`, S shows `SteamUser021`
1 call each; A1, R, B1, A2, B2 and G match; C1 and C2 mismatch with the
note kind `no Reborn answer`, as expected without `rebornd`; Z `zero`.
`main` on those two prints "2 of 3 games with an accepted log", and both
versions "stays candidate" (C1). On `observe-30208` (The Thief, the
Witch, the Toad, and the Mushroom., 2026-11-21, an older proxy, no
`starts.log` log line, so run through `check` directly) S shows
`SteamUser022` 1 call, A1 and R match, B1 and C1 mismatch (no shadow
lines then), and the 0x44d part mismatches (no payload note in that proxy
version). `--self-check` prints "self-check: match".

**Reading, fixed in advance.**

- **Confirmation, per version, under A1:** no log rejected, and every game
  of the version has an accepted log whose SteamUser part matches:
  `SteamUser021` needs Baldi's Basics **and** HoloCure, `SteamUser022`
  needs The Thief, the Witch, the Toad, and the Mushroom. The script then
  prints "`SteamUser02x` position 2: GetSteamID (experiment 48, under
  A1)", and `meanings.md`, `status.json` and later the shim's comments
  carry that tag. What it means is experiment 38's: every logged call
  returned the address it was passed in `rdx`, and right after the return
  the 8 bytes there were the account's Steam ID as `rebornd` has it from
  its own Valve session (compared by SHA-256 only, ADR 0063, read as a
  little-endian 64-bit number, experiment 38's assumption A2, which can
  only turn a match into a mismatch). The 24 functions with a result in
  `rax` are ruled out by R with C1; the 7 without a result only under
  **A1** (*the 8 bytes at the address are what the call wrote, not a
  Steam ID the game had already stored in that stack slot, and `rax` is
  not left equal to `rdx` by a function without a result at every call*).
  For these games A1 is supported, not proven, by the recordings: the one
  call of position 2 comes right after the game got the `SteamUser`
  object and before any 0x44d, so the game had no Steam ID from those to
  keep. "experiment 48: match" needs both versions.
- **`SteamUser022` not run** (the pre-run check did not read `StateFlags`
  `4`, so no log of The Thief, the Witch, the Toad, and the Mushroom.):
  the reading for `SteamUser022` this round is "not run", and the version
  stays "candidate `GetSteamID`". `SteamUser021` is decided by its two
  games as above; the script's overall line is "experiment 48
  (SteamUser022 not run): match" or "MISMATCH". A later round may run the
  022 part alone with this plan once the official client has updated the
  game and the pre-run check reads `4`; only its `SteamUser022` reading
  counts.
- **A version whose games are missing or did not match** stays
  "candidate `GetSteamID`" (the script prints "stays candidate").
- **The 0x44d part** (own verdict): a match adds three games to
  experiment 38's confirmation of bytes 12..20 (the account's own Steam
  ID) and 4..8 (zero). It does not change the reading of position 2.
- **Z** only collects data on bytes 20..24.

**How a mismatch is recorded.** The script's output is quoted here;
nothing in the shim, the proxy or `rebornd` is changed to make it match
without a new plan.

- `shadow mismatch` at position 2 (C1): the 8 bytes are not the account's
  Steam ID as `rebornd` has it (or not little-endian). The version stays a
  candidate; since the same code matched on 020 and 023, a new plan first
  checks the run's conditions (both clients on one account,
  `check_account.py`) before it looks at the meaning.
- `shadow mismatch (result is not the address rdx held)`, or a MISMATCH of
  R: the hidden-return-pointer shape did not hold in that run; recorded as
  a finding against it for that version.
- A1 MISMATCH (no call on the expected version, for example after a game
  update that asks for another `SteamUser` version): not compared on that
  version; recorded with S's survey; the version stays a candidate.
- `shadow: no Reborn answer`, `shadow: skipped`, `shadow: no app ID
  given`, `shadow: no worker thread` or a missing shadow line (B1 or C1):
  the call was not compared; recorded as "not compared" with the kind of
  note, and no conclusion either way.
- `shadow mismatch` on a `bytes 12..20` line, or a MISMATCH of G: recorded
  against experiment 38's 0x44d reading for that game ("not zero", never a
  value); the shim does not write 0x44d bytes 12..20 or 4..8 until a new
  plan explains it. Position 2's reading is not affected.

**What may be quoted** (ADR 0063): the script's output, the kinds and
counts of the notes, and `zero` / `not zero` / `equal`. Never a Steam ID,
an account ID, a digest, a register value or payload byte that may be
one, the leftover text at `rdx`, or the account's name; raw logs,
`rebornd`'s log and screenshots stay on the recorder's computer.

**After a confirmation (LOOP.md step 7, not part of this plan):** ADR 0068
already decides the answer ("`SteamUser021` and `022` position 2: a
later run of experiment 38's plan on those versions, then the same
answer"). For each confirmed version the shim hands out a `SteamUser021`
or `022` object by text, as for `020` and `023`, answers only position 2
with `rebornd`'s `SteamId` (protocol 0.6, no change) written as a
little-endian 64-bit number to the address in `rdx`, returns that
address, and stops the game at every other position. No proxy change: the
shadow entries already exist, and answer mode in the proxy stays never
(ADR 0046, 0063).

**Result of experiment 48: match (021); 022 not run** (agent runs by the
main session on 2026-12-01, after the plan time 2026-12-01 05:25:14 that
the script holds, with binaries built from this plan's branch at
`d6c1431`, the plan after review with the plan time set).

- **Pre-run check for the 022 part:** `StateFlags` of The Thief, the
  Witch, the Toad, and the Mushroom. (2233770) read `6`, so the 022 part
  was skipped as the plan fixed: no update, download or verification was
  started, and the reading for `SteamUser022` this round is "not run".
- **`rebornd`:** its own instance, signed in with the stored login, no
  prompt; the status check of step 4 printed `1` before and after each
  run; none of the three lines of the per-run check (`connection to Steam
  lost`, `signed out`, `reconnecting failed`) in its log; shut down after
  the runs (step 6); `reborn-observe` not armed.
- **Baldi's Basics Classic Remastered (1712830):** `observe-39144`
  (05:27); `run.sh` showed "shadow session registered", the game loaded
  the proxy and closed normally after the close request.
- **HoloCure - Save the Fans! (2420510):** `observe-7888` (05:30); the
  same.
- No dialog on the screenshot after either run; each was deleted once
  looked at. No input.

Script output (`048_steam_id_021_022.py`, the two logs), as printed:

```text
The Thief, the Witch, the Toad, and the Mushroom.: no log given, SteamUser022 not run this round
observe-39144.log (Baldi's Basics Classic Remastered) S: calls of position 2 {'SteamUser021': 1}
observe-39144.log (Baldi's Basics Classic Remastered) A1: 1 calls of SteamUser021 #2 with a result line -> match
observe-39144.log (Baldi's Basics Classic Remastered) R: 1 of 1 calls returned the address rdx held -> match
observe-39144.log (Baldi's Basics Classic Remastered) B1: 1 of 1 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-39144.log (Baldi's Basics Classic Remastered) C1: shadow notes {'match': 1} -> match
observe-39144.log (Baldi's Basics Classic Remastered) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-39144.log (Baldi's Basics Classic Remastered) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-39144.log (Baldi's Basics Classic Remastered) C2: bytes 12..20 notes {'match': 1} -> match
observe-39144.log (Baldi's Basics Classic Remastered) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-39144.log (Baldi's Basics Classic Remastered) Z: bytes 20..24 per callback ['zero']; all equal: n/a (fewer than two)
observe-39144.log (Baldi's Basics Classic Remastered): SteamUser part match, 0x44d part match
observe-7888.log (HoloCure - Save the Fans!) S: calls of position 2 {'SteamUser021': 1}
observe-7888.log (HoloCure - Save the Fans!) A1: 1 calls of SteamUser021 #2 with a result line -> match
observe-7888.log (HoloCure - Save the Fans!) R: 1 of 1 calls returned the address rdx held -> match
observe-7888.log (HoloCure - Save the Fans!) B1: 1 of 1 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-7888.log (HoloCure - Save the Fans!) C1: shadow notes {'match': 1} -> match
observe-7888.log (HoloCure - Save the Fans!) A2: 1 callbacks 0x44d, 1 with payload size 24 -> match
observe-7888.log (HoloCure - Save the Fans!) B2: 1 of 1 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> match
observe-7888.log (HoloCure - Save the Fans!) C2: bytes 12..20 notes {'match': 1} -> match
observe-7888.log (HoloCure - Save the Fans!) G: bytes 4..8 zero in 1 of 1 callbacks (0 without 24 logged bytes) -> match
observe-7888.log (HoloCure - Save the Fans!) Z: bytes 20..24 per callback ['zero']; all equal: n/a (fewer than two)
observe-7888.log (HoloCure - Save the Fans!): SteamUser part match, 0x44d part match
SteamUser part: match
0x44d part: match
experiment 48 (SteamUser022 not run): match
SteamUser021 position 2: GetSteamID (experiment 48, under A1)
SteamUser022 position 2: not run (experiment 48), stays candidate GetSteamID
```

**Reading, as fixed beforehand.**

- **`SteamUser021`: match in both games.** No log was rejected, and
  Baldi's Basics and HoloCure each have an accepted log whose SteamUser
  part matched: the one call of position 2 per run returned the address
  `rdx` held, and right after the return the 8 bytes there were the
  account's Steam ID as `rebornd` has it from its own Valve session
  (compared by SHA-256 only, ADR 0063, read as a little-endian 64-bit
  number, assumption A2). **`SteamUser021` position 2 is confirmed as
  "`GetSteamID` (experiment 48, under A1)"**: the 24 functions of the page
  with a result in `rax` are ruled out by R with C1, the 7 without a
  result only under A1 (*the 8 bytes at the address are what the call
  wrote, not a Steam ID the game had already stored in that stack slot,
  and `rax` is not left equal to `rdx` by a function without a result at
  every call*), supported in these games by the call coming right after
  the game got the `SteamUser` object and before any 0x44d.
- **`SteamUser022`: not run.** The pre-run check read `StateFlags` `6`;
  the version stays "candidate `GetSteamID`". A later round may run the
  022 part alone with this plan once the official client has updated the
  game and the check reads `4` (request in `digest.md`, "Waiting for the
  maintainer").
- **The 0x44d part: match in both games** (own verdict). Bytes 12..20 were
  the account's own Steam ID and bytes 4..8 zero in Baldi's Basics and
  HoloCure, two more games for experiment 38's 0x44d reading. It does not
  change the reading of position 2. **Z:** bytes 20..24 zero in both.

**LOOP step 7:** as ADR 0068 decided for this case ("`SteamUser021` and
`022` position 2: a later run of experiment 38's plan on those versions,
then the same answer"), the shim now hands out a `SteamUser021` object by
text (Baldi's Basics asks for it at `SteamClient020` position 5,
`objects.md` stage 3; every `SteamClient` getter position hands out by
text) and answers only position 2 with `rebornd`'s `SteamId` (protocol
0.6, no change), written as a little-endian 64-bit number to the address
in `rdx`, returning that address; every other position stops the game
(`crates/shim/src/objects.rs`, `user_021`). `SteamUser022` still has no
object. No proxy change: the shadow entry for 021 already exists, and
answer mode in the proxy stays never (ADR 0046, 0063).

## `SteamUser020` and `SteamUser023` position 12: no separating experiment (loop iteration 31)

Gap rows `SteamUser020` 12 (2 games) and `SteamUser023` 12 (1 game), both
"narrowed: `GetVoiceOptimalSampleRate`" by experiments 18 and 26. Page
re-read 2026-12-01: <https://partner.steamgames.com/doc/api/ISteamUser>
(one read). Experiment number 49 was reserved for these rows and is **not
used**: no experiment that only observes the game's own calls rules out
what experiments 18 and 26 left to judgement (below). No game was run for
this iteration.

### Why the rows were only narrowed

Experiments 18 and 26 ruled out, by the value and the page, the
true/false functions, `GetHSteamUser`, `GetGameBadgeLevel` (the page's
limits 5 and 1), `GetSteamID` and the call-handle functions. Left to
judgement ("Residual judgement" under `SteamUser020` position 12 and
`SteamUser023` position 12 above): `GetPlayerSteamLevel` (the page gives
no upper limit), the functions returning an enum whose values the page
does not list (`UserHasLicenseForApp`, `GetVoice`; for 023 also
`BeginAuthSession`, `DecompressVoice`, `GetAvailableVoice`), for 023
`InitiateGameConnection` and the ticket-handle functions
(`GetAuthSessionTicket`, `GetAuthTicketForWebApi`), and the functions
without a result, whose result register is a leftover.

### What is recorded

Every log of the recorder's data folder that has the position
(`tools/shim/observelog.py`), 26 logs from 2026-11-21 to 2026-12-01:

- **Cave Crawlers (2143030), `SteamUser020`, 17 logs:** `rdx` 0xf in all
  17; `r8` a heap address and `r9` 0x33a in 16, `r8` 0x30000003b and `r9`
  0x18 in one.
- **Outcore: Desktop Adventure (1275670), `SteamUser020`, 7 logs:** `rdx`
  an address on the game's stack, `r8` a small number (0x9, 0x19, 0x29 or
  0x39), `r9` a 0x7ff… address (the same low 16 bits in all 7).
- **VPet-Simulator (1920960), `SteamUser023`, 2 logs:** `rdx` a stack
  address, `r8` a 32-bit value above 0x10000000, `r9` a heap address.
- **In all 26:** exactly one call, on the game's first thread, 83 to 117
  ms after the proxy loaded, directly after the game asked
  `SteamClient020`/`021` position 12 for the interface a second time (it
  had called position 2, `GetSteamID`, through the same object about 30
  ms earlier). The result is **one and the same value in all 26 logs**,
  upper 32 bits zero, from 11025 to 48000 (still not written here: as long
  as `GetPlayerSteamLevel` is not ruled out by a fact, it could be the
  account's Steam level).
- **Neighbours:** none of the voice functions appears. Across all 188 logs
  of the data folder, the only `SteamUser` positions ever called are 1, 2,
  7, 8, 9 and 12, and no call has the value position 12 returned in an
  argument register (as `DecompressVoice`'s `nDesiredSampleRate` would
  take it). The call right after position 12 is the next interface
  request (`STEAMUSERSTATS_INTERFACE_VERSION011` or `…013`); in Cave
  Crawlers and Outcore its position 0 follows at once, the same "one call
  right after the interface" pattern.

### Every function on the page with the recorded shape

The page lists 32 functions. The recorded shape: a result in the
register, the same value from 11025 to 48000 in every call, whatever the
arguments.

| Function (page) | Result | Status |
| --- | --- | --- |
| `GetVoiceOptimalSampleRate()` | `uint32`, "the native sample rate of the Steam voice decoder"; `DecompressVoice`: "The decoder supports any sample rate from 11025 to 48000" | fits |
| `GetPlayerSteamLevel()` | `int`, the current user's level (paraphrased: the page describes it as the Steam level shown on the user's community profile) | not ruled out by the page (no limit); a constant for one account, as the recorded value is |
| `UserHasLicenseForApp( steamID, appID )` | `EUserHasLicenseForAppResult`, values not on the page | not ruled out by the page (0xf and a stack address are not Steam IDs, but the page does not say what it returns then) |
| `GetVoice( bWantCompressed, pDestBuffer, … )` | `EVoiceResult`, values not on the page | not ruled out by the page (without recording it names `k_EVoiceResultNotRecording`, whose value it does not give; Outcore's `r8` 0x29 is not a buffer, which matters only if it writes) |
| `BeginAuthSession`, `DecompressVoice`, `GetAvailableVoice`, `InitiateGameConnection` | enum or `int` | ruled out for Cave Crawlers by the pointer argument 0xf (read or written by each), not for 023 (judgement, experiment 26) |
| `GetAuthSessionTicket`, `GetAuthTicketForWebApi` | `HAuthTicket` | ruled out for Cave Crawlers by 0xf; for 023 only by judgement (experiment 26) |
| `AdvertiseGame`, `CancelAuthTicket`, `EndAuthSession`, `StartVoiceRecording`, `StopVoiceRecording`, `TerminateGameConnection`, `TrackAppUsageEvent` | none (`void`) | not ruled out by the page; a leftover equal in 26 logs, three games and different arguments stays a judgement |
| the other 15 (`BIsBehindNAT`, `BIsPhoneIdentifying`, `BIsPhoneRequiringVerification`, `BIsPhoneVerified`, `BIsTwoFactorEnabled`, `BLoggedOn`, `BSetDurationControlOnlineState`, `GetEncryptedAppTicket`, `GetUserDataFolder`, `GetHSteamUser`, `GetGameBadgeLevel`, `GetSteamID`, `GetDurationControl`, `RequestEncryptedAppTicket`, `RequestStoreAuthURL`) | | ruled out as in experiments 18 and 26 |

### Why no experiment separates them

- **More runs:** `GetVoiceOptimalSampleRate` (a property of the decoder)
  and `GetPlayerSteamLevel` (a property of the one test account) both
  predict the same constant in every run of every game; the 26 logs
  already show it. The enum and `void` alternatives are excluded only by
  judgement, and more equal values do not turn a judgement into a page
  fact: the page lists no enum values to compare with and says nothing
  about the result register of a `void` function.
- **Neighbours:** no recorded game records or plays voice, so no later
  call ties the value to the decoder.
- **Reads (ADR 0053):** every candidate returns in the register; the
  ones that fit do not write through an argument, so a read shows
  nothing.
- **Changing conditions:** the page does not say what any candidate
  returns with the client offline, so such a run (which also changes the
  sign-in state, stop and ask under `LOOP.md`) would have no prediction.
  A second account with a different Steam level would separate
  `GetPlayerSteamLevel`, but the loop has one test account.
- **Comparing with the account's Steam level:** a yes/no check "is the
  test account's Steam level equal to the recorded value" (ADR 0043) would
  rule out `GetPlayerSteamLevel` by a fact. Reborn has no call that
  fetches the level (`crates/cm`; no source, no fixture), and reading it
  from the profile means contacting Valve outside this iteration. It
  would also leave the enum and `void` alternatives as judgements, so the
  rows would stay "narrowed" either way. Not planned.
- **The shim:** answering position 12 with a different value would show
  nothing either: no recorded game uses the value afterwards.

### Status

- `SteamUser020` 12 and `SteamUser023` 12 stay **candidates**, "narrowed:
  `GetVoiceOptimalSampleRate`" (experiments 18 and 26), now with "no
  separating experiment, loop iteration 31". Both rows are skipped by the
  loop until a new recording exists (`LOOP.md` step 1).
- Not in the shim: only confirmed meanings are answered (ADR 0012).
- What would decide it: a recorded game that uses voice (calls
  `DecompressVoice` with the returned value, or `GetVoice` and
  `GetAvailableVoice` around it), or, for `GetPlayerSteamLevel` alone, the
  yes/no comparison above.

## `STEAMSCREENSHOTS_INTERFACE_VERSION003` position 3: no separating experiment (loop iteration 32)

Gap row `STEAMSCREENSHOTS_INTERFACE_VERSION003` 3 (2 games), "narrowed:
`HookScreenshots` (experiment 27)". Page re-read 2026-12-01:
<https://partner.steamgames.com/doc/api/ISteamScreenshots> (one read; it
gives no callback numbers). Experiment number 49 was reserved for this row
and is **not used**: no run that only observes the game, without input,
rules out what experiment 27 left to judgement (below). No game was run
for this iteration.

### Why the row was only narrowed

Experiment 27 ruled out the seven functions with a result
(`IsScreenshotsHooked`, `SetLocation`, `TagPublishedFile`, `TagUser` by
the result's lowest byte; `AddScreenshotToLibrary`,
`AddVRScreenshotToLibrary`, `WriteScreenshot` by its upper 32 bits). Left:
the two `void` functions, `HookScreenshots( bool bHook )` and
`TriggerScreenshot()`. Against `TriggerScreenshot` it had only D, the
absence of a new callback number in the 10 s after the call, under the
residual judgement that a screenshot callback would arrive within 10 s
and that its number (not on the page) is not among the baseline's.

### What is recorded

Every log of the recorder's data folder that calls the interface
(`tools/shim/observelog.py`), 11 logs from 2026-11-22 to 2026-12-01:

- **HoloCure - Save the Fans! (2420510), 6 logs:** `observe-3276`,
  `observe-63496`, `observe-7888` (with `log` lines in `starts.log`) and
  `observe-11624` (the reference run), `observe-2896`, `observe-8424`
  (no `log` line; each written within two minutes of a `start 2420510`
  line that has none). Interface asked through `SteamClient020`
  position 12.
- **Pixel Puzzles Ultimate Jigsaw Puzzles (351030), 5 logs:**
  `observe-51312`, `observe-55924`, `observe-51836`, `observe-46088`,
  `observe-55240`, all with `log` lines; asked through `SteamClient021`
  position 12.
- **In all 11:** position 3 is called exactly once, 63 to 117 ms after
  the proxy loaded, on the game's first thread, directly after the
  interface was asked for; **no other position of the interface is ever
  called** (so no `IsScreenshotsHooked` that could read the state back,
  and no `WriteScreenshot` or `AddScreenshotToLibrary`). `rdx` has lowest
  byte 1 in all 11 (HoloCure: the upper bits change from run to run and
  the low 16 bits are 0x0001; Pixel Puzzles: the same small value every
  run). `r8` and `r9` are the same in all 11 (`r9` 0x25, equal to the
  length of the interface name passed in the request just before). The result has the same
  low 16 bits in all 11, both games: a leftover, as either candidate
  predicts for a `void` function.
- **Neighbours:** in all 11, the call before is the single call on the
  previously requested interface (`STEAMUGC_INTERFACE_VERSION016` 67 in
  HoloCure, `STEAMUGC_INTERFACE_VERSION020` 74 in Pixel Puzzles), the
  same "one call right after the interface" pattern; the call after is
  the next interface request (`SteamInput006` in HoloCure, 1.3 to 3.0 s
  later; `STEAMUSERSTATS_INTERFACE_VERSION013` in Pixel Puzzles, 0.3 to
  0.6 s later). Nothing ties position 3 to a later call.
- **Callbacks over the whole run** (ADR 0054 allows listing numbers):
  the 11 logs (9 s to about 8 min 20 s of calls) deliver only the numbers
  304, 336, 703, 1101, 1102, 1103, 1040011, 1040015, 1040044 and 1270006.
  All of them also occur in the 169 other logs of the data folder, whose
  games never call the interface (19 numbers there). So no number appears
  that only games with this interface get, at any time in a run, not just
  in the 10 s of D.

### Every function on the page with the recorded shape

Recorded shape: one call, a `bool`-like `rdx` (lowest byte 1), the result
register a leftover, nothing afterwards.

| Function (page) | Signature | Status |
| --- | --- | --- |
| `HookScreenshots` | `void HookScreenshots( bool bHook )`; "Hooking is disabled by default, and only ever enabled if you do so with this function"; with hooking "the ScreenshotRequested_t callback will be sent if the user presses the hotkey or when TriggerScreenshot is called" | fits (true) |
| `TriggerScreenshot` | `void TriggerScreenshot()`; "Only causes ScreenshotRequested_t if hooking has been enabled with HookScreenshots. Otherwise ScreenshotReady_t will be called when the screenshot has been saved and added to the library." | not ruled out by a fact: no callback outside the baseline arrived in any of 11 runs, but the page gives no number and does not say a callback is sent when no screenshot is saved (at 63 to 117 ms the game has no window yet) |
| `IsScreenshotsHooked`, `SetLocation`, `TagPublishedFile`, `TagUser` | `bool` | ruled out (experiment 27, C) |
| `AddScreenshotToLibrary`, `AddVRScreenshotToLibrary`, `WriteScreenshot` | `ScreenshotHandle` | ruled out (experiment 27, C; under the 32-bit assumption of experiment 24) |

### Why no observation-only experiment separates them

- **Reading the state back:** `IsScreenshotsHooked` would return the
  value `HookScreenshots` set, but no recorded game ever calls it, and the
  loop cannot make a game call it.
- **Callbacks:** without the hotkey, `HookScreenshots(true)` sends
  nothing. `TriggerScreenshot` with hooking off (the default; position 3
  is the only call of the interface) sends `ScreenshotReady_t` "when the
  screenshot has been saved". Eleven runs already show no new number; a
  twelfth adds nothing, because the page leaves open whether a screenshot
  is saved (and a callback sent) at all before the game has a window,
  and gives no number to look for.
- **Arguments and result:** `rdx` with lowest byte 1 in 11 runs of two
  games, with changing upper bits in HoloCure, looks like a `bool`
  written into the low byte, but a function without arguments leaves
  `rdx` to whatever the caller had there, and that can be just as
  regular. The result is a leftover for both.
- **Reads (ADR 0053) or payloads (ADR 0054):** neither candidate writes
  through an argument, and no candidate callback arrives, so nothing can
  be read.
- **Files of the official client:** a saved screenshot would appear in
  the client's screenshot folder for the app, but the page does not say
  that `TriggerScreenshot` saves one before the game has a window, so its
  absence would be the same judgement as D (and the folder lies under the
  account's user data).

### What would separate them (not planned here)

The screenshot hotkey during a run. The page says that with hooking
enabled the hotkey sends `ScreenshotRequested_t`, "in which case Steam
will not take the screenshot itself", and that the game "is expected to
call WriteScreenshot or AddScreenshotToLibrary in response"; with hooking
off (`TriggerScreenshot` at start) `ScreenshotRequested_t` is never sent.
Predictions for `HookScreenshots(true)`: after the key press a callback
number outside the baseline is delivered, followed by a call of another
position of the interface. This iteration was limited to observation
without input, and either outcome writes a screenshot into the test
account's library. The main session decided not to plan it (it needs
input and acts on the test account's screenshot library; the
conservative choice under the maintainer's delegation, ADR 0060).

### Status

- `STEAMSCREENSHOTS_INTERFACE_VERSION003` 3 stays a **candidate**,
  "narrowed: `HookScreenshots`" (experiment 27), now with "no separating
  experiment, loop iteration 32". The row is skipped by the loop until a
  new recording exists (`LOOP.md` step 1), for example a run with the
  hotkey as above.
- Not in the shim: only confirmed meanings are answered (ADR 0012). No
  proxy shadow entry: neither candidate returns a value to compare.

## `STEAMINVENTORY_INTERFACE_V003` 6, 11 and 13 after experiment 47 (loop iteration 33)

`python tools/shim/coverage.py` on `main` (2026-12-01, `e8a76a0`, after
#83; no change to `coverage.md` or `gaps.md`). Open inventory rows:
6 (candidates, 2 games), 5, 11, 13 and 20 (candidates, 1 game) and 2 (not
known). No open pull request (`gh pr list`: #75, #85 to #87) works on
them. Planned here: **6 with the callbacks 4700 and 4701, 11 and 13**,
using what the mismatching lines of experiment 47 showed. Not planned:
5, 20 and 2, for the reasons of loop iterations 17a and 29 (unchanged).

Page read once, 2026-12-01:
<https://partner.steamgames.com/doc/api/ISteamInventory>. Used below:
every signature; "Returns a new result handle via `pResultHandle`" for
`AddPromoItem`, `AddPromoItems`, `ConsumeItem`, `DeserializeResult`
(there `pOutResultHandle`), `ExchangeItems`, `GenerateItems`,
`GetAllItems`, `GetItemsByID`, `GrantPromoItems`,
`TransferItemQuantity`, `TriggerItemDrop`, and `SubmitUpdateProperties(
handle, pResultHandle )`; "always returns true when called by a regular
user" for the grant, drop, consume, transfer, lookup and `GetAllItems`
functions; `DeserializeResult` "Always returns true and then delivers
error codes via GetResultStatus"; `LoadItemDefinitions` "will always
return true"; `GetItemsWithPrices( pArrayItemDefs, pPrices,
unArrayLength )` "true upon success, indicating that pArrayItemDefs and
pPrices have been successfully filled"; `SteamInventoryFullUpdate_t`
`m_handle` "A new inventory result handle", with the
`SteamInventoryResultReady_t` "immediately afterwards"; "There will always
be exactly one callback per handle"; `k_SteamInventoryResultInvalid` is
-1. The page gives no default or initial handle value.

### What the logs show (LOOP step 2)

Logs looked at with `tools/shim/observelog.py` (raw logs stay on the
recorder's computer): the two runs of experiment 47, Cave Crawlers
`observe-66580` and Bongo Cat `observe-59980`, and every older log of
both games with these calls (Bongo Cat: 11 logs with 11 and 13 since
2026-11-21). Item data are given as counts and yes or no only.

- **Cave Crawlers, H3.** Before the call, the slot at 6's `rdx` held
  the page's `k_SteamInventoryResultInvalid` (-1), so 6's write is always
  visible. The game calls 1 once, with 6's handle, right after the 4701
  and before the 4700 for that handle; nothing reads the handle after the
  4700. That is the whole reason H3 mismatched: 6's handle got exactly
  one 4700 (H2's line), and 1 read it after the 4701 that carries it. The
  other 4700 (for a handle no logged call left) is again never passed to
  1, 3 or 5. Position 20 had `r8` 0 this time (both readings not
  readable); earlier logs had a heap address there.
- **Bongo Cat, 13.** The first four bytes at `rdx` were 0 before each of
  6, 11 and 13 (the game seems to clear the slot; one log, so an
  observation, not a rule). 6 and 11 wrote small handles over it; 13's
  bytes were the same before and after, so by experiment 47's definition
  13 "wrote nothing". But the third 4700 carries exactly the value 13's
  slot held after the call (0), which neither 6 nor 11 left; the game
  reads that handle with 3 and 1 (a count of at least 1 item) and frees
  it with 5, as it does the other two. So either 13 wrote a new handle
  that happened to equal the cleared slot, or 13 writes no handle there
  and the third result comes from somewhere else.
- **Handle values change between runs.** In the older Bongo Cat logs the
  three handles were 0, 1 and 2 in most runs, but 5, 6 and 7 in
  `observe-27548` (and 6 wrote 5 in three more logs without 4700
  payloads); which of the three 6 got changed between runs (6 got 0 in
  `observe-51036`). A 13 that writes a new handle therefore shows a
  visible write in every run where its handle is not 0; a 13 that writes
  nothing leaves 0 in every run, and then the third 4700 carries a value
  no logged call left whenever that value is not 0. This is what can
  separate the two shapes, but only if the runs happen to give 13 (or the
  third result) a value other than 0; nothing the loop does chooses it.
- **The same ambiguity for 11 and 6.** 11 and 6 also write into cleared
  slots in Bongo Cat; when their handle is 0 their write is not visible
  either (6 got 0 in `observe-51036`). Experiment 47's strict "wrote"
  would then fail H1 for a reason that says nothing about 6. The plan
  below uses "left" (the value after the call) for 6 and 11, and requires
  a visible write separately.

### Candidates (page read 2026-12-01)

Argument registers as in experiment 7; small means below 0x10000; A1
(zero upper bits) does not hold in Bongo Cat (loop iteration 29), so
only low 32 bits are compared there.

**Position 13** (`rdx` a stack address, `r8` a heap address, `r9` 2,
result 1; 11 logs). Two shapes:

- **List H13, a new result handle at `rdx`:** `AddPromoItems( &h, defs,
  2 )`, `GetItemsByID( &h, ids, 2 )`, `DeserializeResult( &h, buffer, 2,
  … )`, `GrantPromoItems( &h )` with leftovers, `AddPromoItem` and
  `TriggerItemDrop` (`r8`'s low 32 bits as a definition), `ConsumeItem(
  &h, r8, 2 )`, `TransferItemQuantity( &h, r8, 2, … )`; `GetAllItems`
  only if 6 is not confirmed as it (one function has one position).
- **List N13, no handle at `rdx`, result 1:** the functions without
  arguments that can return 1 (`LoadItemDefinitions`, "always return
  true"; `GetNumItemsWithPrices`; `StartUpdateProperties`;
  `SendItemDropHeartbeat`, `void` with a leftover `rax`), and
  `GetItemsWithPrices( rdx, r8, 2 )`, which on true fills the array at
  `rdx` (the bytes there would then be a definition that equals the
  cleared slot). Experiment 47 had ruled these out only because 13 was
  expected to write a handle.
- **Ruled out for 13:** `GenerateItems` and `ExchangeItems` (`r9` 2 is
  no pointer, A3); the functions with a result or update handle first
  (`GetResultItems` and `GetResultTimestamp`, confirmed as 1 and 3 anyway,
  `GetResultStatus`, `GetResultItemProperty`, `SerializeResult`,
  `CheckResultSteamID`, `DestroyResult`, `SubmitUpdateProperties`,
  `SetProperty`, `RemoveProperty`) by A11 below (`rdx` is a stack
  address, no handle an earlier call gave; the only earlier inventory
  call, 11, returned 1); `GetItemDefinitionProperty` and
  `GetEligiblePromoItemDefinitionIDs` (`r9` 2 is no buffer or size
  pointer, A3); `RequestEligiblePromoItemDefinitionsIDs` and
  `StartPurchase` (a call handle 1, A12); `GetItemDefinitionIDs` (21) and
  `RequestPrices` (26); `GetItemPrice( def, pPrice )` by judgement (A14:
  the definition would be the low half of a stack address that differs in
  all 11 logs). If A12 or A14 fails, these three join N13 (see the
  assumptions below).

**Position 11** (`rdx` a stack address, `r8` small and different between
runs, `r9` the module address 6 also has in `r9`, result 1):

- **List H11:** `AddPromoItem`, `TriggerItemDrop`, `GrantPromoItems`,
  `ConsumeItem`, `TransferItemQuantity` (`GetAllItems` as for 13).
  Ruled out: `AddPromoItems`, `GetItemsByID`, `DeserializeResult`,
  `GenerateItems`, `ExchangeItems` (a pointer at `r8` or `r9` they read,
  A3; `r8` is small).
- **List N11:** `LoadItemDefinitions`, `GetNumItemsWithPrices`,
  `StartUpdateProperties`, `SendItemDropHeartbeat`. `GetItemsWithPrices`
  and `GetItemPrice` need a pointer at `r8` (A3); the rest as for 13.

**Position 6:** unchanged since loop iteration 29: `GetAllItems`,
`GrantPromoItems`, `TriggerItemDrop`, `AddPromoItem`, and by shape
`ConsumeItem` and `TransferItemQuantity`; only `GetAllItems` is tied to
`SteamInventoryFullUpdate_t` (A6).

**Inside the lists, no separating experiment.** Telling a promo grant, a
drop, a lookup by ID, a consume and a transfer apart would need the
contents of the array at `r8` (item instance IDs are the account's item
data; definitions or IDs could be told apart only by assumptions about
their numbers that no page gives) or the server's decision on a grant.
Neither is planned: item data stay local, and the loop never causes a
grant or a drop (red lines 3 and 5). The one exception is
`DeserializeResult` for 13, by D below.

### Experiment 50 (planned 2026-12-01, before the runs)

**Reads:** none new. The `after rdx … before` notes of 6, 11 and 13 and
`after r9 … before` of 1 are those of experiment 47 (ADR 0069, on `main`
since #83); 4700 and 4701 payloads are listed since experiment 34. No
ADR, no change to `crates/`.

**Assumptions:** A3 (extended to pointers a function reads through), A4,
A6 and A7 as in experiments 34 and 47; A9 as in experiment 47. A10: a
value a call wrote at `rdx` (visible) that gets exactly one 4700 after
the call and that no other call wrote is a result handle that call
created. A11: a result or update handle argument holds a value an
earlier call or callback of the interface gave the game. A12
(judgement): a handle of a started call is never 1, nor is
`k_uAPICallInvalid` 1, so a `SteamAPICall_t` result 1 is neither (every
call handle recorded so far, 26's included, is wide; the page gives no
number for `k_uAPICallInvalid`). A13: two results alive at the same time
have different handles (the game's first 5 comes after 6, 11 and 13
have all returned, so their three results are alive together). A14
(judgement): `GetItemPrice( def, pPrice )` is not 13, because its
definition would be the low half of a stack address that differs in all
11 logs. If A12 or A14 fails, `RequestEligiblePromoItemDefinitionsIDs`,
`StartPurchase` and `GetItemPrice` join the no-handle lists N11 and N13
(for 11, `GetItemPrice` stays out by A3: no pointer at `r8`); none of
them writes a handle at `rdx`, so a "handle at `rdx`" result is
unaffected, while a "no handle at `rdx`" result is then narrowed to the
longer list. AS2: a buffer of 2 bytes
holds no serialized result set with items (the page: a serialized result
has "a built-in timestamp" and a signature; AS of experiment 47, from one
byte to two).

**Terms:** order is line order in the log. The window is everything
before the first call of 17 or 18. A call of 6, 11 or 13 "left h" if both
readings of its `rdx` note are readable and the after reading starts with
h; it "wrote h" if, in addition, the before reading starts with
something else. "The 4700s for h after a call": 4700s carrying h after
the call and before the next call of 6, 11 or 13 that wrote h. "Read by 1
or 3": a later call of 1 or 3 with h in `rdx`'s low 32 bits.

**Predictions** (`tools/shim/experiments/050_inventory_followup.py`):

- H0: in at least one accepted log a call of 6 wrote its handle
  (visible).
- H1 (every log): 6 is called; every call returns 1 and left a small h.
- H2 (every log): at least one 4701; each has size 4, bytes 0..4 a value
  a call of 6 left before it, and the next callback header is a 4700 for
  it.
- H3 (every log): every 4700 has size 8 and payload bytes; every value a
  call of 6 left gets exactly one 4700 after the call and is read by 1 or
  3 after the call. Changed from experiment 47 ("after that 4700"),
  because Cave Crawlers reads 6's handle as soon as the 4701 hands it
  over; this change was made from `observe-66580`, so that log is not the
  test.

For 11 and 13, per Bongo Cat log and call, with L the value the call
left:

- K: the call returns 1, L is small, exactly one 4700 for L after the
  call, L is read by 1 or 3, and L differs from every value another call
  of 6, 11 or 13 in the log wrote and, if the call did not write L
  itself, from every value such a call left (A13);
- V: the call wrote L (visible);
- R: the call returns 1, both readings are readable, and L is no new
  handle of the call: no 4700 for L anywhere after it in the window
  (A4), or it did not write L while another call of 6, 11 or 13 in the
  log wrote L (A13).

Outcome per position over the three Bongo Cat logs: **"handle at
`rdx`"** if every call in every log is K and some call is V and K;
**"no handle at `rdx`"** if some call is R and no call is V and K; **"not
decided"** otherwise (also an unreadable reading, or both at once).

- D (13 only): in a log where a call of 13 is V and K, a call of 1 with
  `r8` 0 and L in `rdx`'s low 32 bits, after the 4700 for L, left a count
  of at least 1 at `r9` (1 is `GetResultItems`, experiment 47).

Recorded only: X (Cave Crawlers: each 4700 not for a value 6 left, "from
20" if a call of 20 before it wrote that value at `r8`, else "from no
logged call"; how many calls of 20 had `r8` 0) and Y (Bongo Cat: 4700s
not for a value 6, 11 or 13 left).

**What decides what (fixed now):**

- H0, and H1 to H3 in all four logs: **6 `GetAllItems`** (experiment 50,
  under A6 and A7), **4701 `SteamInventoryFullUpdate_t`** and **4700
  `SteamInventoryResultReady_t`** (under A7). Any of them mismatching
  leaves all three as they are. X and Y decide nothing about them: Cave
  Crawlers already shows a 4700 for a result no logged call left, which
  the page does not exclude.
- 11 "handle at `rdx`": narrowed to list H11 (experiment 50, under A4,
  A10 and A13); "no handle at `rdx`": narrowed to list N11; "not decided":
  the row stays as it is.
- 13 the same with H13 and N13; with "handle at `rdx`" and D,
  `DeserializeResult` leaves H13 (under AS2). With "not decided" the row
  stays as it is, with this iteration's two lists noted.
- `GetAllItems` leaves H11 and H13 if 6 is confirmed.
- The script prints "experiment 50: match" when 6 matches and both 11 and
  13 are decided (either way); otherwise MISMATCH, while each part keeps
  its own outcome. A failed log check (a log given twice, another game, a
  log started before the plan time, not exactly one Cave Crawlers and
  three Bongo Cat logs, not the first such logs `starts.log` lists
  after the plan time, the first four starts of these two games after
  the plan time not in the order Cave Crawlers, then Bongo Cat three
  times, or one of these starts without a `log` line, reported as "run
  without log", never skipped) makes every part MISMATCH or "not
  decided".

**Checked before the plan time** (script functions called directly, plan
time and `starts.log` checks bypassed): `observe-66580` and
`observe-59980`: H0 to H3 match in both; in `observe-59980` 11 is K and
V, 13 is K but not V and not R, so over that log alone 11 would be
"handle at `rdx`" and 13 "not decided"; X counts one 4700 "from no logged
call", Y none. Cave Crawlers `observe-48464` and Bongo Cat
`observe-51464` (no `before` readings yet): H1 to H3 mismatch, 11 and 13
neither K nor R, as expected. The predictions were written from these
logs, so they are not the test. `--self-check` runs made-up logs through
every outcome (13 visible, unchanged with a 4700, unchanged without one,
unchanged at a value 11 wrote, 6 and 13 both unchanged, contradictions)
and through the log checks, including the run order (Bongo Cat first,
another Cave Crawlers start in between) and a run without log, each
asserting the exact printed line.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 06:00:05 (commit
`c8a6068` on `loop/plan-33-inventory-followup`). A log started earlier is
rejected.

**Runs** (proxy built from `main` at or after `e8a76a0`: `cargo build -p
reborn-shim-observe`), started after the plan time, no input, default
wait (40 s after Steam loaded), in this order and with no other run of
these two games in between:

- `tools/shim/run.sh 2143030` (Cave Crawlers), once;
- `tools/shim/run.sh 3419430` (Bongo Cat), three times (ADR 0045 and
  0052: one minute between starts).

Three Bongo Cat runs because the outcome for 13 depends on handle values
the loop does not choose; "not decided" after three runs is a possible
result and is recorded as such. No inventory call is asked for: 6, 11
and 13 are the games' own calls at start, recorded in every earlier run;
the experiment only reads what those calls write (red lines 3 to 5). The
script prints no handle, count or payload byte; `docs/shim/` gets counts
and yes or no only.

**Result of experiment 50: mismatch (6), not decided (11, 13)** (agent
runs by the main session on 2026-12-01 after the plan time 06:00:05,
proxy built from the plan branch at `986fc4c`; logs recorded by `run.sh`
with the default wait, in the plan's order: `observe-72856` Cave Crawlers
(06:01), `observe-39224` Bongo Cat (06:04), `observe-54944` Bongo Cat
(06:07), `observe-61608` Bongo Cat (06:10); no `rebornd`; all four games
loaded the proxy and closed normally after the close request; no input),
checked by the script:

```text
observe-72856.log (Cave Crawlers): window is the whole log
observe-72856.log (Cave Crawlers) H1: 1 calls of 6, all true and left a small value: yes -> match
observe-72856.log (Cave Crawlers) 6 wrote its value visibly (for H0): yes
observe-72856.log (Cave Crawlers) H2: 1 of 1 callbacks 4701 with size 4, a value 6 left and a 4700 for it next -> match
observe-72856.log (Cave Crawlers) H3: 2 of 2 callbacks 4700 with size 8; 1 of 1 calls of 6 whose value got exactly one 4700 and was read by 1 or 3 after the call -> match
    X (recorded): 1 callbacks 4700 not for a value 6 left: 0 from 20, 1 from no logged call
    20 (recorded): 1 calls, 0 with r8 0
observe-39224.log (Bongo Cat): window ends at the first call of 17 or 18
observe-39224.log (Bongo Cat) H1: 1 calls of 6, all true and left a small value: yes -> match
observe-39224.log (Bongo Cat) 6 wrote its value visibly (for H0): yes
observe-39224.log (Bongo Cat) H2: 1 of 1 callbacks 4701 with size 4, a value 6 left and a 4700 for it next -> match
observe-39224.log (Bongo Cat) H3: 3 of 3 callbacks 4700 with size 8; 1 of 1 calls of 6 whose value got exactly one 4700 and was read by 1 or 3 after the call -> match
observe-39224.log (Bongo Cat) 11: 1 calls; K: 1, V: 1, R: 0
observe-39224.log (Bongo Cat) 13: 1 calls; K: 1, V: 0, R: 0, D: no
    Y (recorded): 0 of 3 callbacks 4700 not for a value 6, 11 or 13 left
observe-54944.log (Bongo Cat): window ends at the first call of 17 or 18
observe-54944.log (Bongo Cat) H1: 1 calls of 6, all true and left a small value: yes -> match
observe-54944.log (Bongo Cat) 6 wrote its value visibly (for H0): yes
observe-54944.log (Bongo Cat) H2: 1 of 1 callbacks 4701 with size 4, a value 6 left and a 4700 for it next -> match
observe-54944.log (Bongo Cat) H3: 3 of 3 callbacks 4700 with size 8; 1 of 1 calls of 6 whose value got exactly one 4700 and was read by 1 or 3 after the call -> match
observe-54944.log (Bongo Cat) 11: 1 calls; K: 1, V: 0, R: 0
observe-54944.log (Bongo Cat) 13: 1 calls; K: 1, V: 1, R: 0, D: yes
    Y (recorded): 0 of 3 callbacks 4700 not for a value 6, 11 or 13 left
observe-61608.log (Bongo Cat): window is the whole log
observe-61608.log (Bongo Cat) H1: 0 calls of 6, all true and left a small value: no -> MISMATCH
observe-61608.log (Bongo Cat) 6 wrote its value visibly (for H0): no
observe-61608.log (Bongo Cat) H2: 0 of 1 callbacks 4701 with size 4, a value 6 left and a 4700 for it next -> MISMATCH
observe-61608.log (Bongo Cat) H3: 4 of 4 callbacks 4700 with size 8; 0 of 0 calls of 6 whose value got exactly one 4700 and was read by 1 or 3 after the call -> MISMATCH
observe-61608.log (Bongo Cat) 11: 0 calls; K: 0, V: 0, R: 0
observe-61608.log (Bongo Cat) 13: 0 calls; K: 0, V: 0, R: 0, D: no
    Y (recorded): 4 of 4 callbacks 4700 not for a value 6, 11 or 13 left
H0: a call of 6 wrote its value visibly in some log: yes -> match
position 6 and callbacks 4700, 4701: MISMATCH
position 11: not decided
position 13: not decided
experiment 50: MISMATCH
```

The log checks passed (no log given twice, the right games, the first
four starts after the plan time in the planned order, each with a log),
so each part is decided by its own checks, as the plan fixed.

**Reading** (as fixed before the runs, per part):

- **6, 4700 and 4701:** H0 matched, and H1 to H3 matched in three of the
  four logs but mismatched in `observe-61608`. The plan requires H1 to H3
  in all four logs, so `STEAMINVENTORY_INTERFACE_V003` 6 stays a
  candidate (`GetAllItems`, `GrantPromoItems`, `TriggerItemDrop` or
  `AddPromoItem`), and the callbacks 4700 and 4701 stay unconfirmed.
- **11:** "not decided"; the row stays as it is. List H11 is not applied.
- **13:** "not decided"; the row stays as it is, with this iteration's
  two lists (H13 and N13) noted. `DeserializeResult` stays in H13.
- `GetAllItems` stays in H11 and H13, because 6 is not confirmed.

**What failed** (from the script lines and the script's definitions only;
no value read is quoted):

- `observe-61608` (Bongo Cat), H1: the log has no call of 6 at all, and
  H1 requires 6 to be called. The same log has no call of 11 or 13
  either; the window was the whole log (no call of 17 or 18).
- `observe-61608`, H2: the log has one 4701 with size 4, but with no call
  of 6 no value 6 left can come before it.
- `observe-61608`, H3: all four 4700s have size 8, but with no call of 6
  there is no value of 6 to count, and the script counts that as a
  mismatch. Y counts all four 4700s as not for a value 6, 11 or 13 left.
- 11 and 13: the script's outcome needs every call in every log to be K
  for "handle at `rdx`", and a log without a call of the position is not
  K; no call was R in any log, so "no handle at `rdx`" did not hold
  either. In the two other Bongo Cat logs every call of 11 and 13 was K;
  11 was V in `observe-39224`, 13 was V in `observe-54944` (with D yes).

**Notes for a later plan** (not conclusions):

- Bongo Cat does not always call the inventory functions at start: in
  `observe-61608` neither 6, 11 nor 13 was called in the whole log, yet a
  4701 and four 4700s arrived. A later plan has to say before the runs
  what a log without these calls means (for example, ask for a set number
  of logs that do call them and count the others separately).
- The 4700s and the 4701 are therefore not tied to calls of 6, 11 or 13
  in every run; in Cave Crawlers X again counts one 4700 "from no logged
  call". Confirming 4700 and 4701 through 6 needs a check that allows
  results from other sources.
- Without `observe-61608`, the two other Bongo Cat logs would have given
  "handle at `rdx`" for both 11 and 13 by the plan's definitions (every
  call K, one call V and K each); this is an observation about the
  lines, not a result, because the plan fixed all three logs.

## `SteamInput001` position 2: no separating experiment (loop iteration 34)

Gap row `SteamInput001` 2 (4 games in `coverage.md`: Cave Crawlers,
Outcore: Desktop Adventure, Dark Deception, UNBEATABLE [white label];
Gravitas has it too, but only in its runs after its reference run),
"narrowed: a `RunFrame`-like per-frame call" by experiment 16. Page
re-read 2026-12-01: <https://partner.steamgames.com/doc/api/ISteamInput>
(one read; 48 functions, listed alphabetically; the entry for
`SteamInput006` position 3 above records that its constants name
`SteamInput007`). Experiment number 51 was reserved for this row and is
**not used**: no experiment that only observes the game's own calls turns
the row into a confirmed meaning (below). No game was run for this
iteration.

### Why experiment 16 only narrowed it

Experiment 16 confirmed `SteamInput006` position 3 and
`SteamController007`/`008` position 2 as `RunFrame` and left
`SteamInput001` position 2 narrowed. Both reasons still hold:

- **The argument does not fit.** The page's `RunFrame` takes one
  true/false value (`bReservedValue`, default true). In the x64
  convention that value is in the lowest byte of `rdx`, and a true/false
  value is 0 or 1 (a convention of the compiled code, not from the page).
  `SteamInput006` position 3 has lowest byte 0 or 1 in every logged call
  (6586 calls in 108 logs); `SteamInput001` position 2 never has.
- **No page describes version 001.** ADR 0042 lets a page for a newer
  version give the meaning for an older one, but only where the recording
  fits the page's function. Here it fits the role ("performed
  automatically by SteamAPI_RunCallbacks", called from the callback pump
  every frame), not the signature.

### What is recorded

Every log of the recorder's data folder with the position
(`tools/shim/observelog.py`): 54 logs, 3017 logged calls (the proxy logs
call numbers up to 50 and every 10000th). 45 logs are attributed by
`starts.log` or `games.json`: Cave Crawlers (2143030) 12, Dark Deception
(332950) 15, Gravitas (1067310) 9, Outcore: Desktop Adventure (1275670)
6, UNBEATABLE [white label] (1290490) 3; 9 older logs have no `starts.log`
line and are not attributed.

- **Cadence:** about once per frame (median gap between consecutively
  numbered calls 1 to 21 ms, per game), on one thread at a time (Dark
  Deception makes its first 50 calls on a second thread and the later
  ones on its first thread), up to call 190000 in a long Dark Deception
  run.
- **Order:** in every log, every call except the first comes directly
  after `SteamUtils009` position 14 (`GetCurrentBatteryPower`, confirmed)
  on the same thread and is followed directly by `SteamController007`
  position 2 (`RunFrame`, confirmed), then usually by
  `Steam_BGetCallback`. The first call comes right after the object was
  handed out (`SteamClient018`/`019` position 38, `SteamClient020`
  position 12). `SteamInput006` position 3 has the same place in its
  games (directly after `SteamUtils010` position 14 in 6172 of its 6586
  logged calls).
- **Nothing before it:** no other position of `SteamInput001` is called
  in any of the 54 logs: no `Init` (on the page it "must be called when
  starting use of" the interface) and no handle source
  (`GetConnectedControllers`, `GetControllerForGamepadIndex`). The
  `SteamInput006` games that call `Init` (Baldi's Basics, Chronigma,
  HoloCure) call position 0 before position 3.
- **`rdx`:** one value per run, the same in every call of the run, while
  `r8` and `r9` change from call to call. It is always an 8-byte aligned
  0x7ffd… address; its lowest byte took 17 different values (0x08 to
  0xf0), never 0 or 1. The proxy notes no text behind it. The same value
  never appears in another call's argument registers. In all 54 logs,
  values from the same 1 MiB region appear in registers that the
  confirmed functions there do not take: `rdx` of `SteamUtils009`
  position 9 (`GetAppID`, no arguments) in 54, `r8` of `SteamClient018`,
  `019` or `020` position 2 (`ConnectToGlobalUser`) in 54, `r8` of
  `SteamUser020` position 2 (`GetSteamID`) in 46, `r9` of `SteamClient018`
  or `019` position 7 (`SetLocalIPBinding`) and position 9
  (`GetISteamUtils`) in 26. In Cave Crawlers `observe-52912`, for
  example, `GetAppID` had `rdx=0x7ffdcdb9f3a8` and `SteamInput001`
  position 2 `rdx=0x7ffdcdba03a8`. That `rdx` is a leftover of the same
  kind is suggested, not shown.
- **Result:** the register holds 0x7ffcea7d4dc0 or 0x7ffcf1724dc0 (one per
  run, the same low 16 bits), always the value the following
  `SteamController007` position 2 call returns, as in experiment 16 C.
- **Object:** the proxy's shape line counts 35 entries pointing into
  `steamclient64`'s executable memory for the `SteamInput001` object, 48
  for `SteamInput006` and 34 for `SteamController007`. The page lists 48
  functions; version 001 has a smaller table, so the page's list is not
  version 001's list.

Evidence (Cave Crawlers, `observe-52912`; floating-point registers and
the `rcx` note left out):

```text
131 ms ThreadId(1) SteamUtils009#14 call 2 rcx=0x1d5190902e0 rdx=0x0 r8=0x1 r9=0x76022ef330
132 ms ThreadId(1) SteamUtils009#14 return 2 rax=0xffffffff
132 ms ThreadId(1) SteamInput001#2 call 2 rcx=0x1d519190b00 rdx=0x7ffdcdba03a8 r8=0x1d3f26e6180 r9=0x1a
132 ms ThreadId(1) SteamInput001#2 return 2 rax=0x7ffcea7d4dc0
132 ms ThreadId(1) SteamController007#2 call 2 rcx=0x1d7209a0e00 rdx=0x0 r8=0x1d3f26e6180 r9=0x1a
132 ms ThreadId(1) SteamController007#2 return 2 rax=0x7ffcea7d4dc0
```

### Every function on the page with the recorded shape

The recorded shape: called every frame from the callback pump, no other
position of the interface called first, `rdx` a constant aligned address
whose lowest byte is never 0 or 1, the result register a leftover shared
with `SteamController007` position 2.

| Function (page) | Shape on the page | Status |
| --- | --- | --- |
| `RunFrame( bool bReservedValue = true )` | no result; run by `SteamAPI_RunCallbacks` | the role fits; the argument does not (lowest byte of `rdx` never 0 or 1); fits only if version 001 took no argument, which no page says |
| `EnableDeviceCallbacks()` | no argument, no result | fits if `rdx` is a leftover; excluded only by judgement (experiment 16: D and the `Init` rule) |
| `EnableActionEventCallbacks( pCallback )` | a callback pointer, no result | fits if `rdx` is a real argument; the leftover pattern above speaks against it, but only as a judgement; excluded by judgement as in experiment 16 |
| the void functions taking an `InputHandle_t` first (`ActivateActionSet`, `ActivateActionSetLayer`, `DeactivateActionSetLayer`, `DeactivateAllActionSetLayers`, `StopAnalogActionMomentum`, `SetLEDColor`, `SetDualSenseTriggerEffect`, `Legacy_TriggerHapticPulse`, `Legacy_TriggerRepeatedHapticPulse`, `TriggerSimpleHapticEvent`, `TriggerVibration`, `TriggerVibrationExtended`) | handle in `rdx`, no result | excluded by judgement only: no handle source is ever called (experiment 16 D) |
| `BNewDataAvailable`, `BWaitForData`, `Init`, `Shutdown`, `SetInputActionManifestFilePath`, `ShowBindingPanel`, `GetDeviceBindingRevision` | `bool` | ruled out: the lowest result byte is 0xc0, not 0 or 1 (experiment 16 A) |
| `GetConnectedControllers( handlesOut )` and the other functions returning `int`, `uint16`, `uint32` or an enum | a number | ruled out as in experiment 24 for `GetIPCCallCount`: the result has non-zero upper 32 bits, which a 32-bit result would clear (an assumption about the compiled code, not from the page) |
| the functions returning a handle, a text or a struct (`GetActionSetHandle`, `GetAnalogActionHandle`, `GetDigitalActionHandle`, `GetControllerForGamepadIndex`, `GetCurrentActionSet`, the `GetGlyph…` and `GetString…` functions) | a value or a text | ruled out by judgement as in experiment 16: the result is the leftover the next `RunFrame` call leaves too, and the name functions would need a text in `rdx` (none) |
| the functions returning a struct (`GetAnalogActionData`, `GetDigitalActionData`, `GetMotionData`) | a struct | ruled out by the x64 calling convention (hidden return pointer in `rdx` returned in `rax`; here `rax` differs from `rdx`), not from the page |

### Why no experiment separates them

- **More runs:** a version-001 `RunFrame` without argument,
  `EnableDeviceCallbacks` and the void handle functions all predict the
  same observation: a call per frame, no result, nothing else visible.
  The 54 logs already show it.
- **Reads (ADR 0053):** a new proxy check "does `rdx` point into
  executable memory" would rule out `EnableActionEventCallbacks` (a
  callback pointer points to code) if the answer were no. It would leave
  `EnableDeviceCallbacks`, the handle functions and, above all, the
  argument mismatch with the page's `RunFrame`, so the row would stay
  narrowed either way. Not planned: it needs a change to
  `crates/shim-observe` for no change of status.
- **Input (ADR 0049):** `EnableDeviceCallbacks` would show itself only
  with a controller connected (a device-connected callback per
  controller). The agent cannot connect hardware, and this plan uses no
  input.
- **The shim:** answering position 2 with nothing would show nothing
  either: every remaining candidate returns nothing.
- **Equal-position reasoning:** position 2 is `RunFrame` on
  `SteamController007` (34 entries, the 34 functions of the
  `ISteamController` page) and position 3 is `RunFrame` on
  `SteamInput006` (48 entries). Concluding that position 2 of
  `SteamInput001` (35 entries) is `RunFrame` because of where it sits
  would need a source for version 001's table: a public page for that
  version, or recordings of other `SteamInput001` positions whose shapes
  pin the table (an `Init`-shaped call before it, a call that writes
  controller handles). Positions come only from recordings, the page
  order is never used, and ADR 0042 forbids naming positions from memory,
  so the analogy is not a source. No recorded game calls any other
  `SteamInput001` position.

### Status

- `SteamInput001` 2 stays a **candidate**, "narrowed: a `RunFrame`-like
  per-frame call (experiment 16; no separating experiment, loop iteration
  34)". The row is skipped by the loop until a new recording exists
  (`LOOP.md` step 1).
- Not in the shim: only confirmed meanings are answered (ADR 0012); the
  shim has no `SteamInput001` object (experiment 16, "In the shim").
- What would decide it: a recorded game that calls other `SteamInput001`
  positions (`Init`, a handle source), or a public page for version 001.

## `SteamUtils010` positions 4, 10, 17, 18, 23 and 26 (experiment 51)

Six rows of `gaps.md` that one game each calls: 4 and 17 (Fallout
Shelter, 588430), 23 (One's Own Exile, 3086720), 10, 18 and 26 (The
Thief, the Witch, the Toad, and the Mushroom., 2233770; "The Thief"
below). No game was run for this plan; the recordings were read with
`tools/shim/observelog.py`, and only shapes and counts are written here.

### The page

<https://partner.steamgames.com/doc/api/ISteamUtils>, read 2026-12-01
(one page; it names `STEAMUTILS_INTERFACE_VERSION` "SteamUtils009", so
every entry here is for the recorded text `SteamUtils010` only). 38
functions:

- **text** (`const char *`): `GetIPCountry` ("the two-letter ISO 3166-1
  alpha-2 country code"), `GetSteamUILanguage` ("the language the Steam
  client is running in");
- **call handle** (`SteamAPICall_t`): `CheckFileSignature(const char *)`;
- **nothing** (`void`): `SetGameLauncherMode(bool)`,
  `SetOverlayNotificationInset(int, int)`,
  `SetOverlayNotificationPosition(ENotificationPosition)` ("per-game and
  is reset each launch"), `SetVRHeadsetStreamingEnabled(bool)`,
  `SetWarningMessageHook(function)` ("Passing NULL" unhooks),
  `StartVRDashboard()`;
- **bool without arguments**: `BOverlayNeedsPresent` ("Only required if
  using event driven render updates"; poll it about 33 times a second and
  present when it returns true), `InitFilterText`, `IsOverlayEnabled`
  (false "while it loads"), `IsRunningUnderProton`,
  `IsSteamChinaLauncher`, `IsSteamInBigPictureMode`,
  `IsSteamRunningInVR`, `IsSteamRunningOnSteamDeck`,
  `IsVRHeadsetStreamingEnabled`;
- **bool with arguments**: `GetAPICallResult`, `GetCSERIPPort(uint32 *,
  uint16 *)`, `GetEnteredGamepadTextInput(char *, uint32)` (only inside
  `GamepadTextInputDismissed_t`), `GetImageRGBA`, `GetImageSize`,
  `IsAPICallCompleted(handle, bool *)` ("true if the API Call is valid and
  has completed"), `ShowGamepadTextInput(…)`,
  `ShowFloatingGamepadTextInput(…)`;
- **numbers**: `FilterText` (`int`), `GetAppID`,
  `GetEnteredGamepadTextLength`, `GetIPCCallCount`,
  `GetSecondsSinceAppActive`, `GetSecondsSinceComputerActive`,
  `GetServerRealTime` (Unix seconds) (`uint32`),
  `GetCurrentBatteryPower` (`uint8`);
- **enums**: `GetAPICallFailureReason` (`ESteamAPICallFailure`: -1 none,
  0 Steam gone, 1 network failure, 2 invalid handle, 3 mismatched
  callback), `GetConnectedUniverse` (`EUniverse`; the page lists no
  values), `IsRunningOnSteamHardware` (`ESteamHardwareType` 0 none, 1
  Steam Deck, 2 Steam Machine, 3 Steam Frame),
  `GetSteamHardwareDefaultConfig` (0 none, 1 low, … 7).

### What is recorded

Every `observe-*.log` in Reborn's data folder with these positions
(2026-12-01): Fallout Shelter 7 logs, One's Own Exile 10, The Thief 1.

| Position | Game | Calls per run | Arguments | Result |
| --- | --- | --- | --- | --- |
| 4 | Fallout Shelter | 3: at about 120 ms, a few ms later, and at the close (82 to 118 s) | `rdx` 0x18, `r8` the same heap address, `r9` 2 in every call | upper 32 bits not zero in all 21 calls; a different value each call |
| 17 | Fallout Shelter | 1, at 6987 to 7037 ms, right after `SteamUser023` position 1 with the same `rdx` | `rdx` 0x18, `r9` 0x18 | exactly 1 in all 7 runs |
| 23 | One's Own Exile | 1, at 64 to 76 ms, right after the getter that hands out the object | `rdx` 1, `r8` 0x7ffffffffffffffc, `r9` 0xd (the same `rdx` and `r8` as HoloCure's position 34) | upper 32 bits not zero in all 10 runs |
| 10 | The Thief | 1, at 72 ms, right after the getter | `rdx` 1, `r8` a stack address, `r9` a module address | below 4 GiB, a heap-like value (the game's own heap and objects lie below 4 GiB) |
| 26 | The Thief | 1, at 72 ms, between 10 and 34 | `rdx` and `r9` module addresses, the same registers as the call of 34 right after it | 0 |
| 18 | The Thief | 50, from 1087 to 2912 ms, about 30 ms apart (median 31 ms), alternating with 14 | `rdx` the same module address in all 50 calls (also in 26, 34 and the next `STEAMUSERSTATS_INTERFACE_VERSION012` call: a leftover of the game) | 1 at the first call, then `0x100` for 29 calls, then `0x1` and `0x100` mixed: 9 times 1, 41 times `0x100`; 7 falls and 7 rises of the low byte |

Two observations support, but do not prove, that 4 and 23 return texts:
in One's Own Exile the result of 23 lies within 192 bytes of the
two texts `STEAMUSERSTATS_INTERFACE_VERSION012` position 15
(`GetAchievementName`) returned just before, in the same 64-byte-aligned
pattern (low byte `0x42`, `0xc2`, then `0x82`); and the first result of 4
ends in `0x302` in all 7 Fallout Shelter runs, the result of 23 in
`0x182` in 9 of 10 runs. The result of 10 in The Thief does not follow
that pattern (it ends in `0xc0`).

```text
126 ms ThreadId(1) SteamUtils010#4 call 1 rcx=0x179799d02e0 rdx=0x18 r8=0x17978e845c0 r9=0x2
126 ms ThreadId(1) SteamUtils010#4 return 1 rax=0x17979aa0302
7015 ms ThreadId(1) SteamUtils010#17 call 1 rcx=0x179799d02e0 rdx=0x18 r8=0x1772f6f5ac0 r9=0x18
7015 ms ThreadId(1) SteamUtils010#17 return 1 rax=0x1
71 ms ThreadId(1) SteamUtils010#23 call 1 rcx=0x1aafc2002e0 rdx=0x1 r8=0x7ffffffffffffffc r9=0xd
71 ms ThreadId(1) SteamUtils010#23 return 1 rax=0x1aafc3e0182
72 ms ThreadId(1) SteamUtils010#10 call 1 rcx=0x96602e0 rdx=0x1 r8=0x15b6a0 r9=0x7ffcf860376c
72 ms ThreadId(1) SteamUtils010#10 return 1 rax=0x3c810c0
72 ms ThreadId(1) SteamUtils010#26 call 1 rcx=0x96602e0 rdx=0x7ffcf8ce26e0 r8=0x15b970 r9=0x7ffcf860376c
72 ms ThreadId(1) SteamUtils010#26 return 1 rax=0x0
1087 ms ThreadId(1) SteamUtils010#18 call 1 rcx=0x96602e0 rdx=0x7ffcf8ce26e0 r8=0x15a260 r9=0x7ffcf860376c
1088 ms ThreadId(1) SteamUtils010#18 return 1 rax=0x1
1259 ms ThreadId(1) SteamUtils010#18 call 2 rcx=0x96602e0 rdx=0x7ffcf8ce26e0 r8=0x15a260 r9=0x7ffcf860376c
1259 ms ThreadId(1) SteamUtils010#18 return 2 rax=0x100
```

### Assumptions

- **A1** (experiments 34 and 41): a `bool`, 8-, 16- or 32-bit result
  leaves the upper 32 bits of `rax` zero.
- **A2:** `IsOverlayEnabled` does not turn false again while the overlay
  keeps running (the page: false only while it loads).
- **A3:** no client setting (overlay, Big Picture, VR, language) changes
  during a run, so the page's state queries other than
  `BOverlayNeedsPresent` give one value per run.
- **A4** (as for positions 11 and 13): each function holds one position, so
  the confirmed positions 5 (`GetImageSize`), 6 (`GetImageRGBA`), 9
  (`GetAppID`), 13 (`GetAPICallResult`) and 14 (`GetCurrentBatteryPower`)
  are not one of these six.
- **A5** (facts of this computer, used only for 17): a Windows desktop,
  no Steam Deck, no VR headset, the global client (not the Steam China
  launcher), Big Picture not open; so `IsRunningUnderProton`,
  `IsSteamRunningOnSteamDeck`, `IsRunningOnSteamHardware` (1 would be
  Steam Deck), `IsSteamRunningInVR`, `IsVRHeadsetStreamingEnabled`,
  `IsSteamChinaLauncher` and `IsSteamInBigPictureMode` do not give 1.

### Every function of the page, per position

**4 and 23** (64-bit results). Under A1 the 29 functions returning a
`bool`, number or enum are ruled out. Left: the two texts,
`CheckFileSignature` and the six `void` calls (whose `rax` is a
leftover). `CheckFileSignature` would read a file name at 0x18 or 1 (the
lowest 64 KiB are never mapped on Windows); `SetWarningMessageHook` would
get 0x18 or 1, neither a function nor NULL. Left: `GetIPCountry`,
`GetSteamUILanguage`, and `SetGameLauncherMode`,
`SetOverlayNotificationInset`, `SetOverlayNotificationPosition`,
`SetVRHeadsetStreamingEnabled`, `StartVRDashboard` with a leftover
result. The text read separates them: a two-letter text is
`GetIPCountry`, one lower-case word is `GetSteamUILanguage` (the form
`GetCurrentGameLanguage` returned in experiment 41; the page recommends
that function instead "in most cases"). A `void` call's leftover that is
a text of that kind, the same in every call of a run (three calls in
Fallout Shelter, one at the close) and in two runs, is the residual
judgement for the review.

**10** (a result below 4 GiB in a game whose addresses are below 4 GiB,
so A1 cannot tell a pointer from a number). As a number the result is
about 63 million: not a `bool` (low byte `0xc0`), not a battery value,
not in the page's enum ranges, not today's server time
(`GetServerRealTime` would be about 1.79 billion), not the app ID. Left:
the two texts, the five `void` calls above (`rdx` 1 fits
`SetOverlayNotificationPosition`, `SetGameLauncherMode(true)`,
`SetVRHeadsetStreamingEnabled(true)` and an inset of 1), and, judged not
credible, `GetConnectedUniverse` (no values on the page) and the counters
(63 million IPC calls or seconds, or a gamepad text length without a
gamepad text). The read decides text or no text; the plan predicts no
text (the address pattern above, and A4 if 4 and 23 take both texts).
No text leaves the five `void` calls; nothing in this experiment
separates them.

**18.** `rdx` is a leftover (above), so the call is taken as having no
arguments. Results 1 and `0x100` are no addresses (the two texts and
`CheckFileSignature` are out) and fit a `bool` whose upper bytes are
leftovers. The seven constant `bool` queries are ruled out by the change
within a run (A3), `IsOverlayEnabled` by the fall from true to false
(A2), the enums by 256, `GetAppID`, `GetServerRealTime` and
`GetCurrentBatteryPower` by value and A4, and the counters because 50
values would not have only 0 or 1 in their low byte. The `bool` calls
with arguments: `GetImageSize`, `GetImageRGBA`, `GetAPICallResult` by
A4; `IsAPICallCompleted` because `rdx` is a module address, not a call
handle the game got; `GetCSERIPPort` (connection state, A3);
`GetEnteredGamepadTextInput`, `ShowGamepadTextInput` and
`ShowFloatingGamepadTextInput` because no gamepad text input or keyboard
happens in these runs (residual judgement). A `void` call polled 33
times a second whose leftover follows a `bool` pattern is not credible
(residual). Left: `BOverlayNeedsPresent`, whose page asks for polling at
about 33 Hz (the interval matches; not used as proof).

**26** (result 0, the same registers as 34): every function that can
give 0, false or nothing without using its arguments: the nine `bool`
queries (`IsOverlayEnabled` is false at 72 ms while the overlay loads),
the counters, `GetEnteredGamepadTextLength`, the two hardware enums
(0 none), `GetConnectedUniverse` (no values on the page),
`IsAPICallCompleted` with a non-handle, the `void` calls, and
`SetWarningMessageHook` if the module address in `rdx` is a function of
the game. This is the situation of 34 ("no separating experiment"): only
`SetWarningMessageHook` can be checked, with the existing `Executable`
read (ADR 0058; no byte is read). Ruled out if `rdx` is not executable.

**17** (exactly 1): the texts and `CheckFileSignature` (1 is no
address), the seven queries of A5, `GetAppID`, `GetServerRealTime`,
`GetCurrentBatteryPower` and the image and call-result functions (value,
A4) are out. `GetCSERIPPort` and `GetEnteredGamepadTextInput` would write
at 0x18, `FilterText` and `ShowGamepadTextInput` would read a text at
0x18, `SetWarningMessageHook` would get 0x18; out. `IsAPICallCompleted`
and `GetAPICallFailureReason` with the leftover 0x18 as a handle would
say false and 2 (invalid handle), not 1 (residual: 0x18 is not a call
handle the game got). The counters giving exactly 1 at about 7 s in all
7 runs is not credible (residual). Left: `BOverlayNeedsPresent`,
`InitFilterText`, `IsOverlayEnabled`, `GetConnectedUniverse`,
`GetSteamHardwareDefaultConfig` (the page does not say what a desktop
gets), and the `void` calls with a leftover 1. All of them predict 1
again; separating them needs a client setting change (overlay off for
the game), which A3 and this plan exclude. **No separating
experiment**; the runs only check that the value stays 1, and
`BOverlayNeedsPresent` drops out if 18 is confirmed (A4).

### New READS entries (ADR 0053)

In `crates/shim-observe/src/proxy.rs` (test `experiment_51_reads`):

- `("SteamUtils010", 4, Read::ResultText)`,
  `("SteamUtils010", 10, Read::ResultText)`,
  `("SteamUtils010", 23, Read::ResultText)`: the only candidates that
  return a text are `GetIPCountry` and `GetSteamUILanguage`; the others
  return nothing or a call handle. None hands back a ticket, a token, a
  password or an account identifier. The country is personal data but
  not an account identifier; the raw log stays local (ADR 0043), and the
  script and this file give only its kind (two letters: yes or no).
  Residual for the review: for a `void` call `rax` is a leftover, which
  `ascii_at` could find pointing at some other printable text; the local
  log would hold it, the script prints only "other text".
- `("SteamUtils010", 26, Read::Executable("rdx"))`: whether the address
  is executable and whether it lies in `steamclient64`; no byte is read
  (ADR 0058).

`reborn-shim-protocol` is not changed; no shim answer, no shadow entry.

### Experiment 51 (planned 2026-12-01, before the runs)

Two agent runs (ADR 0044) of each game with `tools/shim/run.sh` and the
proxy built from this plan's branch, at least one minute apart (ADR 0045),
in the order Fallout Shelter, One's Own Exile, The Thief, Fallout
Shelter, One's Own Exile, The Thief; each to its first screen with
`run.sh`'s default wait and closed by its normal close request; no input
(ADR 0049 is not used), no client setting changed, the official client
signed in to the test account. A game the pre-run check skips or a stop
ends (below) is left out of the order. Then
`python tools/shim/experiments/051_utils_batch.py <logs>` with the logs
`run.sh` named (`log observe-<pid>.log`), full paths: two per game that
ran, none of a game skipped or stopped.

**Pre-run check (experiment 48's step 1, for all three games):** before
any run, read `StateFlags` from
`C:\Program Files (x86)\Steam\steamapps\appmanifest_<app id>.acf` for
588430 (Fallout Shelter), 3086720 (One's Own Exile) and 2233770 (The
Thief, the Witch, the Toad, and the Mushroom.) (`grep '"StateFlags"'`;
only that line is looked at). Only a game at `4` is run. For any other
value, or no manifest, that game is skipped this round: the agent starts
no update, download, installation or verification, in neither client; it
adds to `digest.md` under "Waiting for the maintainer" a plain request to
let the official client update (or install) the game; and the positions
of that game read "not run" this round. For 2233770 the request from
experiment 48 is already there: the agent adds "and experiment 51
(`SteamUtils010` 10, 18, 26)" to that entry instead of a second request.
At plan time (2026-12-01) the manifests read `4`, `4` and `6` (2233770,
update pending), so unless the official client has updated it by then,
The Thief is not run and 10, 18 and 26 read "not run".

**After each `run.sh`, before the next start:** take a screenshot with
`powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1
-Out <scratch>/051-<id>.png`, look at it for dialogs of the official
client, of the game or of Windows, and **delete it** once looked at (it
may show the account, ADR 0044).

**Stop rule** (experiment 48's update and dialog parts, unchanged; the
rest of experiment 48's stop rule applies as written, without its
`rebornd` parts):

- An update, a download or any dialog at the launch of a game (of the
  official client, of the game or of Windows): a stop for that game. The
  run does not count, nothing is accepted or clicked, and the agent starts
  no update; that game is not started again this round, and the other
  games are decided independently unless another stop applies.
- Any dialog of the official client (a cloud conflict, an agreement, a
  purchase): stop, nothing is accepted, the dialog is left as it is.
- **Logs of a stopped or skipped game:** none is passed to the script,
  not even the log of an earlier run of that game that completed. The
  script then prints for that game "no log given, not run this round",
  "not run" for each of its positions and "experiment 51 (not run:
  <games>)" as the overall line, not a one-log mismatch. A later round may
  run such a game with this plan once the cause is gone; only that game's
  positions count there.

**Predictions** (per log; the script's labels):

- **F4a** (Fallout Shelter): position 4 is called at least twice; every
  call has a result with non-zero upper 32 bits (A1) and exactly one read
  note. **F4b:** every note is a text of kind "two letters" (exactly two
  ASCII letters) or "word" (three or more letters `a`-`z`), all of one
  kind, all texts the same.
- **F17** (Fallout Shelter): position 17 is called at least once; every
  result is exactly 1.
- **O23a, O23b** (One's Own Exile): as F4a (at least one call) and F4b
  for position 23.
- **T10a** (The Thief): position 10 is called at least once; every call
  has a result and exactly one read note. **T10b:** every note is
  `result: no text`.
- **T18a:** position 18 is called at least 10 times; every result has
  the upper 32 bits zero and a low byte of 0 or 1. **T18b:** in call
  order the low byte falls (1 then 0) at least once and rises (0 then 1)
  at least once.
- **T26a:** position 26 is called at least once; every result is 0;
  every call has exactly one `Executable` note.
- **S18, S26** (survey, no verdict): true and false counts, the first
  value and the median interval of 18; the `Executable` notes of 26.
- **R4, R23** (both logs of the game): the texts of the position are the
  same in both logs (compared by the script, never printed).
- **X:** of 4 and 23, one is "two letters" and the other "word".

**Reading, fixed beforehand:**

- 4 and 23: F4a, F4b, O23a, O23b in both logs, R4, R23 and X match: the
  "two letters" position is `GetIPCountry`, the "word" position
  `GetSteamUILanguage`, confirmed (experiment 51, under A1; residual as
  above). Otherwise both stay not known, with what the notes showed.
- 10: T10a and T10b in both logs: narrowed to
  `SetOverlayNotificationPosition`, `SetGameLauncherMode`,
  `SetVRHeadsetStreamingEnabled`, `SetOverlayNotificationInset` or
  `StartVRDashboard` (experiment 51). A text instead: not decided (it
  contradicts X if 4 and 23 take both kinds).
- 18: T18a and T18b in both logs: `BOverlayNeedsPresent`, confirmed
  (experiment 51, under A1 to A4; residual as above).
- 17: F17 in both logs: narrowed to `InitFilterText`, `IsOverlayEnabled`,
  `GetConnectedUniverse`, `GetSteamHardwareDefaultConfig` or a `void`
  call with a leftover 1, plus `BOverlayNeedsPresent` unless 18 is
  confirmed in the same evaluation; recorded with "no separating
  experiment".
- 26: T26a in both logs: narrowed to the functions above that give 0,
  false or nothing; `SetWarningMessageHook` ruled out if every note says
  `not executable`, left in otherwise; "no separating experiment" for the
  rest, as for 34.
- "experiment 51: match" needs every prediction in all six logs. A game
  without a log (skipped by the pre-run check or stopped) is "not run":
  the script prints `<game>: no log given, not run this round`,
  `SteamUtils010 position <n>: not run` for each of its positions
  (Fallout Shelter 4 and 17, One's Own Exile 23, The Thief 10, 18 and
  26), `R4: not run (Fallout Shelter)` or `R23: not run (One's Own
  Exile)`, `X: not run (<games>)` if Fallout Shelter or One's Own Exile
  did not run (then the other text position reads "not decided"), and
  `experiment 51 (not run: <games>): match` or `MISMATCH` from the games
  that ran. A game with one log is a mismatch (a log given by mistake).

The script rejects a log given twice, a log `starts.log` does not tie to
one of the three games, a third log of a game, and a log whose start is
earlier than `PLAN_COMMITTED` (left `None` until the final plan commit,
so every log is rejected until then). It prints only counts, kinds,
yes/no and match or mismatch, never a text, an address or a register
value. `--self-check` runs `main` on made-up logs and a made-up
`starts.log` in a temporary folder (47 cases, including a check that no
made-up text or value is printed, and the exact lines for The Thief not
run, Fallout Shelter not run, One's Own Exile not run, two games not run,
no game run, and The Thief not run with a mismatch in Fallout Shelter).

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 06:27:23 (commit
`88ef8ee` on `loop/plan-35-utils-batch`). A log started earlier is
rejected.

**Result of experiment 51: match (4, 23); 17 narrowed; 10, 18, 26 not
run** (agent runs by the main session on 2026-12-01 after the plan time
06:27:23, proxy built from the plan branch at `52cba01`; no `rebornd`;
logs recorded by `run.sh` with the default wait, no input, in the plan's
order without The Thief: `observe-24804` Fallout Shelter (06:29),
`observe-51096` One's Own Exile (06:31), `observe-61784` Fallout Shelter
(06:34), `observe-57520` One's Own Exile (06:37); all four games loaded
the proxy and closed normally after the close request; the screenshot
after each run showed no dialog and was deleted). Pre-run check:
`StateFlags` 4 for 588430, 4 for 3086720 and 6 for 2233770, so The
Thief, the Witch, the Toad, and the Mushroom. was skipped this round
and no log of it was passed to the script. Checked by the script (it
prints no text):

```text
The Thief, the Witch, the Toad, and the Mushroom.: no log given, not run this round
observe-24804.log (Fallout Shelter) F4a: 3 calls of 4, 3 returned, 3 with a 64-bit result, 3 with exactly one read note -> match
observe-24804.log (Fallout Shelter) F4b: kinds {'two letters': 3}, all texts the same: yes -> match
observe-24804.log (Fallout Shelter) F17: 1 calls of 17, 1 returned, 1 results exactly 1 -> match
observe-61784.log (Fallout Shelter) F4a: 3 calls of 4, 3 returned, 3 with a 64-bit result, 3 with exactly one read note -> match
observe-61784.log (Fallout Shelter) F4b: kinds {'two letters': 3}, all texts the same: yes -> match
observe-61784.log (Fallout Shelter) F17: 1 calls of 17, 1 returned, 1 results exactly 1 -> match
observe-51096.log (One's Own Exile) O23a: 1 calls of 23, 1 returned, 1 with a 64-bit result, 1 with exactly one read note -> match
observe-51096.log (One's Own Exile) O23b: kinds {'word': 1}, all texts the same: yes -> match
observe-57520.log (One's Own Exile) O23a: 1 calls of 23, 1 returned, 1 with a 64-bit result, 1 with exactly one read note -> match
observe-57520.log (One's Own Exile) O23b: kinds {'word': 1}, all texts the same: yes -> match
R4: the texts of position 4 are the same in both logs: yes -> match
R23: the texts of position 23 are the same in both logs: yes -> match
X: position 4 ['two letters'], position 23 ['word'] -> match
SteamUtils010 position 4: GetIPCountry (experiment 51, under A1)
SteamUtils010 position 23: GetSteamUILanguage (experiment 51, under A1)
SteamUtils010 position 10: not run
SteamUtils010 position 18: not run
SteamUtils010 position 17: narrowed: BOverlayNeedsPresent, InitFilterText, IsOverlayEnabled, GetConnectedUniverse, GetSteamHardwareDefaultConfig or a void call with a leftover 1 (experiment 51, no separating experiment)
SteamUtils010 position 26: not run
experiment 51 (not run: The Thief, the Witch, the Toad, and the Mushroom.): match
```

**Reading** (as fixed before the runs, per position):

- **4 and 23:** F4a, F4b, O23a, O23b in both logs, R4, R23 and X match:
  the "two letters" position 4 is `GetIPCountry`, the "word" position 23
  `GetSteamUILanguage`, confirmed (experiment 51, under A1; residual as
  above: a `void` call's leftover that is a text of that kind, the same
  in every call of a run and in two runs). The texts themselves are not
  written here (location and account data); the raw logs stay local
  (ADR 0043).
- **17:** F17 in both logs: narrowed to `InitFilterText`,
  `IsOverlayEnabled`, `GetConnectedUniverse`,
  `GetSteamHardwareDefaultConfig` or a `void` call with a leftover 1,
  plus `BOverlayNeedsPresent`, because 18 is not confirmed in this
  evaluation; recorded with "no separating experiment".
- **10, 18 and 26:** not run (The Thief skipped by the pre-run check,
  `StateFlags` 6). The rows stay as they are; a later round may run The
  Thief with this plan once the official client has updated it, and only
  its positions count there. The request from experiment 48 under
  "Waiting for the maintainer" in `digest.md` now also names experiment
  51.

**Shim answers (LOOP step 7):**

- `GetIPCountry` (4): the answer is a location tied to the user's IP
  address, which Reborn would have to take from Valve or account data
  (location data, never made up); no shim answer and no shadow entry in
  this iteration.
- `GetSteamUILanguage` (23): no shim answer, because Reborn has no
  client UI language setting yet (ADR 0055 keeps texts in English
  "until Reborn has a language setting"), the game manifest's
  `UserConfig` language answers a different question
  (`GetCurrentGameLanguage`), and an OS locale would need a mapping to
  the client's language names that has no source; left for a later
  decision.

## Remaining single-game rows (loop iteration 36)

A survey of the "not known" rows of `gaps.md` that one game each calls
and that no iteration had handled. No game was run, no experiment is
planned (number 52 stays free), and nothing was read beyond the logs
already on the recorder's computer. Pages read on 2026-12-01, once each:
<https://partner.steamgames.com/doc/api/ISteamGameServer> (44
functions), <https://partner.steamgames.com/doc/api/ISteamMatchmakingServers>
(18 functions) and <https://partner.steamgames.com/doc/api/ISteamNetworking>
(22 functions; the page calls the interface deprecated). Only the
signatures and the page's own remarks are used; positions come from the
recordings, never from the page order.

**Assumptions:** A1 as in experiment 31 (a `bool`, an enum or an 8- to
32-bit argument arrives with the upper 32 bits of its register zero, a
`bool` as 0 or 1 in the lowest byte; about the compiled code, not from
the pages). P: a function that reads or writes through a pointer argument
gets NULL or an address of at least 0x10000 below 0x800000000000 (as A3
of experiment 34, extended to reads); 0x7ffffffffffffffc is not a usable
address on x64 (about the processor, not from the pages), so a function
that touched it would have crashed the game.

### Rows an earlier iteration already settled (skipped)

`LOOP.md` step 1: these rows ended with "no candidate", "no separating
experiment" or a deferral before. The local logs now hold more runs of them
(`STEAMREMOTESTORAGE_INTERFACE_VERSION014` 21 and 22: 19 logs;
`…VERSION016` 22: 9; `STEAMUGC_INTERFACE_VERSION016` 67: 6;
`STEAMUGC_INTERFACE_VERSION020` 74: 5; `STEAMUSERSTATS_INTERFACE_VERSION012`
2: 9 logs, 243 calls; `…VERSION013` 8: 14), all with the shapes and
results recorded before and no read by the proxy, so they add nothing.

- `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 21 and 22, `…VERSION016` 22,
  `STEAMUGC_INTERFACE_VERSION016` 67: no separating experiment (loop
  iteration 17a, above).
- `STEAMUGC_INTERFACE_VERSION020` 74: no candidate, no experiment
  ("`STEAMUGC_INTERFACE_VERSION020` position 74 (Pixel Puzzles)", above).
- `STEAMUSERSTATS_INTERFACE_VERSION012` 2 and `…VERSION013` 8: every
  read-by-name function fits and output bytes would not separate them
  while the values are 0 ("Rows looked at and not planned here", above).
- `STEAMINVENTORY_INTERFACE_V003` 2: deferred, because a read of what it
  writes could hand back an account identifier (loop iteration 16a and
  the experiment 34 plan, above). Unchanged; no account data is read.

All eight stay not known.

### What is recorded for the three new rows

Every log of the recorder's data folder (`tools/shim/observelog.py`):
Dark Deception (332950) 16 logs, Gravitas (1067310) 10 logs; Gravitas's
reference run (`observe-496`) has none of these calls, so `coverage.md`
counts Dark Deception only. The shapes are the same in every log:

- **`SteamNetworking005` 7** (both games): called twice at about 0.13 s,
  right after the game asked for the interface for the user (pipe 1) and
  for the game server (pipe 2): first on the user's object with `rdx` 1,
  `r8` 0x7ffffffffffffffc, `r9` 0x12, then on the game server's object
  with `rdx` 1, `r8` a heap address, `r9` small; both return 1. No other
  position of `SteamNetworking005` is called in any log.
- **`SteamMatchMakingServers002` 10** (Dark Deception only): once, when
  the game closes (about 129 s in `observe-44940`), right after it asks
  for the interface again; `rdx` 0, `r8` 0x7ffffffffffffffc, `r9` 0x1a,
  result 0. Then `ReleaseUser` and `BReleaseSteamPipe` on pipe 1. The
  game's only call of this interface.
- **`SteamGameServer012` 7** (Dark Deception only): once, right after
  that, between `BShutdownIfAllPipesClosed` on pipe 1 and `ReleaseUser`
  on pipe 2: `rdx` 3, `r8` 0x7ffffffffffffffc, `r9` 0x12, result 0. The
  only other position called is 0 (`InitGameServer`, confirmed). Gravitas
  calls position 8 at the same place instead (`rdx` 2, `r9` an address,
  result 0) and never 7; 8 is not a gap row (not in its reference run).

The proxy's shape lines count 44 table entries for the
`SteamGameServer012` object, 22 for `SteamNetworking005` and 17 for
`SteamMatchMakingServers002`; the pages list 44, 22 and 18 functions.

Evidence (Dark Deception, `observe-44940`; floating-point registers and
the `rcx` note left out):

```text
125 ms ThreadId(1) SteamNetworking005#7 call 1 rcx=0x1e0d4ab0380 rdx=0x1 r8=0x7ffffffffffffffc r9=0x12
125 ms ThreadId(1) SteamNetworking005#7 return 1 rax=0x1
125 ms ThreadId(1) SteamNetworking005#7 call 1 rcx=0x1e0d4ab0400 rdx=0x1 r8=0x1e0cd7b1680 r9=0x24
133 ms ThreadId(1) SteamNetworking005#7 return 1 rax=0x1
128956 ms ThreadId(1) SteamMatchMakingServers002#10 call 1 rcx=0x1e0d4ab0370 rdx=0x0 r8=0x7ffffffffffffffc r9=0x1a
128956 ms ThreadId(1) SteamMatchMakingServers002#10 return 1 rax=0x0
128990 ms ThreadId(1) SteamGameServer012#7 call 1 rcx=0x1e0d6830c20 rdx=0x3 r8=0x7ffffffffffffffc r9=0x12
128990 ms ThreadId(1) SteamGameServer012#7 return 1 rax=0x0
```

### `SteamNetworking005` 7: every function of the page

The first call's `r8` rules out every function with a pointer or a
second 8- to 32-bit argument: a function that returned true after
filling or reading the buffer at `r8` would have touched it (P), and a
second `bool`, `int`, `uint16` or `uint32` would have its upper 32 bits
zero (A1).

| Function (page) | Status |
| --- | --- |
| `AllowP2PPacketRelay( bool bAllow )` | fits: `rdx` 1 is true, result true |
| `AcceptP2PSessionWithUser( CSteamID )`, `CloseP2PSessionWithUser( CSteamID )` | fit if `rdx` 1 is the Steam ID (the page does not say what they return for such an ID) |
| `GetMaxPacketSize( SNetSocket_t )` (`int`), `GetSocketConnectionType( SNetSocket_t )` (enum) | fit if 1 is a socket handle; no call creates one |
| `CloseP2PChannelWithUser`, `DestroySocket`, `DestroyListenSocket`, `CreateConnectionSocket`, `CreateListenSocket`, `CreateP2PConnectionSocket` | A1: a second argument of 32 bits or less (`int`, `bool`, `uint16`, `uint32`) in `r8` |
| `GetListenSocketInfo`, `GetSocketInfo`, `GetP2PSessionState`, `IsDataAvailable`, `IsDataAvailableOnSocket`, `RetrieveData`, `RetrieveDataFromSocket`, `SendDataOnSocket`, `SendP2PPacket` | P: a pointer in `r8` that a successful call (result 1) writes or reads |
| `IsP2PPacketAvailable`, `ReadP2PPacket` | P: a pointer in `rdx` (1) |

**No separating experiment:** the five remaining functions all predict
the same observation (one call per object at start, result 1, nothing
written), no later call uses 1 as a handle or Steam ID, and no argument
is an output the proxy could read. Recorded as a candidate,
"narrowed: `AllowP2PPacketRelay`, `AcceptP2PSessionWithUser`,
`CloseP2PSessionWithUser`, `GetMaxPacketSize` or
`GetSocketConnectionType` (under A1; no separating experiment)". That
the call is a setting made once on each object at start fits
`AllowP2PPacketRelay` best, but that is a judgement, not a source.

### `SteamMatchMakingServers002` 10: every function of the page

| Function (page) | Status |
| --- | --- |
| `CancelQuery`, `RefreshQuery`, `ReleaseRequest` (`HServerListRequest`, no result), `CancelServerQuery` (`HServerQuery`, no result) | fit: a handle 0, a leftover 0 |
| `GetServerCount( HServerListRequest )` | fits: "Returns 0 if hRequest is invalid" |
| `IsRefreshing( HServerListRequest )` | fits: false |
| `GetServerDetails( hRequest, int iServer )`, `RefreshServer( hRequest, int iServer )` | A1: an `int` in `r8` |
| `PingServer`, `PlayerDetails`, `ServerRules`, `ServerFriends` (`uint32` IP, `uint16` port, a response object) | A1: a `uint16` in `r8`; P: a response pointer of 0x1a in `r9` |
| `RequestFavoritesServerList`, `RequestFriendsServerList`, `RequestHistoryServerList`, `RequestInternetServerList`, `RequestSpectatorServerList` | P: a filter pointer in `r8` with a count of 0x1a |
| `RequestLANServerList( AppId_t, response )` | P: the response pointer in `r8` |

**No separating experiment:** the six remaining functions take only a
handle, the handle is 0 (no request is ever made in any log), and their
results (none, 0, false) all look the same; it is the game's only call.
Recorded as a candidate, "narrowed: a function taking only a server list
or server query handle (`CancelQuery`, `CancelServerQuery`,
`GetServerCount`, `IsRefreshing`, `RefreshQuery` or `ReleaseRequest`;
under A1; no separating experiment)". The page lists 18 functions and the
object has 17 counted entries, so the page's list may not be version
002's list exactly.

### `SteamGameServer012` 7: every function of the page

- **Ruled out:** a text or buffer pointer first (`rdx` 3, P):
  `BeginAuthSession`, `GetAuthSessionTicket`, `GetNextOutgoingPacket`,
  `HandleIncomingPacket`, `LogOn`, `SetGameData`, `SetGameDescription`,
  `SetGameTags`, `SetKeyValue`, `SetMapName`, `SetModDir`, `SetProduct`,
  `SetRegion`, `SetServerName`, `SetSpectatorServerName`; a pointer in
  `r8` (P): `BUpdateUserData`, `SendUserConnectAndAuthenticate`; an
  `AppId_t` in `r8` (A1): `UserHasLicenseForApp`; one `bool` (3 is not 0
  or 1, A1): `EnableHeartbeats`, `SetDedicatedServer`,
  `SetPasswordProtected`. `InitGameServer` is position 0.
- **Fit (22):** the no-argument functions (`BLoggedOn`, `BSecure`,
  `WasRestartRequested` false; `ClearAllKeyValues`, `ForceHeartbeat`,
  `GetGameplayStats`, `LogOff`, `LogOnAnonymous` with a leftover 0;
  `GetPublicIP`, `GetServerReputation`, `GetSteamID`,
  `CreateUnauthenticatedUserConnection` returning 0), the one-number
  functions with 3 (`SetBotPlayerCount`, `SetMaxPlayerCount`,
  `SetHeartbeatInterval`, `SetSpectatorPort`, `CancelAuthTicket`), and the
  Steam ID functions with 3 (`EndAuthSession`, `SendUserDisconnect`,
  `AssociateWithClan`, `ComputeNewPlayerCompatibility`, and
  `RequestUserGroupStatus` with a second Steam ID in `r8`).

**No separating experiment:** one call when the game closes, result 0,
no output pointer, no later call on the object. A shutdown call such as
`LogOff` fits the place best, but 21 others fit the shape. Left as not
known; no candidate recorded in `status.json`.

### Status

- `SteamNetworking005` 7 and `SteamMatchMakingServers002` 10: candidates
  (narrowed, no separating experiment); `SteamGameServer012` 7 and the
  eight skipped rows: not known. The loop skips all eleven until a new
  recording adds something (`LOOP.md` step 1). Matchmaking, networking
  and UGC calls stay observed only; nothing in the shim.
- What would decide them: a recorded game that calls other positions of
  these objects with shapes that pin the table (a request call before
  `SteamMatchMakingServers002` 10, a socket or P2P call after
  `SteamNetworking005` 7), or a game server that sets its rules before
  `SteamGameServer012` 7.

## Shadow validation of entries below three games (experiment 52)

LOOP.md step 7: "Answer mode only after shadow mode matched in three
games." This plan checks, under a plan written before the runs, the
shadow entries of the proxy (`crates/shim-observe/src/proxy.rs`,
`SHADOWS`) that Reborn computes without `rebornd` and that have not
matched in three games under a plan. No new meaning is claimed; the
three meanings are confirmed already.

### Where each shadow entry stands (2026-12-01, from this file)

| Entry | Position | Matched under a plan | Needs `rebornd` |
| --- | --- | --- | --- |
| `AppId` | `SteamUtils010` 9 | 3 games (Linsips, Paper Lily, Chronigma); answer mode since 2026-11-21 | no |
| `AppId` | `SteamUtils009` 9 | 1 game (Dark Deception, `observe-53604`, after experiment 15) | no |
| `BatteryPower` | `SteamUtils010` 14 | no shadow result written up (experiment 10 confirmed the meaning) | no |
| `BatteryPower` | `SteamUtils009` 14 | 1 game (Dark Deception, `observe-53604`) | no |
| `InputInit` | `SteamInput006` 0 | none (PR #71) | no |
| `GameLanguage` | `STEAMAPPS_INTERFACE_VERSION008` 4 | none (PR #73) | no: the proxy reads the app manifest itself |
| `Subscribed` | `STEAMAPPS_INTERFACE_VERSION008` 0 | 3 games; the shim answers it | yes |
| `PersonaName` | `SteamFriends017` 0 | 2 games (experiment 33) | yes |
| `SteamId` | `SteamUser020`, `023` 2 | 3 games (experiment 38); the shim answers it | yes |
| `SteamId` | `SteamUser021` 2 | 2 games (experiment 48); `022` none | yes |
| `FileSize`, `FileRead` | `STEAMREMOTESTORAGE_INTERFACE_VERSION014` 15, 1 | 1 game (experiment 33) | yes |
| `AchievementCount` | `STEAMUSERSTATS_INTERFACE_VERSION011`/`012` 14 | 2 games (experiment 35) | yes |
| `AchievementName` | `STEAMUSERSTATS_INTERFACE_VERSION011`/`012` 15 | mismatch (experiment 35, the index finding) | yes |

**Unplanned observations, not counted:** runs of earlier experiments
were armed with `--app`, so the proxy also wrote shadow lines for these
entries. `SteamInput006` 0 logged `shadow match` in Baldi's Basics
(`observe-39144`) and HoloCure (`observe-7888`), both experiment 48
runs; `STEAMAPPS_INTERFACE_VERSION008` 4 logged `shadow match` in two
Fallout Shelter runs of experiment 51 (`observe-24804`, `observe-61784`);
`SteamUtils010` and `009` 14 logged only `shadow match` in every local
log that has such lines. None of these was predicted before the run, so
none counts toward the three games; the script below rejects all of
them by the plan time. They show only that the lines appear.

**Third caller of `GetCurrentGameLanguage`:** Linsips (4301370) and
Fallout Shelter (588430) are the only recorded callers of
`STEAMAPPS_INTERFACE_VERSION008` 4 that are linked to a game
(`coverage.md`, row `STEAMAPPS_INTERFACE_VERSION008`: "4 (LS, FS)");
nine further local logs call it but are not linked to a game in
`starts.log`, so they name no third game. This plan
therefore runs two games for it, and `GameLanguage` cannot reach three
games here.

**`rebornd` is not needed:** `Shadow::InputInit` compares with the
constant `INPUT_INIT_ANSWER` (1), `Shadow::GameLanguage` with
`reborn_language`, which reads the app manifest of the game's library
in the proxy (`reborn_formats::app_manifest::game_language`, the same
steps as `crates/shim`'s `game_language`), and `Shadow::BatteryPower`
with `GetSystemPowerStatus`. All three are compared on the game's
thread in `describe_shadow` (`proxy.rs`); only the account-data entries
go to `rebornd` (`ask`). `rebornd` is not started for this experiment;
`reborn-observe arm --app` then says "No shadow session", and the
account-data entries log `shadow: ...` notes, which the script counts
in its survey line only.

**`BatteryPower` (`SteamUtils010` 14) is checked as well:** all five
games call it in every recorded run, so the same runs cover it at no
extra start. On AC power both answers are 255, so a match there tests
the AC case only (as noted for experiment 10).

### Experiment 52 (planned 2026-12-01, before the runs)

One agent run (ADR 0044) of each game with `tools/shim/run.sh <app id>`
(default wait; `NOAPP` not set, so `run.sh` arms with `--app`, which
shadow mode needs) and the proxy built from this plan's branch, at least
one minute apart (ADR 0045), in the order Baldi's Basics Classic
Remastered (1712830), Chronigma (4051150), HoloCure - Save the Fans!
(2420510), Fallout Shelter (588430), Linsips (4301370): five runs, one
per game (the sixth allowed run is left unused: there is no third
`GetCurrentGameLanguage` caller). Each game to its first screen and
closed by its normal close request; no input (ADR 0049 is not used); no
client setting changed; the official client signed in to the test
account (`run.sh` checks it); no `rebornd`. Then
`python tools/shim/experiments/052_shadow_validation.py <logs>` with the
logs `run.sh` named (`log observe-<pid>.log`), full paths: one per game
that ran, none of a game skipped or stopped.

**Pre-run check:** before any run, read `StateFlags` from
`C:\Program Files (x86)\Steam\steamapps\appmanifest_<app id>.acf` for the
five app IDs (`grep '"StateFlags"'`; only that line is looked at). Only
a game at `4` is run; for any other value or no manifest, that game is
skipped this round, the agent starts no update, download, installation
or verification, and adds a plain request to let the official client
update it under "Waiting for the maintainer" in `digest.md`. At plan
time all five read `4`.

**After each `run.sh`, before the next start:** a screenshot with
`tools/shim/shot.ps1`, looked at for dialogs of the official client, the
game or Windows, and deleted once looked at (ADR 0044).

**Stop rule** (experiment 51's, unchanged): an update, a download or
any dialog at a game's launch stops that game (the run does not count,
nothing is accepted or clicked, the game is not started again this
round); any dialog of the official client (a cloud conflict, an
agreement, a purchase) stops the experiment, nothing accepted. No log
of a stopped or skipped game is passed to the script; it then prints
`<game>: no log given, not run this round`, and the overall line
`experiment 52 (not run: <games>)`. A game that does not close within
two minutes of the close request may be ended under ADR 0060; its log
counts if the predictions can be read from it.

**What the proxy logs** for a logged call `<n>` of a shadowed position,
after `return <n> rax=...` on the game's thread: `shadow match: client
<c>, Reborn <r>` or `shadow mismatch: ...` (InputInit, BatteryPower);
`shadow match`, `shadow mismatch`, `shadow mismatch: the client's result
is no text`, `shadow: no app ID given` or `shadow: no Reborn answer,
<why>` (GameLanguage). The script keeps only the kind: match, mismatch,
no comparison (`shadow:`), other.

**Predictions** (per log; the script's labels), for the game's entry
(`InputInit` in Baldi's Basics, Chronigma and HoloCure; `GameLanguage` in
Fallout Shelter and Linsips) and for `BatteryPower` in all five:

- **A:** the position is called at least once; every logged call has a
  result line; every logged call has exactly one shadow line, on the
  thread of its call line and after its result line; no shadow line of
  the position without a call line.
- **B:** every shadow note of the position is of kind match (at least
  one note); zero mismatch, zero no comparison.
- **S** (survey, no verdict): the kinds of the shadow notes of every
  other position.

An entry has **matched in a game** when A and B match in that game's
log.

**Reading, fixed beforehand:**

- **`InputInit` matched in all three games:** the three-game condition
  of LOOP.md step 7 is met for `SteamInput006` 0. Answer mode for it
  may then be enabled in the proxy (`ANSWERS`, an answer function giving
  `INPUT_INIT_ANSWER`, with a test), as a **separate follow-up pull
  request** with its own review pass (ADR 0051); the maintainer's OK
  that `ANSWERS` requires is given there by the agent under ADR 0060 and
  recorded as such. Not part of this plan.
- **`GameLanguage` matched in both games:** two of three; the condition
  is not met and answer mode stays off. A third caller has to be
  recorded first (ADR 0056 decision 3 allows extra recordings) and run
  with the same predictions under a later plan; only then may the same
  kind of follow-up pull request follow.
- **`BatteryPower` matched in at least three games:** the condition is
  met for `SteamUtils010` 14, for the case the computer was in (on AC
  power: 255). Answer mode for it is likewise only a separate follow-up,
  which has to say whether a run on battery is needed first.
- **A shadow mismatch** (B fails with a mismatch note) in any game:
  Reborn's answer differs from the official client's there. The
  confirmed meaning stays (a different result does not change which
  function it is), but the entry gets no answer mode, and the shim's
  answer is questioned: for `InputInit` the unconditional `true` of
  `crates/shim` (`input_init`), for `GameLanguage` assumption A3 of
  experiment 41 (the manifest's `UserConfig` language is what the
  client answers), for `BatteryPower` the power-status mapping. A
  follow-up looks at that game's calls before anything else changes.
  The values are not written here.
- **No comparison or a broken line shape** (A fails, or B fails with
  only no comparison or other notes): not evidence either way; the game
  does not count as matched. `shadow: no app ID given` means the run was
  not armed with `--app` (a setup error); `no Reborn answer, <why>` that
  the proxy could not compute Reborn's answer (the reason is recorded,
  never a path); a missing, doubled, misplaced or other-thread shadow
  line is a proxy fault to fix in a follow-up, then rerun under a new
  plan.
- `experiment 52: match` needs A and B for every entry in all five logs.
  A game not run gives `experiment 52 (not run: <games>)`; an entry then
  reads "matched in k of n games", and the condition is judged on k.

The script rejects a log given twice, a log `starts.log` does not tie to
one of the five games, a second log of a game, and a log whose start is
earlier than `PLAN_COMMITTED` (left `None` until the final plan commit,
so every log is rejected until then). It prints only counts, kinds and
match or mismatch, never a note's values, a text, an address or a
register value. `--self-check` runs `main` on made-up logs and a made-up
`starts.log` in a temporary folder (`LOCALAPPDATA` pointed there): 27
cases with exact lines, among them plan time not set, a log given twice,
a wrong game, a second log of a game, a log started too early, a log
missing from `starts.log`, a missing shadow line, a mismatch note, two
shadow lines, a shadow line on another thread or before the result, a
call without a result, no call, a shadow line without a call, a no
comparison note, the language's "no text" mismatch, a battery mismatch,
games not run, and a check that no made-up value or text is printed.
The parser was also tried, with a temporary plan time, on three of the
unplanned logs named above (counts only); that is a tool check, not
evidence.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 07:08:07 (commit
`c4483ae` on `loop/plan-37-shadow-validation`). A log started earlier is
rejected.

**Result of experiment 52: match** (agent runs by the main session on
2026-12-01 after the plan time 07:08:07, proxy built from the plan
branch at `c4483ae`; no `rebornd`; logs recorded by `run.sh` with the
default wait, no input, in the plan's order: `observe-64112` Baldi's
Basics Classic Remastered (07:09), `observe-47744` Chronigma (07:12),
`observe-58236` HoloCure - Save the Fans! (07:15), `observe-62324`
Fallout Shelter (07:18), `observe-66708` Linsips (07:21); all five games
loaded the proxy and closed normally after the close request; the
screenshot after each run showed no dialog and was deleted). No game
was skipped or stopped. Checked by the script (it prints only counts,
kinds and match or mismatch):

```text
observe-64112.log (Baldi's Basics Classic Remastered) InputInit A: 1 logged calls of SteamInput006 0, 1 with a result line, 1 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-64112.log (Baldi's Basics Classic Remastered) InputInit B: shadow notes {'match': 1} -> match
observe-64112.log (Baldi's Basics Classic Remastered) BatteryPower A: 81 logged calls of SteamUtils010 14, 81 with a result line, 81 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-64112.log (Baldi's Basics Classic Remastered) BatteryPower B: shadow notes {'match': 81} -> match
observe-64112.log (Baldi's Basics Classic Remastered) S: other shadow notes: SteamUser021#2 {'no comparison': 1}
observe-47744.log (Chronigma) InputInit A: 1 logged calls of SteamInput006 0, 1 with a result line, 1 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-47744.log (Chronigma) InputInit B: shadow notes {'match': 1} -> match
observe-47744.log (Chronigma) BatteryPower A: 66 logged calls of SteamUtils010 14, 66 with a result line, 66 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-47744.log (Chronigma) BatteryPower B: shadow notes {'match': 66} -> match
observe-47744.log (Chronigma) S: other shadow notes: SteamUser023#2 {'no comparison': 1}
observe-58236.log (HoloCure - Save the Fans!) InputInit A: 1 logged calls of SteamInput006 0, 1 with a result line, 1 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-58236.log (HoloCure - Save the Fans!) InputInit B: shadow notes {'match': 1} -> match
observe-58236.log (HoloCure - Save the Fans!) BatteryPower A: 50 logged calls of SteamUtils010 14, 50 with a result line, 50 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-58236.log (HoloCure - Save the Fans!) BatteryPower B: shadow notes {'match': 50} -> match
observe-58236.log (HoloCure - Save the Fans!) S: other shadow notes: SteamUser021#2 {'no comparison': 1}
observe-62324.log (Fallout Shelter) GameLanguage A: 1 logged calls of STEAMAPPS_INTERFACE_VERSION008 4, 1 with a result line, 1 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-62324.log (Fallout Shelter) GameLanguage B: shadow notes {'match': 1} -> match
observe-62324.log (Fallout Shelter) BatteryPower A: 50 logged calls of SteamUtils010 14, 50 with a result line, 50 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-62324.log (Fallout Shelter) BatteryPower B: shadow notes {'match': 50} -> match
observe-62324.log (Fallout Shelter) S: other shadow notes: SteamUser023#2 {'no comparison': 15}
observe-66708.log (Linsips) GameLanguage A: 1 logged calls of STEAMAPPS_INTERFACE_VERSION008 4, 1 with a result line, 1 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-66708.log (Linsips) GameLanguage B: shadow notes {'match': 1} -> match
observe-66708.log (Linsips) BatteryPower A: 114 logged calls of SteamUtils010 14, 114 with a result line, 114 with exactly one shadow line after the result on the call's thread, 0 shadow lines without a call -> match
observe-66708.log (Linsips) BatteryPower B: shadow notes {'match': 114} -> match
observe-66708.log (Linsips) S: other shadow notes: SteamUser023#2 {'no comparison': 2}
InputInit (SteamInput006 0): matched in 3 of 3 games -> match
InputInit: three-game condition met (LOOP.md step 7)
GameLanguage (STEAMAPPS_INTERFACE_VERSION008 4): matched in 2 of 2 games -> match
GameLanguage: three-game condition not met (2 games; only two callers recorded)
BatteryPower (SteamUtils010 14): matched in 5 of 5 games -> match
BatteryPower: three-game condition met (LOOP.md step 7)
experiment 52: match
```

**Reading** (as fixed before the runs, per entry):

- **`InputInit` (`SteamInput006` 0):** A and B match in Baldi's Basics,
  Chronigma and HoloCure: matched in 3 of 3 games, so the three-game
  condition of LOOP.md step 7 is met. Answer mode for it in the proxy
  (`ANSWERS`, an answer function giving `INPUT_INIT_ANSWER`, with a
  test) may follow as a **separate follow-up pull request** with its own
  review pass (ADR 0051); the maintainer's OK that `ANSWERS` requires is
  given there by the agent under ADR 0060 and recorded as such. Not part
  of this pull request.
- **`GameLanguage` (`STEAMAPPS_INTERFACE_VERSION008` 4):** A and B match
  in Fallout Shelter and Linsips: matched in 2 of 2 games, two of three.
  The condition is not met and the entry stays shadow-only, answer mode
  off. A third caller has to be recorded first (ADR 0056 decision 3
  allows extra recordings) and run with the same predictions under a
  later plan; only then may the same kind of follow-up pull request
  follow.
- **`BatteryPower` (`SteamUtils010` 14):** A and B match in all five
  games: the condition is met for `SteamUtils010` 14, for the case the
  computer was in (on AC power both answers are 255; the script prints
  no values). Answer mode for it is likewise only a separate follow-up,
  which has to say whether a run on battery is needed first.
  `SteamUtils009` 14 was not part of this plan and stays at one game.
- **No mismatch, no "no comparison" note and no broken line shape** for
  any of the three entries, so no shim answer is questioned. Survey S:
  the only other shadow notes are "no comparison" notes of the
  `SteamUser021`/`023` 2 entries, expected because `rebornd` was not
  started (those entries need it); they are not evidence either way.
- No `status.json` change: the three meanings were confirmed before this
  plan, and the plan claims no new meaning.

**Decision (main session, ADR 0060):** answer mode in the proxy for
`BatteryPower` (`SteamUtils010` 14) only (PR #93). `InputInit`
(`SteamInput006` 0) stays shadow-only: `Init` has side effects, because
once the proxy answers it the official client's input system is never
initialised while the game keeps calling positions 3 (`RunFrame`) and 6.
ADR 0046 makes the first answer-mode run itself an experiment, so
`InputInit` waits for a planned answer-mode experiment that predicts the
later calls of positions 3 and 6 look the same as with the official
client. The on-battery branch of the battery answer was never compared
with the official client (shadow mode ran on AC power only); this is
accepted because the answer computes the live value from
`GetSystemPowerStatus` at each call, not a constant.

## First answer-mode run of `GetCurrentBatteryPower` (experiment 53)

ADR 0046, "Answer mode": once a listed call is answered by Reborn, "the
run is then an experiment in the sense of ADR 0042: the prediction is
that the game behaves as in a normal run (it reaches the same screen,
closes normally, and the other recorded calls look the same)". PR #93
put `SteamUtils010` 14 (`GetCurrentBatteryPower`, experiment 10) into
the proxy's `ANSWERS` after experiment 52 matched it in shadow mode in
five games. This plan is that first answer-mode run. No new meaning is
claimed, and no `status.json` change follows from it.

**How answer mode is armed:** it needs no flag. In `observe_method`
(`crates/shim-observe/src/proxy.rs`) the proxy calls `answer_for` for
every call through a stand-in unless the session is `--read-only`
(`READ_ONLY_MARKER`), and `answer_for` gives `answer_battery_power` for
`SteamUtils010` 14 whether or not `--app` was given (unlike `GetAppID`,
which needs the app ID). `run.sh` never passes `--read-only`, so every
run with a proxy that contains PR #93 answers position 14. `run.sh` is
used as in experiment 52 (with `--app`, so `GetAppID` is answered and the
other shadow entries write their lines as in the reference logs). A
consequence for every other experiment run with such a proxy: its logs
show position 14 as "answered by Reborn", with no shadow line.

**What the proxy logs** for a logged call `<n>` of position 14 in answer
mode: the usual call line, then `SteamUtils010#14 call <n> answered by
Reborn, not forwarded` on the same thread, then `return <n> rax=...`;
no shadow line (shadow mode is skipped for an answered call). The
answer is a `uint8`, so only the lowest byte of `rax` is the answer;
the rest is left over.

**References:** each game's experiment 52 log, the most recent log of
the game before answer mode, recorded with the proxy at `c4483ae`. Its
only difference to this plan's proxy (`git diff c4483ae` of `crates`,
`apps` and `tools` before this plan: `proxy.rs` and one line of the
experiment 52 script) is PR #93's `ANSWERS` entry and its answer
function, so the proxy reads are the same. The script pins each
reference by name and by its start in `starts.log`: Baldi's Basics
Classic Remastered `observe-64112` (07:09:33), Chronigma `observe-47744`
(07:12:24), HoloCure - Save the Fans! `observe-58236` (07:15:15),
Fallout Shelter `observe-62324` (07:18:01), Linsips `observe-66708`
(07:20:52), all 2026-12-01. A reference overwritten by a later run with
the same process ID no longer has that start and is not used.

**Tolerance, calibrated before this plan:** run-to-run differences are
known (experiments 4 and 5: stats calls that come from the server at
different times). The rules below were tried on the 14 earlier normal
logs of the same five games (`observe-34292`, `39144`, `63024`, `3276`,
`7888`, `63496`, `69620`, `54624`, `24804`, `61784`, `12100`, `20260`,
`55108`, `45668`) against their game's reference; all 14 match B1, B2,
B3 and C. Calls numbered above 50 are left out of the counts, because
the proxy logs the first 50 calls of a position one by one and then
every 10000th, which depends on the frame rate. The largest difference
seen in the 14 pairs, next to each rule:

| Rule | Tolerance | Largest difference seen |
|---|---|---|
| B1 | none: the same set in the first 10 s | 0 positions (also with a 5 s and a 30 s window) |
| B2 | max(2, 10 % of the larger count) per position | 0 calls per position with the cap at 50 (3 without the cap); also 0 at 5 s and 30 s |
| B3 | none: the same order, but only before the first delivered callback | none over 8 to 34 compared positions; a strict order over the whole 10 s first differed at entry 36 of 42 in two Fallout Shelter pairs (`54624`, `61784`: stats and friends calls after the first callback swap places), hence the cut at the first callback |
| C | none: the same last three calls | none |

B2 keeps its tolerance although the calibration saw no difference:
experiments 4 and 5 recorded stats calls that arrive at different times
from the server. This is a tool check, not evidence.

### Experiment 53 (planned 2026-12-01, before the runs)

One agent run (ADR 0044) of each game with `tools/shim/run.sh <app id>`
(default wait; `NOAPP` not set) and the proxy built
(`cargo build -p reborn-shim-observe -p reborn-shim`) from this plan's
branch at the plan commit, which contains PR #93's proxy change (merged
into `main` before the plan commit); at least one minute apart (ADR 0045),
in the order Baldi's Basics Classic Remastered (1712830), Chronigma
(4051150), HoloCure - Save the Fans! (2420510), Fallout Shelter
(588430), Linsips (4301370): five runs, one per game. Each game to its
first screen and closed by `run.sh`'s normal close request; no input
(ADR 0049 is not used); no client setting changed; the official client
signed in to the test account (`run.sh` checks it); no `rebornd` (as in
the references). No arm flag is added for answer mode (see above).
Then
`python tools/shim/experiments/053_battery_answer_mode.py --screens <scratch>/053-screens.txt <logs>`
with the screens file below and the logs `run.sh` named
(`log observe-<pid>.log`), full paths: one per game that ran, none of a
game skipped or stopped.

**Per game, in this order** (`<scratch>` is the main session's scratch
folder, outside the repository; the screens file is never committed):

1. The power check below prints `Online`.
2. `tools/shim/run.sh <app id>` started in the background.
3. Wait until `<Reborn data>/shim-observe/run-live.txt` (which `run.sh`
   fills while the capture runs) has a line containing `[S_API]`, then
   about 30 seconds more. The game is still running then: the capture
   lasts 60 seconds from the launch and `run.sh` waits 40 more before
   its close request.
4. `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1 -Out <scratch>/053-shot-<app id>.png`;
   look at it, compare it with the expected first screen below, append
   one line `<app id> first-screen yes` or `<app id> first-screen no` to
   `<scratch>/053-screens.txt`, and delete the screenshot (it may show
   the account; ADR 0044). No `[S_API]` line: no screenshot and no line
   (the game is then not decided).
5. When `run.sh` has ended: the after-run screenshot below, then
   `echo "<app id> power-after $(powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus" | tr -d '\r')" >> <scratch>/053-screens.txt`.

**Screens file** (`--screens`): only lines of these two forms, at most
one of each per game, app IDs of the five games only (anything else
rejects the file and nothing is decided):

```
<app id> first-screen yes|no
<app id> power-after <what the power check printed>
```

**Expected first screen** (ADR 0046: "it reaches the same screen"). No
earlier run wrote down what a game's first screen looks like: the
screenshots of experiments 42 and 52 were taken after the close and
deleted, and none showed a dialog. So the expected screen is fixed by
what the earlier no-input runs of all five games share, the same for
each game: the game's own window in front, drawn (not black, white or
frozen with a "not responding" title), showing the game's own start
content as it comes up without input (a logo, a loading picture, a
title, a menu or the game's first scene), with no error or crash message
of the game, no dialog of the official client or of Windows, and the
desktop not showing in its place. `yes` when all of that holds; `no`
otherwise. Per game, without account data, the same for each of Baldi's
Basics Classic Remastered (1712830), Chronigma (4051150), HoloCure - Save
the Fans! (2420510), Fallout Shelter (588430) and Linsips (4301370): the
game's window with its own start content and no dialog. A more specific
description per game is not recorded and is not made up here; the main
session may add one line per game to the result from the first
screenshot it sees, for later runs, never as a reason to change this
run's lines.

**Pre-run checks:**

- `reborn-observe status` says not armed.
- `StateFlags` from
  `C:\Program Files (x86)\Steam\steamapps\appmanifest_<app id>.acf` for
  the five app IDs (`grep '"StateFlags"'`; only that line is looked at).
  Only a game at `4` is run; otherwise that game is skipped this round,
  the agent starts no update, download, installation or verification,
  and adds a plain request to let the official client update it under
  "Waiting for the maintainer" in `digest.md`. At experiment 52 all five
  read `4`.
- Power, before each run:
  `powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus"`
  must print `Online` (AC power, as in experiment 52, so
  `GetSystemPowerStatus` gives 255). Any other value: that run is not
  started, and the plan is not continued on battery (the on-battery
  branch was never compared with the official client; it needs its own
  plan). The same check after each run goes into the screens file
  (step 5 above, P below).

**After each `run.sh`, before the next start:** a screenshot with
`tools/shim/shot.ps1`, looked at for dialogs of the official client, the
game or Windows, and deleted once looked at (ADR 0044). `run.sh`'s
output should show `exited after ~<n>s` and none of `game already gone
before close request`, `STILL RUNNING` or `PROXY NOT LOADED`; the main
session records which it showed in the result.

**Stop rule** (experiment 52's, unchanged): an update, a download or
any dialog at a game's launch stops that game (the run does not count,
nothing is accepted or clicked, the game is not started again this
round); any dialog of the official client (a cloud conflict, an
agreement, a purchase) stops the experiment, nothing accepted. No log
of a stopped or skipped game is passed to the script. A game that does
not close within two minutes of the close request may be ended under
ADR 0060; its log is passed and C then decides.

**Predictions** (per game, the answer-mode log against the reference;
the script's labels):

- **A (answered):** `SteamUtils010` 14 is called at least once; every
  logged call line of it has exactly one `answered by Reborn, not
  forwarded` line on its thread, after the call line and before its
  result line, and a result line whose lowest byte is 255 (the live
  value on AC power); no answered line without an open call, no shadow
  line and no other note of the position.
- **B1 (same positions):** the set of other positions (every
  `Interface#position` except `SteamUtils010` 14) with a logged call
  line in the first 10 000 ms is the same in both logs.
- **B2 (same counts):** for each of those positions, the number of
  logged call lines numbered at most 50 in the first 10 000 ms differs
  by at most max(2, 10 % of the larger).
- **B3 (same order):** the order in which the other positions are first
  called before the first delivered callback (the first
  `Steam_BGetCallback return <n> rax=0x1` line) is the same: with k the
  shorter of the two lists, the first k entries are equal, and k is at
  least 1.
- **C (normal close):** the last three logged method calls are the same
  positions in the same order as in the reference (the close calls of
  experiment 11: `ReleaseUser`, `BReleaseSteamPipe`,
  `BShutdownIfAllPipesClosed` on the game's `SteamClient` version), each
  with a result line, and the log ends with the last one's result line.
- **D (same screen):** the screens file has `<app id> first-screen yes`
  for the game (step 4 above). `no` is a mismatch; no line leaves the
  game not decided.
- **P** (condition, not a prediction): the screens file has
  `<app id> power-after Online` for the game. Any other value (also an
  empty one) or no line leaves the game not decided, whatever A to D
  show: the answer may then have come from the on-battery branch.
- **S** (survey, no verdict): positions called after the window in only
  one of the two logs (experiment 4 saw such late stats calls).

A game **matched** when A, B1, B2, B3, C and D match and P holds.

**Reading, fixed beforehand:**

- **Match** (at least three games matched and none with a mismatch:
  `experiment 53: match`, or `experiment 53 (not decided or not run:
  <games>): match`): battery answer mode stays; `SteamUtils010` 14 is
  answered by Reborn in the proxy, tested for the AC-power case. The
  on-battery branch stays uncompared (as recorded after experiment 52).
- **Mismatch** in any accepted log (A, B1, B2, B3, C or D fails while
  position 14 was answered and P holds): answer mode for `SteamUtils010` 14 is
  switched off again in a follow-up pull request (the entry leaves
  `ANSWERS`; shadow mode stays), and the difference is recorded here:
  which prediction failed and which positions the script names (labels
  only, no values). A different behaviour does not change the confirmed
  meaning (experiment 10).
- **Not decided:** a rejected log or screens file (the script then
  decides nothing); a log in which position 14 has shadow lines and no
  answered line (the proxy was built without PR #93 or the session was
  `--read-only`: a setup error, rerun); a missing or overwritten
  reference; a game for which P does not hold, or with no D line and no
  other mismatch; or fewer than three games matched without a mismatch
  (games skipped or stopped).
  Then the missing games are run under a new plan with the same
  predictions before any other shim plan; if three games cannot be run
  (fewer than three at `StateFlags` 4), answer mode for 14 is switched
  off as for a mismatch until they can.

The script rejects a log given twice, a reference log given as a new
log, a log `starts.log` does not tie to one of the five games, a second
log of a game, and a log whose start is earlier than `PLAN_COMMITTED`
(left `None` until the final plan commit, so every log is rejected until
then). It prints only counts, position labels and match or mismatch,
never a register value, an address, a text or a battery value.
It also rejects the screens file when it is not given, missing, has a
line of another form, names a game not in the plan or repeats a line.
`--self-check` runs `main` on made-up logs, made-up reference logs,
made-up screens files and a made-up `starts.log` in a temporary folder
(`LOCALAPPDATA` pointed there): 52 cases with exact lines and one of the
command line, among them a first screen not reached (mismatch), no
first-screen line (not decided), no first-screen line with another
mismatch (mismatch), power not on AC after the run, no power-after line
and an empty power value (not decided each), power not on AC with a
first screen not reached (not decided), each rejection of the screens
file, plan time not set, a log
given twice, a reference log given, a wrong game, a second log of a
game, a log started too early, a log missing from `starts.log`, games
not run (three run: match; two run: not decided), one call forwarded,
an answered line on another thread or after the result, a result byte
other than 255, left-over upper bits of `rax` (match), a shadow line or
another note as well, an answered line without a call, a call without
a result, no call of 14, no answer mode, a position added or missing in
the window, a position added after the window only (match), counts
inside and outside the tolerance, per-frame counts above 50 (ignored),
the first-call order swapped before and after the first callback, no
close calls, a close call without a result, close calls in another
order, a call after the close, a reference missing or overwritten, and
a mismatch with games not run; every case also checks that no made-up
value is printed.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 07:58:12 (commit
`f156ed6` on `loop/plan-38-battery-answer`). A log started earlier is
rejected.

**Result of experiment 53: match** (agent runs by the main session on
2026-12-01 after the plan time 07:58:12, proxy built from the plan
branch at `2dccd22`; no `rebornd`; no arm flag; logs recorded by
`run.sh` with the default wait, no input, in the plan's order and with
the plan's per-game steps: the power check printed `Online` before each
run, `run.sh` ran in the background, the screenshot about 30 s after the
`[S_API]` line was looked at and deleted, the after-run screenshot
showed no dialog and was deleted, and the power check after the run went
into the screens file: `observe-44876` Baldi's Basics Classic
Remastered (08:00), `observe-73640` Chronigma (08:02), `observe-61684`
HoloCure - Save the Fans! (08:05), `observe-48400` Fallout Shelter
(08:08), `observe-41012` Linsips (08:11); all five closed normally after
the close request). The screens file had `first-screen yes` and
`power-after Online` for all five games. No game was skipped or
stopped. `reborn-observe status` said not armed before the first run; `run.sh`
printed `exited after ~10s` (Baldi's Basics, Chronigma, Fallout
Shelter) or `exited after ~5s` (HoloCure, Linsips). **Deviation:** the
`StateFlags` pre-run check was not done before the runs (the agent's
helper script left it out); checked right after the runs, all five
manifests had `StateFlags` 4 and no update or download was seen in any
screenshot, so the deviation does not affect the result. Checked by the script (it prints only counts, labels and match
or mismatch):

```text
observe-44876.log (Baldi's Basics Classic Remastered) A: 81 logged calls of SteamUtils010 14, 81 with one answered line on the call's thread, 81 with a result line, 81 answered between call and result, 81 with the AC power result byte, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-44876.log (Baldi's Basics Classic Remastered) B1: 36 other positions called in the first 10000 ms, 36 in the reference -> match
observe-44876.log (Baldi's Basics Classic Remastered) B2: 36 positions in both, 0 with a count outside the tolerance -> match
observe-44876.log (Baldi's Basics Classic Remastered) B3: first-call order before the first callback compared over 34 positions -> match
observe-44876.log (Baldi's Basics Classic Remastered) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-44876.log (Baldi's Basics Classic Remastered) D: first screen reached: yes -> match
observe-44876.log (Baldi's Basics Classic Remastered) P: power after the run on AC
observe-44876.log (Baldi's Basics Classic Remastered) S: positions after the window the same
observe-44876.log (Baldi's Basics Classic Remastered): matched
observe-73640.log (Chronigma) A: 66 logged calls of SteamUtils010 14, 66 with one answered line on the call's thread, 66 with a result line, 66 answered between call and result, 66 with the AC power result byte, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-73640.log (Chronigma) B1: 33 other positions called in the first 10000 ms, 33 in the reference -> match
observe-73640.log (Chronigma) B2: 33 positions in both, 0 with a count outside the tolerance -> match
observe-73640.log (Chronigma) B3: first-call order before the first callback compared over 30 positions -> match
observe-73640.log (Chronigma) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-73640.log (Chronigma) D: first screen reached: yes -> match
observe-73640.log (Chronigma) P: power after the run on AC
observe-73640.log (Chronigma) S: positions after the window the same
observe-73640.log (Chronigma): matched
observe-61684.log (HoloCure - Save the Fans!) A: 50 logged calls of SteamUtils010 14, 50 with one answered line on the call's thread, 50 with a result line, 50 answered between call and result, 50 with the AC power result byte, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-61684.log (HoloCure - Save the Fans!) B1: 16 other positions called in the first 10000 ms, 16 in the reference -> match
observe-61684.log (HoloCure - Save the Fans!) B2: 16 positions in both, 0 with a count outside the tolerance -> match
observe-61684.log (HoloCure - Save the Fans!) B3: first-call order before the first callback compared over 13 positions -> match
observe-61684.log (HoloCure - Save the Fans!) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-61684.log (HoloCure - Save the Fans!) D: first screen reached: yes -> match
observe-61684.log (HoloCure - Save the Fans!) P: power after the run on AC
observe-61684.log (HoloCure - Save the Fans!) S: positions after the window the same
observe-61684.log (HoloCure - Save the Fans!): matched
observe-48400.log (Fallout Shelter) A: 50 logged calls of SteamUtils010 14, 50 with one answered line on the call's thread, 50 with a result line, 50 answered between call and result, 50 with the AC power result byte, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-48400.log (Fallout Shelter) B1: 42 other positions called in the first 10000 ms, 42 in the reference -> match
observe-48400.log (Fallout Shelter) B2: 42 positions in both, 0 with a count outside the tolerance -> match
observe-48400.log (Fallout Shelter) B3: first-call order before the first callback compared over 32 positions -> match
observe-48400.log (Fallout Shelter) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-48400.log (Fallout Shelter) D: first screen reached: yes -> match
observe-48400.log (Fallout Shelter) P: power after the run on AC
observe-48400.log (Fallout Shelter) S: positions after the window the same
observe-48400.log (Fallout Shelter): matched
observe-41012.log (Linsips) A: 113 logged calls of SteamUtils010 14, 113 with one answered line on the call's thread, 113 with a result line, 113 answered between call and result, 113 with the AC power result byte, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-41012.log (Linsips) B1: 12 other positions called in the first 10000 ms, 12 in the reference -> match
observe-41012.log (Linsips) B2: 12 positions in both, 0 with a count outside the tolerance -> match
observe-41012.log (Linsips) B3: first-call order before the first callback compared over 8 positions -> match
observe-41012.log (Linsips) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-41012.log (Linsips) D: first screen reached: yes -> match
observe-41012.log (Linsips) P: power after the run on AC
observe-41012.log (Linsips) S: positions after the window the same
observe-41012.log (Linsips): matched
SteamUtils010 14 in answer mode: matched in 5 games, mismatch in 0, not decided in 0, not run in 0
battery answer mode stays (SteamUtils010 14)
experiment 53: match
```

**Reading** (as fixed before the runs): at least three games matched
(all five) and none with a mismatch, so **battery answer mode stays**:
`SteamUtils010` 14 is answered by Reborn in the proxy, tested for the
AC-power case. With position 14 answered, every game reached its first
screen, called the same other positions in its first 10 s with counts
inside the tolerance and in the same first-call order before the first
callback, and closed with the same three calls as its experiment 52
reference. The on-battery branch stays uncompared (as recorded after
experiment 52). No `status.json` change: the meaning was confirmed by
experiment 10, and this plan claims no new meaning.

**First screens seen** (from the screenshot about 30 s after `[S_API]`,
no account data; recorded for later runs as the plan allows, not a
reason to change this run's lines):

- Baldi's Basics Classic Remastered (1712830): the game's title window
  with Play, Website and Exit.
- Chronigma (4051150): the main menu (Play Story, Settings, Credits,
  Exit).
- HoloCure - Save the Fans! (2420510): windowed intro story text.
- Fallout Shelter (588430): the title screen with the enter-vault button
  (German UI on the test computer: "Vault betreten").
- Linsips (4301370): a windowed menu (Play, Options, Credits, Exit).

## First answer-mode run of `SteamInput006` `Init` (experiment 54)

ADR 0046, "Answer mode": once a listed call is answered by Reborn, "the
run is then an experiment in the sense of ADR 0042: the prediction is
that the game behaves as in a normal run (it reaches the same screen,
closes normally, and the other recorded calls look the same)".
Experiment 52 matched `SteamInput006` 0 (`Init`, experiment 13) in shadow
mode in 3 of 3 games; the main session then kept it out of `ANSWERS`
because `Init` has side effects (see "Decision (main session, ADR 0060)"
after experiment 52): once the proxy answers it, the official client's
input system is never initialised, while the game keeps calling
positions 3 (`RunFrame`, experiment 16) and 6 (narrowed by experiment 42
to `GetConnectedControllers`, `BNewDataAvailable` or
`GetSessionInputConfigurationSettings`; PR #75, open at plan time) on the
official client. This plan is that answer-mode experiment, with the later
calls of 3 and 6 predicted to look the same as with the official
client's `Init`. No new meaning is claimed, and no `status.json` change
follows from it.

**Run-only proxy branch:** answer mode needs no arm flag (experiment 53,
"How answer mode is armed"): `answer_for` gives Reborn's function for
every `ANSWERS` entry unless the session is `--read-only`, which `run.sh`
never passes. So the runs need a proxy whose `ANSWERS` lists
`SteamInput006` 0. That proxy is on its own branch,
`loop/run-54-input-init-answer` (commit `3b95789`, from `main` at
`a90bdc5`, draft pull request #95, not merged before the result), with one
commit in `crates/shim-observe/src/proxy.rs`:

- `ANSWERS` gets `("SteamInput006", 0, Shadow::InputInit)`, answered by
  `answer_input_init`, which returns `INPUT_INIT_ANSWER` (1, true: the
  value shadow mode compared in experiment 52 and `crates/shim` answers),
  with a test.
- `READS` gets `("SteamInput006", 6, Read::OutputBytes("rdx"))`, the same
  entry as experiment 42 (PR #75, ADR 0053: candidate
  `GetConnectedControllers` writes controller handles there, not account
  data), with a test, so the runs log the 16 bytes at `rdx` after each
  logged call of 6. Without it the bytes cannot be compared; the
  experiment 52 references do not have the entry, so the bytes are
  compared with what experiment 42 recorded (below).

Whether the `ANSWERS` entry goes to `main` is decided by the result: a
match, a follow-up merges it (the draft pull request, marked ready, with
its own review pass under ADR 0051); a mismatch, it is dropped (the draft
is closed and the branch deleted). The OK that `ANSWERS` requires is given
for these runs only, by the main session under the maintainer's
delegation of 2026-11-23 (ADR 0060). Nothing else is armed differently:
`run.sh` with `--app`, as in experiments 52 and 53, so `GetAppID` and the
battery level (PR #93) are answered as in experiment 53's runs.

**What the proxy logs** for a logged call `<n>` of position 0 in answer
mode: the call line, then `SteamInput006#0 call <n> answered by Reborn,
not forwarded` on the same thread, then `return <n> rax=...`; no shadow
line. The answer is a `bool`, so only the lowest byte of `rax` is the
answer. After a logged call of 6: its result line, then `SteamInput006#6
return <n> after rdx->[<16 bytes>]` (or `after rdx->not readable`).

**References:** each game's experiment 52 log, pinned by name and by its
start in `starts.log`, as in experiment 53: Baldi's Basics Classic
Remastered `observe-64112` (07:09:33), Chronigma `observe-47744`
(07:12:24), HoloCure - Save the Fans! `observe-58236` (07:15:15), all
2026-12-01. They were recorded with the proxy at `c4483ae`; its only
differences to the run branch (`git diff c4483ae` of `crates`, `apps`,
`run.sh`, `observelog.py` and `shot.ps1`: `proxy.rs` only) are PR #93's
battery `ANSWERS` entry and the run branch's commit. Experiment 53 showed
that the battery answer leaves B and C as in these references, and
experiment 42's logs (with the `READS` entry) match them too (calibration
below). In all three references position 0 is called once (result 1,
one shadow match), positions 3 and 6 are called on the game's main
thread with one result line each, and every result of 6 is exactly 0
(1, 66 and 51 logged calls).

**Bytes at `rdx` (E4), fixed from experiment 42:** with the official
client's `Init`, experiment 42 logged the 16 bytes at `rdx` after all 117
calls of 6 in the three games (`observe-34292`, `observe-63024`,
`observe-3276`; PR #75, commit `5feb79a`): every one readable and all
zero ("1 of 1", "65 of 65", "51 of 51 calls left 16 zero bytes").
"Unchanged in kind" is therefore: every logged call of 6 leaves 16
readable zero bytes.

**Tolerance, calibrated before this plan:** B1, B2, B3 and C are
experiment 53's rules, unchanged (its table). E1 to E3 were tried with
this script's functions on the nine earlier normal logs of the three
games against their reference (Baldi's Basics `observe-34292`, `39144`,
`44876`; Chronigma `63024`, `73640`; HoloCure `63496`, `3276`, `7888`,
`61684`): all nine match E1 (largest difference 0 calls for 3 and for
6), E2 and E3 (the same `rdx` kinds: 3 zero and one in Baldi's Basics
and HoloCure, zero only in Chronigma; 6 address-like in all), and B1, B2,
B3 and C. E4 holds in the three experiment 42 logs (1, 65 and 51 calls,
each with one after line after its result, all zero); the other six have
no after line (no `READS` entry). E1 keeps experiment 53's tolerance
max(2, 10 %) although no difference was seen. This is a tool check, not
evidence.

### Experiment 54 (planned 2026-12-01, before the runs)

One agent run (ADR 0044) of each game with `tools/shim/run.sh <app id>`
(default wait; `NOAPP` not set) and the proxy built
(`cargo build -p reborn-shim-observe -p reborn-shim`) from
`loop/run-54-input-init-answer` at `3b95789`, at least one minute apart
(ADR 0045), in the order Baldi's Basics Classic Remastered (1712830),
Chronigma (4051150), HoloCure - Save the Fans! (2420510): three runs,
one per game. Each game to its first screen and closed by `run.sh`'s
normal close request; no input (ADR 0049 is not used); no controller
connected (as in experiments 42 and 52); no client setting changed; the
official client signed in to the test account (`run.sh` checks it); no
`rebornd` (as in the references). Then
`python tools/shim/experiments/054_input_init_answer_mode.py --screens <scratch>/054-screens.txt --runlog <scratch>/054-run-<app id>.txt ... <logs>`
from this plan's branch, with the logs `run.sh` named
(`log observe-<pid>.log`), full paths, and one `--runlog` per log (the
saved `run.sh` output of that game's run, step 2 below): one per game
that ran, none of a game skipped or stopped.

**Before the first game** (`<scratch>` is the main session's scratch
folder, outside the repository; the screens file is never committed):

1. A separate worktree of the run branch, for example
   `git worktree add <scratch>/run-54 3b95789`; in it
   `cargo build -p reborn-shim-observe -p reborn-shim`. `run.sh` uses
   `./target/debug` of the folder it is started from, so every `run.sh`
   below is started from that worktree (its `run.sh` is `main`'s).
2. `./target/debug/reborn-observe.exe status` (in that worktree) says not
   armed.
3. In this plan's checkout: `cargo build -p reborn-shim-observe`, so that
   `target/debug/reborn-observe.exe` exists there; `--pre-run` runs its
   `status` (it only reads the armed state, whichever build runs it).
4. `<scratch>/054-screens.txt` and `<scratch>/054-run-<app id>.txt` do
   not exist yet (files of an earlier attempt are moved away, never
   reused).

**Per game, in this order:**

1. **Pre-run check (a script step; never skipped):**
   `python tools/shim/experiments/054_input_init_answer_mode.py --pre-run <app id> --screens <scratch>/054-screens.txt`
   from this plan's branch, run right before step 2. It first runs
   `target/debug/reborn-observe.exe status` of this plan's checkout (the
   repository root the script lives in) and refuses, writing nothing,
   unless that exits 0 and prints `Not armed.` with no `Armed` line and
   no `The value points to the proxy.` line (also when it cannot be
   run): then no game is started until the cause is found (a session
   left armed, or the build of step 3 above missing), and the check is
   run again. Then it reads only the `"StateFlags"` line of
   `C:\Program Files (x86)\Steam\steamapps\appmanifest_<app id>.acf`,
   appends `<app id> stateflags-before <value> <YYYY-MM-DD HH:MM:SS>`
   (local time, the format and zone `run.sh` writes to `starts.log`) to
   the screens file and prints `-> run` (exit 0) only for `4`. Anything
   else (another value, no manifest, already checked this round, a game
   not in the plan): the game is not started this round, the agent
   starts no update, download, installation or verification, and adds a
   plain request to let the official client update it under "Waiting for
   the maintainer" in `digest.md`. At plan time all three read `4`.
   Experiment 53 missed this check; here the script requires its line
   and its time (R below), so a skipped or late check leaves the game
   not decided.
2. Only after `-> run`, from the run worktree, started in the
   background with its output saved:
   `tools/shim/run.sh <app id> > <scratch>/054-run-<app id>.txt 2>&1`.
   The saved output is passed to the script with `--runlog` (G below)
   and deleted after the evaluation (outside the repository, never
   committed).
3. Wait until `<Reborn data>/shim-observe/run-live.txt` has a line
   containing `[S_API]`, then about 30 seconds more (the game still runs
   then; see experiment 53).
4. `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1 -Out <scratch>/054-shot-<app id>.png`;
   look at it, compare it with the expected first screen below, append
   one line `<app id> first-screen yes` or `<app id> first-screen no` to
   `<scratch>/054-screens.txt`, and delete the screenshot (it may show
   the account; ADR 0044). No `[S_API]` line: no screenshot and no line
   (the game is then not decided).
5. When `run.sh` has ended: the after-run screenshot (below), and the
   `run.sh` output (in `<scratch>/054-run-<app id>.txt`) noted for the
   result (`exited after ~<n>s`, or one of `game already gone before
   close request`, `STILL RUNNING`, `PROXY NOT LOADED`).

No power check: the battery answer was validated by experiment 53 and is
not what this plan tests.

**Screens file** (`--screens`): only lines of these two forms, at most
one of each per game, app IDs of the three games only (anything else,
also experiment 53's `power-after` lines and a `stateflags-before` line
without its time or with an impossible time, rejects the file and nothing
is decided):

```
<app id> stateflags-before <value> <YYYY-MM-DD HH:MM:SS>   (written by --pre-run only)
<app id> first-screen yes|no
```

**`run.sh` outputs** (`--runlog`, one per log): each file must exist, be
given once and have exactly one line `log observe-<pid>.log`, naming a log
given on the command line that no other `--runlog` file names; anything
else rejects the run and nothing is decided. Only that line and the line
`game already gone before close request` are read.

**Expected first screen** (ADR 0046: "it reaches the same screen"), as
experiment 53's result recorded it from the screenshot about 30 s after
`[S_API]`: the game's own window in front, drawn (not black, white or
frozen with a "not responding" title), no error or crash message of the
game, no dialog of the official client or of Windows, the desktop not
showing in its place, and showing:

- Baldi's Basics Classic Remastered (1712830): the game's title window
  with Play, Website and Exit.
- Chronigma (4051150): the main menu (Play Story, Settings, Credits,
  Exit).
- HoloCure - Save the Fans! (2420510): windowed intro story text.

`yes` when all of that holds; `no` otherwise (also when the window shows
a message about controllers or input that the description does not
name).

**After each `run.sh`, before the next start:** a screenshot with
`tools/shim/shot.ps1`, looked at for dialogs of the official client, the
game or Windows, and deleted once looked at (ADR 0044).

**Stop rule** (experiment 53's, unchanged): an update, a download or
any dialog at a game's launch stops that game (the run does not count,
nothing is accepted or clicked, the game is not started again this
round); any dialog of the official client (a cloud conflict, an
agreement, a purchase) stops the experiment, nothing accepted. No log
of a stopped or skipped game is passed to the script. A game that does
not close within two minutes of the close request may be ended under
ADR 0060; its log is passed and C then decides.

**Predictions** (per game, the answer-mode log against the reference;
the script's labels):

- **A (answered):** `SteamInput006` 0 is called as many times as in the
  reference (once in each), at least once; every logged call line of it
  has exactly one `answered by Reborn, not forwarded` line on its
  thread, after the call line and before its result line, and a result
  line whose lowest byte is 1 (true); no answered line without an open
  call, no shadow line and no other note of the position.
- **B1, B2, B3:** experiment 53's, with `SteamInput006` 0 as the
  answered position left out: the same set of other positions with a
  logged call line in the first 10 000 ms; per position, logged call
  lines numbered at most 50 in that window differing by at most
  max(2, 10 % of the larger); the same first-call order before the first
  delivered callback (k at least 1).
- **E (positions 3 and 6 of `SteamInput006`, over the whole log):**
  - **E1 (same calls):** each is called in the new log exactly when it
    is called in the reference, and its logged call lines numbered at
    most 50 differ by at most max(2, 10 % of the larger).
  - **E2 (results):** every logged call of 3 and 6 has exactly one
    result line on its thread, and every result of 6 is exactly 0 (all
    64 bits; 0 in every call of the three references).
  - **E3 (arguments):** per position, the set of kinds of `rdx` (zero,
    one, address-like: upper 32 bits non-zero and not all ones, other)
    is the same as in the reference.
  - **E4 (bytes at `rdx`):** every logged call of 6 has exactly one
    `after rdx->` line on its thread after its result line; every one
    shows 16 readable bytes, all zero (as in all 117 calls of
    experiment 42); no other note of 3 or 6.
- **C (normal close):** experiment 53's: the last three logged method
  calls are the same positions in the same order as in the reference,
  each with a result line, and the log ends with the last one's result
  line.
- **D (same screen):** the screens file has `<app id> first-screen yes`
  for the game (step 4 above). `no` is a mismatch; no line leaves the
  game not decided.
- **G (normal close, from `run.sh`):** the game's `run.sh` output
  (`--runlog`) has no line `game already gone before close request`.
  Such a line is a mismatch for that game (it ended before `run.sh`
  asked it to close, which C alone may not show); no `run.sh` output for
  an accepted log leaves the game not decided unless another prediction
  fails.
- **R** (condition, not a prediction): the screens file has
  `<app id> stateflags-before 4 <time>`, written by the pre-run step, and
  that time lies between `PLAN_COMMITTED` and the game's start in
  `starts.log` (`observelog.start_of` of its log; both bounds inclusive,
  to the second, as `run.sh` writes it). Any other value, no line, a
  check before the plan time or a check after the game's start (a late
  `--pre-run`) leaves the game not decided, whatever A to G show.
- **S** (survey, no verdict): positions called after the window in only
  one of the two logs.

A game **matched** when A, B1, B2, B3, E1 to E4, C, G and D match and
R holds.

**Reading, fixed beforehand:**

- **Match** (all three games matched: `experiment 54: match`):
  `InputInit` answer mode may be merged: the run branch's draft pull
  request is marked ready and merged as a follow-up with its own review
  pass (ADR 0051), with `PROGRESS.md` updated there. With `Init`
  answered, each game then reached its first screen, kept calling
  positions 3 and 6 as with the official client's `Init` (same counts,
  arguments, results and bytes at `rdx`), called the same other
  positions in its first 10 s in the same first-call order and closed
  with the same three calls. The match covers runs without a controller
  connected only (all runs of this plan): with a controller the game may
  use the input system that the official client's `Init` would have set
  up, which these runs do not test; answering `Init` with a controller
  connected needs its own experiment before anything relies on it. If
  PR #75 is merged first, its identical `READS` entry is kept once.
- **Mismatch** in any accepted log (A, B1, B2, B3, E1 to E4, C, G or D
  fails while position 0 was answered and R holds): `InputInit` stays
  shadow-only; the run branch's `ANSWERS` entry is dropped (the draft
  pull request is closed). The difference is recorded here: which
  prediction failed and which positions or kinds the script names
  (labels and kinds only, no values). A different behaviour does not
  change the confirmed meaning (experiment 13); it means the official
  client's `Init` does something the game later relies on, which a
  later plan looks at before the shim's unconditional `true`
  (`crates/shim`, `input_init`) is changed.
- **Not decided:** a rejected log or screens file (the script then
  decides nothing); a log in which position 0 has a shadow line and no
  answered line (the proxy was not built from the run branch, or the
  session was `--read-only`: a setup error, rerun); a log with calls of
  6 and no `after rdx` line (the proxy had no `READS` entry: a setup
  error, rerun); a missing or overwritten reference; a game for which R
  does not hold (also a pre-run check before the plan time or after the
  game's start), or with no D line or no `run.sh` output and no other
  mismatch; or fewer than
  three games matched without a mismatch (games skipped or stopped). The
  missing games are then run under a new plan with the same predictions;
  until all three have matched, `InputInit` stays shadow-only.

The script rejects a log given twice, a reference log given as a new
log, a log `starts.log` does not tie to one of the three games, a second
log of a game, and a log whose start is earlier than `PLAN_COMMITTED`
(left `None` until the final plan commit, so every log is rejected until
then). It prints only counts, kinds, position labels and match or
mismatch, never a register value, an address, a byte, a text or a
result value; `--pre-run` prints only the `StateFlags` number. It also
rejects the screens file when it is not given, missing, has a line of
another form (also a `stateflags-before` line without its time or with an
impossible time), names a game not in the plan or repeats a line, and the
`run.sh` outputs when one is missing, given twice, names no log or more
than one, names a log another one names, or names a log not given.
`--self-check` runs `main` on made-up logs, made-up reference logs,
made-up screens files, made-up `run.sh` outputs and a made-up
`starts.log`, and `--pre-run` on made-up manifests with a made-up
`reborn-observe status` output and clock (reborn-observe is not run), in
a temporary folder (`LOCALAPPDATA` and the manifest folder pointed
there): 102 cases with exact lines, among them `Init`
forwarded, an answered line on another thread or after the result, the
result false, left-over upper bits of `rax` (match), a shadow line or
another note as well, an answered line without a call, a call without a
result, `Init` called twice, no call of `Init`, no answer mode; for 3 and
6: 6 never called, called less often (outside and inside the tolerance),
3 only with call numbers above 50, a result of 6 not 0 or with upper
bits, a result of 3 missing or on another thread, `rdx` of 6 zero or
small once, `rdx` of 3 one once, non-zero or unreadable bytes, an after
line missing, doubled, on another thread or before the result, another
note of 3, no `READS` entry (not decided); the B and C cases of
experiment 53; a first screen not reached, no first-screen line (with
and without another mismatch), the pre-run check not done, `StateFlags`
not 4 or no manifest (with a first screen not reached: not decided),
the pre-run check before the plan time, after the game's start (also
one second after), exactly at the plan time and in the second of the
game's start (match); a game gone before the close request (mismatch;
with `StateFlags` not 4: not decided), no `run.sh` output (with and
without another mismatch), each rejection of the `run.sh` outputs;
each rejection of the screens file (also an experiment 53 power line),
plan time not set, the log checks, a game not run, a reference missing
or overwritten, a mismatch with a game not run; the pre-run step armed,
with a status that could not be run, that points to the proxy or has no
`Not armed.` line (each refused, nothing written), at 4, at 6, with no
manifest, checked twice, for a game not in the plan, with no app ID and
with no screens file, and its lines (with their times) read back; and
the command line (also `--runlog`). Every case of `main` also checks that no made-up value is
printed. A check that the self-check catches faults: with the true byte,
the ready value, the tolerance, the byte kinds, the `rdx` kinds or the
three-game rule changed, the self-check fails; so it does with either
bound of the pre-run time dropped or the start bound made strict, the
`game already gone` rule or the missing-output rule dropped, the status
check dropped or made to ignore the proxy line, or a `run.sh` output
rejection dropped (nine changes, each caught).

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 08:47:22 (commit
`a30d8e8` on `loop/plan-39-input-init-answer`). A log started earlier is
rejected, and a pre-run check written earlier does not satisfy R.

**Result of experiment 54: mismatch (D in HoloCure)** (agent runs by
the main session on 2026-12-01 after the plan time 08:47:22, proxy built
from the run branch `loop/run-54-input-init-answer` at `3b95789` (draft
pull request #95), `--pre-run` and the evaluation from the plan checkout
at `21a1a29`; no `rebornd`; logs recorded by `run.sh` with the default
wait, no input, in the plan's order and with the plan's per-game steps:
`--pre-run` printed `StateFlags 4 -> run`, `run.sh` ran in the
background, the screenshot about 30 s after the `[S_API]` line was
judged against the plan's expected first screen and deleted, and the
after-run screenshot showed no dialog and was deleted: `observe-49156`
Baldi's Basics Classic Remastered (08:50), `observe-21484` Chronigma
(08:53), `observe-56488` HoloCure - Save the Fans! (08:55); all three
closed normally after the close request). The screens file had
`first-screen yes` for Baldi's Basics (its title window) and Chronigma
(the main menu), and `first-screen no` for HoloCure: the screenshot
showed the HoloCure window entirely black, which the plan's fixed
criteria ("drawn (not black, ...)") count as `no`. No game was skipped
or stopped. Checked by the script (it prints only counts, labels and
match or mismatch):

```text
observe-49156.log (Baldi's Basics Classic Remastered) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-49156.log (Baldi's Basics Classic Remastered) B1: 36 other positions called in the first 10000 ms, 36 in the reference -> match
observe-49156.log (Baldi's Basics Classic Remastered) B2: 36 positions in both, 0 with a count outside the tolerance -> match
observe-49156.log (Baldi's Basics Classic Remastered) B3: first-call order before the first callback compared over 34 positions -> match
observe-49156.log (Baldi's Basics Classic Remastered) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 1 logged calls up to 50, called with 1 in the reference -> match
observe-49156.log (Baldi's Basics Classic Remastered) E2: SteamInput006#3 81 of 81 calls with one result line; SteamInput006#6 1 of 1 calls with one result line, 1 with the result exactly 0 -> match
observe-49156.log (Baldi's Basics Classic Remastered) E3: SteamInput006#3 rdx kinds one, zero, in the reference one, zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-49156.log (Baldi's Basics Classic Remastered) E4: 1 logged calls of SteamInput006#6, 1 with one after-rdx line on the call's thread after the result, 1 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-49156.log (Baldi's Basics Classic Remastered) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-49156.log (Baldi's Basics Classic Remastered) G: run.sh output does not say the game was already gone before the close request -> match
observe-49156.log (Baldi's Basics Classic Remastered) D: first screen reached: yes -> match
observe-49156.log (Baldi's Basics Classic Remastered) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-49156.log (Baldi's Basics Classic Remastered) S: positions after the window the same
observe-49156.log (Baldi's Basics Classic Remastered): matched
observe-21484.log (Chronigma) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-21484.log (Chronigma) B1: 33 other positions called in the first 10000 ms, 33 in the reference -> match
observe-21484.log (Chronigma) B2: 33 positions in both, 0 with a count outside the tolerance -> match
observe-21484.log (Chronigma) B3: first-call order before the first callback compared over 30 positions -> match
observe-21484.log (Chronigma) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 50 logged calls up to 50, called with 50 in the reference -> match
observe-21484.log (Chronigma) E2: SteamInput006#3 66 of 66 calls with one result line; SteamInput006#6 66 of 66 calls with one result line, 66 with the result exactly 0 -> match
observe-21484.log (Chronigma) E3: SteamInput006#3 rdx kinds zero, in the reference zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-21484.log (Chronigma) E4: 66 logged calls of SteamInput006#6, 66 with one after-rdx line on the call's thread after the result, 66 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-21484.log (Chronigma) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-21484.log (Chronigma) G: run.sh output does not say the game was already gone before the close request -> match
observe-21484.log (Chronigma) D: first screen reached: yes -> match
observe-21484.log (Chronigma) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-21484.log (Chronigma) S: positions after the window the same
observe-21484.log (Chronigma): matched
observe-56488.log (HoloCure - Save the Fans!) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-56488.log (HoloCure - Save the Fans!) B1: 16 other positions called in the first 10000 ms, 16 in the reference -> match
observe-56488.log (HoloCure - Save the Fans!) B2: 16 positions in both, 0 with a count outside the tolerance -> match
observe-56488.log (HoloCure - Save the Fans!) B3: first-call order before the first callback compared over 13 positions -> match
observe-56488.log (HoloCure - Save the Fans!) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 50 logged calls up to 50, called with 50 in the reference -> match
observe-56488.log (HoloCure - Save the Fans!) E2: SteamInput006#3 51 of 51 calls with one result line; SteamInput006#6 51 of 51 calls with one result line, 51 with the result exactly 0 -> match
observe-56488.log (HoloCure - Save the Fans!) E3: SteamInput006#3 rdx kinds one, zero, in the reference one, zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-56488.log (HoloCure - Save the Fans!) E4: 51 logged calls of SteamInput006#6, 51 with one after-rdx line on the call's thread after the result, 51 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-56488.log (HoloCure - Save the Fans!) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-56488.log (HoloCure - Save the Fans!) G: run.sh output does not say the game was already gone before the close request -> match
observe-56488.log (HoloCure - Save the Fans!) D: first screen reached: no -> MISMATCH
observe-56488.log (HoloCure - Save the Fans!) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-56488.log (HoloCure - Save the Fans!) S: positions after the window the same
observe-56488.log (HoloCure - Save the Fans!): did not match
SteamInput006 0 in answer mode: matched in 2 games, mismatch in 1, not decided in 0, not run in 0
mismatch in HoloCure - Save the Fans!: InputInit stays shadow-only (the run branch's ANSWERS entry is dropped; the difference is recorded)
experiment 54: MISMATCH
```

**Reading** (as fixed before the runs): a mismatch in an accepted log
(D in HoloCure, while position 0 was answered and R held), so
**`InputInit` stays shadow-only**: the run branch's `ANSWERS` entry is
dropped, and the draft pull request #95 is closed unmerged (by the main
session). The failed prediction is D (first screen) in HoloCure only;
A, B1, B2, B3, E1 to E4, C and G matched in HoloCure, and every
prediction matched in Baldi's Basics and Chronigma. No `status.json`
change: the meaning was confirmed by experiment 13, and this plan
claims no new meaning. The shim's unconditional `true` (`crates/shim`,
`input_init`) is not changed by this result.

**Extra observation, not part of the result** (not used for D and
recorded only as an observation): a second screenshot of HoloCure, taken
about 10 s later (08:56:17), after the `first-screen no` line had
already been written, showed the game's intro story picture and text as
normal. The black frame was therefore most likely a fade between intro
pictures. The second screenshot was deleted after looking at it
(ADR 0044). This does not change the line or the reading above.

**Notes for a later plan:** D's single-screenshot criterion is too
strict for games with fading intros (HoloCure). A repeat should fix in
advance, for example, two screenshots a few seconds apart, with `yes`
if either shows the game's content as described. Everything except D
matched in all three games, including `SteamInput006` positions 3 and 6
(E1 to E4: the same calls, results, `rdx` kinds and zero bytes at `rdx`
after 6 as with the official client's `Init`).

## Repeat of the first answer-mode run of `SteamInput006` `Init` (experiment 55)

Experiment 54 ended in a mismatch on one prediction only: D (first
screen) in HoloCure, where the single screenshot about 30 s after the
`[S_API]` line showed the game's window entirely black. Every other
prediction matched in all three games. **Experiment 54's result stands
as recorded** (mismatch; draft pull request #95 closed; `InputInit`
shadow-only); this plan does not reinterpret it. Experiment 55 repeats
experiment 54 in full, with **one change, fixed here before any run:
D is judged from two screenshots per game** instead of one.

**The change, and that it was made after seeing the result:** experiment
54's "Notes for a later plan" proposed it after the HoloCure black frame
was seen; its extra observation (a screenshot about 10 s later, not part
of the result) showed the intro story as normal, most likely a fade
between intro pictures. So this change is not blind to experiment 54's
data, and this plan says so. Why it is still not tuning to pass:

- The criterion for a screenshot is the same, word for word (experiment
  54's "Expected first screen", below): each screenshot is judged on its
  own against it. Only the sampling is widened, from one moment to two
  fixed moments (about 30 s and about 38 s after the `[S_API]` line).
- Both judgements are recorded (`first-screen-1` and `first-screen-2` in
  the screens file, both printed by the script and copied into the
  result); neither can be left out after seeing the other: a missing
  line leaves the game not decided, never matched, whatever the other
  line says.
- A game that is black, white, frozen, showing a dialog or an error at
  both moments is still a mismatch; every other prediction (A, B1 to B3,
  E1 to E4, C, G, R) is experiment 54's, unchanged, with the same
  references and tolerances.
- The second moment is fixed by `run.sh`, not by experiment 54's extra
  screenshot: 38 s is the latest time that is safely before the close
  request (timing below). That it lies near the extra screenshot's time
  (about 40 s) is known and stated here.

What the widening costs: a game that reaches its first screen only
between about 30 s and 38 s after the `[S_API]` line now passes D, where
experiment 54 would have failed it. A delay of up to 8 s in reaching the
first screen is therefore not detected by this plan; experiment 53's
references for the expected screens were judged at about 30 s. The
reverse also passes D now: a game whose first screen is right at about
30 s and that shows an error, a dialog or "not responding" at about 38 s.
Such a later change is not detected by D (C and G still check the close).

**Timing, checked against `tools/shim/run.sh` and `dbwin.ps1` at plan
time:** `run.sh` starts `dbwin.ps1 -Seconds 60 -Launch` (`CAPTURE`
default 60), whose stopwatch starts before it launches the game, so an
`[S_API]` line (the one `run.sh` takes the game's PID from) is written
less than 60 s after the capture starts; the capture ends at 60 s, then
`run.sh` waits `sleep "$WAIT"` (default 40) before its close request
(`taskkill`; the `game already gone` check runs right before it). The
close request therefore comes at least 40 s after the `[S_API]` line's
time, and both screenshots (about 30 s and at most 39 s after it) are
taken before it. The `[S_API]` line's time is the `HH:mm:ss.fff` stamp
`dbwin.ps1` writes at its start in `run-live.txt`.

**Run-only proxy branch:** as in experiment 54, the runs need a proxy
whose `ANSWERS` lists `SteamInput006` 0 (experiment 53, "How answer mode
is armed"). It is on `loop/run-55-input-init-answer` (commit `043d0f8`,
from `main` at `47f7154`, draft pull request #97, not merged before the
result): experiment 54's run commit `3b95789` (closed draft #95),
cherry-picked, with the same two changes in
`crates/shim-observe/src/proxy.rs` and only its comments changed to name
experiment 55:

- `ANSWERS` gets `("SteamInput006", 0, Shadow::InputInit)`, answered by
  `answer_input_init`, which returns `INPUT_INIT_ANSWER` (1, true), with
  a test.
- `READS` gets `("SteamInput006", 6, Read::OutputBytes("rdx"))`, the same
  entry as experiment 42 (PR #75, still open at plan time; ADR 0053),
  with a test.

Whether the `ANSWERS` entry goes to `main` is decided by the result: a
match, a follow-up merges it (draft #97 marked ready, with its own review
pass under ADR 0051); a mismatch, it is dropped (#97 closed and the
branch deleted). The OK that `ANSWERS` requires is given for these runs
only, by the main session under the maintainer's delegation of
2026-11-23 (ADR 0060). Nothing else is armed differently: `run.sh` with
`--app`, as in experiments 52 to 54.

**Unchanged from experiment 54** (its section above): what the proxy
logs in answer mode and after position 6; the references (each game's
experiment 52 log: Baldi's Basics Classic Remastered `observe-64112`
(07:09:33), Chronigma `observe-47744` (07:12:24), HoloCure - Save the
Fans! `observe-58236` (07:15:15), all 2026-12-01, pinned by name and
start in `starts.log`); the bytes at `rdx` (E4: every logged call of 6
leaves 16 readable zero bytes, as in all 117 calls of experiment 42);
the tolerances (B1 to B3 and C as in experiment 53, E1 max(2, 10 %)).
Experiment 54's own logs (`observe-49156`, `observe-21484`,
`observe-56488`) are not references and are rejected as new logs (they
started before this plan's time).

### Experiment 55 (planned 2026-12-01, before the runs)

One agent run (ADR 0044) of each game with `tools/shim/run.sh <app id>`
(default wait and capture; `NOAPP` not set) and the proxy built
(`cargo build -p reborn-shim-observe -p reborn-shim`) from
`loop/run-55-input-init-answer` at `043d0f8`, at least one minute apart
(ADR 0045), in the order Baldi's Basics Classic Remastered (1712830),
Chronigma (4051150), HoloCure - Save the Fans! (2420510): three runs,
one per game. Each game to its first screen and closed by `run.sh`'s
normal close request; no input (ADR 0049 is not used); no controller
connected; no client setting changed; the official client signed in to
the test account (`run.sh` checks it); no `rebornd`. Then
`python tools/shim/experiments/055_input_init_answer_repeat.py --screens <scratch>/055-screens.txt --runlog <scratch>/055-run-<app id>.txt ... <logs>`
from this plan's branch, with the logs `run.sh` named
(`log observe-<pid>.log`), full paths, and one `--runlog` per log: one
per game that ran, none of a game skipped or stopped.

**Before the first game** (`<scratch>` is the main session's scratch
folder, outside the repository; nothing in it is committed):

1. A separate worktree of the run branch, for example
   `git worktree add <scratch>/run-55 043d0f8`; in it
   `cargo build -p reborn-shim-observe -p reborn-shim`. Every `run.sh`
   below is started from that worktree.
2. `./target/debug/reborn-observe.exe status` (in that worktree) says not
   armed.
3. In this plan's checkout: `cargo build -p reborn-shim-observe`, so that
   `--pre-run` can run `target/debug/reborn-observe.exe status` there.
4. `<scratch>/055-screens.txt` and `<scratch>/055-run-<app id>.txt` do
   not exist yet (files of an earlier attempt, also experiment 54's, are
   moved away, never reused).

**Per game, in this order:**

1. **Pre-run check (a script step; never skipped):**
   `python tools/shim/experiments/055_input_init_answer_repeat.py --pre-run <app id> --screens <scratch>/055-screens.txt`
   from this plan's branch, right before step 2. As in experiment 54: it
   refuses, writing nothing, unless `reborn-observe status` of this
   checkout exits 0 and says `Not armed.` with no `Armed` line and no
   `The value points to the proxy.` line; then it appends
   `<app id> stateflags-before <value> <YYYY-MM-DD HH:MM:SS>` and prints
   `-> run` (exit 0) only for `4`. Anything else: the game is not started
   this round, no update, download, installation or verification is
   started, and a plain request to let the official client update it
   goes under "Waiting for the maintainer" in `digest.md`.
2. Only after `-> run`, from the run worktree, in the background with
   its output saved:
   `tools/shim/run.sh <app id> > <scratch>/055-run-<app id>.txt 2>&1`.
3. Wait until `<Reborn data>/shim-observe/run-live.txt` has a line
   containing `[S_API]`; note that line's time stamp `t`.
4. **Two screenshots, at fixed times:** at about `t` + 30 s
   `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/shot.ps1 -Out <scratch>/055-shot-<app id>-1.png`,
   and at about `t` + 38 s (not later than `t` + 39 s) the same with
   `-Out <scratch>/055-shot-<app id>-2.png`. Nothing is judged between
   them; a screenshot that could not be taken in its time is not taken
   later (its line is then missing, and the game is not decided).
   Screenshot 1 is taken no earlier than `t` + 28 s and no later than
   `t` + 33 s. The result records both offsets from `t` per game.
5. Then look at screenshot 1 alone, compare it with the expected first
   screen below and append `<app id> first-screen-1 yes` or
   `<app id> first-screen-1 no` to `<scratch>/055-screens.txt`; then
   screenshot 2 alone, the same, with `first-screen-2`. Both lines are
   written whatever the first one says. Delete both screenshots (they may
   show the account; ADR 0044). No `[S_API]` line: no screenshots and no
   lines (the game is then not decided).
6. When `run.sh` has ended: the after-run screenshot (below), and the
   `run.sh` output noted for the result (`exited after ~<n>s`, or one of
   `game already gone before close request`, `STILL RUNNING`,
   `PROXY NOT LOADED`).

No power check (experiment 54's reason).

**Screens file** (`--screens`): only lines of these three forms, at most
one of each per game, app IDs of the three games only (anything else,
also experiment 54's single `first-screen yes|no` line, a
`first-screen-3` line, experiment 53's `power-after` lines and a
`stateflags-before` line without its time or with an impossible time,
rejects the file and nothing is decided):

```
<app id> stateflags-before <value> <YYYY-MM-DD HH:MM:SS>   (written by --pre-run only)
<app id> first-screen-1 yes|no                             (screenshot about 30 s after [S_API])
<app id> first-screen-2 yes|no                             (screenshot about 38 s after [S_API])
```

**`run.sh` outputs** (`--runlog`, one per log): as in experiment 54
(each must exist, be given once and have exactly one line
`log observe-<pid>.log` naming a log given that no other `--runlog` file
names; only that line and `game already gone before close request` are
read).

**Expected first screen** (experiment 54's, unchanged; applied to each
screenshot on its own): the game's own window in front, drawn (not
black, white or frozen with a "not responding" title), no error or crash
message of the game, no dialog of the official client or of Windows,
the desktop not showing in its place, and showing:

- Baldi's Basics Classic Remastered (1712830): the game's title window
  with Play, Website and Exit.
- Chronigma (4051150): the main menu (Play Story, Settings, Credits,
  Exit).
- HoloCure - Save the Fans! (2420510): windowed intro story text.

`yes` when all of that holds; `no` otherwise (also when the window shows
a message about controllers or input that the description does not
name).

**After each `run.sh`, before the next start:** a screenshot with
`tools/shim/shot.ps1`, looked at for dialogs of the official client, the
game or Windows, and deleted once looked at (ADR 0044).

**Stop rule** (experiment 53's and 54's, unchanged): an update, a
download or any dialog at a game's launch stops that game (the run does
not count, nothing is accepted or clicked, the game is not started again
this round); any dialog of the official client stops the experiment,
nothing accepted. No log of a stopped or skipped game is passed to the
script. A game that does not close within two minutes of the close
request may be ended under ADR 0060; its log is passed and C then
decides.

**Predictions** (per game, the answer-mode log against the reference;
the script's labels): **A, B1, B2, B3, E1 to E4, C, G, R and S exactly as
in experiment 54** (its "Predictions"): A, `SteamInput006` 0 called as
often as in the reference (at least once), each call answered by Reborn
on its thread between call and result line, result true, no shadow or
other line; B1 to B3, the other positions in the first 10 000 ms (same
set, counts within max(2, 10 %), same first-call order before the first
callback); E1 to E4, positions 3 and 6 (same calls, one result each,
every result of 6 exactly 0, same `rdx` kinds, after every call of 6 one
`after rdx->` line with 16 readable zero bytes); C, the same last three
calls, each with a result, the log ending with the last one's result; G,
no `game already gone before close request` in the `run.sh` output; R,
`<app id> stateflags-before 4 <time>` with the time between
`PLAN_COMMITTED` and the game's start in `starts.log` (both inclusive,
to the second), otherwise not decided; S, a survey only. The only
changed prediction:

- **D (same screen, two screenshots):** the screens file has both
  `<app id> first-screen-1 ...` and `<app id> first-screen-2 ...`. D
  matches when at least one of them is `yes`, and is a mismatch when both
  are `no`. When either line is missing, D leaves the game not decided
  (unless another prediction fails), also when the other line is `yes`.

A game **matched** when A, B1, B2, B3, E1 to E4, C, G and D match and
R holds.

**Reading, fixed beforehand:**

- **Match** (all three games matched: `experiment 55: match`):
  `InputInit` answer mode may be merged: draft #97 is marked ready and
  merged as a follow-up with its own review pass (ADR 0051), with
  `PROGRESS.md` updated there. As in experiment 54's reading, the match
  covers runs without a controller connected only; answering `Init` with
  a controller connected needs its own experiment before anything relies
  on it. If PR #75 is merged first, its identical `READS` entry is kept
  once. The result records both screenshot lines of every game, and
  experiment 54's mismatch stays in this file as recorded.
- **Mismatch** in any accepted log (A, B1, B2, B3, E1 to E4, C, G or D
  fails while position 0 was answered and R holds): `InputInit` stays
  shadow-only; draft #97 is closed and the `ANSWERS` entry dropped. The
  difference is recorded here (labels and kinds only, no values). A
  second mismatch on D alone is not answered by widening D again: a
  later plan then looks at what the game shows, as experiment 54's
  reading says for any mismatch, before anything else is changed.
- **Not decided:** as in experiment 54 (a rejected log, screens file or
  `run.sh` output; no answer mode or no `READS` entry in a log, setup
  errors; a missing or overwritten reference; R not holding; a missing
  `first-screen-1` or `first-screen-2` line or no `run.sh` output and no
  other mismatch; fewer than three games matched without a mismatch).
  The missing games are then run under a new plan with the same
  predictions; until all three have matched, `InputInit` stays
  shadow-only.

The script is experiment 54's with only D and the screens lines changed
(and its texts naming experiment 55). It rejects a log given twice, a
reference log given as a new log, a log `starts.log` does not tie to one
of the three games, a second log of a game, and a log whose start is
earlier than `PLAN_COMMITTED` (left `None` until the final plan commit,
so every log is rejected until then). It prints only counts, kinds,
position labels, the two screenshot answers (yes, no or missing) and
match or mismatch, never a register value, an address, a byte, a text
or a result value; `--pre-run` prints only the `StateFlags` number.
`--self-check` runs `main` and `--pre-run` on made-up data in a
temporary folder as in experiment 54: 112 cases with exact lines.
These are experiment 54's 102 with the screens lines in the new form
(its case of `StateFlags` not 4 with the first screen not reached now
with both screenshots `no`: not decided; the pre-run lines read back
with both screenshot lines), its three D cases replaced by ten (one
screenshot of two `yes`, in either order: match; both `no`: mismatch;
only `first-screen-1` or only `first-screen-2`, each with `yes` and with
`no`: not decided; no screenshot line: not decided; one line missing
together with another mismatch: mismatch; both `yes` together with
another mismatch: mismatch), and three new rejections of the screens
file (experiment 54's single `first-screen yes` line, a `first-screen-3`
line, a repeated `first-screen-2` line).
A check that the self-check catches faults, run before this plan (a
copy of the script with one change at a time): with D needing both
screenshots `yes`, D decided from one line, D from only the first or
only the second screenshot, both `no` not counted as a mismatch,
experiment 54's single line or a third screenshot line accepted, or a
repeated screenshot line accepted (8 changes), and experiment 54's
kinds of change (the true byte, the ready value, the tolerance, the
byte kinds, the `rdx` kinds, the three-game rule, either bound of the
pre-run time dropped, the start bound made strict, the `game already
gone` rule, the missing-output rule, the status check dropped or made
to ignore the proxy line, a `run.sh` output rejection dropped: 14
changes), the self-check fails each time (22 of 22 caught).

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 09:21:53 (commit
`dd5cd5e`, the plan after review). A log started earlier is rejected,
and a pre-run check written earlier does not satisfy R.

**Result of experiment 55: match** (agent runs by the main session on
2026-12-01 after the plan time 09:21:53, proxy built from the run branch
`loop/run-55-input-init-answer` at `043d0f8` (draft pull request #97),
`--pre-run` and the evaluation from the plan checkout at `3ea19f7`; no
`rebornd`; logs recorded by `run.sh` with the default wait, no input, in
the plan's order and with the plan's per-game steps: `--pre-run` printed
`StateFlags 4 -> run`, `run.sh` ran in the background, the two
screenshots were taken by a timer at `t` + 30.0 s and `t` + 38.0 s after
the `[S_API]` line's time stamp `t`, each judged alone against the
plan's expected first screen and deleted, and the after-run screenshot
showed no dialog and was deleted: `observe-57728` Baldi's Basics Classic
Remastered (09:24), `observe-25040` Chronigma (09:27), `observe-55196`
HoloCure - Save the Fans! (09:30); all three closed normally after the
close request). Screenshot offsets from `t` per game: Baldi's Basics
30.0 s and 38.0 s, Chronigma 30.0 s and 38.0 s, HoloCure 30.0 s and
38.0 s. The screens file had `first-screen-1 yes` and
`first-screen-2 yes` for all three games: Baldi's Basics showed its
title window both times, Chronigma its main menu both times, HoloCure
its intro story pictures with text both times. No game was skipped or
stopped. Checked by the script (it prints only counts, labels and match
or mismatch):

```text
observe-57728.log (Baldi's Basics Classic Remastered) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-57728.log (Baldi's Basics Classic Remastered) B1: 36 other positions called in the first 10000 ms, 36 in the reference -> match
observe-57728.log (Baldi's Basics Classic Remastered) B2: 36 positions in both, 0 with a count outside the tolerance -> match
observe-57728.log (Baldi's Basics Classic Remastered) B3: first-call order before the first callback compared over 34 positions -> match
observe-57728.log (Baldi's Basics Classic Remastered) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 1 logged calls up to 50, called with 1 in the reference -> match
observe-57728.log (Baldi's Basics Classic Remastered) E2: SteamInput006#3 80 of 80 calls with one result line; SteamInput006#6 1 of 1 calls with one result line, 1 with the result exactly 0 -> match
observe-57728.log (Baldi's Basics Classic Remastered) E3: SteamInput006#3 rdx kinds one, zero, in the reference one, zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-57728.log (Baldi's Basics Classic Remastered) E4: 1 logged calls of SteamInput006#6, 1 with one after-rdx line on the call's thread after the result, 1 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-57728.log (Baldi's Basics Classic Remastered) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-57728.log (Baldi's Basics Classic Remastered) G: run.sh output does not say the game was already gone before the close request -> match
observe-57728.log (Baldi's Basics Classic Remastered) D: first-screen-1 yes, first-screen-2 yes; first screen reached: yes -> match
observe-57728.log (Baldi's Basics Classic Remastered) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-57728.log (Baldi's Basics Classic Remastered) S: positions after the window the same
observe-57728.log (Baldi's Basics Classic Remastered): matched
observe-25040.log (Chronigma) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-25040.log (Chronigma) B1: 33 other positions called in the first 10000 ms, 33 in the reference -> match
observe-25040.log (Chronigma) B2: 33 positions in both, 0 with a count outside the tolerance -> match
observe-25040.log (Chronigma) B3: first-call order before the first callback compared over 30 positions -> match
observe-25040.log (Chronigma) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 50 logged calls up to 50, called with 50 in the reference -> match
observe-25040.log (Chronigma) E2: SteamInput006#3 66 of 66 calls with one result line; SteamInput006#6 66 of 66 calls with one result line, 66 with the result exactly 0 -> match
observe-25040.log (Chronigma) E3: SteamInput006#3 rdx kinds zero, in the reference zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-25040.log (Chronigma) E4: 66 logged calls of SteamInput006#6, 66 with one after-rdx line on the call's thread after the result, 66 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-25040.log (Chronigma) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-25040.log (Chronigma) G: run.sh output does not say the game was already gone before the close request -> match
observe-25040.log (Chronigma) D: first-screen-1 yes, first-screen-2 yes; first screen reached: yes -> match
observe-25040.log (Chronigma) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-25040.log (Chronigma) S: positions after the window the same
observe-25040.log (Chronigma): matched
observe-55196.log (HoloCure - Save the Fans!) A: 1 logged calls of SteamInput006 0, 1 in the reference, 1 with one answered line on the call's thread, 1 with a result line, 1 answered between call and result, 1 with the result true, 0 answered lines without a call, 0 shadow lines, 0 other lines -> match
observe-55196.log (HoloCure - Save the Fans!) B1: 16 other positions called in the first 10000 ms, 16 in the reference -> match
observe-55196.log (HoloCure - Save the Fans!) B2: 16 positions in both, 0 with a count outside the tolerance -> match
observe-55196.log (HoloCure - Save the Fans!) B3: first-call order before the first callback compared over 13 positions -> match
observe-55196.log (HoloCure - Save the Fans!) E1: SteamInput006#3 called with 50 logged calls up to 50, called with 50 in the reference; SteamInput006#6 called with 50 logged calls up to 50, called with 50 in the reference -> match
observe-55196.log (HoloCure - Save the Fans!) E2: SteamInput006#3 51 of 51 calls with one result line; SteamInput006#6 51 of 51 calls with one result line, 51 with the result exactly 0 -> match
observe-55196.log (HoloCure - Save the Fans!) E3: SteamInput006#3 rdx kinds one, zero, in the reference one, zero; SteamInput006#6 rdx kinds address-like, in the reference address-like -> match
observe-55196.log (HoloCure - Save the Fans!) E4: 51 logged calls of SteamInput006#6, 51 with one after-rdx line on the call's thread after the result, 51 with 16 zero bytes, 0 with non-zero bytes, 0 not readable, 0 other lines of positions 3 and 6 -> match
observe-55196.log (HoloCure - Save the Fans!) C: last three calls the same as the reference's, 3 of 3 with a result line, log ends with the last result -> match
observe-55196.log (HoloCure - Save the Fans!) G: run.sh output does not say the game was already gone before the close request -> match
observe-55196.log (HoloCure - Save the Fans!) D: first-screen-1 yes, first-screen-2 yes; first screen reached: yes -> match
observe-55196.log (HoloCure - Save the Fans!) R: StateFlags 4, checked after the plan commit and not after the game's start
observe-55196.log (HoloCure - Save the Fans!) S: positions after the window the same
observe-55196.log (HoloCure - Save the Fans!): matched
SteamInput006 0 in answer mode: matched in 3 games, mismatch in 0, not decided in 0, not run in 0
InputInit answer mode may be merged (SteamInput006 0; follow-up pull request with a review pass)
experiment 55: match
```

**Reading** (as fixed before the runs): all three games matched, so
**`InputInit` answer mode may be merged**: the answer mode for
`SteamInput006` 0 (`Init`) in the proxy goes in through the follow-up
pull request #97 (marked ready, merged after its own review pass,
ADR 0051), with `PROGRESS.md` updated there. The match covers runs
without a controller connected only; answering `Init` with a controller
connected needs its own experiment before anything relies on it.
Experiment 54's mismatch stays in this file as recorded. No
`status.json` change: the meaning was confirmed by experiment 13, and
this plan claims no new meaning. The shim's unconditional `true`
(`crates/shim`, `input_init`) is not changed by this result.

## A third caller of `GetCurrentGameLanguage` (experiment 56)

Experiment 52 matched the proxy's `GameLanguage` shadow entry
(`STEAMAPPS_INTERFACE_VERSION008` 4, `GetCurrentGameLanguage`,
experiment 41) in its only two recorded callers, Fallout Shelter
(588430) and Linsips (4301370). LOOP.md step 7 asks for three games
before answer mode, and experiment 52's reading says a third caller has
to be recorded first and run with the same predictions under a later
plan. This plan does that. No new meaning is claimed; the meaning is
confirmed already.

### Which games (2026-12-01)

**Installed games first.** The local app manifests
(`C:\Program Files (x86)\Steam\steamapps\appmanifest_*.acf`; only the
`appid`, `name`, `installdir`, `StateFlags` and `LastOwner` lines were
looked at, and `LastOwner` only compared with that of Linsips, a known
test-account game, never printed) list eleven installed games at
`StateFlags` 4 that the test account owns and that are not in
`tools/shim/games.json`. None is a candidate:

- 32-bit (only `steam_api.dll` in the game folder, checked again
  today; M5): Super Jigsaw Puzzle: Generations (1036950), SCP –
  Containment Breach (2178380), Travellin Cats in Paris (2313250),
  Katawa Shoujo (3068300), Higurashi When They Cry Hou - Ch.1 (310360),
  Life is Strange (319630), Nonogram - Master's Legacy (742500),
  Coloring Pixels (897330), Cube Escape: Paradox (909080);
- How Fish Is Made (1854430): `steam_api64.dll`, but it loaded no Steam
  library up to its menu (`m4-games.md`);
- Zaccaria Pinball (444930): `steam_api64.dll`, but in experiment 35
  the official client reported that it could not be started (error 51)
  and the game made no interface method call; that plan did not repeat
  it because the cause is not known, and nothing has changed since.

The other installed manifests have a different `LastOwner` (games of
another account; ADR 0044 allows only games the test account owns) or
are tools or Valve's test app (Spacewar, 480).

**So the candidates are free games to add** (decided by the agent under
the maintainer's delegation of 2026-11-23, ADR 0060; ADR 0044 and 0052
allow adding free games that an experiment planned here needs, at most
50 a day). From `recording-candidates.md` (store pages read on
2026-11-22), the games not in `games.json` whose page says 64-bit and
names no EULA, third-party account or anti-cheat, preferring games with
many interface languages (a hint that the game asks for the language,
not a source that it calls position 4; that shows only in the log):

| Order | App | Name | Store page (2026-11-22) | Min. disk |
| --- | --- | --- | --- | --- |
| 1 | 2398450 | Classic Marathon | Workshop, Steam Cloud, Achievements; online co-op and PvP (run single-player only) | 100 MB, 64-bit |
| 2 | 599390 | Battle for Wesnoth | Steam Cloud, 16 languages; online PvP (run single-player only) | 800 MB, 64-bit |
| 3 | 1902490 | Aperture Desk Job | 28 languages, Source 2 engine | 4 GB, 64-bit |
| 4 | 1653970 | Jigsaw Puzzle Dreams | Workshop, Steam Cloud, 6 paid DLC, online co-op | 4 GB, 64-bit |
| 5 | 2093940 | vivid/stasis | Steam Leaderboards, Steam Cloud, Achievements | 4 GB, 64-bit |

Left out: Picross Touch and Simutrans (EULA: the agent never accepts an
agreement, ADR 0060), Quaver (third-party account), McOsu and Emily is
Away (64-bit not stated; Emily is Away likely 32-bit), Zaccaria Pinball
(above). vivid/stasis failed to install with a connection time-out in
experiment 35; that was a network error, not a dialog asking for
anything, so it is tried once more, but **last**: an install error
notice is left alone (never clicked), and while it stays open no
further install or start may follow, so vivid/stasis is installed and
run only after the other four have run (step 5). Whether any of the
five starts without input, a launcher or a first-run window is not
known (no source); order 1 and 2 are the smallest downloads. Classic
Marathon and Battle for Wesnoth are open-source games: their source is
**not** read and is no source for the shim (red line 6,
`recording-candidates.md`).

**ADRs.** ADR 0044 (with 0045, 0049, 0052 and 0060) allows the runs and
adding free games for an experiment planned here; ADR 0056 decision 3
lets recordings of games outside the M4 list count in `coverage.md` and
`gaps.md` and enter `games.json` as extra entries. No new ADR is needed.
M4's list (`m4-games.md`) does not change.

**`rebornd` is not needed:** `Shadow::GameLanguage` compares with
`reborn_language`, which reads the `UserConfig` language of the game's
app manifest in the proxy itself (experiment 52). `rebornd` is not
started; the account-data entries then log `shadow: ...` notes, which
the script counts in its survey line only.

### Experiment 56 (planned 2026-12-01, before the runs)

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`,
proxy built from it with `cargo build -p reborn-shim-observe`; the
`GameLanguage` shadow code is the one on `main`):

1. Check: the official client runs and is signed in to the test account;
   no game runs; `target/debug/reborn-observe.exe status` says not armed.
2. Candidates 1 to 4 (Classic Marathon, Battle for Wesnoth, Aperture
   Desk Job, Jigsaw Puzzle Dreams), in the order of the table, all four
   installs first: read the store page once (price free, size as above
   and at most 10 GB), add the free license with the store page's
   button, then `steam://install/<app id>` with the default folder
   (ADR 0044). If the official client shows any agreement, payment,
   account or Windows administrator dialog while adding or installing,
   that candidate is **dropped**: nothing is accepted or clicked, and no
   further install or game start (no other candidate, no run) follows
   while a dialog of the official client or Windows stays open. An
   install that fails with an error notice drops that candidate too
   (the notice is left alone; experiment 35's deviation is not
   repeated). After the download, search the whole game folder
   recursively for `steam_api64.dll` and `steam_api.dll`; a game whose
   folder has only `steam_api.dll` is **dropped** as 32-bit (M5; the
   proxy is 64-bit only). Then read its `StateFlags` (only that line);
   only `4` is run.
3. `tools/shim/run.sh <app id>` (default wait; `NOAPP` not set, so
   `run.sh` arms with `--app`, which shadow mode needs) for each kept
   candidate of 1 to 4, in the order of the table, one run each;
   `run.sh` keeps the one-minute gap (ADR 0052). **No input** is sent
   to any game (ADR 0049 is not used): only the start, the wait and the
   normal close request.
4. **After each `run.sh`, before the next start or install:** a
   screenshot with `tools/shim/shot.ps1`, looked at for dialogs of the
   official client, the game or Windows, and deleted once looked at
   (ADR 0044).
5. **vivid/stasis (order 5) last**, only after the runs of step 3 and
   their screenshots are done and the experiment was not stopped: its
   install exactly as in step 2 (same checks and drop rules), then, if
   kept, its run as in step 3 and its screenshot as in step 4. If its
   install fails again with an error notice, it is dropped and the
   notice is left open; nothing else is started after it.
6. `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`). Then
   `python tools/shim/experiments/056_language_third_caller.py <logs>`
   with the logs `run.sh` named (`log observe-<pid>.log`), full paths:
   one per game that ran, none of a game dropped or stopped. This step
   also follows a stop or a dialog left open; it starts no game.

**Waiting for the maintainer** (`digest.md`, one entry for this
experiment after step 6): every candidate dropped at install in step 2
or 5, with the kind of dialog or notice (agreement, payment, account,
Windows administrator prompt, install error, 32-bit); every game
stopped at launch by an agreement, an account question or a Windows
administrator prompt (for example a UAC prompt of a redistributable
installer at first launch); and any dialog of the official client that
stopped the experiment. Each is left as it was; the maintainer decides.
A game that did not start is listed there only as "not run".

**Stop rules** (ADR 0044 as amended by ADR 0060, LOOP.md "Stop and ask
the maintainer"):

- A window **of the game** or **of Windows** that waits for input at a
  game's launch (an EULA, agreement, consent, account sign-in or linking
  screen of the game, a launcher, a settings or first-run window, a
  Windows administrator (UAC) prompt, for example of a redistributable
  installer at first launch, or any other such window) is a **stop for
  that game**: it is not accepted, clicked or answered, the run does
  not count, its log is not given to the script, and the game is not
  started again this round. An agreement, an account question or a
  Windows administrator prompt goes under "Waiting for the maintainer"
  (above).
- A dialog **of the official client** at a game's launch (its EULA or
  agreement dialog before the game starts included) is not a stop for
  that game only: it **stops the whole experiment**, as below.
- A game that does not start, crashes before the close request or gives
  `no S_API line seen` **does not count** and is not repeated.
- Any dialog of the official client at launch or during a run (a cloud
  conflict, an agreement, a purchase, an error notice) **stops the
  whole experiment**: no further install or game start, nothing is
  accepted or clicked, the game's run does not count, and the logs of
  games already run are still evaluated (step 6).
- A game that does not close within two minutes of the close request
  may be ended under ADR 0060; its log counts if the predictions can be
  read from it.
- A rate limit or warning from Valve: no further start (ADR 0052).

**Predictions** (per log; the script's labels):

- **R** (survey): the number of interface method lines. A log with none
  (the game loaded the proxy but called no interface method) is no
  recording and not a caller.
- **S0** (survey, no verdict): the calls per position of every
  `STEAMAPPS_INTERFACE_VERSION…` interface, and whether the game calls
  `STEAMAPPS_INTERFACE_VERSION008` 4 at all (a **caller**). A call of
  position 4 of another `…VERSION` is not counted as a caller (another
  version's table may differ).
- For every **caller**, as in experiment 52:
  - **A:** every logged call of 008 4 has a result line; every logged
    call has exactly one shadow line, on the thread of its call line and
    after its result line; no shadow line of 008 4 without a call line.
  - **B:** every shadow note of 008 4 is of kind match (at least one
    note); zero mismatch, zero no comparison, zero other.
- **S** (survey, no verdict): the kinds of the shadow notes of every
  other position.

A non-caller with a shadow line of 008 4 fails A (a proxy fault). A
caller **has matched** when A and B match in its log.

**Reading, fixed beforehand:**

- **At least one new caller matched and every new caller matched:**
  with Fallout Shelter and Linsips (experiment 52) `GameLanguage` has
  matched in 2 + m games under plans, so the three-game condition of
  LOOP.md step 7 is met. Answer mode for `STEAMAPPS_INTERFACE_VERSION008`
  4 in the proxy (`ANSWERS`, with a test) may then follow as a
  **separate pull request** with its own review pass (ADR 0051), and
  its first answer-mode run is itself an experiment planned like 53 and
  55 (ADR 0046). Not part of this plan. `experiment 56: match`.
- **A shadow mismatch in any new caller:** Reborn's answer differs from
  the official client's there; the entry stays shadow-only, answer mode
  off, and assumption A3 of experiment 41 (the manifest's `UserConfig`
  language is what the client answers) is questioned; a follow-up looks
  at that game's calls first. The values are not written here.
  `experiment 56: MISMATCH`.
- **A caller without a valid comparison** (A or B failed without a
  mismatch note: a missing, doubled, misplaced or other-thread shadow
  line, `shadow: no app ID given` (a setup error) or `no Reborn answer,
  <why>`): a proxy fault or setup error to fix first; the three-game
  condition is not judged. `experiment 56: MISMATCH`.
- **No new caller** among the games that ran (or none ran): the
  condition stays unmet at two games, the entry stays shadow-only; a
  later plan needs other games. `experiment 56: no third caller`.
- Games dropped, stopped or not started are listed as "not run" and do
  not change the reading.

**`games.json`:** after the evaluation, every game whose log the script
accepted and that has at least one interface method line (the script's
`recorded` line) is added to `tools/shim/games.json` as an extra entry
(ADR 0056 decision 3), in the existing form `[code, name, app ID, log,
"agent"]`, with that run's log as its reference log; codes `MA`, `BW`,
`AD`, `JD`, `VS` in table order. Callers and non-callers alike (the
recording is what counts). Then `python tools/shim/coverage.py`
regenerates `coverage.md` and `gaps.md` (never edited by hand). A game
not run, or with no interface method call, is not added.

**Script:** `tools/shim/experiments/056_language_third_caller.py`. It
rejects a log given twice, a log `starts.log` does not tie to one of the
five games (Fallout Shelter's and Linsips' logs included), a second log
of a game, and a log whose start is earlier than `PLAN_COMMITTED` (left
`None` until the final plan commit, so every log is rejected until
then); a rejected log means nothing is decided. It prints only counts,
kinds, interface names, positions and match or mismatch, never a
language text, a note's values, an address or a register value.
`--self-check` runs `main` on made-up logs and a made-up `starts.log` in
a temporary folder (`LOCALAPPDATA` pointed there): 27 cases with exact
lines, among them plan time not set, a log given twice, a game of
experiment 52, a second log of a game, a log started too early, a log
missing from `starts.log`, one caller among non-callers and a log
without method calls, no caller, position 4 of another Apps version,
no game run, games not run, a mismatch note, the "no text" mismatch, a
match and a mismatch in one log, a missing shadow line, two shadow
lines, a shadow line on another thread or before the result, a call
without a result, a shadow line without a call (with and without
calls), both no comparison notes, an other note, a mismatch and a
broken caller beside a match, the survey of other notes, and a check
that no made-up value or text is printed. The parser was also tried on
experiment 52's Fallout Shelter and Linsips logs (`observe-62324`,
`observe-66708`, under a made-up game label, counts only): both read as
one call of 008 4 with A and B matching; that is a tool check, not
evidence.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): 2026-12-01 09:56:49 (commit
`e4bcc0b`, the plan after review). A log started earlier is rejected.

**Result of experiment 56: no third caller (stopped at Aperture Desk
Job)** (agent runs by the main session on 2026-12-01 after the plan time
09:56:49, proxy built from this plan's branch at `851e954`; no
`rebornd`: the arm printed "No shadow session (cannot reach
rebornd…)", which the `GameLanguage` shadow does not need, as planned):

- **Step 1:** the official client ran signed in to the test account
  (`check_account.py` ok); not armed.
- **Step 2 (installs):** for each candidate the official client's store
  page showed "Free" or "Free To Play" and "Add to Library"; the agent
  clicked "Add to Library", the client confirmed that the game had been
  added to the account, the agent clicked OK on that confirmation (a
  third click that ADR 0044 does not name; the main session treated it
  as part of the add flow, decided under ADR 0060), then
  `steam://install/<app id>`; the install dialog showed the size and the
  default drive and the agent clicked Install. No agreement, payment,
  account or Windows administrator dialog appeared. Clicks were only in
  the store's add button, the add confirmation and the install dialog
  (ADR 0044).
  - Classic Marathon (2398450): 50.95 MB, `steam_api64.dll`,
    `StateFlags` 4: kept.
  - Battle for Wesnoth (599390): about 677 MB, `StateFlags` 4, but **no
    `steam_api64.dll` or `steam_api.dll` anywhere in the game folder**:
    dropped. The plan named only the 32-bit case (`steam_api.dll`
    alone); a game without any Steam API library cannot load the proxy
    and gives no recording, so it was dropped the same way.
  - Aperture Desk Job (1902490): 4.33 GB, `steam_api64.dll`,
    `StateFlags` 4: kept.
  - Jigsaw Puzzle Dreams (1653970): 2.65 GB, `steam_api64.dll`,
    `StateFlags` 4: kept.
- **Step 3 (runs, no input):**
  - Classic Marathon, `observe-27520` (10:07): the proxy loaded; the
    game did not close within two minutes of the close request and was
    ended under ADR 0060 (the process "Classic Marathon Launcher" with
    `/F`, the process "Classic Marathon Steam" with a normal close
    request). The screenshot afterwards showed no dialog. The log counts
    (the plan's stop rule for a game ended under ADR 0060).
  - Aperture Desk Job (10:10): at launch the **official client showed a
    dialog "Grab your controller!"** (the game requires a controller;
    buttons Cancel and OK). `run.sh` saw no `[S_API]` line and no game
    process. A dialog of the official client at launch stops the whole
    experiment (stop rules): nothing was clicked, the dialog was left
    open, the run does not count.
  - Jigsaw Puzzle Dreams: not run (stopped). vivid/stasis (step 5):
    never added or installed, not run (stopped).
- **Step 6:** not armed; the script was run on `observe-27520` only.

Checked by the script (it prints only counts, kinds, interface names,
positions and match or mismatch):

```text
observe-27520.log (Classic Marathon) R: 430 interface method lines
observe-27520.log (Classic Marathon) S0: Apps calls {'STEAMAPPS_INTERFACE_VERSION008#18': 1}; does not call STEAMAPPS_INTERFACE_VERSION008 4
observe-27520.log (Classic Marathon) S: other shadow notes: SteamUser023#2 {'no comparison': 2}
observe-27520.log (Classic Marathon): not a caller
Battle for Wesnoth: no log given, not run this round
Aperture Desk Job: no log given, not run this round
Jigsaw Puzzle Dreams: no log given, not run this round
vivid/stasis: no log given, not run this round
survey: run 1 of 5 games; callers of STEAMAPPS_INTERFACE_VERSION008 4: none; not callers: Classic Marathon; no interface method calls: none; not run: Battle for Wesnoth, Aperture Desk Job, Jigsaw Puzzle Dreams, vivid/stasis
recorded (extra entries for games.json after the evaluation): Classic Marathon
GameLanguage (STEAMAPPS_INTERFACE_VERSION008 4): 0 new callers, matched in 0, shadow mismatch in 0, no valid comparison in 0; with experiment 52 matched in 2 games
GameLanguage: no third caller this round; three-game condition not met (2 games)
experiment 56: no third caller
```

**Reading** (as fixed before the runs): **no new caller** among the
games that ran. Classic Marathon calls `STEAMAPPS_INTERFACE_VERSION008`
only at position 18, not at 4. The three-game condition of LOOP.md
step 7 stays unmet at two games (Fallout Shelter and Linsips,
experiment 52); the `GameLanguage` entry stays shadow-only, answer mode
off. A later plan needs other games. Battle for Wesnoth, Aperture Desk
Job, Jigsaw Puzzle Dreams and vivid/stasis are "not run" and do not
change the reading. Aperture Desk Job needs a controller to start, so
it is unsuitable for runs without input; later plans skip it. Jigsaw
Puzzle Dreams is installed and was not run; a later plan may name it.

**`games.json`:** Classic Marathon (the script's `recorded` line) is
added as the extra entry `MA` with `observe-27520.log` as its reference
log (ADR 0056 decision 3); `coverage.py` regenerated `coverage.md` and
`gaps.md` (228 positions recorded with the games outside the M4 list,
168 confirmed, 60 open; the M4 games alone unchanged at 205 and 158).
No `status.json` change: no meaning is claimed.

## Second round for The Thief (experiments 48 and 51, fixed before the runs)

On 2026-12-01 (morning) The Thief, the Witch, the Toad, and the Mushroom.
(2233770) has `StateFlags` 4; the update that kept it out of both
experiments is done (the maintainer checked; no update was started by the
agent). Both plans said only that the game is "not run this round". This
addendum, committed before any run, fixes a second round with the plans'
own predictions, scripts and readings, unchanged:

- **Experiment 48, 022 part:** one run of 2233770 exactly as the plan's
  steps (pre-run `StateFlags` check, `rebornd` started and signed in with
  the stored login, status count 1 before and after, `run.sh 2233770 60`,
  screenshot for dialogs, shutdown). The script is given the two 021 logs
  of the first round (`observe-39144`, `observe-7888`, both after the plan
  time) and the new 022 log. The reading for 021 stays as recorded; the
  reading for 022 is the plan's for that version.
- **Experiment 51, positions 10, 18, 26:** two runs of 2233770 as the
  plan's steps (pre-run check, `run.sh` in the background, after-run
  screenshot), at least one minute apart. The script is given the four
  logs of the first round (Fallout Shelter `observe-24804`,
  `observe-61784`; One's Own Exile `observe-51096`, `observe-57520`) and
  the two new logs. The readings for 4, 17 and 23 stay as recorded.
- Harmless dialogs of the official client (an information or controller
  hint with only OK, Cancel or close) may now be closed by the agent
  (maintainer, 2026-12-01; ADR 0070 being written); such a run does not
  count. Agreements, payments, account or administrator prompts stay a
  stop.
- Order: experiment 48's run first (it needs `rebornd`), then `rebornd`
  shut down, then experiment 51's two runs.

**Round 2, experiment 48: 022 not decided — the game now calls
`SteamUser023`** (agent run by the main session on 2026-12-01 after this
addendum, committed at 11:05:37, with binaries built from the plan branch
at `d6c1431`).

- **Pre-run check:** `StateFlags` of 2233770 read `4`; the official
  client's account check (`check_account.py`) printed ok.
- **`rebornd`:** its own instance, signed in with the stored login; the
  status count printed `1` before and after the run; none of the three
  lines of the per-run check in its log; shut down after the run;
  `reborn-observe` not armed.
- **The Thief, the Witch, the Toad, and the Mushroom. (2233770):**
  `run.sh 2233770 60` gave `observe-22872` (11:06); `run.sh` showed
  "shadow session registered", the game loaded the proxy and closed
  normally after the close request. The screenshot after the run showed
  no dialog (the game's library page in the official client showed an
  inline consent panel about anonymous framerate data; it is not a dialog
  and was left untouched). No input.

Script output (`048_steam_id_021_022.py`, given the two 021 logs of the
first round, `observe-39144` and `observe-7888`, and the new log): the
lines of the new log and the summary, as printed. The 021 lines are the
same as in the first round's result above.

```text
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) S: calls of position 2 {'SteamUser023': 1}
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) A1: 0 calls of SteamUser022 #2 with a result line -> MISMATCH
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) R: 1 of 1 calls returned the address rdx held -> match
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) B1: 1 of 1 calls with exactly one shadow line after the result on the same thread, 0 shadow lines without a call, 0 calls without a result line -> match
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) C1: shadow notes {'match': 1} -> match
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) A2: 0 callbacks 0x44d, 0 with payload size 24 -> MISMATCH
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) B2: 0 of 0 callbacks with exactly one bytes 12..20 line, 0 lines without a callback -> MISMATCH
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) C2: bytes 12..20 notes {} -> MISMATCH
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) G: bytes 4..8 zero in 0 of 0 callbacks (0 without 24 logged bytes) -> MISMATCH
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.) Z: bytes 20..24 per callback []; all equal: n/a (fewer than two)
observe-22872.log (The Thief, the Witch, the Toad, and the Mushroom.): SteamUser part MISMATCH, 0x44d part MISMATCH
SteamUser part: MISMATCH
0x44d part: MISMATCH
experiment 48: MISMATCH
SteamUser021 position 2: GetSteamID (experiment 48, under A1)
SteamUser022 position 2: stays candidate GetSteamID
```

**Reading, as fixed beforehand.**

- **`SteamUser021`:** stays as recorded in the first round (confirmed,
  "`GetSteamID` (experiment 48, under A1)"); the script printed the same
  line from the same two logs.
- **`SteamUser022`: not decided, stays "candidate `GetSteamID`".** A1
  mismatched because the game made no call of `SteamUser022` at all: S
  shows its one position 2 call on **`SteamUser023`**. The update the
  game received between the rounds changed the `SteamUser` version it
  asks for from 022 to 023. This round cannot decide 022.
- **The `SteamUser023` call is no new confirmation.** `SteamUser023`
  position 2 is already confirmed by experiment 38. R, B1 and C1 matched
  on this call too (it returned the address `rdx` held, and the 8 bytes
  there were the account's Steam ID as `rebornd` has it, compared by
  SHA-256 only, ADR 0063). The plan fixed no reading for 023, so this is
  recorded as an observation and nothing changes for 023.
- **The 0x44d part:** no 0x44d callback came in this run, so A2, B2, C2
  and G mismatch for lack of anything to check; no payload contradicted
  the first round's reading. It changes nothing.
- **What is left for 022:** the coverage table still counts
  `SteamUser022` from The Thief's reference run (`observe-30208`,
  2026-11-21, the game's older version). That is the only recorded
  caller of 022, and the game in its current version calls
  `SteamUser023` instead; no other game in `games.json` asks for 022.
  Deciding 022 needs a recorded game that still calls it.

**Round 2, experiment 51: match (18 confirmed; 10, 26 narrowed)** (agent
runs by the main session on 2026-12-01 after this addendum, committed at
11:05:37, proxy built from the plan branch at `52cba01`; no `rebornd`,
`reborn-observe` not armed).

- **Pre-run check:** `StateFlags` of 2233770 read `4`.
- **Runs:** `run.sh 2233770` twice, more than a minute apart:
  `observe-67400` (11:09) and `observe-25612` (11:12). Both loaded the
  proxy and closed normally after the close request; the screenshot after
  each run showed no dialog. No input.

Script output (`051_utils_batch.py`, given the four logs of the first
round and the two new logs), as printed:

```text
observe-24804.log (Fallout Shelter) F4a: 3 calls of 4, 3 returned, 3 with a 64-bit result, 3 with exactly one read note -> match
observe-24804.log (Fallout Shelter) F4b: kinds {'two letters': 3}, all texts the same: yes -> match
observe-24804.log (Fallout Shelter) F17: 1 calls of 17, 1 returned, 1 results exactly 1 -> match
observe-61784.log (Fallout Shelter) F4a: 3 calls of 4, 3 returned, 3 with a 64-bit result, 3 with exactly one read note -> match
observe-61784.log (Fallout Shelter) F4b: kinds {'two letters': 3}, all texts the same: yes -> match
observe-61784.log (Fallout Shelter) F17: 1 calls of 17, 1 returned, 1 results exactly 1 -> match
observe-51096.log (One's Own Exile) O23a: 1 calls of 23, 1 returned, 1 with a 64-bit result, 1 with exactly one read note -> match
observe-51096.log (One's Own Exile) O23b: kinds {'word': 1}, all texts the same: yes -> match
observe-57520.log (One's Own Exile) O23a: 1 calls of 23, 1 returned, 1 with a 64-bit result, 1 with exactly one read note -> match
observe-57520.log (One's Own Exile) O23b: kinds {'word': 1}, all texts the same: yes -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) T10a: 1 calls of 10, 1 returned, 1 with exactly one read note -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) T10b: kinds {'none': 1} -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) T18a: 50 calls of 18, 50 returned, 50 with the upper 32 bits zero and a low byte of 0 or 1 -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) T18b: 2 falls, 1 rises -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) S18: 2 true, 48 false, first true, median interval 35 ms
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) T26a: 1 calls of 26, 1 returned, 1 results 0, 1 with exactly one Executable note -> match
observe-67400.log (The Thief, the Witch, the Toad, and the Mushroom.) S26: Executable notes {'not executable': 1}
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) T10a: 1 calls of 10, 1 returned, 1 with exactly one read note -> match
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) T10b: kinds {'none': 1} -> match
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) T18a: 50 calls of 18, 50 returned, 50 with the upper 32 bits zero and a low byte of 0 or 1 -> match
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) T18b: 2 falls, 1 rises -> match
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) S18: 24 true, 26 false, first true, median interval 36 ms
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) T26a: 1 calls of 26, 1 returned, 1 results 0, 1 with exactly one Executable note -> match
observe-25612.log (The Thief, the Witch, the Toad, and the Mushroom.) S26: Executable notes {'not executable': 1}
R4: the texts of position 4 are the same in both logs: yes -> match
R23: the texts of position 23 are the same in both logs: yes -> match
X: position 4 ['two letters'], position 23 ['word'] -> match
SteamUtils010 position 4: GetIPCountry (experiment 51, under A1)
SteamUtils010 position 23: GetSteamUILanguage (experiment 51, under A1)
SteamUtils010 position 10: narrowed: SetOverlayNotificationPosition, SetGameLauncherMode, SetVRHeadsetStreamingEnabled, SetOverlayNotificationInset or StartVRDashboard (experiment 51)
SteamUtils010 position 18: BOverlayNeedsPresent (experiment 51, under A1 to A3)
SteamUtils010 position 17: narrowed: InitFilterText, IsOverlayEnabled, GetConnectedUniverse, GetSteamHardwareDefaultConfig or a void call with a leftover 1 (experiment 51, no separating experiment)
SteamUtils010 position 26: narrowed: a function giving 0, false or nothing; SetWarningMessageHook ruled out (experiment 51)
experiment 51: match
```

**Reading** (as fixed before the runs, per position):

- **18: confirmed, `BOverlayNeedsPresent`** (experiment 51, under A1 to
  A4). T18a and T18b matched in both logs: 50 calls per run, every
  result a `bool` 0 or 1 with the upper 32 bits zero, falling and rising
  within each run (S18: about every 35 ms, close to the page's 33 Hz; not
  used as proof). The script's line names A1 to A3; the plan's reading
  above names A1 to A4, and A4 is used in the elimination for 18
  (`GetCurrentBatteryPower` and the image and call-result functions), so
  this file and `status.json` carry the plan's wider tag.
- **10: narrowed** to `SetOverlayNotificationPosition`,
  `SetGameLauncherMode`, `SetVRHeadsetStreamingEnabled`,
  `SetOverlayNotificationInset` or `StartVRDashboard` (experiment 51).
  T10a and T10b matched in both logs: the one call per run left no text
  in `rax`. Nothing in this experiment separates the five `void` calls
  (no separating experiment).
- **26: narrowed** to the functions that give 0, false or nothing;
  `SetWarningMessageHook` ruled out, because every `Executable` note
  said `not executable` (experiment 51; no separating experiment for the
  rest, as for 34).
- **4, 17 and 23:** not re-decided (the same four logs; the script
  printed the same F, O, R and X lines). The plan's reading for 17 lists
  `BOverlayNeedsPresent` only "unless 18 is confirmed in the same
  evaluation" (A4, one function per position); 18 is confirmed in this
  evaluation, so `BOverlayNeedsPresent` drops out of 17's list, as the
  script printed. 17 stays narrowed to `InitFilterText`,
  `IsOverlayEnabled`, `GetConnectedUniverse`,
  `GetSteamHardwareDefaultConfig` or a `void` call with a leftover 1,
  with no separating experiment.

**Shim answers (LOOP step 7):** none in this iteration.
`BOverlayNeedsPresent` asks whether the official client's overlay needs
a present call; Reborn has no overlay, and what the shim answers there is
left for a later iteration with its own test. 10 and 26 are not
confirmed.
## `SteamInput006` position 6 with a controller connected (experiment 57)

Experiment 42 (PR #75, open at plan time) narrowed `SteamInput006`
position 6 to `GetConnectedControllers`, `BNewDataAvailable` or
`GetSessionInputConfigurationSettings`: without a controller every call
returned 0 and left the 16 bytes at `rdx` zero, which all three predict.
Its reading says that telling them apart needs one run with a game
controller connected. The maintainer said on 2026-12-01 that they have a
controller and will plug it in when the agent asks (a human action; the
agent sends no input to any game, ADR 0049 is not used). This plan is
that run. Planned, not run.

### The page (read once, 2026-12-01)

<https://partner.steamgames.com/doc/api/ISteamInput>, the three
functions left by experiment 42 (quoted, nothing from memory):

- `int GetConnectedControllers( InputHandle_t *handlesOut );`
  "Enumerates currently connected Steam Input enabled devices by filling
  handlesOut with controller handles." `handlesOut` "must point to a
  STEAM_INPUT_MAX_COUNT sized array of InputHandle_t." Returns "The
  number of handles written to `handlesOut`." Also: "RunFrame (or
  SteamAPI_RunCallbacks) must be called before this will return any
  handles", and "Developers can opt in controllers by type (ex:
  Xbox/PlayStation/etc) via the Steam Input settings on the Steamworks
  site, or users can opt in in their controller settings in Steam."
- `bool BNewDataAvailable();` "Returns true if new data has been received
  since the last time action data was accessed via GetDigitalActionData
  or GetAnalogActionData. The game will still need to call RunFrame or
  SteamAPI_RunCallbacks() before this to update the data stream."; returns
  "true if new data is available; otherwise false." (This entry re-read
  once on 2026-12-01 for the review of PR #102.)
- `uint16 GetSessionInputConfigurationSettings();` "Get a bitmask of the
  Steam Input Configuration types opted in for the current session";
  returns "A bitmask of ESteamInputConfigurationEnableType values":
  `None` 0x0000, `Playstation` 0x0001, `Xbox` 0x0002, `Generic` 0x0004,
  `Switch` 0x0008.
- Constants: `STEAM_INPUT_MAX_COUNT` 16; `InputHandle_t` is `uint64`,
  "This handle will consistently identify a controller, even if it is
  disconnected and re-connected".

So with one controller reported to the game, `GetConnectedControllers`
returns 1 and writes a handle into the first 8 bytes at `rdx`; the other
two take no argument (`rdx` is a leftover of the game) and write nothing
there, `BNewDataAvailable` returns 0 or 1, and
`GetSessionInputConfigurationSettings` a bitmask of the four bits.

### What is recorded without a controller

From experiment 42 and the E4 rows of experiments 54 and 55 (counts only):

- **Chronigma (4051150)** calls position 6 once per frame from about
  100 ms after the proxy loaded, very fast: calls 1 to 50 within about
  50 ms, and up to call 150000 in one run (the proxy logs calls 1 to 50
  and every 10000th; `observe-63024`). One heap address in `rdx` per run.
- **HoloCure - Save the Fans! (2420510)** calls it twice per frame after
  `RunFrame` with `rdx` 1, from about 1.5 s; calls 1 to 50 within about
  0.5 s, about 10000 calls per run (`observe-3276`, `observe-55196`).
  Two stack addresses in `rdx`, alternating.
- **Baldi's Basics Classic Remastered (1712830)** calls it once, about
  117 ms after the proxy loaded, right after `Init` and its first own
  `RunFrame`. Not used here: one call that early may come before the
  official client has seen the controller (the page: `RunFrame` "must be
  called before this will return any handles"), and one call cannot show
  a change.
- In every logged call of the three games (117 in experiment 42, 118 in
  54, 118 in 55) the result was 0 and the 16 bytes at `rdx` after the
  call were readable and zero.

Because only calls 1 to 50 and every 10000th are logged, a normal proxy
would see less than a second of each game; the moment the official
client first reports the controller could fall between logged calls.
The run branch below therefore also logs every call that changes
something.

### Proxy mode for this experiment (decided by the agent, ADR 0060)

The proxy on `main` answers `SteamInput006` 0 (`Init`) itself since
PR #97 (experiment 55). In answer mode the official client's `Init` never
runs, so its input system is never initialised (`answer_for` in
`crates/shim-observe/src/proxy.rs`, and experiment 54's notes); it could
not report a controller, and experiment 55's match covers runs without a
controller only. So `Init` has to reach the official client. The options
were checked against `proxy.rs`:

- **`--read-only`** (`reborn-observe arm --read-only`, `READ_ONLY_MARKER`
  in `crates/shim-observe/src/session.rs`): it does turn answer mode off
  (`observe_method`: `answered` only when not read-only), but it also
  turns stand-ins off (`stand_in_for` returns `None` when the marker
  exists, step 3a of ADR 0040). Without stand-ins no call of any
  interface method is logged, `SteamInput006` 6 included. Unusable here;
  besides, `run.sh` never passes it and the main session does not arm by
  hand.
- **`NOAPP=1`** only leaves out `--app` (the `GetAppID` answer and the
  shadows that need an app ID); `Init` stays answered.
- **A run-only branch** (chosen): `loop/run-57-input-init-forwarded`,
  draft PR #100, commit `b9a3973` (from `main` at `c4d4ed9`), never
  merged and closed after the result, as the run branches of experiments
  54 and 55. Three changes, all in `crates/shim-observe/src/proxy.rs`, with
  tests:
  1. `ANSWERS` leaves out `("SteamInput006", 0, Shadow::InputInit)`:
     `Init` is forwarded to the official client and still shadowed (a
     `shadow match` line as in experiment 52).
  2. `READS` for `SteamInput006` 6 becomes
     `Read::OutputBytesAround("rdx")` (ADR 0069): the 16 bytes at `rdx`
     are read as the call starts and after it returns, so the log shows
     whether the call wrote there. Controller handles, not a ticket, a
     token, a password or an account identifier (ADR 0053; for the two
     candidates without an argument the bytes are the game's own memory,
     and the script prints only counts about them).
  3. A call of `SteamInput006` 6 that is not logged is still watched: when
     the low 32 bits of its result differ from the previous call's of the
     same stand-in position, or the 16 bytes at `rdx` changed during the
     call, it gets one line
     `<ms> ms ThreadId(<t>) SteamInput006#6 change <n> rax=0x<value> after rdx->[...] before [...]`
     (at most 500 per run). Every candidate's result fits in 32 bits, so
     upper leftovers are not a change.

  A logged call of 6 then shows its result line and, after it,
  `SteamInput006#6 return <n> after rdx->[<16 bytes>] before [<16 bytes>]`
  (either side `not readable`). Everything else is as on `main`: `run.sh`
  arms with `--app`, so `GetAppID` and the battery level are answered as
  in experiment 55's runs.

### Assumptions

- **H1:** a handle `GetConnectedControllers` writes is not zero. The page
  does not say so; if wrong, G2 and G3 can fail although position 6 is
  `GetConnectedControllers`, and the reading would be "narrowed" or "no
  candidate fits" instead of "confirmed": pessimistic, never a false
  confirmation of it.
- **H2:** a `bool` result comes back in the lowest byte as 0 or 1 (as
  `Init`'s result in experiment 13); the upper bytes of `rax` may be
  leftovers. A `uint16` result is in the low 16 bits, an `int` in the low
  32.
- **H3:** a function without arguments does not write into the memory at
  the game's leftover `rdx`, and no other thread of the game writes there
  while the call runs. Calibrated only as far as experiments 42, 54 and
  55 go: 353 logged calls without a controller left those bytes zero. If
  wrong, B2 and C2 can fail and G3 can hold wrongly; the reading needs G2
  and G3 in both games, and B2 or C2 to fail as well, so a single stray
  write in one game does not confirm `GetConnectedControllers` (see the
  readings).
- **H4 (A6 of experiment 42):** one position is one function, in both
  games.
- **H5:** the maintainer connects exactly one controller and leaves it
  connected for both runs. G1 allows counts up to 16, so a second device
  does not break the predictions; K checks that Windows still sees a
  controller after each run.

### Experiment 57 (planned 2026-12-01, before the runs)

**Games:** Chronigma (4051150), then HoloCure - Save the Fans! (2420510),
one run each with `tools/shim/run.sh <app id>` (default wait), at least
one minute apart (ADR 0045, 0052), with the proxy built from the run
branch above. Both are installed and called position 6 in every earlier
run; `StateFlags` is checked right before each start. No `rebornd` (as in
experiments 42, 54 and 55). No input in any game; nothing is clicked in a
game; no client setting is changed.

**Script:** `tools/shim/experiments/057_controller_connected.py`, run from
this plan's branch, with the logs `run.sh` named and the conditions file
(below):
`python tools/shim/experiments/057_controller_connected.py --conditions <scratch>/057-conditions.txt <log> <log>`.

**An observation** is a logged call of position 6 (its result line and its
after-and-before line) or a `change` line. A call that is neither kept the
previous call's result (low 32 bits) and did not change the 16 bytes.

**Conditions (K, from the conditions file; any failing leaves the game not
decided):**

- K1: a `pre-run` line written by `--pre-run`, with `StateFlags` 4 and at
  least one controller seen, at a time between `PLAN_COMMITTED` and the
  game's start in `starts.log` (both inclusive, to the second).
  `--pre-run` first runs `reborn-observe status` of this checkout and
  refuses, writing nothing, unless it says `Not armed.` (as in
  experiments 54 and 55); then it asks Windows how many controllers it
  sees and refuses, writing nothing, when none (so it can be run again
  once the maintainer has checked the controller); only then it reads the
  `StateFlags` line of the game's app manifest and writes
  `<app id> pre-run stateflags <value> xinput <n> hid <m> <YYYY-MM-DD HH:MM:SS>`;
  `-> run` only for 4.
- K2: a `post-run` line written by `--post-run` after `run.sh` ended, with
  at least one controller still seen, not before the game's start:
  `<app id> post-run xinput <n> hid <m> <YYYY-MM-DD HH:MM:SS>`.
- K3: the main session's line `<app id> dialog none` (below). `closed` or
  `left` means the run does not count.

The controller query only reads: the number of the four XInput slots for
which `XInputGetState` (`xinput1_4.dll`, through Python's `ctypes`)
returns success, and the number of present HID devices with the game pad
or joystick usage (`Get-PnpDevice -PresentOnly -Class HIDClass`, hardware
ID matching `HID_DEVICE_UP:0001_U:0004` or `0005`, independent of the
Windows language). Only the two counts are kept; the state buffer is
cleared. `--controllers` prints the two counts and writes nothing. At plan
time, with no controller connected, it printed `xinput 0, hid 0 -> none
seen`.

The conditions file has only these lines, at most one of each kind per
game, the two app IDs only (anything else rejects the file and nothing is
decided):

```
<app id> pre-run stateflags <value> xinput <n> hid <m> <YYYY-MM-DD HH:MM:SS>   (--pre-run only)
<app id> post-run xinput <n> hid <m> <YYYY-MM-DD HH:MM:SS>                     (--post-run only)
<app id> dialog none|closed|left                                              (the main session)
```

**Setup checks (any failing: the game is not decided, a setup error):**

- S1 (`Init` forwarded): `SteamInput006` 0 has at least one logged call,
  each with a result line, and no `answered by Reborn` line.
- S2 (the run branch's read): every logged call of 6 has exactly one
  after-and-before line, on the call's thread after its result line, and
  the log has no plain `after rdx->[...]` line without `before`.
- S3: position 6 has at least 20 logged calls (experiment 42's P1).
- S4: every `change` line is well formed, for a call number that is not
  logged (above 50 and not a multiple of 10000) and not repeated.

**P0 (reported):** at least one observation has a non-zero result (low 32
bits). Otherwise the game is "not reported" (every result 0; the reading
lists the possible causes, `BNewDataAvailable` with an untouched
controller among them) and is not decided.

**Predictions per candidate** (over all observations of a reported game;
the script's labels):

- **`GetConnectedControllers`:**
  - G1: every result (low 32 bits) is a count from 0 to 16.
  - G2: every observation with a result from 1 to 16 has readable bytes
    after the call whose first 8 (the first handle) are not zero.
  - G3: at least one observation with a result of at least 1 wrote a
    handle: readable bytes before and after, the first 8 after not zero
    and different from the first 8 before.
- **`BNewDataAvailable`:**
  - B1: every result has its lowest byte 0 or 1.
  - B2: every observation left the 16 bytes unchanged (before equals
    after; both not readable counts as unchanged).
- **`GetSessionInputConfigurationSettings`:**
  - C1: every result's low 16 bits use only the page's four bits (at most
    15).
  - C2: as B2.

A candidate is consistent with a game when all its predictions hold.
`GetConnectedControllers` and the other two exclude each other: G3 needs a
write, B2 and C2 forbid any. `BNewDataAvailable` and
`GetSessionInputConfigurationSettings` both fit results 0 and 1 (a
PlayStation-only bitmask is 1); a result of 2, 4 or 8 in the lowest byte
rules out the `bool`.

**Survey (no verdict):** the time of the first non-zero result; results
per class (zero, one, two to 16, above 16); other `SteamInput` or
`SteamController` positions called, and how many of their calls had `rdx`
equal to a handle written by position 6 (counts only, never a handle);
`Init`'s shadow lines; the number of `change` lines and whether the cap of
500 was reached.

**Reading, fixed beforehand** (over the decided games: K holds, S1 to S4
match, P0 reported):

- **Both games decided and exactly one candidate consistent with both:**
  position 6 is **confirmed** as that candidate (experiment 57).
  `status.json` and `coverage.py` follow (LOOP.md step 6), the meaning is
  recorded with the evidence excerpt; Reborn's answer in `crates/shim`
  is a later plan (the shim reads no controllers yet).
- **Both decided and two candidates consistent with both** (only
  possible for `BNewDataAvailable` and
  `GetSessionInputConfigurationSettings`, with results 0 and 1 only and
  no write): position 6 is **narrowed** to those two (experiment 57);
  `GetConnectedControllers` is ruled out under H1 and H3. A later plan
  needs a controller of a type whose bit is not 1 (an Xbox controller,
  bit 2), if the maintainer has one. With a PlayStation controller this
  is the best possible outcome for those two: its bitmask is 1, which the
  `bool` also returns, so a PlayStation run can confirm or rule out
  `GetConnectedControllers` but never separate `BNewDataAvailable` from
  `GetSessionInputConfigurationSettings`; it ends at "narrowed" at most.
  That is why step 3 asks for an Xbox controller first.
- **At least one decided game and no candidate consistent with every
  decided game** (also when the two games disagree): **no candidate
  fits**; the difference is recorded (labels and counts only), position
  6 goes back to the page (experiment 42's ruling out is looked at
  again, assumptions first), and nothing is confirmed.
- **Otherwise not decided:** a rejected log or conditions file; a game
  not run, stopped, with K not holding (also a closed dialog), with a
  setup error, or not reported (all results 0); or only one game decided
  (its consistent candidates are recorded as an indication only). The
  missing game is run under a new plan with the same predictions.
  "Not reported" has more than one possible cause, and the result lists
  them all: the controller was not connected, not seen by the official
  client, or Steam Input is not enabled for its type in the maintainer's
  settings or the game's defaults; or position 6 is `BNewDataAvailable`,
  which the page says reports new data only "since the last time action
  data was accessed via GetDigitalActionData or GetAnalogActionData", so
  with a controller nobody touches it may return 0 on every call even
  when the controller is reported. The plan cannot tell these apart, so
  "not reported" never counts against or for any candidate. If both
  games say "not reported", the digest first records these causes, the
  `BNewDataAvailable` one included, and only then asks the maintainer
  whether they want to enable Steam Input for that controller type in
  the official client's settings or use another controller (their
  decision; the agent changes no setting).

The script rejects a log given twice, a log `starts.log` does not tie to
one of the two games, a second log of a game, more than two logs, and a
log whose start is earlier than `PLAN_COMMITTED` (left `None` until the
plan commit after review, so every log is rejected until then). It
prints only counts, classes, position labels and verdicts, never a
register value, an address, a byte, a handle or a result value;
`--pre-run` and `--post-run` print only the `StateFlags` number and the
controller counts. `--self-check` runs `main` on made-up logs, made-up
conditions files and a made-up `starts.log`, and the pre-run, post-run
and controller steps on made-up manifests, status outputs, controller
counts and clocks, in a temporary folder (`LOCALAPPDATA` and the
manifest folder pointed there; `reborn-observe` is not run, no
controller is queried): 87 cases with exact lines, among them each of the
three readings and their mixes (one controller with the write in a logged
call or only in a `change` line, two controllers, upper leftovers in
`rax`, a bool alternating 0 and 1, a bitmask of 2 or 1, results with bits
beyond a bool and a bitmask, a count above 16, a count of 1 with zero
bytes, bytes not readable, a handle already there before every seen call,
a write with result 0 only, the two games disagreeing), not reported, one
game only, `Init` answered, not called or without a result, a plain
after line (alone or as well), an after line missing, doubled, on another
thread or before the result, a result missing, fewer than 20 calls, each
bad `change` line, the cap reached, the handle survey, each condition
(`StateFlags`, no controller before or after, a dialog closed or left, a
line missing, the pre-run check before the plan time, after the start,
exactly at the plan time and in the second of the start, the post-run
check before the start, HID only), each rejection of the conditions file
and the logs, the plan time not set, and the pre-run step (ready, twice,
`StateFlags` 6, no manifest, armed, pointing to the proxy, status not
run, no `Not armed.` line, no controller, controllers not queried, a game
not in the plan, no app ID, no conditions file), the post-run step (still
seen, twice, no pre-run line, controller gone, not queried), the
controllers step and the command line. Every case of `main` also checks
that no made-up value is printed. A mutation check run at plan time: with
G1's bound, G2, G3, B1, B2, C1, C2, the low-32-bit mask, either bound of
the pre-run time, the post-run bound, the dialog rule, the after-run
controller rule, S1's answered rule, S2's plain rule, S4's call-number
rule, the two-game rule, the pre-run controller refusal, the not-armed
check or P0 changed, the self-check fails (20 of 20 caught).

**Steps for the main session** (`<scratch>` is its scratch folder,
outside the repository; nothing there is committed):

1. A separate worktree of the run branch, for example
   `git worktree add <scratch>/run-57 b9a3973`; in it
   `cargo build -p reborn-shim-observe -p reborn-shim`. Every `run.sh`
   below is started from that worktree (it uses its `./target/debug`).
2. In this plan's checkout: `cargo build -p reborn-shim-observe` (for
   `--pre-run`'s status check). `<scratch>/057-conditions.txt` and
   `<scratch>/057-run-<app id>.txt` do not exist yet (files of an earlier
   attempt are moved away, never reused). `reborn-observe status` says not
   armed.
3. **Now, before the first `--pre-run`, the session asks the maintainer
   to plug in the controller** and waits for their answer. The request
   says: one controller, preferably an Xbox controller (its bitmask, 2,
   separates `BNewDataAvailable` from
   `GetSessionInputConfigurationSettings`), a PlayStation controller only
   if there is no Xbox one (then the result can at most be "narrowed" for
   those two, see the reading), by USB cable if possible (a wireless one
   may switch itself off when idle); no other controller
   connected; please do not press any button or move a stick until the
   session says both runs are over (that would be input to the game, and
   some buttons open the official client's overlay); please change no
   controller setting in the official client for this experiment; if the
   official client shows anything when the controller is plugged in, say
   so.
4. `python tools/shim/experiments/057_controller_connected.py --controllers`
   (read-only; writes nothing). It must print `-> seen`. Otherwise the
   session asks the maintainer to check the cable or pairing and runs it
   again; no game is started until it says `seen`.
5. A screenshot (`tools/shim/shot.ps1`), looked at for a dialog of the
   official client that appeared when the controller was plugged in, then
   deleted. An informational one (only OK, Cancel or close; ADR 0070) may
   be closed by the agent and is recorded in the result; it does not
   count against any run (no game is running). One that offers to change
   a setting (for example to turn on Steam Input or configure the
   controller) is left for the maintainer and the experiment waits.

**Per game, in this order (Chronigma, then HoloCure):**

1. `python tools/shim/experiments/057_controller_connected.py --pre-run <app id> --conditions <scratch>/057-conditions.txt`
   from this plan's checkout, right before step 2. Only `-> run` lets the
   game start. A refusal without a line (armed, no controller): find the
   cause and run it again. `StateFlags` not 4 (a line is written): the
   game is not started this round, the agent starts no update, and adds a
   request under "Waiting for the maintainer" in `digest.md`.
2. From the run worktree, in the background, with its output saved:
   `tools/shim/run.sh <app id> > <scratch>/057-run-<app id>.txt 2>&1`.
3. When `<Reborn data>/shim-observe/run-live.txt` has a line with
   `[S_API]`, about 30 s later: a screenshot, looked at for a dialog of the
   official client or Windows, or the official client switching to Big
   Picture, then deleted. No input, no click, no screenshot of the game
   kept.
4. When `run.sh` has ended: the after-run screenshot, looked at the same
   way, then deleted; then
   `python tools/shim/experiments/057_controller_connected.py --post-run <app id> --conditions <scratch>/057-conditions.txt`.
   `NOT SEEN` means the run does not count (K2); the session asks the
   maintainer to reconnect before the next game.
5. One line appended by hand to the conditions file:
   `<app id> dialog none` when neither screenshot showed a dialog of the
   official client; `<app id> dialog closed` when one was closed under
   ADR 0070; `<app id> dialog left` when one was left open (an agreement,
   a payment, sign-in, a Windows administrator prompt, anything that
   changes a setting) or the official client switched to Big Picture.
   A notice of the official client's overlay that disappears by itself
   and has no button is not a dialog (`none`), and is noted in the result.

**Stop rules and dialogs (ADR 0044 as amended by ADR 0070):** an update,
a download or a dialog at a game's launch: that game does not start or is
stopped, its log is not passed, it is not started again this round. An
informational dialog of the official client during a run (a controller
hint, a notice with only OK, Cancel or close): the agent may close it
under ADR 0070 (Cancel or close where there is one) after the screenshot
was judged; the run does not count (`dialog closed`: K3 fails, the game is
not decided), and the game is not started again this round; the next
game may run. A dialog that is not informational (an agreement or EULA,
a payment, an account or sign-in dialog, a Windows administrator prompt,
anything that changes a setting, for example a controller configuration
or a Steam Input opt-in), or Big Picture mode: left as it is, `dialog
left`, the experiment stops (no further game) and the question goes into
`digest.md`. A game that does not close within two minutes of the close
request may be ended under ADR 0060; its log is passed and the
predictions decide (no prediction here depends on the close).

**After the last game** (also when the experiment stopped early): the
session tells the maintainer that the runs are over and the controller
may be unplugged. Then the script on the logs `run.sh` named
(`log observe-<pid>.log`, full paths) with the conditions file; the
`run.sh` outputs and the conditions file stay in `<scratch>` and are
deleted after the result is written. In the result, handles are never
quoted: counts and yes or no only, the script's output as printed.

**Plan time:** 2026-12-01 11:28:25, the local committer time (as
`run.sh` writes `starts.log`) of commit `53aa146` on
`loop/plan-42-controller`, the plan after review; `PLAN_COMMITTED` holds
it. A log started earlier is rejected, and a pre-run check written
earlier does not satisfy K1.

**Status:** planned, not run. No `status.json` change, no change to
`reborn-shim-protocol`.

**Result of experiment 57: not decided (the controller was not reported)**
(agent runs by the main session on 2026-12-01 after the plan time
11:28:25, proxy built from the run branch
`loop/run-57-input-init-forwarded` at `b9a3973` (draft pull request #100,
label `do-not-merge`), `--pre-run`, `--post-run` and the evaluation from
the plan checkout at `098400d`; no `rebornd`; no input in any game,
nothing clicked in a game, no client setting changed):

- **Setup (steps 3 to 5):** at the session's request the maintainer
  connected one Xbox controller at about 11:30, before the first
  `--pre-run`, and did not touch it until the runs were over.
  `--controllers` printed `xinput 1, hid 1 -> seen`. The screenshot after
  plugging in showed no dialog of the official client. Its library page
  showed, for the game selected there at that moment (The Thief, not one
  of this plan's games), an inline panel "Controller: Controllers Not
  Supported — This game wasn't designed to support controllers"; that is
  part of the page, not a dialog, and nothing was closed.
- **Per game, in the plan's order:** `--pre-run` printed `-> run`
  (`StateFlags` 4, controller seen), `run.sh` ran from the run worktree
  in the background, the screenshot about 30 s after `[S_API]`
  (Chronigma its main menu, HoloCure its intro) and the after-run
  screenshot showed no dialog and were deleted, `--post-run` printed
  `still seen`, and the conditions line was `dialog none`. Chronigma
  `observe-60036` (11:32), HoloCure - Save the Fans! `observe-51580`
  (11:35); both loaded the proxy and closed normally.

Checked by the script (it prints only counts, classes, position labels
and verdicts):

```text
observe-60036.log (Chronigma) K: holds (StateFlags 4, a controller seen before and after the run, no dialog, checked after the plan commit and not after the game's start)
observe-60036.log (Chronigma) S1: 1 logged calls of SteamInput006 0, 0 answered by Reborn, 1 with a result line -> match
observe-60036.log (Chronigma) S2: 65 logged calls of SteamInput006 6, 65 with one after-and-before line after the result on the call's thread, 0 plain after lines -> match
observe-60036.log (Chronigma) S3: 65 logged calls of position 6 (at least 20) -> match
observe-60036.log (Chronigma) S4: 0 change lines, 0 malformed, repeated or for a logged call number, cap of 500 reached: no -> match
observe-60036.log (Chronigma) P0: 65 observations, 0 with a non-zero result -> not reported
observe-60036.log (Chronigma) G: G1 65 of 65 results a count of 0 to 16; G2 0 of 0 results of 1 to 16 with a non-zero first handle after; G3 0 calls with a non-zero result that wrote a non-zero first handle -> ruled out
observe-60036.log (Chronigma) B: B1 65 of 65 results with the lowest byte 0 or 1; B2 65 of 65 calls left the bytes unchanged -> consistent
observe-60036.log (Chronigma) C: C1 65 of 65 results within the page's four bits; C2 65 of 65 calls left the bytes unchanged -> consistent
observe-60036.log (Chronigma) survey: first non-zero result at none; results zero 65, one 0, two to 16 0, above 16 0; other SteamInput or SteamController positions called: SteamController008#2; their calls with rdx equal to a written handle: 0; Init shadow lines: match 1, other 0
observe-60036.log (Chronigma): not decided (the controller was not reported)
observe-51580.log (HoloCure - Save the Fans!) K: holds (StateFlags 4, a controller seen before and after the run, no dialog, checked after the plan commit and not after the game's start)
observe-51580.log (HoloCure - Save the Fans!) S1: 1 logged calls of SteamInput006 0, 0 answered by Reborn, 1 with a result line -> match
observe-51580.log (HoloCure - Save the Fans!) S2: 51 logged calls of SteamInput006 6, 51 with one after-and-before line after the result on the call's thread, 0 plain after lines -> match
observe-51580.log (HoloCure - Save the Fans!) S3: 51 logged calls of position 6 (at least 20) -> match
observe-51580.log (HoloCure - Save the Fans!) S4: 0 change lines, 0 malformed, repeated or for a logged call number, cap of 500 reached: no -> match
observe-51580.log (HoloCure - Save the Fans!) P0: 51 observations, 0 with a non-zero result -> not reported
observe-51580.log (HoloCure - Save the Fans!) G: G1 51 of 51 results a count of 0 to 16; G2 0 of 0 results of 1 to 16 with a non-zero first handle after; G3 0 calls with a non-zero result that wrote a non-zero first handle -> ruled out
observe-51580.log (HoloCure - Save the Fans!) B: B1 51 of 51 results with the lowest byte 0 or 1; B2 51 of 51 calls left the bytes unchanged -> consistent
observe-51580.log (HoloCure - Save the Fans!) C: C1 51 of 51 results within the page's four bits; C2 51 of 51 calls left the bytes unchanged -> consistent
observe-51580.log (HoloCure - Save the Fans!) survey: first non-zero result at none; results zero 51, one 0, two to 16 0, above 16 0; other SteamInput or SteamController positions called: SteamController008#2, SteamInput006#38; their calls with rdx equal to a written handle: 0; Init shadow lines: match 1, other 0
observe-51580.log (HoloCure - Save the Fans!): not decided (the controller was not reported)
SteamInput006 6 with a controller: decided in 0 games, not decided in 2, not run in 0
experiment 57: not decided (no game decided)
```

**Reading** (as fixed before the runs): both games are **not reported**
(K and S1 to S4 hold, but position 6 returned 0 in every observation and
no `change` line was written), so no game is decided and experiment 57
is **not decided**. "Not reported" counts neither for nor against any
candidate; the per-candidate lines above (`ruled out` for G, `consistent`
for B and C) come from results of 0 only and are not a ruling. Position
6 stays **narrowed** to `GetConnectedControllers`, `BNewDataAvailable`
or `GetSessionInputConfigurationSettings` (experiment 42); no
`status.json` change.

The plan cannot tell the possible causes apart; all of them, as listed
before the runs:

- The controller was not connected, or not seen by the official client.
  Windows saw it before and after each run (`xinput 1, hid 1`), so "not
  connected" is unlikely; whether the official client saw it is not
  recorded.
- Steam Input is not enabled for its type (Xbox) in the maintainer's
  settings or in these games' defaults. The page: "Developers can opt in
  controllers by type (ex: Xbox/PlayStation/etc) via the Steam Input
  settings on the Steamworks site, or users can opt in in their
  controller settings in Steam", and `GetConnectedControllers`
  enumerates only "Steam Input enabled devices". Consistent with this,
  but not evidence for these two games: the official client's library
  page showed "Controllers Not Supported" for another game (The Thief).
- Position 6 is `BNewDataAvailable`, which the page says returns true
  for new data only "since the last time action data was accessed via
  GetDigitalActionData or GetAnalogActionData"; with a controller nobody
  touches (as here: no input under this plan) it may return 0 on every
  call even when the controller is reported.

**Survey:** HoloCure called `SteamInput006` position 38, which no
reference log recorded (`coverage.md` lists `SteamInput006` 0, 3 and 6
only): it is **new**. It is seen in this run's log `observe-51580` only
and is not yet in `coverage.md` or `gaps.md` (HoloCure's reference log
in `games.json` stays `observe-11624`); recording it is left to a later
iteration. Chronigma called only `SteamController008` 2 (`RunFrame`,
confirmed) besides `SteamInput006` 0 and 6. `Init` was forwarded and
its shadow matched once in each game.

**For a later plan:** a repeat with the same predictions needs a game
that supports Steam Input or declares controller support, chosen only
from local data (`games.json` has no controller information; the
official client's local app data or its library page, never a request
to the store or to Valve), and possibly a controller type the
maintainer has opted in to Steam Input in the official client (their
decision; the agent changes no setting). Even then, separating
`BNewDataAvailable` without input needs care: an untouched controller
may give no new data. The run branch (draft pull request #100) is never
merged and is closed after this result.

## First wave of popular-game recordings (experiment 58)

ADR 0071 adds a second goal list, the popular games
([`popular-games.md`](popular-games.md)), and allows one reference run
per game: start, reach the main menu, close normally, every call
forwarded to the official client (`run.sh` with `NOAPP=1`). This plan
makes the first such runs. It is a **survey**: no meaning is claimed and
nothing in `status.json` changes. Each game's row in `popular-games.md`
is the written purpose ADR 0044 asks for.

### Which games (2026-12-01)

**Local facts** (read by the planning agent on 2026-12-01): from the
official client's app manifests only the `appid`, `name`, `installdir`,
`StateFlags` and `SizeOnDisk` lines; from the install folders only file
names (where `steam_api64.dll` lies, the executables, and a search for
files or folders named for an anti-cheat: Easy Anti-Cheat, BattlEye,
`start_protected_game`, Vanguard, XIGNCODE, GameGuard, nProtect, EQU8;
none found in any of the six).

**Store pages** (ADR 0071, "Anti-cheat": read once before the first
run, here by the plan): one fetch of each game's store page on
2026-12-01, with the store's age-check cookies set so that the pages of
mature games show; only the feature list, the notice block for
third-party accounts and agreements, and the minimum system
requirements were looked at. None names an anti-cheat; all six list
Family Sharing.

| Order | App | Name | Code | Size on disk | Steam API | Main executable (file names) | Store page (2026-12-01) | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2670630 | Supermarket Simulator | SS | 2.2 GB | `Supermarket Simulator_Data/Plugins/x86_64/steam_api64.dll` | `Supermarket Simulator.exe` | single-player, online co-op; no third-party account or EULA | run |
| 2 | 2709570 | Supermarket Together | ST | 12 GB | `Supermarket Together_Data/Plugins/x86_64/steam_api64.dll` | `Supermarket Together.exe` | single-player, online co-op; no third-party account or EULA | run |
| 3 | 1326470 | Sons Of The Forest | SF | 16 GB | `SonsOfTheForest_Data/Plugins/x86_64/steam_api64.dll` | `SonsOfTheForest.exe` | single-player, online co-op; no third-party account or EULA | run |
| 4 | 526870 | Satisfactory | SA | 30 GB | `Engine/Binaries/ThirdParty/Steamworks/…/Win64/steam_api64.dll` | `Engine/Binaries/Win64/FactoryGameSteam-Win64-Shipping.exe` (only this one counts; `FactoryGameSteam.exe` in the install folder is treated as a helper under step 4) | single-player, online co-op, cross-platform multiplayer; no third-party account or EULA | run |
| 5 | 1091500 | Cyberpunk 2077 | CP | 73 GB | `bin/x64/steam_api64.dll` | `bin/x64/Cyberpunk2077.exe` (the folder also has `REDprelauncher.exe`) | single-player; **requires agreement to a 3rd-party EULA** | stopped before any run, unless allowed first (below) |
| 6 | 1551360 | Forza Horizon 5 | FH | 190 GB | `steam_api64.dll` | `ForzaHorizon5.exe` | single-player, online PvP and co-op; requires a 3rd-party account (Xbox Live; allowed); **requires agreement to a 3rd-party EULA** | stopped before any run, unless allowed first (below) |

Order: smallest and safest first, the two large games with a
third-party EULA last. Sons Of The Forest and Supermarket Together are
added to `popular-games.md` by this plan, from local data (installed,
`StateFlags` 4, `steam_api64.dll`; ADR 0071, section 5); the request
for this wave named them. The codes are new in `games.json`.

**Decisions** (by the agent under the maintainer's delegation of
2026-11-23, ADR 0060, from ADR 0071 section 4):

- **Cyberpunk 2077 and Forza Horizon 5 are "stopped" before any run.**
  Both store pages name a separate EULA. ADR 0071 makes such a game
  "stopped" unless the maintainer allowed it for that game in
  `popular-games.md`, and only an entry there counts. Forza Horizon 5's
  entry allows the Xbox (Microsoft) account sign-in, not the EULA;
  Cyberpunk 2077 has no entry. Both are written into "Waiting for the
  maintainer" in `digest.md`. **Fixed condition:** one of the two is run
  in this experiment (at its place in the order, after the four others)
  only if, when its turn comes, the "Allowed by the maintainer" table
  of `popular-games.md` on `main` names that game's EULA with the
  maintainer's words and date. Otherwise it is not run this round. Even
  then an EULA or any other agreement shown during the run is a stop
  (the agent never accepts one, ADR 0060). Whether the official client
  or the game shows the EULA to the test account at its first start is
  not known.
- **Cyberpunk 2077's launcher (`REDprelauncher`).** If the game runs at
  all, the agent may click the launcher's own Play button: that is input
  "past a launcher" on the way to the main menu (ADR 0049, purpose),
  which ADR 0071 ("Input") keeps. ADR 0049's rule on the official
  client's Play button is not needed (`run.sh` starts the game through
  `steam://rungameid`). Only that one button: a sign-in, account
  creation or linking (for example a GOG or other account), an
  agreement, a mod or settings question, or any other choice in the
  launcher is a stop for the game; nothing is entered or clicked in it.
- **Mod files.** Supermarket Simulator's folder holds files named for
  mod loaders (`bepinex`, `doorstop_config.ini`, `winhttp.dll`,
  `mlloader`, `vortex.deployment.json`), Cyberpunk 2077's for mods and a
  mod manager (`mods`, `red4ext`, `vortex.deployment.json`); file names
  only, nothing was opened. Games are used as installed (ADR 0071): the
  agent disables, moves or writes nothing. A recording of such a game
  may contain calls that installed mods make; the result says so, and
  the recording is still that game's reference recording as installed.
- **Size and start time.** Nothing is downloaded: all six are installed
  at `StateFlags` 4. A game whose `StateFlags` is not 4 when its turn
  comes is not run this round (no update in this plan). Forza Horizon 5
  takes 190 GB on disk and Cyberpunk 2077 73 GB; large games may take
  long to start (for example compiling shaders at a first start). A game
  that has not reached its menu at the close request is "menu not
  reached" (reading below), not a stop; a later plan may give it a
  longer wait. Only one game runs at a time.

**ADRs.** ADR 0071 (with 0044, 0045, 0049, 0052, 0060 and 0070) allows
these runs with the test account and borrowed licences. No new ADR;
`reborn-shim-protocol` does not change.

### Experiment 58 (planned 2026-12-01, before the runs)

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`,
proxy built from it with `cargo build -p reborn-shim-observe`; no
`rebornd`, which `NOAPP=1` does not need):

1. Check: the official client runs and is signed in to the test account
   (`run.sh` checks this again before each start with
   `check_account.py`); no game runs;
   `target/debug/reborn-observe.exe status` says not armed.
2. For each game in the order of the table (Cyberpunk 2077 and Forza
   Horizon 5 only under the fixed condition above), one run:
   1. Read the `StateFlags` line of its app manifest (only that line);
      only `4` is run.
   2. Start `NOAPP=1 tools/shim/run.sh <app id> 120 <capture>` in the
      background, with `<capture>` **90** for Supermarket Simulator,
      Supermarket Together, Sons Of The Forest and Satisfactory, and
      **150** for Cyberpunk 2077 and Forza Horizon 5 (time for the
      launcher click and a slow start). `run.sh` keeps the one-minute
      gap (ADR 0052). Fixed in advance: `run.sh` sends the close request
      after the capture plus the wait of **120 s**, so about 210 s after
      the launch (270 s for the two large games); with up to two minutes
      to close, a run stays within ADR 0044's 10 minutes.
   3. Screenshots with `tools/shim/shot.ps1`, timed from the `launched`
      line in `run-live.txt`: at about **30 s** and **60 s**, at about
      **195 s** (255 s for the two large games), just before the close
      request (the **menu check**), and once more after `run.sh` ended.
      Each is looked at for dialogs and the screen's state, then deleted
      (ADR 0044). The result records per screenshot only a short
      description ("loading screen", "title screen", "main menu",
      "dialog of the official client: <kind>"); nothing shown on it,
      such as an account or player name or an Xbox gamertag, goes into
      the repository, a log line or a message.
   4. While the game runs, the image name of the process whose ID
      `run.sh`'s `[S_API]` line names is read once (`tasklist /FI "PID eq
      <pid>"`, the image name only). If it is not the game's main
      executable of the table (for example `REDprelauncher.exe`, a crash
      handler or another helper), the run does not count: its log is not
      given to the script, and the game stays "planned" with the note
      "the proxy log was of <image name>"; a later plan handles it.
   5. After `run.sh` ended: no process from the game's install folder may
      still run. One that does (for example a launcher or a helper) gets
      a normal close request and, after two minutes, ADR 0060's forced
      kill of that process only.
3. `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`). Then, **before** `games.json`
   or `coverage.md` change,
   `python tools/shim/experiments/058_popular_wave1.py <logs>` with the
   logs `run.sh` named (`log observe-<pid>.log`), full paths: one per
   game whose run counted, none of a game stopped, not run or whose run
   did not count. This step also follows any stop; it starts no game.
4. Then the follow-ups of the reading below (`games.json`,
   `coverage.py`, `popular-games.md`, `PROGRESS.md`, `digest.md`).

**Input during a run** (ADR 0049, 0060, 0070 and ADR 0071 "Input"):
none, except to get to the main menu: a launcher's Play button (above),
a settings or language window passed with its default button and no
value changed, a title screen ("press any key" or its continue button),
and a notice of the game that only informs (for example a
photosensitivity warning or an early-access note, with one continue or
OK button that changes nothing). Never a new game, loading a save, a
settings change, a multiplayer, online or server menu, or anything in a
store. An informational dialog of the official client (ADR 0070: only
OK, Cancel or close, changing nothing) may be closed; it is recorded in
the result.

**Stop rules** (ADR 0071 section 4; ADR 0044 as amended by 0060 and
0070). A stop for a game means: nothing is entered or clicked in what
caused it; the game is closed with a normal close request to its
process and, after two minutes, ADR 0060's forced kill; the run does not
count, its log is not given to the script, the game is not started again
this round, it is recorded as "stopped: <why>" in `popular-games.md` and
under "Waiting for the maintainer" in `digest.md`; and the experiment
goes on with the next game once `run.sh` ended. Stops for a game:

- any sign-in, account creation or account-linking prompt (Xbox or
  Microsoft, Epic or EOS, GOG or any other), and any signed-in or online
  state of a service other than Steam that was not allowed for the game
  (only Forza Horizon 5's Xbox sign-in is allowed; its run may be online
  with the maintainer's Xbox account, but never joins a session and
  opens no online menu). This includes a sign-in or online indicator of
  such a service shown without any prompt (for example Satisfactory's
  cross-platform service connecting on its own): it is a stop as well,
  decided here before the run, not judged afterwards;
- an EULA, agreement, privacy or data-collection consent screen of the
  game or its launcher; a purchase or payment screen;
- a Windows administrator (UAC) prompt, for example of a redistributable
  installer at a first start;
- an anti-cheat shown at the run (the game refuses to start or exits
  with an anti-cheat message): recorded as "unsupported: anti-cheat",
  never retried; a DRM refusal: "unsupported: DRM", nothing looked at;
- the official client says the borrowed game is not available (for
  example because the lender is playing): a notice that only informs may
  be closed under ADR 0070; the game is "stopped: borrowed game not
  available" and not retried this session (red line 8).

Stops for the **whole experiment**: a dialog of the official client that
is not informational (an agreement or EULA, a cloud conflict, a
purchase, a sign-in, an update, a setting) is left open with nothing
clicked, and no further game starts while it is open; a rate limit or
warning from Valve stops all further starts (ADR 0052). Logs of games
already run are still evaluated (step 3).

A game that does not start, crashes before the close request, gives
`no S_API line seen` or `PROXY NOT LOADED` does not count and is not
repeated this round. A game still running two minutes after the close
request is ended under ADR 0060; its run still counts.

**Predictions** (survey only, the script's labels; no meaning is
decided):

- **P:** the proxy's first line (`loading the real DLL from …`) is in
  the log (the path is never printed). Beside it, the main session
  records from `run.sh`'s output whether an `[S_API]` line named the
  proxy (`shim-observe`) or `run.sh` printed `PROXY NOT LOADED`.
- **R:** the number of interface method calls.
- **C:** the `SteamClient` version the game asked `CreateInterface` for.
- **V:** the interface versions called, and the positions called in each.
- **N:** which of those positions and interface versions `coverage.md`
  does not list yet (as it is before this experiment's games are
  added), per game and for the wave together.
- **Menu** (from the menu-check screenshot, not the script): whether the
  game showed its main menu before the close request.

Expected beforehand, without a source and not a verdict: each game that
runs loads the proxy, as every 64-bit game with `steam_api64.dll` has so
far, and calls at least one interface method. How many positions are
new is not predicted.

**Reading, fixed beforehand:**

- A game whose run counted, which the script lists as `recorded` (at
  least one interface method call), and whose menu check showed its main
  menu is **recorded**: it is added to the `popular` list of
  `tools/shim/games.json` as `[code, name, app ID, log, "agent"]`, with
  the code of the table and this run's log as its reference log, and its
  state in `popular-games.md` becomes "recorded (experiment 58)".
- A game the script lists as `recorded` whose menu check did not show
  the main menu (still loading, compiling shaders, an intro) stays
  "planned" with the note "menu not reached in experiment 58 (wait
  120 s)" and is not added; a later plan may give it a longer wait.
- A game with no interface method calls stays "planned" with that note
  and is not added.
- Stopped and unsupported games: as in the stop rules. Games not run
  (`StateFlags` not 4, the EULA condition not met, the experiment
  stopped) are "not run" in the result; their state does not change.
- After the `games.json` change, `python tools/shim/coverage.py`
  regenerates `coverage.md` and `gaps.md` (never edited by hand), and
  `PROGRESS.md`'s "Popular games" section and its "Last updated" line
  take the new counts. The result quotes the script's lines and says,
  per game, which mod files its folder held (Supermarket Simulator,
  Cyberpunk 2077), the image name check, every closed dialog (its title
  or a short description, the button, when), every stop, and the menu
  check.
- The script's last line is `experiment 58: survey done`. A rejected
  log or a rejected `coverage.md` gives `experiment 58: not decided (a
  log or coverage.md was rejected) -> MISMATCH`, and then nothing is
  added.

**Script:** `tools/shim/experiments/058_popular_wave1.py`. It rejects a
log given twice, a log file that does not exist, a log `starts.log` does
not tie to one of the six games (an M4 game, Rust, or a log missing from
`starts.log`), a second log of a game, and a log whose start is earlier
than `PLAN_COMMITTED` (left `None` until the plan commit after review,
so every log is rejected until then); it also rejects a `coverage.md`
without its position table or one that already lists one of the six
games by code or app ID (the script must run before they are added). It
prints only counts, interface names, positions, the `SteamClient`
version and game names, never a path, an address, a register value or a
text from a call. `--self-check` runs `main` on made-up logs, a made-up
`starts.log` and a made-up `coverage.md` in a temporary folder
(`LOCALAPPDATA` pointed there): 15 cases with exact lines, among them
plan time not set, a log given twice, a wrong game (an M4 game and
Rust), a second log of a game, a log started one second too early and
one started exactly at the plan time, a log missing from `starts.log`, a
missing log file, `coverage.md` listing a game of this experiment (by
code, by app ID) or lacking its position table, new positions and a new
interface version beside known ones (positions in cells with and without
game codes), a log without method calls and without the proxy line,
games not run, no game run, and in every case a check that no made-up
path, register value or text is printed.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): not set yet (`None`); it is set
in a follow-up commit after the review. A log started earlier is
rejected.

**Result of experiment 58: survey done; recorded: Supermarket
Simulator, Supermarket Together, Sons Of The Forest** (agent runs by
the main session on 2026-12-01 after the plan time 12:08:08, from this
plan's branch at `5f8d923`, the commit that sets `PLAN_COMMITTED`;
`NOAPP=1`, no `rebornd`; the official client signed in to the test
account, `check_account.py` ok before each start; every screenshot was
looked at and deleted, and nothing shown on one is recorded here):

- **Deviations, recorded as they happened:**
  - A first Supermarket Simulator run at 12:09 started while Forza
    Horizon 5 was running: the maintainer had started it at 11:46 and
    was playing it. The agent missed step 1's "no game runs" check. That
    run does not count; its log (`observe-61188`) was not given to the
    script. Supermarket Simulator was started again at 12:17, after an
    explicit check that no game ran; that second run is the one below.
    The plan names one run per game and does not cover a run lost to a
    missed precondition; the repeat was the main session's decision.
  - In that counted Supermarket Simulator run the menu-check screenshot
    was taken at about 72 s instead of about 195 s (a bug in the
    session's screenshot helper). It showed the main menu, as did the
    screenshots at about 30 s and 60 s. Nothing was looked at between
    72 s and the close request; the game then closed normally.
  - The maintainer used the computer (a browser) during the later runs;
    some after-run screenshots showed it. Nothing of it is recorded.
- **Per game, in the plan's order** (`StateFlags` 4 for all six; the
  image name is that of the process `run.sh`'s first `[S_API]` line
  named):
  - **Supermarket Simulator** (12:17:23): `[S_API]` pid 70872, image
    name `Supermarket Simulator.exe` (the main executable: counts).
    Screenshots: about 30 s main menu, 60 s main menu, 72 s (menu check,
    see above) main menu, after the run the official client's library
    with nothing of the game. No dialog, no input. Closed about 10 s
    after the close request. Log `observe-70872`. Its folder holds files
    named for mod loaders and a mod manager (`bepinex`,
    `doorstop_config.ini`, `winhttp.dll`, `mlloader`,
    `vortex.deployment.json`); the recording may contain calls that
    installed mods make, and it is the game's reference recording as
    installed.
  - **Supermarket Together** (12:22:05): `[S_API]` pid 62520,
    `Supermarket Together.exe` (counts). Screenshots at about 30, 60 and
    195 s (menu check): main menu; after the run: the client's library.
    No dialog, no input. Closed about 10 s after the close request. Log
    `observe-62520`.
  - **Sons Of The Forest** (12:26:47): `[S_API]` pid 66820,
    `SonsOfTheForest.exe` (counts). Screenshots at about 30, 60 and
    195 s (menu check): main menu; after the run: the client's library.
    No dialog, no input. Closed about 10 s after the close request. Log
    `observe-66820`.
  - **Satisfactory** (12:31:30): the first `[S_API]` line named pid
    41120, image name `FactoryGameSteam.exe`, the stub the table treats
    as a helper; the `-Shipping` executable
    (`FactoryGameSteam-Win64-Shipping.exe`) loaded the Steam API 12 s
    later as pid 57552. Under step 4 the run **does not count** ("the
    proxy log was of FactoryGameSteam.exe"); neither `observe-41120` nor
    `observe-57552` was given to the script. **Stop:** the screenshot at
    about 30 s showed the game's own data-collection consent dialog (a
    welcome notice with "continue and decline" and "continue and
    agree") over the main menu, beside an indicator of the Steam profile
    (nothing of it recorded). The agent clicked nothing. At about 56 s
    the dialog was gone and the main menu showed; the agent had not
    touched it, and who closed it is not known (the maintainer was at
    the computer). The agent sent a normal close request to pid 57552
    at 12:32:44; the game was gone about 10 s later (`run.sh`: "game
    already gone before close request"). Step 2.5: after the close
    request no `FactoryGame*` process ran any more (checked every 5 s,
    none left after about 10 s), so the stub was gone as well. After
    the run: the client and the maintainer's browser. State: "stopped: data-collection consent
    screen".
  - **Cyberpunk 2077** (12:36:07): the fixed EULA condition held: the
    maintainer's allowance for its EULA was merged on `main` at 12:35:31
    (pull request #105, "Allowed by the maintainer" in
    `popular-games.md`). The first `[S_API]` line (12:36:24) named pid
    13040, image name `REDlauncher.exe` (the plan's table named
    `REDprelauncher.exe` from the install folder; the window that showed
    was the game's launcher): the run **does not count** ("the proxy log
    was of REDlauncher.exe"); `observe-13040` was not given to the
    script. Screenshots at about 30 and 56 s: the launcher with its Play
    button and a sign-in link (a link, no prompt; not clicked); no EULA.
    That the visible sign-in link was not a stop is a judgment the agent
    made during the run; the plan's launcher and indicator rules do not
    settle it, and the next Cyberpunk 2077 plan must decide it before
    any click. No recorded data depends on it (the log was not used).
    At 12:37:19 the agent clicked the launcher's Play button, the only
    input the plan allows there. At 12:37:21 `Cyberpunk2077.exe` (pid
    60580) **crashed** (exception `0xc0000005`, faulting module unknown,
    a Windows "Application Error" event) before it loaded the Steam
    API: no `[S_API]` line and no proxy log for it. The launcher was
    gone as well (`run.sh`: "game already gone before close request").
    The cause is open; the folder holds mod files (`mods`, `red4ext`,
    `vortex.deployment.json`).
  - **Forza Horizon 5** (12:41:44): the fixed EULA condition held (pull
    request #105). `[S_API]` pid 32304, `ForzaHorizon5.exe` (counts).
    Screenshots: about 30 s a studio intro; about 56 s the title screen
    ("Enter: start game", "X: accessibility/settings"); about 255 s
    (menu check) the same title screen; after the run the client and the
    maintainer's browser. No sign-in prompt, EULA or other dialog. The
    agent did not press Start: by the agent's prior knowledge of the game
    (not seen in this run), Start continues into the open world with
    the save, and the plan forbids loading a save.
    Closed about 10 s after the close request. Log `observe-32304`.
- **Step 3:** not armed; the script was run on `observe-70872`,
  `observe-62520`, `observe-66820` and `observe-32304` only.

Checked by the script (it prints only counts, interface names,
positions, the `SteamClient` version and game names):

```text
observe-70872.log (Supermarket Simulator) P: proxy line seen
observe-70872.log (Supermarket Simulator) R: 271 interface method calls
observe-70872.log (Supermarket Simulator) C: SteamClient version SteamClient021
observe-70872.log (Supermarket Simulator) V: 7 interface versions, 16 positions: STEAMAPPS_INTERFACE_VERSION008 7; SteamClient021 0 1 2 4 5 12 23 32; SteamController008 2; SteamFriends017 0; SteamInput006 3; SteamUser023 2 12; SteamUtils010 9 14
observe-70872.log (Supermarket Simulator) N: 0 positions new to coverage.md (none); 0 interface versions new to coverage.md (none)
observe-70872.log (Supermarket Simulator): recorded
observe-62520.log (Supermarket Together) P: proxy line seen
observe-62520.log (Supermarket Together) R: 332 interface method calls
observe-62520.log (Supermarket Together) C: SteamClient version SteamClient020
observe-62520.log (Supermarket Together) V: 6 interface versions, 37 positions: STEAMAPPS_INTERFACE_VERSION008 6; SteamClient020 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 22 23 24 27 28 29 30 31 34 35 36 37 38 39 40; SteamController008 2; SteamInput006 3; SteamUser023 2; SteamUtils010 9 14
observe-62520.log (Supermarket Together) N: 0 positions new to coverage.md (none); 0 interface versions new to coverage.md (none)
observe-62520.log (Supermarket Together): recorded
observe-66820.log (Sons Of The Forest) P: proxy line seen
observe-66820.log (Sons Of The Forest) R: 287 interface method calls
observe-66820.log (Sons Of The Forest) C: SteamClient version SteamClient021
observe-66820.log (Sons Of The Forest) V: 8 interface versions, 43 positions: STEAMAPPS_INTERFACE_VERSION008 15 23 26; STEAMTIMELINE_INTERFACE_V001 0 1 3; STEAMUSERSTATS_INTERFACE_VERSION012 0 6; SteamClient021 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 22 23 24 26 27 28 29 32 33 34 35 36 37 38; SteamController008 2; SteamInput006 3; SteamUser023 2; SteamUtils010 9 14
observe-66820.log (Sons Of The Forest) N: 6 positions new to coverage.md (STEAMAPPS_INTERFACE_VERSION008#15, STEAMAPPS_INTERFACE_VERSION008#23, STEAMAPPS_INTERFACE_VERSION008#26, STEAMTIMELINE_INTERFACE_V001#0, STEAMTIMELINE_INTERFACE_V001#1, STEAMTIMELINE_INTERFACE_V001#3); 1 interface versions new to coverage.md (STEAMTIMELINE_INTERFACE_V001)
observe-66820.log (Sons Of The Forest): recorded
Satisfactory: no log given, not run this round
Cyberpunk 2077: no log given, not run this round
observe-32304.log (Forza Horizon 5) P: proxy line seen
observe-32304.log (Forza Horizon 5) R: 275 interface method calls
observe-32304.log (Forza Horizon 5) C: SteamClient version SteamClient021
observe-32304.log (Forza Horizon 5) V: 7 interface versions, 16 positions: STEAMAPPS_INTERFACE_VERSION008 6 7 21 23; STEAMUSERSTATS_INTERFACE_VERSION012 0; SteamClient021 0 2 5 12 32; SteamController008 2; SteamInput006 3; SteamUser023 1 2; SteamUtils010 9 14
observe-32304.log (Forza Horizon 5) N: 2 positions new to coverage.md (STEAMAPPS_INTERFACE_VERSION008#21, STEAMAPPS_INTERFACE_VERSION008#23); 0 interface versions new to coverage.md (none)
observe-32304.log (Forza Horizon 5): recorded
survey: run 4 of 6 games; recorded: Supermarket Simulator, Supermarket Together, Sons Of The Forest, Forza Horizon 5; no interface method calls: none; not run: Satisfactory, Cyberpunk 2077
wave: 80 distinct positions in 10 interface versions; 7 positions new to coverage.md; 1 interface versions new to coverage.md
recorded (popular entries for games.json after the evaluation, if the run reached the main menu): Supermarket Simulator, Supermarket Together, Sons Of The Forest, Forza Horizon 5
experiment 58: survey done
```

The script's "not run this round" for Satisfactory and Cyberpunk 2077
means only that no log of theirs was given; both were started, and
neither run counted (above). Its `recorded` line lists Forza Horizon 5
as well; the menu check decides that (reading below). **P:** every
counted run loaded the proxy; no `PROXY NOT LOADED`.

**Reading** (as fixed before the runs):

- **Supermarket Simulator, Supermarket Together and Sons Of The
  Forest** are **recorded**: the run counted, the script lists them as
  `recorded`, and the menu check showed the main menu (for Supermarket
  Simulator the early menu check above). Each is added to the `popular`
  list of `games.json` with its code and this run's log (`SS`
  `observe-70872`, `ST` `observe-62520`, `SF` `observe-66820`); state
  "recorded (experiment 58)".
- **Forza Horizon 5** stays **planned** with the note "menu not reached
  in experiment 58 (wait 120 s)" and is not added. The plan's reading
  names a menu check that "did not show the main menu"; the title
  screen is not the main menu, and the way past it (by the agent's
  prior knowledge, not seen in this run) loads the save, which the plan
  forbids. The reading does not name this case
  separately, so it is read in the cautious way. A longer wait would
  not change it; a later plan has to decide whether a title screen that
  leads only into the save can count for this game. Its two positions
  new to `coverage.md` (`STEAMAPPS_INTERFACE_VERSION008` 21 and 23) are
  in `observe-32304` only; 23 is in `coverage.md` now through Sons Of
  The Forest, 21 is not.
- **Satisfactory:** "stopped: data-collection consent screen" (the stop
  rule; the run would not have counted anyway, its first `[S_API]`
  process was the stub). Waiting for the maintainer in `digest.md`. A
  later plan must take the `-Shipping` executable's process (the second
  `[S_API]` line), not the first.
- **Cyberpunk 2077** stays **planned** with the note "the proxy log was
  of REDlauncher.exe"; the game itself crashed before it loaded the
  Steam API. Not repeated this round. A later plan: a reference start
  without the proxy (a normal start through the official client, not
  armed; `NOAPP=1` only leaves out the shadow) to see whether it
  crashes regardless, and a counting rule for a launcher that loads the
  Steam API first.
- No dialog of the official client was seen on the screenshots and
  none was closed; the run notes record no rate limit or warning from
  Valve.

**`games.json` and coverage:** three `popular` entries (`SS`, `ST`,
`SF`); `coverage.py` regenerated `coverage.md` and `gaps.md`: 234
positions recorded with all games, 169 confirmed, 65 open (before: 228,
169, 59); the M4 games alone unchanged at 205 and 159; the popular games
alone 78 positions, 67 confirmed, 11 open. New with Sons Of The Forest:
`STEAMAPPS_INTERFACE_VERSION008` 15, 23 and 26 and the interface
version `STEAMTIMELINE_INTERFACE_V001` (0, 1 and 3), all "not known".
No `status.json` change: no meaning is claimed.

## Second wave of popular-game recordings (experiment 59)

Experiment 58 left three popular games open (`popular-games.md`):
Forza Horizon 5 stayed at its title screen, because the plan forbade the
Start press that, by the agent's prior knowledge (not seen), continues
into the save; Satisfactory stopped at its data-collection consent
dialog, and its first `[S_API]` process was the stub
`FactoryGameSteam.exe`, not the `-Shipping` executable; Cyberpunk 2077's
first `[S_API]` process was its launcher `REDlauncher.exe`, and after
the launcher's Play button `Cyberpunk2077.exe` crashed before it loaded
the Steam API. Since then the maintainer has decided ADR 0072 (any
in-game input that serves the shim, as the plan names it) and closed
Satisfactory's consent dialog in person (`popular-games.md`, "Allowed by
the maintainer"). This plan runs the three again. It is a **survey**: no
meaning is claimed and nothing in `status.json` changes. Each game's row
in `popular-games.md` is the written purpose ADR 0044 asks for.

### Which games (2026-12-01)

Local facts as in experiment 58 (app manifests and file names, read on
2026-12-01; no anti-cheat named in any install folder or store page;
store pages not read again). The `StateFlags` line is read again before
each run.

| Order | App | Name | Code | Counted executable (`EXE=`) | Other `[S_API]` process seen in experiment 58 | Allowed by the maintainer (`popular-games.md`) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1551360 | Forza Horizon 5 | FH | `ForzaHorizon5.exe` | none | Xbox sign-in (done in person), 3rd-party EULA |
| 2 | 526870 | Satisfactory | SA | `FactoryGameSteam-Win64-Shipping.exe` | `FactoryGameSteam.exe` (the stub, first) | none needed; its consent dialog was closed by the maintainer in person, and the agent never answers it |
| 3 | 1091500 | Cyberpunk 2077 | CP | `Cyberpunk2077.exe` | `REDlauncher.exe` (the launcher, first) | 3rd-party EULA |

Order: Forza Horizon 5 first, because ADR 0072 was decided for it;
Satisfactory second (no launcher, no input); Cyberpunk 2077 last,
because it needs a start without the proxy first and may not get a run
with the proxy at all. The codes are new in `games.json`.

**Decisions** (by the agent under the maintainer's delegation of
2026-11-23, ADR 0060, from ADR 0071 and 0072):

- **Which log counts.** `run.sh` counts the process of the first
  `[S_API]` line by default. This plan uses its new `EXE=<image name>`
  (this pull request, `tools/shim/pick_pid.py`): after the capture,
  `run.sh` reads the image name of every process the capture's lines
  name (`tasklist /FO CSV`, which prints long names in full, unlike the
  table format), counts the first one whose image name is the table's
  executable (ignoring case), closes that one, and writes an
  `image <app> observe-<pid>.log <image name>` line directly before its
  `log` line in `starts.log`. The script accepts a log only if that
  `image` line names the table's executable (`observelog.image_of`). If
  no process of that name runs when the capture ends, `run.sh` prints
  `no S_API line seen of <EXE>` and takes its no-`[S_API]` branch (it
  closes every process of the game's folder and writes `log` lines
  without an `image` line, which the script rejects): the run does not
  count. Why this way: the image name is read by a tool, not judged by
  the session during the run; the check that it matches is in the
  script, so a helper's log cannot be counted by mistake; and the
  default of `run.sh` stays as it is for every other plan. The process
  must still run when the capture ends; Satisfactory's `-Shipping`
  process did in experiment 58 (it ran until the close request), and
  `Cyberpunk2077.exe` is checked by the start without the proxy below.
  The same is used for Forza Horizon 5, whose only `[S_API]` process
  was its executable, so that all three logs carry the same check.
- **No game of the maintainer runs (fixed precondition).** The
  maintainer plays on this computer (experiment 58's first Supermarket
  Simulator run started while Forza Horizon 5 ran). Directly before
  **every** start of this plan (each `run.sh` and the start without the
  proxy), the main session runs, from Git Bash:

  ```sh
  powershell -NoProfile -Command "Get-Process | Where-Object { \$_.Path -like '*\\steamapps\\common\\*' } | ForEach-Object { \$_.Id.ToString() + ' ' + \$_.ProcessName }"
  ```

  It lists every process whose executable lies under a `steamapps\common`
  folder of any library (tested on the planning day: it printed nothing
  while no game ran). `Get-Process` leaves `Path` empty for a process
  that runs elevated (as administrator) when the check itself does not;
  such a process would be missed. None of the three games runs elevated
  (the official client started all three without an administrator
  prompt in experiment 58), so this does not matter here. Only if it
  prints nothing is the game started. If it prints a process, nothing
  is started and nothing is closed (a game the agent did not start is
  never touched); the check is repeated
  every 5 minutes, and the experiment waits. To keep the time between
  the check and the launch short, the check is made only once the last
  line of `starts.log` is at least 65 s old, so that `run.sh` does not
  wait for its gap after the check. If a game the agent did not start
  appears during a run (on a screenshot or in the check after the run),
  the run still ends as planned, and the result records it.
- **Forza Horizon 5: Start is pressed (ADR 0072).** The maintainer
  allowed it in so many words ("Du darfst in forza auch auf spielen
  klicken"). The run counts when the game is **past the title screen**
  (defined in the reading below), not "at the main menu": the title
  screen is the only menu experiment 58 saw before the game's world.
  Its Xbox sign-in and EULA are allowed (`popular-games.md`); a new
  sign-in, account, EULA, agreement or consent prompt is still a stop.
  That the game may go online on its own after Start, with the
  maintainer's Xbox account, is the game's doing (ADR 0071, ADR 0072
  section 5); the agent never picks an online, multiplayer, co-op,
  convoy, session or lobby option and never answers an invitation.
- **Cyberpunk 2077: first a start without the proxy.** Experiment 58's
  crash happened before `Cyberpunk2077.exe` loaded the Steam API, so
  the proxy was most likely not involved, but that is not known. A
  normal start through the official client with nothing armed (step 5
  below) shows whether the game crashes regardless; the folder holds
  files of installed mods (`mods`, `red4ext`,
  `vortex.deployment.json`), and the agent changes no mod file. Only if
  it runs to P+120 s without the proxy (step 5) is it run with the
  proxy. The start without the
  proxy is a game start like any other (ADR 0052's 1-minute gap,
  ADR 0044's 10 minutes); it writes no proxy log and nothing is given
  to the script.
- **Cyberpunk 2077's sign-in link is not a stop.** The launcher shows a
  sign-in link beside its Play button (experiment 58: a link, no
  prompt). Under ADR 0072 section 4, a sign-in or account link that the
  agent does not click, with no prompt shown, is not a stop: it is
  neither a prompt nor a signed-in state (ADR 0071 section 4, "Sign-in
  states during a run"). The agent never clicks it. A window, dialog or
  overlay that asks to sign in, create or link an account (even with a
  "skip" or "later" button) is a stop.
- **Mod files.** As in experiment 58: games are used as installed
  (ADR 0071); a window of an installed mod or mod loader gets no input,
  and a recording may contain calls that mods make; the result says so.
- **Size.** Nothing is downloaded. A game whose `StateFlags` is not `4`
  when its turn comes is not run this round.

**ADRs.** ADR 0071 and 0072 (with 0044, 0045, 0049, 0052, 0060 and 0070)
allow these runs with the test account and borrowed licences. ADR 0072
is part of this pull request. `reborn-shim-protocol` does not change.

### Experiment 59 (planned 2026-12-01, before the runs)

**Steps for the main session** (in a normal terminal, not the desktop
app; on this plan's branch at the commit that sets `PLAN_COMMITTED`,
proxy built from it with `cargo build -p reborn-shim-observe`; no
`rebornd`, which `NOAPP=1` does not need):

1. Check: the official client runs and is signed in to the test account
   (`run.sh` checks this again before each start with
   `check_account.py`); `target/debug/reborn-observe.exe status` says
   not armed.
2. Before each start below: read the game's `StateFlags` line of its app
   manifest (only that line; only `4` is run), wait until the last line
   of `starts.log` is at least 65 s old (and, after step 5, until its
   start is at least 65 s ago), then the fixed precondition above (no
   process under `steamapps\common`).
3. **Forza Horizon 5:**
   1. Start `NOAPP=1 EXE=ForzaHorizon5.exe tools/shim/run.sh 1551360 300 150`
      in the background. `run.sh` sends the close request after the
      capture plus the wait, about **450 s** after the launch; with up to
      two minutes to close, the run stays within ADR 0044's 10 minutes.
   2. Screenshots with `tools/shim/shot.ps1`, timed from the `launched`
      line in `run-live.txt`, at about **30, 45, 60, 75, 90, 105, 120
      and 135 s** until one shows the title screen ("Enter: start
      game"). Right after the first screenshot that shows it (within
      about 3 s, see "Timing of every key and click"), and not before
      45 s, the agent presses Enter once:
      `powershell -NoProfile -ExecutionPolicy Bypass -File tools/shim/key.ps1 -Image ForzaHorizon5.exe`.
      If `key.ps1` prints `not sent` (another window is in front), the
      agent tries again after the next screenshot of the list, at most
      three tries in all; it never brings the window forward itself. If
      no screenshot up to 135 s shows the title screen, or no try was
      sent, nothing is pressed: "title screen not passed".
   3. After the Start press at time T: screenshots at about **T+30,
      T+60, T+120, T+180 and T+240 s** (only those before 420 s), the
      **screen check** at about **435 s** after the launch (just before
      the close request), and once more after `run.sh` ended. On a
      screenshot from T+30 to T+240, the agent presses Enter once with
      `key.ps1`, within about 3 s of that screenshot, if it shows either
      a screen of the game which only informs and names a single key to
      continue (for example news, a welcome-back notice or a "press
      Enter" prompt), or a choice screen whose focused (preselected)
      option, as the screenshot shows it, is a difficulty, a car with no
      price or purchase marker, or a solo or offline option (`key.ps1`
      sends only Enter or Space, so Enter accepts only that preselected
      option; the agent never moves the focus). At most five such
      presses in the run, both kinds together. Nothing else: no
      driving, no menu navigation, no Escape, no change of the focused
      option. A choice screen whose focused option is anything else, or
      any choice about an online, co-op or multiplayer session, a
      profile or account, a store or purchase, a consent or a setting,
      gets no input (a prompt of a kind named in the stop rules is a
      stop); the reading below then applies.
   4. Each screenshot is looked at for dialogs and the screen's state,
      then deleted (ADR 0044). The result records per screenshot only a
      short description ("studio intro", "title screen", "loading
      screen", "game world with HUD", "game menu", "notice of the game:
      <kind>", "dialog of the official client: <kind>"); nothing shown
      on it, such as an account, player or gamertag name or other
      players' names, goes into the repository, a log line or a
      message.
4. **Satisfactory:**
   1. Start `NOAPP=1 EXE=FactoryGameSteam-Win64-Shipping.exe tools/shim/run.sh 526870 120 90`
      in the background (close request about **210 s** after the
      launch).
   2. Screenshots at about **30 s** and **60 s**, the **menu check** at
      about **195 s**, and once more after `run.sh` ended; looked at and
      deleted as in 3.4.
   3. Input: **none**. Experiment 58 reached the main menu without any.
5. **Cyberpunk 2077, start without the proxy** (`reborn-observe status`
   is read right before and must say not armed):
   1. Start it as `dbwin.ps1` does, without arming:
      `powershell -NoProfile -Command "Start-Process 'steam://rungameid/1091500'"`;
      note the time L. Nothing is written to `starts.log` (the start
      does not go through `run.sh`); the next start keeps the gap by
      waiting at least 65 s after L, checked by the session (step 2).
   2. Screenshots at about **L+30, L+45, L+60, L+75 and L+90 s** until
      one shows the launcher with its Play button. Right after it (within
      about 3 s), the agent clicks the launcher's Play button once
      (`click.ps1`, full size coordinates; time P). Nothing else in the
      launcher; the sign-in link is not clicked. If the launcher shows a prompt
      (sign-in, account, agreement, consent, mod or settings question)
      or never shows by L+90 s, nothing is clicked; the start is closed
      as in 5.4, Cyberpunk 2077 is not run with the proxy this round,
      and a prompt is a stop as in the stop rules.
   3. From P on, every 5 s up to **P+120 s**:
      `tasklist /FI "IMAGENAME eq Cyberpunk2077.exe" /FO CSV /NH` (the
      process ID only). Screenshots at about **P+30, P+60 and P+120 s**.
      At P+120 s, the Application Error events since L:
      `powershell -NoProfile -Command "Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Application Error'; Id=1000; StartTime=(Get-Date '<L>')} -ErrorAction SilentlyContinue | Where-Object { \$_.Properties[0].Value -eq 'Cyberpunk2077.exe' } | ForEach-Object { \$_.TimeCreated.ToString('HH:mm:ss') }"`
      (only the times are printed; on the planning day the first field
      of these events was checked to be the faulting executable's name,
      and experiment 58's crash showed as one at 12:37:21). No input in
      the game.
   4. At P+120 s (or as soon as no process of the game runs any more):
      a normal close request to every process under the game's folder
      (`taskkill /PID <pid>` per process), and after two minutes
      ADR 0060's forced kill of any that still runs.
   5. The outcome, fixed here: **crashed** if an Application Error
      event for `Cyberpunk2077.exe` after L is listed, or if
      `Cyberpunk2077.exe` was seen and then ended before P+120 s
      without a close request; **not started** if `Cyberpunk2077.exe`
      was never seen up to P+120 s (or the Play button was never
      clicked); **ran to P+120 s** if it was seen and still ran at
      P+120 s, with no such event (it is watched only that long, so this
      does not say that it would not crash later). Only **ran to
      P+120 s** leads to step 6.
6. **Cyberpunk 2077, with the proxy** (only if step 5 gave "ran to
   P+120 s"):
   1. Start `NOAPP=1 EXE=Cyberpunk2077.exe tools/shim/run.sh 1091500 180 180`
      in the background (close request about **360 s** after the
      launch). The capture of 180 s leaves time for the launcher click
      and the game's own `[S_API]` line. The wait is kept short so that
      the launcher's close (6.3) fits: in the worst case the game is
      force-closed at about 480 s (ADR 0060) and the launcher at about
      600 s, which is ADR 0044's 10 minutes and not more.
   2. Launcher: as in 5.2 (screenshots at about 30, 45, 60, 75 and 90 s;
      one click on its Play button within about 3 s of the first that
      shows it, at time P; the sign-in link is not clicked). Then
      screenshots at about **P+30, P+60, P+120 and P+180 s** (only those
      before 330 s), the **menu check** at about **345 s**, and once
      more after `run.sh` ended. On a screenshot from P+30 to P+180 that
      shows a screen of the game which only informs and names a single
      key to continue (for example "press any key" or a notice with one
      continue button), the agent presses Enter once within about 3 s
      (`key.ps1 -Image Cyberpunk2077.exe`; Space only if the screen
      names Space), at most three such presses in the run. No main-menu
      choice (no Continue, Load or New Game), no settings.
   3. The launcher (`REDlauncher.exe`, or any other process of the
      game's folder) gets a normal close request as soon as
      `Cyberpunk2077.exe` is gone (after `run.sh`'s close request, or
      earlier if the game exits by itself; checked every 5 s), and
      ADR 0060's forced kill two minutes later if it still runs.
7. After every `run.sh` run (steps 3, 4 and 6): `run.sh`'s output shows
   every `[S_API]` process with its image name (`S_API pid <n>:
   <image>`) and the `chosen` line; the result records them. No process
   from the game's folder may still run (for example Satisfactory's
   stub; Cyberpunk 2077's launcher is handled by 6.3); one that does gets
   a normal close request and, after two minutes, ADR 0060's forced kill
   of that process only.
8. `target/debug/reborn-observe.exe status` says not armed (if `run.sh`
   ended early, `reborn-observe disarm`). Then, **before** `games.json`
   or `coverage.md` change,
   `python tools/shim/experiments/059_popular_wave2.py <logs>` with the
   logs `run.sh` named (`log observe-<pid>.log`), full paths: one per
   game whose run counted, none of a game stopped, not run, or whose run
   did not count. This step also follows any stop; it starts no game.
9. Then the follow-ups of the reading below (`games.json`,
   `coverage.py`, `popular-games.md`, `PROGRESS.md`, `digest.md`).

**Input during the runs** (ADR 0072: the plan names it): exactly what
steps 3, 4, 5 and 6 name, and nothing else. Forza Horizon 5: Enter once
at the title screen, and Enter on up to five screens that only inform or
whose preselected option is a difficulty, a car without a price or
purchase marker, or a solo or offline option (step 3.3).
Satisfactory: none. Cyberpunk 2077: one click on the launcher's Play
button in each of its two starts, and, in the run with the proxy, Enter
(or Space) on up to three screens that only inform. Every key goes
through `key.ps1`, which sends only to a foreground window of the named
executable. An informational dialog of the official client (ADR 0070:
only OK, Cancel or close, changing nothing) may be closed; it is
recorded in the result.

**Timing of every key and click** (amended before any run, after the
plan time was first set: looking at a screenshot takes the agent longer
than 3 s, so the 3 s rule could not be met as written). Every key press
or click goes through a **screen guard**:

1. The agent looks at a screenshot A (`tools/shim/shot.ps1`, a fresh
   file name) that shows the expected screen and picks on it, in A's
   half-size coordinates: a **prompt region** tight around the text
   that names the key to be pressed (for example "Enter: start game")
   or, for a click, the button's label (the click point divided by 2
   must lie inside it); and, where the screen's background is static
   (the launcher, a notice, a menu), a **centre region** covering the
   middle of the screen, where a dialog would open. Where the
   background is animated (Forza Horizon 5's title screen) a centre
   region cannot be used; then only the prompt region is guarded, and
   the remaining risk (a dialog that leaves the prompt visible) is
   accepted here, covered by point 4.
2. Then one command chained with `&&`, so that the exit codes decide:
   `powershell ... shot.ps1 -Out B && python tools/shim/same_screen.py
   A B --region <prompt> [--region <centre>] && powershell ...
   key.ps1 -Image <exe>` (or `click.ps1 -X <x> -Y <y>`). B is a new file
   name for every guard. `same_screen.py` passes only if B is a
   different, newer file than A and at most 5 s old, and in every
   region the mean absolute RGB difference is at most 12 **and** at most
   1 % of the pixels changed by more than 40 in a colour channel (so
   thin text that vanished fails). The gap between B and the key is
   then about 1.5 to 2.5 s (Python and PowerShell start-up); it is
   narrowed, not closed.
3. If the guard fails (`different` or an error), nothing is pressed or
   clicked. It does not use up one of a step's presses (3.3) but counts
   as one of the "at most three tries" of 3.2 (together with `not
   sent`); in 5.2 and 6.2 it counts as "this screenshot did not show
   the launcher", and the next screenshot of the step's schedule
   becomes the new A, within the step's L+90 s or 90 s bound. In 3.2
   and 3.3 a retry may take an extra screenshot A off the schedule
   right away; extra screenshots are never taken beyond a step's last
   scheduled time (135 s in 3.2, T+240 s in 3.3).
4. B is looked at right after the command, like every screenshot. If B
   or the next screenshot shows a screen of a stop kind (EULA,
   agreement, consent, sign-in, purchase, invitation), the result
   records that the key or click may have reached it, and it is a stop
   for that game.

The result records per guard the regions' kinds (not their contents)
and the printed differences. Reason: `key.ps1` checks only which
program is in front, not what it shows, and `click.ps1` checks nothing;
an EULA or consent screen of the game belongs to the game's own
process. When `key.ps1` prints `not sent`, its line names the program
in front; the result records only "not sent (another window in
front)", never that program's name. Where the steps above say "within
about 3 s" of a screenshot, the screen guard is meant.

**Stop rules** (ADR 0071 section 4, ADR 0072 section 3; ADR 0044 as
amended by 0060 and 0070). A stop for a game means: nothing is entered
or clicked in what caused it; the game is closed with a normal close
request to its process and, after two minutes, ADR 0060's forced kill;
the run does not count, its log is not given to the script, the game is
not started again this round, it is recorded as "stopped: <why>" in
`popular-games.md` and under "Waiting for the maintainer" in
`digest.md`; and the experiment goes on with the next game once
`run.sh` ended. Stops for a game:

- any sign-in, account creation or account-linking prompt (Xbox or
  Microsoft, Epic or EOS, GOG or any other), even one with a "skip"
  button; for Satisfactory and Cyberpunk 2077 also any signed-in or
  online indicator of a service other than Steam (not allowed for them,
  ADR 0071). For Forza Horizon 5 the signed-in Xbox state and the game
  going online on its own are allowed; a new prompt is not. A sign-in
  link that is not clicked is not a stop (ADR 0072 section 4);
- an EULA, agreement, privacy or data-collection consent screen of the
  game or its launcher, including Satisfactory's consent dialog if it
  shows again (the maintainer's entry does not let the agent answer it);
  a purchase or payment screen;
- an invitation, or a prompt to join or create an online session,
  convoy, lobby or event with other players;
- a Windows administrator (UAC) prompt;
- an anti-cheat shown at the run: "unsupported: anti-cheat", never
  retried; a DRM refusal: "unsupported: DRM", nothing looked at;
- the official client says the borrowed game is not available: a
  notice that only informs may be closed under ADR 0070; the game is
  "stopped: borrowed game not available" and not retried this session
  (red line 8).

Stops for the **whole experiment**: a dialog of the official client that
is not informational (an agreement or EULA, a cloud conflict, a
purchase, a sign-in, an update, a setting) is left open with nothing
clicked, and no further game starts while it is open; a rate limit or
warning from Valve stops all further starts (ADR 0052). Logs of games
already run are still evaluated (step 8).

A game that does not start, crashes before the close request, gives
`no S_API line seen`, `no S_API line seen of <EXE>` or
`PROXY NOT LOADED` does not count and is not repeated this round. A game
still running two minutes after the close request is ended under
ADR 0060; its run still counts.

**Predictions** (survey only, the script's labels; no meaning is
decided):

- **P:** the proxy's first line (`loading the real DLL from …`) is in
  the log (the path is never printed). Beside it, the main session
  records from `run.sh`'s output whether an `[S_API]` line named the
  proxy (`shim-observe`) or `run.sh` printed `PROXY NOT LOADED`.
- **R:** the number of interface method calls.
- **C:** the `SteamClient` version the game asked `CreateInterface` for.
- **V:** the interface versions called, and the positions called in each.
- **N:** which of those positions and interface versions `coverage.md`
  does not list yet (as it is before this experiment's games are
  added), per game and for the wave together.
- **Screen check** (from the screenshots, not the script): Forza
  Horizon 5 past the title screen; Satisfactory and Cyberpunk 2077 at
  the main menu.
- **Cyberpunk 2077 without the proxy** (from step 5, not the script):
  crashed, not started, or ran to P+120 s.

Expected beforehand, without a source and not a verdict: Forza Horizon
5 calls positions after Start that its title screen did not (experiment
58: 16 positions); whether Cyberpunk 2077 crashes without the proxy is
not predicted.

**Reading, fixed beforehand:**

- **Forza Horizon 5 is past the title screen** if the screen check
  (about 435 s) shows the game after the Start press: its world with the
  game's driving display (a car with the speedometer or the mini map),
  or a menu screen of the game other than the title screen, shown after
  the Start press; and none of: the studio intro, the title screen
  ("Enter: start game"), a loading screen (a progress or loading
  indicator without the world), a prompt for sign-in, account,
  agreement, consent or an online session, a screen that asks for a
  choice, or a dialog of the official client. When the agent cannot
  tell, it is not past the title screen.
- A game whose run counted (its `image` line names its executable),
  which the script lists as `recorded`, and whose screen check passed
  (Forza Horizon 5: past the title screen; Satisfactory and Cyberpunk
  2077: the main menu, as in experiment 58) is **recorded**: it is added
  to the `popular` list of `tools/shim/games.json` as `[code, name, app
  ID, log, "agent"]`, with the table's code and this run's log, and its
  state in `popular-games.md` becomes "recorded (experiment 59)" (for
  Forza Horizon 5: "recorded (experiment 59, past the title screen with
  Start pressed, ADR 0072)").
- A game the script lists as `recorded` whose screen check did not pass
  stays "planned" with the note "<what the screen check showed> in
  experiment 59" and is not added; for Forza Horizon 5 also "title
  screen not passed" if Enter was never sent (step 3.2).
- A game with no interface method calls stays "planned" with that note
  and is not added. A run that did not count (`no S_API line seen of
  <EXE>`, a crash, `PROXY NOT LOADED`) stays "planned" with that note.
- **Cyberpunk 2077 without the proxy:** "crashed" makes the game
  "stopped: `Cyberpunk2077.exe` crashes at start without the proxy as
  well (experiment 59; installed mods)", written into "Waiting for the
  maintainer" in `digest.md` (only the maintainer may change the mods);
  "not started" makes it "stopped: `Cyberpunk2077.exe` did not start
  without the proxy (experiment 59)", likewise. In both cases there is
  no run with the proxy. "Ran to P+120 s" leads to the run with the
  proxy, read as above; if that run crashes, the game stays "planned"
  with the note "crashed with the proxy armed; without the proxy it ran
  to P+120 s (experiment 59)", which a later plan looks at; it is not
  repeated this round.
- Stopped and unsupported games: as in the stop rules. Games not run
  (`StateFlags` not 4, the experiment stopped) are "not run" in the
  result; their state does not change.
- After the `games.json` change, `python tools/shim/coverage.py`
  regenerates `coverage.md` and `gaps.md` (never edited by hand), and
  `PROGRESS.md`'s "Popular games" section and its "Last updated" line
  take the new counts. The result quotes the script's lines and records
  per game the `S_API pid` and `chosen` lines of `run.sh`, every input
  given (key or click, screen, time), every closed dialog, every stop,
  the screen check, and for Cyberpunk 2077 the outcome of step 5 and
  its mod files.
- The script's last line is `experiment 59: survey done`. A rejected
  log or a rejected `coverage.md` gives `experiment 59: not decided (a
  log or coverage.md was rejected) -> MISMATCH`, and then nothing is
  added.

**Script:** `tools/shim/experiments/059_popular_wave2.py`. It rejects a
log given twice, a log file that does not exist, a log `starts.log` does
not tie to one of the three games (an M4 game, a game of experiment 58,
or a log missing from `starts.log`), a log without an `image` line
directly before its `log` line or whose `image` line names another
executable (Satisfactory's stub, Cyberpunk 2077's launcher), a second
log of a game, and a log whose start is earlier than `PLAN_COMMITTED`
(left `None` until the plan commit after review, so every log is
rejected until then); it also rejects a `coverage.md` without its
position table or one that already lists one of the three games by code
or app ID (the script must run before they are added). It prints only
counts, interface names, positions, the `SteamClient` version, image
names and game names, never a path, an address, a register value or a
text from a call. `--self-check` runs `main` on made-up logs, a made-up
`starts.log` and a made-up `coverage.md` in a temporary folder
(`LOCALAPPDATA` pointed there): 20 cases with exact lines, among them
plan time not set, a log given twice, a wrong game (an M4 game and a
game of experiment 58), a helper's log (the stub, the launcher), a log
without an `image` line, a reused log name whose last run has no `image`
line, an image name in other case, a second log of a game, a log
started one second too early and one started exactly at the plan time,
a log missing from `starts.log`, a missing log file, `coverage.md`
listing a game of this experiment (by code and app ID, by app ID, by
code) or lacking its position table, new positions and a new interface
version beside known ones, a log without method calls and without the
proxy line, no game run, and in every case a check that no made-up path,
register value or text is printed. `python -I tools/shim/pick_pid.py
--self-check` checks the process choice on made-up captures and made-up
`tasklist` output (10 cases); `key.ps1`'s refusal (another program's
window in front, a key outside Enter and Space) was tried on the
planning day without sending a key; its sending path is first used in
this experiment's runs.

**Plan time** (`PLAN_COMMITTED`, local committer time of the plan after
review, as `run.sh` writes `starts.log`): not set yet (`None`); it is set
in a follow-up commit after the review. A log started earlier is
rejected.
