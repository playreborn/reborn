# Shim progress

How far Reborn is on the way to **milestone M4**: the 20 games of
[`m4-games.md`](m4-games.md) start, play, keep achievements and cloud
saves on a computer where the official Steam client was never
installed. Since ADR 0071 it also tracks a second list, the popular
games (section "Popular games" below). Written for people, not for
tools; the detailed records are linked at the end.

**Last updated:** 2026-12-01 (ADR 0072: any in-game input that serves the shim, in any game, as the plan names it; experiment 59 planned: Forza Horizon 5 with Start pressed, Satisfactory with the `-Shipping` process's log after the maintainer closed its consent dialog, Cyberpunk 2077 after a start without the proxy; counts unchanged; experiment 58 run: Supermarket Simulator, Supermarket Together and Sons Of The Forest recorded, 3 of 7 popular games, 78 positions, 67 confirmed; Sons Of The Forest brings 6 new positions, so 234 positions with all recorded games, 169 confirmed, M4 unchanged; Forza Horizon 5 stayed at its title screen (menu not reached), Cyberpunk 2077 crashed after its launcher before loading the Steam API, Satisfactory stopped at its data-collection consent dialog; the maintainer allowed the EULAs of Cyberpunk 2077 and Forza Horizon 5; experiment 58 planned: the first wave of popular-game recordings; Sons Of The Forest and Supermarket Together added to the popular list, now 7 games, 0 recorded; Cyberpunk 2077 and Forza Horizon 5 stopped before any run, their store pages name a 3rd-party EULA that is not allowed; ADR 0071: a second list of popular games beside M4, borrowed by the test account through Steam Families, with its own section below and its own counts in `gaps.md`; 5 planned, 0 recorded, Rust not observed because of its anti-cheat; `gaps.md` now ranks open positions by the number of M4 and popular games together, M4 numbers unchanged; second round for The Thief after its update: experiment 51 matched, `BOverlayNeedsPresent` confirmed for `SteamUtils010` 18, 10 and 26 narrowed, so 228 positions with the games outside the M4 list, 169 confirmed; experiment 48's 022 part not decided, the updated game now asks for `SteamUser023` instead of `022`, so `SteamUser022` stays a candidate with no current caller among the recorded games; experiment 56: no third caller of `GetCurrentGameLanguage` found, stopped at Aperture Desk Job's controller dialog; Classic Marathon recorded as a third game outside the M4 list, so 228 positions with those games, 168 confirmed; the proxy now answers `SteamInput006` `Init` after experiment 55 matched, runs without a controller; experiment 55: the repeat of the answer-mode run of `SteamInput006` `Init` in the proxy, with two screenshots per game fixed in advance, matched in all three games, so answer mode for `Init` may be merged in a follow-up pull request with a review pass, for runs without a controller; experiment 54: the first answer-mode run of `SteamInput006` `Init` in the proxy mismatched on the first-screen check in HoloCure only (a black frame, most likely an intro fade, from a later screenshot not used for the result), everything else matched in all three games, so `Init` stays shadow-only in the proxy and a repeat needs a less strict screen check; experiment 53: the proxy's answer mode for `GetCurrentBatteryPower` validated in live runs, five games reached their first screen and behaved as with the official client's answer, on AC power; proxy answer mode for `GetCurrentBatteryPower` after experiment 52, `SteamInput006` `Init` stays shadow-only in the proxy until a planned answer-mode experiment; experiment 52: shadow mode matched under a plan for `SteamInput006` `Init` in three games and the battery level (`SteamUtils010` 14, on AC power) in five, so answer mode may follow for both in separate reviewed PRs; `GetCurrentGameLanguage` matched in its only two recorded callers and stays shadow-only; experiment 51: `GetIPCountry` and `GetSteamUILanguage` confirmed for `SteamUtils010` 4 and 23, 17 narrowed with no separating experiment, 10, 18 and 26 not run while The Thief waits for an update; no shim answer, the country is location data from Valve and Reborn has no UI language setting yet; experiment 48: `GetSteamID` confirmed for `SteamUser021` position 2 in Baldi's Basics and HoloCure, and answered by the shim like `020` and `023`; `SteamUser022` not run, the game waits for an update; experiment 47: `GetResultItems` and `GetItemDefinitionIDs` confirmed for `STEAMINVENTORY_INTERFACE_V003` 1 and 21; 6, 11, 13 and the callbacks 4700 and 4701 mismatched and stay open; no shim answer, both need an inventory request to Valve; experiment 44: `RequestGlobalStats` and `GetGlobalStat` confirmed for `STEAMUSERSTATS_INTERFACE_VERSION013` 37 and 39, and callback 1112 as "global stats received"; no shim answer, it needs a global-stats request to Valve; experiment 45: `SetWarningMessageHook` confirmed on `SteamClient018` and `019` 34, and position 7 recorded as `SetLocalIPBinding` under A1 to A4; the shim answers all four, so Gravitas and Dark Deception no longer stop at 7 or 34; the shim answers `GetSteamID`, `SteamUser020` and `023` position 2, with the account's Steam ID from `rebornd`, ADR 0068; experiment 41: `GetCurrentGameLanguage` confirmed and answered by the shim; experiment 40: `SetWarningMessageHook` confirmed on `SteamClient020`, `021`, `023` and answered by the shim; experiment 38: `GetSteamID` confirmed for `SteamUser020` and `023` position 2, and bytes 4..20 of the stats callback 0x44d; the shim answers controller `RunFrame` and `SteamInput006` `Init`).

## In one sentence

We know what roughly half of the Steam functions our 20 games use mean,
but no game runs fully without Steam yet: **M4 is about 15 to 20 % done**
(an estimate, see below).

## Where we are

| Area | State | Roughly |
| --- | --- | --- |
| Steam functions whose meaning is confirmed | 159 of the 205 positions our 20 M4 games call (this percentage counts the M4 games only; with the 3 recorded games outside the M4 list, ADR 0056, and the 3 recorded popular games, ADR 0071: 169 of 234, 72 %) | **78 %** |
| Of those, answered by the shim itself | connecting to Steam, handing out the interfaces, cleaning up at exit, the app ID, the battery level, accepting the warning hook (`SteamUtils009` 16 and `SteamClient018` 34, `019` 34, `020` 34, `021` 32, `023` 30), accepting the local IP binding (`SteamClient018` and `019` 7, ignored), the per-frame controller calls (`RunFrame`), starting controller input (`SteamInput006` `Init`), the game's language (`GetCurrentGameLanguage`, from the app manifest) and the account's Steam ID (`GetSteamID`, `SteamUser020`, `021` and `023` 2, from `rebornd`) | **about 40 %** of all positions |
| Callbacks (messages from Steam to the game) | how they are delivered is confirmed (header, polling, freeing), and the shim has that delivery machinery (a queue per handle, handing over and freeing); no callback content is in the shim yet, so it delivers nothing to games; 4 of 15 recorded message types have a confirmed meaning ("stats received", "stats stored", "call completed", "global stats received") | **about 25 %** |
| Real data from Valve inside the shim (ownership, DLC, achievements, cloud) | ADR 0055 accepted; stage 0 started: `rebornd` answers `AppOwnership` over the shim channel for the game and the DLC its depots name (strict, other apps refused), from the account's licence list loaded at a shim-mode launch; it also answers `RequestStats` for the run's own app (`Accepted`, then the event `StatsReceived` with Valve's result and English achievement names, from `Session::user_stats`, one `ClientGetUserStats` per run, no writes), and the cloud reads `CloudFileSize` and `CloudRead` from the run's cloud folder (`<Reborn data>/cloud/<account>/<app>/`, names checked, no symlinks, quota at most 16 MiB; at a shim-mode launch the folder is filled from Valve's cloud by the L/C/B rules with a base file next to it, a true conflict refuses the launch until the user picks a version (IPC 1.13 `CloudConflict`, GUI question, `reborn-cli daemon launch --cloud`); no writes by the game, no uploads); read-only shadow sessions: `reborn-observe arm --app` registers the game with a signed-in `rebornd`, the proxy claims it and compares `BIsSubscribed` with Reborn's answer (match or mismatch only; any logoff stops it) — first live run matched in 3 of 3 games; it also compares the size, app ID and result of each stats callback 0x44d (ran live in experiment 30: matched), and `GetFileSize` and `FileRead` (size and SHA-1) with a shadow folder `rebornd` fills from Valve once per shadow run (ran live in experiment 33: matched), and the persona name at `SteamFriends017` 0 by digest (ran live in experiment 33: matched); in shim mode the shim now answers `BIsSubscribed` (`STEAMAPPS_INTERFACE_VERSION008` 0) with `rebornd`'s `AppOwnership` for the game itself (maintainer OK; no answer from `rebornd` stops the game), and `GetSteamID` (`SteamUser020`, `021` and `023` 2) with the Steam ID of the Valve session the game was launched in (ADR 0068, protocol 0.6; signed out or another account stops the game); DLC (position 7), stats, stores and cloud writes still to come, and the shim does not send the cloud requests yet, so no game runs on it yet | **about 10 %** (estimate; one ownership call and the Steam ID answered by Reborn in the shim, not yet run in a game) |
| Games that run with no Steam installed | not tested on a clean computer yet | **0 of 20** |
| **M4 overall** (estimate) | | **about 15–20 %** |

The percentages for "M4 overall", the shim share and callbacks are
judgement calls: the work left (callbacks, real data from Valve, a clean
test computer) is larger per step than the positions done so far. The
first two rows are counts from [`coverage.md`](coverage.md).

## Popular games

A second list beside M4 (ADR 0071): well-known games the maintainer
wants Reborn to run, borrowed by the test account through Steam
Families. They do not change M4 or the percentages above. The planned
games and the state of each are in [`popular-games.md`](popular-games.md).

| Area | State |
| --- | --- |
| Games on the list | 7: Supermarket Simulator, Supermarket Together, Sons Of The Forest (recorded, experiment 58); Cyberpunk 2077 (planned: its launcher loaded the Steam API first, then the game crashed before loading it), Forza Horizon 5 (planned: stayed at its title screen, which by the agent's prior knowledge, not seen, leads only into the save); Satisfactory (planned: experiment 58 stopped at its data-collection consent dialog, which the maintainer has since closed in person); Rust (not observed: anti-cheat) |
| Recorded (reference run to the main menu) | **3** of 7 (experiment 58); Rust will not be run (an anti-cheat in its install folder) |
| Positions the popular games call | 78 (from the 3 recorded games); 6 of them recorded by no other game (`STEAMAPPS_INTERFACE_VERSION008` 15, 23, 26 and `STEAMTIMELINE_INTERFACE_V001` 0, 1, 3) |
| Of those, confirmed | **67** of 78; 11 open (`gaps.md`) |
| Games that run on Reborn's shim | **0**; borrowed licences are not handled by Reborn yet (ADR 0071, Consequences) |

## What we have

- **The observation proxy:** a stand-in `steamclient64.dll` that logs
  what a game asks the official client and what it answers. It can also
  read selected return values (ADR 0043, 0053) and the size and hash of
  callback data (ADR 0050).
- **Shadow mode:** for confirmed functions the proxy computes Reborn's own
  answer next to the real one and logs whether they match (ADR 0046).
- **Answer mode in the proxy:** after shadow mode matched in three games
  (ADR 0046), the proxy gives the game Reborn's answer instead of
  forwarding the call: `GetAppID` (`SteamUtils010` 9, experiment 4),
  `GetCurrentBatteryPower` (`SteamUtils010` 14, since experiment 52;
  validated in live runs by experiment 53: with Reborn's answer five
  games reached their first screen, made the same other calls and closed
  normally, on AC power; the on-battery case is not compared yet) and
  `SteamInput006` `Init` (since experiment 55). `Init` needed a planned
  answer-mode run first, because answering it leaves the official
  client's input system uninitialised: experiment 54 matched everything
  except the first-screen check in HoloCure, whose single screenshot
  caught a black frame (most likely an intro fade, from a later
  screenshot not used for the result); the repeat with two screenshots
  per game (experiment 55) matched in all three games, for runs without
  a controller connected only (with a controller it is not compared
  yet). `GetCurrentGameLanguage` stays in shadow mode (two games so
  far; experiment 56 found no third caller).
- **The autonomous loop:** an AI agent picks the next gap, plans an
  experiment before running anything, runs the games, checks the result
  with a script, has it reviewed by a second agent, and merges (ADR 0051,
  [`LOOP.md`](LOOP.md)).
- **In the shim** (`crates/shim`):
  - `SteamClient020`, `021`, `023`: the connection to Steam, handing out
    the other interfaces, cleaning up when the game closes, and accepting
    the warning hook (never called, Reborn's choice; experiment 40);
  - `SteamClient018`, `019` (Gravitas, Dark Deception): the same, plus
    the second (game server) pipe the games open and close; nothing is
    handed out over that pipe yet; the warning hook at 34 (experiment 45)
    and the local IP binding at 7 (experiment 45, under A1 to A4), both
    accepted and ignored (Reborn's choice);
  - `SteamUtils009`, `010`: the app ID and the battery level (`010`
    battery level shadow-matched in five games by experiment 52, on AC
    power, and answered by the proxy in five games by experiment 53);
  - `SteamController007`, `008` and `SteamInput006`: the per-frame
    `RunFrame` (does nothing: the shim reads no controllers yet) and
    `SteamInput006` `Init` (true; shadow-matched in three games by
    experiment 52, and answered by the proxy in three by experiment 55,
    without a controller); every other controller position, such
    as listing connected controllers, still stops the game, and
    `SteamInput001` has no object;
  - `STEAMAPPS_INTERFACE_VERSION008` position 0 (`BIsSubscribed`): whether
    the account owns the game, asked from `rebornd` per call (ADR 0055;
    the first real account data in the shim); position 4
    (`GetCurrentGameLanguage`): the language the official client keeps
    for the game in its app manifest (no manifest language stops the
    game; shadow-matched in its only two recorded callers by experiment
    52); every other position of that object, DLC included, still
    stops the game;
  - `SteamUser020`, `021` and `023` position 2 (`GetSteamID`): the
    account's Steam ID, asked from `rebornd` per call (ADR 0068; confirmed
    and shadow-matched in three games by experiment 38 for `020` and
    `023`, in two by experiment 48 for `021`); every other `SteamUser`
    position still stops the game, and `SteamUser022` has no object yet
    (not decided: The Thief, its only recorded caller, now asks for
    `023`);
  - callback delivery: `Steam_BGetCallback` and `Steam_FreeLastCallback`
    hand over and free queued callbacks as experiment 19 confirmed;
    nothing fills the queue yet (callback contents must come from
    `rebornd`).
- **Confirmed but not in the shim yet** (they need real data from Valve):
  - whether the game's DLC are owned;
  - cloud saves: write, read, file size;
  - stats: request at start, store at close; achievement display data;
  - reading images, an inventory timestamp;
  - the IP country (`GetIPCountry`) and the client's UI language
    (`GetSteamUILanguage`; Reborn has no UI language setting yet).

## What is missing, in order

1. **Callbacks.** Many games wait for messages such as "stats are ready"
   or "cloud is done". Without them they stall.
2. **Real data from Valve.** Ownership, DLC, achievements and cloud must
   come from the user's account through `rebornd`. This touches sign-in
   and the account, so the maintainer decides each step.
3. **The other 47 open positions** (60 with the games outside the M4 list), mostly friends, the user's own data (such
   as the Steam ID) and controllers. Many of them look the same as other
   functions on Valve's pages or involve account data, so they go slower.
4. **A real test** on a computer (a virtual machine) where Steam was never
   installed.

## Details

- [`digest.md`](digest.md): one line per loop iteration, newest first.
- [`gaps.md`](gaps.md): the open positions, in the order the loop takes
  them.
- [`coverage.md`](coverage.md): every recorded position per game.
- [`meanings.md`](meanings.md): every candidate, experiment and result.
