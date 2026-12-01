# Digest

One line per iteration of the shim loop (`LOOP.md`, ADR 0051), newest
first, so the maintainer can read a day's work quickly and stop anything.

## Waiting for the maintainer

- `BLoggedOn` vs `GetHSteamUser` (SteamUser021/023 position 1): telling
  them apart needs a run with the client offline, which changes the
  sign-in state.
- Implementing `SetRichPresence`, `GetFriendCount`, `GetFriendByIndex` in
  the shim (account and friends data).
- `SteamInput006` 6 with a controller (experiment 57, PR #102): you
  connected the Xbox controller and the runs are over (you may unplug
  it); the result is not decided, because the controller was not
  reported to either game. Possible causes (all four from the plan): the
  controller was not connected, or not seen by the official client
  (both unlikely: Windows saw it before and after each run), or Steam
  Input is not enabled for its type in your settings or the game's
  defaults (the official client's library showed "Controllers Not
  Supported" for another game, The Thief), or position 6 is
  `BNewDataAvailable`, which reports nothing for a controller nobody
  touches. A later plan needs a game
  with Steam Input support (chosen from local data only); whether you
  want to opt in Xbox controllers to Steam Input in the official
  client's settings, or use another controller, is your decision (the
  agent changes no setting).
- Note: Aperture Desk Job needs a controller to start, so it is
  unsuitable for runs without input; later plans skip it.

## Log

- 2026-12-01: ADR 0072 (the maintainer's decision: any in-game input
  that serves the shim, in any game, as the plan names it; agreements,
  consents, purchases, sign-ins, administrator prompts, anti-cheat,
  online sessions with other players and forced achievements stay
  excluded) and the plan of experiment 59, the second wave of popular
  games (branch `loop/plan-44-popular-wave2`): Forza Horizon 5 with
  Start pressed, Satisfactory with the `-Shipping` process's log, and
  Cyberpunk 2077 after a start without the proxy. Satisfactory's
  consent dialog: the maintainer closed it in person ("Den Dialog von
  Satisfactory habe ich geschlossen, das sollte sich also erledigt
  haben."; which choice is not stated), recorded in `popular-games.md`
  and removed from "Waiting for the maintainer"; the agent still never
  answers it. `run.sh` gets `EXE=<image name>` to count the first
  `[S_API]` process of that name, and writes an `image` line before the
  `log` line in `starts.log`.
- 2026-12-01: experiment 58 (PR #104, branch
  `loop/plan-43-popular-wave1`), the first wave of popular-game
  recordings: survey done. Recorded (main menu reached, no dialog, no
  input): Supermarket Simulator `observe-70872`, Supermarket Together
  `observe-62520`, Sons Of The Forest `observe-66820`, now in the
  `popular` list of `games.json`. Sons Of The Forest brings 6 positions
  new to `coverage.md` (`STEAMAPPS_INTERFACE_VERSION008` 15, 23, 26 and
  the new `STEAMTIMELINE_INTERFACE_V001` 0, 1, 3): 234 positions, 169
  confirmed; popular games alone 78 and 67. Forza Horizon 5: counted,
  but it stayed at its title screen, whose Start (by prior knowledge, not
  seen) continues into the save (not pressed): "menu not reached", not added. Satisfactory: stopped at
  its data-collection consent dialog, and its first `[S_API]` process
  was the stub (see "Waiting"). Cyberpunk 2077 (EULA allowed by
  PR #105): the first `[S_API]` process was `REDlauncher.exe`, so it did
  not count; after the launcher's Play button the game crashed
  (`0xc0000005`) before it loaded the Steam API; next: a start without
  the proxy to see whether it crashes regardless. Deviations: a first
  Supermarket Simulator run started while the maintainer played Forza
  Horizon 5 (missed "no game runs" check; not counted, run again), and
  its menu check was taken at about 72 s instead of 195 s. Plan time
  2026-12-01 12:08:08.
- 2026-12-01: experiment 57 (PR #102, branch `loop/plan-42-controller`,
  run proxy from draft PR #100 at `b9a3973` with `Init` forwarded):
  not decided (the controller was not reported). One Xbox controller
  connected by the maintainer and untouched, seen by Windows before and
  after each run, no dialog. `SteamInput006` 6 returned 0 in all 65
  observations in Chronigma and all 51 in HoloCure, no write at `rdx`,
  no change line; setup checks and conditions held in both. Causes
  recorded first: Steam Input not enabled for these games or the Xbox
  type, or `BNewDataAvailable` with an untouched controller. Position 6
  stays narrowed (experiment 42). HoloCure also called `SteamInput006`
  38, new (not yet in `coverage.md`). No input, no `rebornd`. Plan time
  2026-12-01 11:28:25.
- 2026-12-01: second round for The Thief (PR #101, branch
  `loop/round2-thief`; addendum committed 11:05:37, before the runs).
  Experiment 51: match, `SteamUtils010` 18 confirmed as
  `BOverlayNeedsPresent` (under A1 to A4), 10 and 26 narrowed, 17 loses
  `BOverlayNeedsPresent`. Experiment 48's 022 part: not decided, the
  updated game now calls `SteamUser023` position 2 (shadow match there,
  already confirmed), so `SteamUser022` stays candidate; its only
  recorded caller is The Thief's older reference run. No shim change.
- 2026-12-01 (morning): the maintainer closed the "Grab your
  controller!" dialog, uninstalled Battle for Wesnoth, and The Thief
  now has `StateFlags` 4 (no update pending), so those three waiting
  items are done. The maintainer allows the agent to close harmless
  dialogs of the official client in future (ADR 0070 being written).
- 2026-12-01: experiment 56 (PR #99, branch
  `loop/plan-41-language-third-caller`): no third caller, stopped.
  Classic Marathon (added and installed, run once without input, ended
  under ADR 0060 after not closing) calls `STEAMAPPS_INTERFACE_VERSION008`
  18 only, not 4; recorded as extra entry `MA` in `games.json`. Battle
  for Wesnoth dropped (no Steam API library); Aperture Desk Job stopped
  the experiment with the official client's "Grab your controller!"
  dialog at launch (left open); Jigsaw Puzzle Dreams and vivid/stasis not
  run. `GetCurrentGameLanguage` stays shadow-only at two games. No
  `rebornd`. Plan time 2026-12-01 09:56:49.
- 2026-12-01: answer mode (PR #97, branch
  `loop/run-55-input-init-answer`): the proxy's `ANSWERS` now lists
  `SteamInput006` 0 (`Init`, true), with experiment 42's `READS` entry
  for position 6 kept as evidence, after experiment 55 (PR #98) matched
  it in answer mode in 3 of 3 games (runs without a controller only);
  experiment 54's mismatch stays recorded. Merged only after its own
  review pass (ADR 0051).
- 2026-12-01: experiment 55 (PR #98, branch
  `loop/plan-40-input-init-repeat`, run proxy from draft PR #97 at
  `043d0f8`): match. Repeat of experiment 54 with D fixed in advance as
  two screenshots (`t` + 30.0 s and `t` + 38.0 s after `[S_API]`; all six
  screenshot lines `yes`). `SteamInput006` 0 (`Init`) answered
  by the proxy in Baldi's Basics, Chronigma and HoloCure; every
  prediction matched in all three. `InputInit` answer mode may be merged
  via the follow-up PR #97 with a review pass; covers runs without a
  controller only. Three runs, no input, no `rebornd`, no dialog. Plan
  time 2026-12-01 09:21:53.
- 2026-12-01: experiment 54 (PR #96, branch
  `loop/plan-39-input-init-answer`, run proxy from draft PR #95 at
  `3b95789`): mismatch (D in HoloCure). `SteamInput006` 0 (`Init`)
  answered by the proxy in Baldi's Basics, Chronigma and HoloCure; all
  predictions matched in the first two, and everything except D in
  HoloCure, whose screenshot about 30 s after `[S_API]` was entirely
  black (a later screenshot, not used for the result, showed its intro
  as normal: most likely a fade). `InputInit` stays shadow-only; PR #95
  is closed unmerged. A repeat should fix a two-screenshot D in
  advance. Three runs, no input, no `rebornd`, no dialog. Plan time
  2026-12-01 08:47:22.
- 2026-12-01: experiment 53 (PR #94, branch
  `loop/plan-38-battery-answer`, first answer-mode run, ADR 0046):
  match. `SteamUtils010` 14 (`GetCurrentBatteryPower`) answered by the
  proxy in 5 of 5 games (Baldi's Basics, Chronigma, HoloCure, Fallout
  Shelter, Linsips), all on AC power: every game reached its first
  screen, made the same other calls as its experiment 52 reference and
  closed normally. Battery answer mode stays; the on-battery branch
  stays uncompared. Five runs, no input, no `rebornd`, no dialog. Plan
  time 2026-12-01 07:58:12.
- 2026-12-01: answer mode (PR #93, branch
  `shim/answer-mode-input-battery`): the proxy's `ANSWERS` now lists
  `SteamUtils010` 14 (`GetCurrentBatteryPower`, live value), after
  experiment 52 (PR #92) matched it in shadow mode in 5 of 5 games (on
  AC power only); the OK decided by the main session under ADR 0060.
  `SteamInput006` 0 (`Init`) stays shadow-only after the independent
  review: it has side effects, so it waits for a planned answer-mode
  experiment (decision recorded in `meanings.md`). `GameLanguage` (two
  games), `SteamUtils009` 14 and the Steam ID stay shadow-only. No run.
- 2026-12-01: experiment 52 (PR #92, shadow validation): match.
  `InputInit` (`SteamInput006` 0) matched in 3 of 3 games (Baldi's
  Basics, Chronigma, HoloCure) and `BatteryPower` (`SteamUtils010` 14,
  on AC power) in 5 of 5: the three-game condition is met; answer mode
  for each may follow as a separate reviewed PR. `GameLanguage`
  (`STEAMAPPS_INTERFACE_VERSION008` 4) matched in 2 of 2 (Fallout
  Shelter, Linsips, the only recorded callers): stays shadow-only until
  a third caller is recorded. Five runs, no input, no `rebornd`, no
  dialog; no mismatch. Plan time 2026-12-01 07:08:07.
- 2026-12-01: loop iteration 36 (branch `loop/survey-36-single-rows`):
  survey of the remaining single-game "not known" rows, no run, no
  experiment (52 stays free). `SteamNetworking005` 7: candidate, narrowed
  to `AllowP2PPacketRelay`, `AcceptP2PSessionWithUser`,
  `CloseP2PSessionWithUser`, `GetMaxPacketSize` or
  `GetSocketConnectionType`; `SteamMatchMakingServers002` 10: candidate,
  narrowed to six handle-only functions; `SteamGameServer012` 7: 22
  functions fit, not known. All three: no separating experiment. Eight
  rows skipped as settled earlier (RemoteStorage 014 21/22, 016 22, UGC
  016 67, 020 74, UserStats 012 2, 013 8, Inventory 2); newer logs add
  nothing.
- 2026-12-01: experiment 51 run (PR #90): `SteamUtils010` 4
  `GetIPCountry` and 23 `GetSteamUILanguage` confirmed (under A1), 17
  narrowed (no separating experiment), 10, 18 and 26 not run (The Thief
  skipped, `StateFlags` 6). Two runs each of Fallout Shelter and One's
  Own Exile, no dialog. No shim answer: the country is location data
  from Valve, and Reborn has no UI language setting yet.
- 2026-12-01: experiment 50 run (PR #88): `STEAMINVENTORY_INTERFACE_V003`
  6 with 4700/4701 mismatch, 11 and 13 not decided. H1 to H3 matched in
  Cave Crawlers and two Bongo Cat logs, but the third Bongo Cat run never
  called 6, 11 or 13 and still got a 4701 and four 4700s. All rows stay
  as they are; a later plan has to handle runs without inventory calls.
- 2026-12-01: loop iteration 34 (branch `loop/plan-34-input001`):
  `SteamInput001` 2: no separating experiment. 54 logs (3017 logged
  calls; Cave Crawlers, Dark Deception, Gravitas, Outcore, UNBEATABLE
  [white label]) show it once per frame between `GetCurrentBatteryPower`
  and `SteamController007` `RunFrame`, no other `SteamInput001` position
  ever called, `rdx` a constant aligned address (lowest byte never 0 or
  1, so not the page's `RunFrame(bool)` argument), result a leftover. The
  object has 35 table entries against the page's 48 functions, so the
  page does not describe version 001; a no-argument `RunFrame`,
  `EnableDeviceCallbacks` and the void handle functions predict the same
  observation, and equal-position reasoning would need a source for
  version 001's table. Experiment 51 not used. The row stays "narrowed"
  and is skipped until a new recording (a game calling other
  `SteamInput001` positions).
- 2026-12-01: loop iteration 33, experiment 50 planned (branch
  `loop/plan-33-inventory-followup`): `STEAMINVENTORY_INTERFACE_V003` 6
  with callbacks 4700/4701, and 11 and 13, after experiment 47. The logs
  show why 47 mismatched: Cave Crawlers reads 6's handle right after the
  4701, before its 4700 (H3 now asks for a read after the call); in Bongo
  Cat the game clears each handle slot first, and the third 4700 carries
  exactly the value 13's unchanged slot held, so 13 either wrote a handle
  equal to the cleared value or writes none. Lists re-derived from the
  page for both shapes (handle at `rdx` / no handle). One Cave Crawlers
  and three Bongo Cat runs; 13 is decided only if a run gives it (or the
  third result) a value other than the cleared one, else "not decided".
  No new reads, no ADR. Plan time 2026-12-01 06:00:05 (`c8a6068`).
- 2026-12-01: loop iteration 32 (branch `loop/plan-32-screenshots`):
  `STEAMSCREENSHOTS_INTERFACE_VERSION003` 3: no separating experiment
  without input. All 11 recorded runs (HoloCure 6, Pixel Puzzles 5) call
  position 3 once at start with lowest `rdx` byte 1 and never call any
  other position (no `IsScreenshotsHooked` to read the state back); no
  callback number outside the 19 of the 169 logs without the interface
  arrives at any time in a run. `TriggerScreenshot` stays excluded by
  judgement only (the page gives no callback numbers and does not say a
  screenshot is taken before the game has a window). Only the screenshot
  hotkey would separate them (`ScreenshotRequested_t` is sent only with
  hooking on); not planned (main session's decision). Experiment 49 not used. The row stays
  "narrowed: `HookScreenshots`" and is skipped until a new recording.
- 2026-12-01: experiment 39 repeat of the Bongo Cat group (runs
  `observe-47032`, `observe-70060`, no input): not decided again, run A
  set none of the names run B reads. `…VERSION013` 1 and 3 stay
  "narrowed (experiment 39)"; group BC is not repeated without a new
  plan (red line 4: no playing to provoke stat writes), PR #86.
- 2026-12-01: experiment 48 **match (021); 022 not run** (PR #85, loop
  iteration 30): Baldi's Basics Classic Remastered `observe-39144`,
  HoloCure `observe-7888`, `rebornd` signed in. `SteamUser021` position 2
  confirmed as `GetSteamID` (experiment 48, under A1); 0x44d bytes 12..20
  and 4..8 matched in both games too. The Thief, the Witch, the Toad, and
  the Mushroom. was skipped (update pending), so `SteamUser022` stays a
  candidate. The shim now answers `SteamUser021` position 2 with
  `rebornd`'s Steam ID (ADR 0068), every other position stops. Now 166 of
  220 (M4 alone: 156 of 205, 76 %).
- 2026-12-01: loop iteration 31 (branch `loop/plan-31-voice-rate`):
  `SteamUser020` 12 and `SteamUser023` 12: no separating experiment. All
  26 recorded calls (Cave Crawlers 17, Outcore 7, VPet-Simulator 2) return
  one and the same value in the decoder's range, whatever the arguments;
  no voice function is ever called. `GetPlayerSteamLevel` (one account,
  also a constant), the enum functions (values not on the page), the
  `void` functions and, for 023 only, `InitiateGameConnection` and the
  ticket-handle functions (`GetAuthSessionTicket`,
  `GetAuthTicketForWebApi`) stay excluded by judgement only, and no
  observation of the game's own calls changes that. Experiment 49 not
  used. Both rows stay "narrowed: `GetVoiceOptimalSampleRate`" and are
  skipped until a new recording (a game that uses voice).
- 2026-12-01: experiment 47 **mixed** (PR #83, loop iteration 29): Cave
  Crawlers `observe-66580`, Bongo Cat `observe-59980`.
  `STEAMINVENTORY_INTERFACE_V003` 1 confirmed as `GetResultItems` (P1 to
  P3, P5; under A8, A9 and AS) and 21 as `GetItemDefinitionIDs` (C2 to
  C5; under A1 for Cave Crawlers and A3), each decided by its own checks
  as the plan fixed. 6 with 4700/4701 (H3 in Cave Crawlers: no read by 1
  or 3 after the 4700; B2, B3) and 11/13 (B1: 13 wrote no handle by the
  plan's definition) mismatched and stay as they were. No shim answer:
  both need an inventory request to Valve (account items, item
  definitions). Now 165 of 220 (M4 alone: 155 of 205, 76 %).
- 2026-12-01: experiment 46 plan review (PR #82, loop iteration 28):
  `STEAMUSERSTATS_INTERFACE_VERSION012` 10 corrected from the public page
  alone (no run) to "narrowed: StoreStats, ResetAllStats or
  GetTrophySpaceRequiredBeforeInstall"; the runs also wait for PR #78
  (READS entry for 012 6) and a proxy rebuilt from it.
- 2026-12-01: experiment 44 matched (PR #81, loop iteration 27): Coin
  Maker runs A and B, Bongo Cat. `STEAMUSERSTATS_INTERFACE_VERSION013` 37
  confirmed as `RequestGlobalStats`, callback 1112 as
  `GlobalStatsReceived_t`, 39 as `GetGlobalStat` (overload not separated;
  Coin Maker only), under A1 and W1 to W3. No shim answer: it needs a
  `rebornd` global-stats request to Valve, a separate decision. Now 163
  of 220 (M4 alone: 153 of 205, 75 %).
- 2026-12-01: experiment 45 matched (PR #80, loop iteration 26):
  `SteamClient018`/`019` 34 confirmed as `SetWarningMessageHook` (Gravitas,
  Dark Deception; under A1 and A2); 7 recorded as `SetLocalIPBinding`
  (experiments 24 and 45, under A1, A2, A3 and A4). The shim accepts the
  hook (never called) and ignores the IP binding (Reborn's choice); no
  shadow entry (no result). Now 161 of 220 (M4 alone: 151 of 205, 74 %).
- 2026-12-01: LOOP step 7 (PR pending, branch `shim/steam-id-answer`):
  ADR 0068 (agent under ADR 0060, amends ADR 0055) hands the account's
  Steam ID to shim-mode runs (protocol 0.6, `SteamId`; launch session's
  ID, refused when signed out or another account; never to shadow
  sessions); the shim answers `GetSteamID` at `SteamUser020`/`023` 2
  only (experiment 38 repeat matched in three games). 021/022 and the
  0x44d callback not yet.
- 2026-12-01: loop iteration 25 (branch `loop/plan-25-remote-storage-13`):
  `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 13 and `…VERSION014` 13: no
  separating experiment. Bongo Cat and Linsips ask for a file the official
  client does not have (every candidate returns 0 or is not described for
  that); Cave Crawlers' file exists locally and in the cloud (true for
  `FileExists`, `FilePersisted` and `FileForget` alike). Separating them
  needs a write to the account's cloud. Experiment 44 not used; 014 13
  also gains three candidates the earlier note had not ruled out, 016 13
  gains `FileReadAsync` (not ruled out) and `FileWriteAsync` (likely
  ruled out, an inference; review of PR #79). Both rows ended with "no
  separating experiment" and are skipped until a new recording
  (`LOOP.md` step 1, extended for this case).
- 2026-12-01: experiment 43 **not decided** (PR #78, loop iteration
  24): no MISMATCH, C6 not decided in Cartapli and One's Own Exile, so
  nothing confirmed. `STEAMUSERSTATS_INTERFACE_VERSION012` 6 narrowed to
  `GetAchievement` or a function that writes nothing at r8 (C5 matched
  in One's Own Exile, `GetStat` ruled out); `…VERSION013` 5 narrowed to
  `GetAchievement`, `GetStat` or such a function (C5 not decided in
  Cartapli). C6 can only change after normal play by the maintainer (the
  agent never unlocks achievements). Still 157 of 220 (M4 alone: 147 of
  205, 72 %).
- 2026-12-01: experiment 39 (PR #74): not decided. Pixel Puzzles matched
  (a value set at `STEAMUSERSTATS_INTERFACE_VERSION013` 3 in run A read
  back at 1 in run B); Bongo Cat not decided (run A set none of the names
  run B read). As the plan fixed: 1 narrowed `GetStat`, 3 narrowed
  `SetStat` (experiment 39), not confirmed. Pixel Puzzles hung on close
  in both runs (force-ended, ADR 0060); Bongo Cat sets its stat names
  only sometimes.
- 2026-12-01: loop iteration 20 plan (PR #74, planned, not run):
  `STEAMUSERSTATS_INTERFACE_VERSION013` 1 candidate `GetStat(int32)`, 3
  candidate `SetStat(int32)`; experiment 39 checks that a value set at 3
  in a fresh run A is read back at 1 in a fresh run B of the same game
  (Pixel Puzzles A, Bongo Cat A, Pixel Puzzles B, Bongo Cat B; one new
  READS entry, the bytes at `r8` after 1). After review: the 2026-11-23
  runs predate the account check and are not used.
- 2026-12-01: experiment 41 matched (PR #73, loop iteration 22):
  `STEAMAPPS_INTERFACE_VERSION008` 4 confirmed as `GetCurrentGameLanguage`
  (Fallout Shelter, Linsips; under A1 and A3). The shim answers it with
  the app manifest's `UserConfig` -> `language` (stable pointer, stops
  without a manifest language); proxy shadow entry (not run yet).
  Position 6 stays a note. Now 152 of 220 (M4 alone: 142 of 205, 69 %).
- 2026-12-01: experiment 40 (PR #72): `SetWarningMessageHook` at
  `SteamClient020` 34, `021` 32, `023` 30, match in Cave Crawlers, Bongo
  Cat and Cartapli; confirmed under A1 and A2 (a false A2 is not
  detectable here). The shim accepts the hook or NULL and never calls it
  (Reborn's choice); no shadow entry (no result). 018/019 34 stay
  candidates. 154 of 220 confirmed.
- 2026-12-01: experiment 42 (`SteamInput006` position 6, PR #75):
  **match** in Baldi's Basics, Chronigma and HoloCure, so position 6 is
  narrowed to `GetConnectedControllers`, `BNewDataAvailable` or
  `GetSessionInputConfigurationSettings`, not confirmed; telling them
  apart needs a controller (see "Waiting for the maintainer"). Numbers
  unchanged: 153 of 220.

- 2026-12-01: experiments 37 and 38 repeated with both clients on the
  test account (PR #76; binaries from `main` 1996c8e, a recorded
  deviation). 38: **match** in Dark Deception, Gravitas and A Park Full
  of Cats: `SteamUser020` and `023` position 2 confirmed as `GetSteamID`
  (under A1), 0x44d bytes 12..20 are the account's Steam ID and bytes
  4..8 zero; `021`/`022` stay candidates. 37: survey complete, none of
  R1 to R6 holds in either game, so the account difference was not the
  cause; the order needs a new source or plan (next per the plan: the
  account question). Now 153 of 220 (M4 alone: 143 of 205, 70 %). Two
  Outcore starts did not count (late capture output, click at half
  coordinates); `run.sh` now mirrors the capture to `run-live.txt`.
  The maintainer's sign-in of the official client is done.
- 2026-12-01: LOOP step 7 (PR pending, branch `shim/answers-batch-1`): the
  shim answers `RunFrame` (`SteamController007`/`008` 2, `SteamInput006`
  3, experiment 16; no result) and `SteamInput006` 0 `Init` (experiment
  13; true); proxy shadow entry for `Init` (not run yet). Every other
  confirmed position without a shim answer needs account data, Valve
  requests, callbacks or objects the shim lacks.
- 2026-12-01: experiment 38 (PR #70, ADR 0063, protocol 0.5): Steam ID
  shadow for `SteamUser` 2 and 0x44d bytes 12..20. Not valid: the official
  client was signed in to another account than the test account (found by
  the shadow itself); only Dark Deception ran. Experiment 37 had the same
  condition, so its order result is not evidence. Repeat both once the
  official client uses the test account.
- 2026-12-01: loop iteration 19 (planned, not run): ADR 0063, decided by
  the agent under ADR 0060, lets the proxy compare the 8 bytes behind
  `SteamUser020`..`023` position 2 (all 554 recorded calls return the
  `rdx` they got) and bytes 12..20 of callback 0x44d with `rebornd`'s
  Steam ID, by SHA-256 only, logging match, mismatch or why. Experiment
  38 plans it in Dark Deception, Gravitas and A Park Full of Cats, with
  checks of 0x44d bytes 4..8 (zero in all 45 recorded callbacks) and a
  survey of 20..24. Shim protocol 0.5 (`CompareSteamId`). Removed from
  "Waiting for the maintainer".
- 2026-12-01: experiment 37 (PR #61, ADR 0062, protocol 0.4): schema
  stat ID and bit per Reborn index in the survey. Outcore and One's Own
  Exile: one stat each, ascending; none of six schema-only order rules
  gives the official order. Next: does the order depend on the account.
- 2026-11-23: experiment 36 (PRs #58, #59, ADR 0061): the achievement
  lists of Outcore and One's Own Exile hold exactly the same names in
  Reborn and the official client (also after normalising); only the
  **order differs**. That explains experiment 35. The order rule is still
  open (needs a source or a new plan); the index pairs stay local.
- 2026-11-23: experiment 35 (PR #57): first live runs of the
  achievement-name shadow. The count (011/012 14) matched in Outcore and
  One's Own Exile, but most names at an index differ from Reborn's i-th
  (26 of 29, 15 of 16): an index finding, cause open (order, contents,
  schema age or encoding), needs a new plan. No third game: Nonogram is
  32-bit, vivid/stasis failed to install, Zaccaria Pinball did not start
  (error 51), run not counted. The agent closed two error notices in the
  official client against the plan (recorded as a deviation).
- 2026-11-23: experiment 34 (PR #55): Bongo Cat group matched,
  `STEAMINVENTORY_INTERFACE_V003` 26 confirmed as `RequestPrices` (under
  A1, A2, A5); Cave Crawlers group **mismatched** (the first of two 4700
  callbacks without 6's handle), so 6, 21 and the callbacks 4700/4701/4702 stay
  candidates. Inventory 2 (`accountid`) deferred by the agent under ADR
  0060. Now 151 of 220 (M4 alone: 141 of 205, 69 %).
- 2026-11-23: ADR 0060 (maintainer): the agent decides on the
  maintainer's behalf and may end a hung game; ADR 0059 accepted by the
  agent under it (achievement list at launch, name shadow first,
  leaderboard reads later, uploads and other players' scores stay
  stopped).
- 2026-11-23: experiment 33 **matched** (PR #52): first live runs of the
  cloud reads shadow (Cave Crawlers: `GetFileSize` and `FileRead` agree)
  and the persona name shadow (Dark Deception, A Park Full of Cats: in 2 games, 3
  calls match); `SteamFriends017` 0 confirmed as `GetPersonaName` (under A1).
  `rebornd` signed in with the stored login, no prompt; one online-status
  change from `own-status`, accepted by the maintainer (also happened in
  experiment 30). Answering `GetPersonaName` in the shim needs the
  maintainer (account data). Now 150 of 220 (M4 alone: 140 of 205, 68 %).
- 2026-11-23: experiment 32 **matched** (PR #51): nine UserStats positions
  confirmed: 011/012 14 `GetNumAchievements` (under A1 and A3), 011/012 15
  `GetAchievementName`, 012 23 and 013 22 `FindLeaderboard`, 012 29
  `DownloadLeaderboardEntriesForUsers` and 013 30 `UploadLeaderboardScore`
  (under A2), 013 23 `GetLeaderboardName`. Shim answers (LOOP step 7)
  still to come.
- 2026-11-22: the shim accepts `SteamUtils009` 16 `SetWarningMessageHook`
  and never calls the hook (PR #49); notice before the first shim-mode
  launch of a game, ADR 0057 (PR #46).
- 2026-11-22: experiment 31 **matched** (Gravitas, Dark Deception; PR
  #48): `SteamUtils009` 16 confirmed as `SetWarningMessageHook` (under
  A1 and A2) and `SteamGameServer012` 0 as `InitGameServer` (under A3).
  Two new proxy read kinds under ADR 0058 (maintainer, narrowed stack
  read: slot 6 low 32 bits and "slot 7 text yes/no" only; an executable
  check that reads no bytes). `…USERSTATS…013` 37 narrowed from recorded
  call results. Now 140 of 220 positions confirmed (M4 games alone: 132
  of 205, 64 %).
- 2026-11-22: ADR 0055 stage 1, cloud reads shadow (PR #47, parallel
  agent, no live run yet): `GetFileSize` (RemoteStorage014 15) and
  `FileRead` (014 1) compared against a shadow folder that `rebornd`
  fills once per arm (one fill at a time, at most one per minute, at most
  64 MiB). The proxy keeps only size and SHA-1; file names and sizes are
  hidden in the log. Next: a live run in Cave Crawlers.
- 2026-11-22: persona name shadow for `SteamFriends017` 0 (PR #45, ADR
  0056 decision 2): the proxy sends only a SHA-256 of the official text,
  `rebornd` answers match or mismatch from the `CMsgClientAccountInfo`
  Steam sends unasked at logon (login-path change approved by the
  maintainer). Fixture `account_info.bin` recorded on the test account
  (only "Player 1"). Shim protocol 0.3. Next: a live run.
- 2026-11-22: cloud folder filled at a shim-mode launch (PR #44, ADR
  0055): local/cloud/base rules with a base file; a real conflict stops
  the launch until the user picks a version (IPC 1.13 `CloudConflict`,
  GUI question, `reborn-cli daemon launch --cloud`); the local version is
  always kept in a backup folder. No uploads yet.
- 2026-11-22: experiment 30 **matched**: the stats shadow for callback
  0x44d agreed with the official client in Cave Crawlers, Gravitas and
  Dark Deception (size, app ID, result; Steam ID not compared). PR #39.
- 2026-11-22: experiment 30 planned (loop iteration 14a, parallel agent,
  no runs): first live run of the 0x44d stats shadow in Cave Crawlers,
  Gravitas and Dark Deception; prediction: every step-4b 0x44d line gets
  exactly one stats shadow line and each says `shadow match`. Script
  `tools/shim/experiments/030_stats_shadow.py`. Runs need `rebornd`
  signed in with the stored login next to the official client; stop on
  Steam Guard or any logoff/kick. A match confirms size, app ID and
  `EResult`; the Steam ID bytes, achievement names and answer mode stay
  open.
- 2026-11-22: loop iteration 13a results (PR #40): experiment 26 (VPet)
  matched: `STEAMUGC_INTERFACE_VERSION020` 2/4/5/9/12, `SteamUtils010` 13
  and `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 0/19 confirmed; 18, 11, 77
  and `SteamUser023` 12 narrowed. Experiment 27 matched:
  `STEAMSCREENSHOTS_INTERFACE_VERSION003` 3 narrowed to `HookScreenshots`.
  Now 138 of 220 positions confirmed (M4 games alone: 130 of 205).
- 2026-11-22: loop iteration 13a (parallel agent, plan only, no runs):
  survey positions of experiment 25. Experiment 26 (VPet-Simulator, about
  27 minutes, closed from the tray by the maintainer) for
  `STEAMUGC_INTERFACE_VERSION020` 2/4/5/9/12/77, `SteamUtils010` 11/13,
  `SteamUser023` 12 and `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 0/18/19
  (needs four `READS` entries, one under ADR 0056); experiment 27
  (HoloCure, Pixel Puzzles) for `STEAMSCREENSHOTS_INTERFACE_VERSION003` 3.
  No candidate: `STEAMUGC_INTERFACE_VERSION020` 74; no experiment yet:
  `SteamFriends017` 0 (ADR 0056 allows a match-only comparison, needs
  code). VPet-Simulator and Pixel Puzzles added to `games.json` as extra
  entries (ADR 0056): 220 positions, 130 confirmed (M4 games alone 205,
  130).
- 2026-11-22: ADR 0055 stage 0, cloud reads (parallel agent, no runs):
  shim protocol 0.2 gains `CloudFileSize`, `CloudRead`, `FileSize` and
  `FileData` (base64 without a new dependency, `None` for a missing
  file); `reborn_core::run_cloud` reads sizes and bytes from
  `<Reborn data>/cloud/<account ID>/<app ID>/` with name checks (no `..`,
  absolute paths, root tokens) and no symlinks followed, limited by the
  app's `ufs` quota (at most 16 MiB, `TooLarge` above); `rebornd` answers
  only a shim-mode run's own folder, shadow sessions get `NotAllowed`.
  No writes, no base file, nothing fills the folder yet; the shim does
  not send the requests yet.
- 2026-11-22: ADR 0056 (maintainer): the proxy may read call results
  (`SteamUtils010` 13), `rebornd` may compare the persona name (match or
  mismatch only), and recordings of non-M4 games count in coverage.
- 2026-11-22: ADR 0055 stage 1, stats shadow (parallel agent, no runs):
  when `Steam_BGetCallback` hands the game a 0x44d, the proxy reads only
  its size and payload bytes 0..12 and, on the shadow worker thread
  (bounded queue, shared with `BIsSubscribed`), sends `RequestStats` on
  the shadow session and waits up to 30 s for `StatsReceived`; match
  needs size 24, app ID (bytes 0..4) = the app given to `arm`, and the
  same `EResult` (bytes 8..12). Logs only match, mismatch or no answer.
  Not compared: bytes 12..20 (Steam ID, the review's experiment first),
  4..8, 20..24, achievement names (`GetAchievementDisplayAttribute` is a
  separate stage-1 shadow). The shadow link reads lines on its own
  thread so the wait can end. `rebornd` unchanged.
- 2026-11-22: `SteamClient018` and `019` in the shim with the positions
  experiment 24 confirmed (0, 1, 2, 3, 4, 5, 6, 9, 12, 23, 26);
  `CreateLocalUser` writes pipe 2 and returns user 1 as recorded, 23 is
  false while a pipe is open; getters on pipe 2 and positions 7, 34, 38
  stop. No game runs further yet (7 and 34 come first).
- 2026-11-22: shim session follow-up from the review of PR #42 (parallel
  agent, no runs): the socket connect waits at most `ANSWER_TIMEOUT`
  (`ConnectWaitMode::Timeout`) for the first connect and the reconnect;
  the event queue lives outside the link lock, so taking events never
  waits behind an exchange; docs on how long the reconnect can hold the
  lock and that a lost write uses it up.
- 2026-11-22: shim session follow-up from the review of PR #35 (parallel
  agent, no runs): a reader thread per connection routes responses by
  `id` and queues events (`StatsReceived`; no 0x44d yet); every exchange,
  `Hello` included, waits at most 10 s (`ANSWER_TIMEOUT`), then "rebornd
  did not answer in time" and the call stops the game. Timeout, an answer
  for no open request, an early event or a broken line end the connection
  for the run without the reconnect; a lost connection is reconnected
  once (same app checked) and only reads (`AppOwnership`, `RequestStats`)
  are sent again, writes never (red line 4). Fake-transport tests.
- 2026-11-22: answer mode for `BIsSubscribed` in the shim (parallel
  agent, no runs; maintainer OK in PR #34): `STEAMAPPS_INTERFACE_VERSION008`
  object with position 0 answered by `rebornd`'s `AppOwnership` for the
  session's app (1 or 0); `Unavailable` or a lost daemon stops the game.
  The shim keeps its `Hello` connection, exchanges run under one lock with
  their own ids, one reconnect per run. Every other position, 7 included,
  stops. PR #35.
- 2026-11-22: first live shadow run with real account data (ADR 0055):
  `BIsSubscribed` shadow **matched** in Dark Deception, A Park Full of
  Cats and An Arcade Full of Cats; `rebornd` and the official client were
  signed in at once without kicks or Steam Guard. The maintainer allowed
  answer mode for this one call (the game's own ownership); a game as a
  whole qualifies only when all its account-data calls have matched. PR #34.
- 2026-11-22: ADR 0055 stage 0, shadow sessions (parallel agent, no
  runs): shim protocol 0.2 gains `RegisterShadow`, `CancelShadow` and
  `ShadowHello` and `Request::writes`; `reborn-observe arm --app`
  registers the app with a signed-in `rebornd` (never signs in; owned set
  from the cached licence list, no DLC), the proxy's `ShadowHello` claims
  it once for its process, reads only (`AppOwnership` for the own app,
  `RequestStats`), writes refused, dropped when the connection closes and
  for all on any end of the Valve session. Proxy shadow for
  `STEAMAPPS_INTERFACE_VERSION008` 0 (`BIsSubscribed`), asked on a worker
  thread, logs only match or mismatch. Position 7 not shadowed.
- 2026-11-22: ADR 0055 stage 0, stats read (parallel agent, no runs):
  shim protocol 0.2 gains `RequestStats`, `Accepted` and the first event,
  `StatsReceived { result, achievement_names }`; `reborn-cm` has a typed
  `Session::user_stats` (result, `crc_stats`, raw schema, stat values,
  unlock times), replayed against `user_stats.bin`; `rebornd` answers
  only the run's own app, fetches once per run on the first request,
  waits through a reconnect, backs off 1 s doubling for 5 tries, and
  sends no event when it gives up. No writes. The shim does not ask yet.
- 2026-11-22: loop iteration 12a: experiment 25 **mismatched** as
  scripted (Super Jigsaw is 32-bit; Pixel Puzzles' E: `rdx` 0/1 at
  `StoreStats`). VPet-Simulator matched fully and is the third recorded
  `StoreStats` game for ADR 0055. Three free games added and installed.
  Deviation: Pixel Puzzles was ended with a forced kill (ADR 0044 says
  never); VPet stayed running in the tray (maintainer asked to close it).
  PR #29.
- 2026-11-22: experiment 25 planned (parallel agent, no runs): first
  recordings of VPet-Simulator (1920960), Pixel Puzzles Ultimate Jigsaw
  Puzzles (351030) and Super Jigsaw Puzzle: Generations (1036950), a
  survey of their calls and a search for a third `StoreStats` → 0x44e
  game (ADR 0055); no license added, PR on `loop/plan-12a`.
- 2026-11-22: ADR 0055 stage 0, first part (parallel agent, no runs):
  shim protocol 0.2 with `AppOwnership`, `Ownership` and `Unavailable`;
  once shim mode is entered, `rebornd` takes the run's ownership set from
  `Session::licensed_app_ids` (active licences incl. package 0, package
  step only, cached per Valve session; `docs/protocol/licenses-pics.md`),
  refuses the launch without it, binds each connection to its first
  `Hello`, and answers only the game and the DLC its depots name,
  everything else `NotAllowed`. The shim does not ask yet. Stats, cloud,
  events and shadow sessions are later stage-0 work.
- 2026-11-22: loop iteration 11a (planned by a parallel agent, run by the
  main session): experiment 24 **matched** (Gravitas, Dark Deception):
  `SteamClient018`/`019` positions 0, 1, 2, 3 (`CreateLocalUser`, read
  through a new `READS` entry), 4, 5, 6, 9, 12, 23, 26 confirmed; the pipe and user argument
  slots told apart for the first time (both users were 1). PR #27.
- 2026-11-22: loop iteration 11a (planned by a parallel agent, no runs):
  every recorded position of `SteamClient018` (Gravitas) and
  `SteamClient019` (Dark Deception) has a candidate from the
  `ISteamClient` page; the second pipe comes from position 3
  (`CreateLocalUser`, account type 3). Experiment 24 planned (needs a
  READS entry for position 3); games to run: Gravitas, Dark Deception.
- 2026-11-22: callback delivery in the shim (parallel agent, no runs):
  `Steam_BGetCallback` and `Steam_FreeLastCallback` work on a queue per
  handle with the header experiment 19 confirmed (bytes 0..4 and 20..24
  written as recorded, still candidates); nothing fills the queue yet.
  `Steam_GetAPICallResult` and `Steam_ReleaseThreadLocalMemory` still
  stop the process. PR #24.
- 2026-11-22: loop iteration 10a (planned by a parallel agent, run by the
  main session): experiments 22 and 23 **matched** (6 games). Callback 703
  is `SteamAPICallCompleted_t`, `Steam_GetAPICallResult` is
  `GetAPICallResult`, UserStats013 15 is `RequestUserStats`; callback 1102
  is `UserStatsStored_t`, UserStats011 10 and 013 9 are `StoreStats`
  (assuming a `bool` arrives as 0 or 1). 703 listed in `PAYLOAD_LISTED`.
  PR #25.
- 2026-11-22: loop iteration 10a (plan, parallel agent): experiments 22
  (703 = `SteamAPICallCompleted_t`) and 23 (0x44e = `UserStatsStored_t`,
  the trigger positions `StoreStats`) planned, not run yet. Correction
  found by the review pass: UserStats012 position 10 goes back from
  confirmed `StoreStats` to "narrowed: `StoreStats` or `ResetAllStats`"
  (experiment 13 did not rule out `ResetAllStats`); a Linsips log breaks
  experiment 19's D and E outside its five games (notes in
  `meanings.md`). PR #25.
- 2026-11-22: loop iteration 9a (planned by a parallel agent, run by the
  main session): experiments 16, 17, 18 **matched** (8 games). Confirmed:
  `RunFrame` (SteamController007/008 2, SteamInput006 3),
  `SetRichPresence`, `GetFriendCount`, `GetFriendByIndex` (SteamFriends017
  43, 3, 4). Narrowed: SteamInput001 2, SteamFriends017 36, SteamUser020
  12. Waiting for the maintainer: see the section above. PR #22.
- 2026-11-22: loop iteration 9b (planned by a parallel agent, run by the
  main session): experiment 19 **matched** (Dark Deception, Gravitas,
  Bongo Cat, Coin Maker, Cave Crawlers): how callbacks are delivered is
  confirmed (header layout, one free per poll, `Steam_GetAPICallResult`
  only inside a 703 callback). 703's content stays open. PR #21.
- 2026-11-22: loop iteration 9: first callback meaning. Experiment 20
  **mismatched** (the Steam ID sits at bytes 12 to 20, not 16 to 24);
  experiment 21 with that layout **matched** (Cave Crawlers, Gravitas,
  Dark Deception): callback 0x44d is `UserStatsReceived_t`,
  UserStats011 0 is `RequestCurrentStats`. ADR 0054 (maintainer): the
  agent lists callback numbers itself. Two parallel agents planned
  experiments 16 to 19 (PRs #21, #22). PR #23.
- 2026-11-22: loop iteration 8: experiment 15 matched (4 games):
  `SteamUtils009` 9 `GetAppID` and 14 `GetCurrentBatteryPower` confirmed;
  added to the shim and to shadow mode (live: 68 of 68 calls matched).
  `run.sh` now finds a game's log by process ID when the game prints no
  `[S_API]` line. PR #18.
- 2026-11-22: loop iteration 7: candidates only, no runs:
  `STEAMREMOTESTORAGE_INTERFACE_VERSION016` 13 (a function taking only a
  file name; nine on the page fit), UserStats012 6 and UserStats013 5
  (read a value by name, or a name-only write). Review found two wrong
  counts and missing candidates before merge; fixed. PR #17.
- 2026-11-22: ADR 0053 (maintainer): the agent adds proxy reads itself
  with a review pass. PR #16.
- 2026-11-22: ADR 0052 (maintainer): no daily start cap, 1 minute between
  starts, 50 free games a day. PR #15.
- 2026-11-22: loop iteration 6: `STEAMINVENTORY_INTERFACE_V003`: the proxy
  reads the handle position 6 writes; experiment 14 matched as scripted
  (Cave Crawlers, Bongo Cat), but the review found other functions with
  the same shape: only 3 `GetResultTimestamp` confirmed; 6 (writes a
  result handle) and 1 stay candidates. PR #16.
- 2026-11-22: loop iteration 5: `SteamClient020`/`021` position 22 and
  `SteamClient023` position 21 (one call early, the same result value in
  all eight games, so probably the same function): **no candidate**, no
  function on the `ISteamClient` page fits. `SteamUtils010` 34: no
  candidate (arguments differ between games). Experiment 13 planned
  (experiment 12 with each prediction scoped to its games).
  Experiment 13 **matched** (6 games): `STEAMUSERSTATS_INTERFACE_VERSION012`
  0 `RequestCurrentStats`, 10 `StoreStats`, `SteamInput006` 0 `Init`
  confirmed; not in the shim yet (needs those objects, stats from Valve
  and callbacks). PR #14.
- 2026-11-22: loop iteration 4: ADR 0050 in the proxy: 24 header bytes
  at `rdx`, size and SHA-256 of the callback data, the first 64 bytes only
  for listed numbers (none listed yet). Live in Cave Crawlers: all 14
  callbacks had a readable size (1 to 784), the same size per number
  (`entry-points.md`).
- 2026-11-22: loop iteration 3: seven new candidates and one narrowed (UserStats012 0/10,
  UserStats013 15, SteamInput006 0/6, SteamInput001 2, SteamUser023 1,
  SteamFriends017 0). Experiment 12 **mismatched** as scripted: the check
  applied each prediction to all six logs, not only to the games it named;
  nothing confirmed. Also caught and corrected before the runs: candidate
  sources written without re-reading the pages.
- 2026-11-22: loop iteration 2: UserStats 011/012 position 0 recorded as
  candidates (`RequestCurrentStats` or `StoreStats`, no experiment yet);
  experiment 11 matched (4 games): `SteamClient021` 4/1/23 and
  `SteamClient023` 4/1/22 are the close calls; added to the shim.
- 2026-11-22: loop iteration 1: `SteamUtils010` 14 confirmed as
  `GetCurrentBatteryPower` (experiment 10, 3 games, 238 calls, all 255 on
  AC power); `SteamUtils009` 14 stays a candidate (Outcore not run).
  Implemented in the shim and in shadow mode (live: every call matched);
  the review pass found a Linux test abort, fixed before merging. PR #10.
- 2026-11-22: loop set up (ADR 0051): `tools/shim/` (coverage, gap
  list, runs), `LOOP.md`. Gaps: 205 positions recorded, 87 confirmed,
  118 open; first gap `SteamUtils010` position 14 (14 of 20 games).
- 2026-11-22: experiment 9 matched, `SteamUtils010` 5 and 6
  (`GetImageSize`, `GetImageRGBA`), PR #8.
- 2026-11-22: experiment 8 matched, `STEAMAPPS_INTERFACE_VERSION008` 0
  and 7, PR #7.
- 2026-11-22: experiment 7 matched, `SteamClient020/021/023` pipe, user,
  interface and shutdown positions, PR #4.
