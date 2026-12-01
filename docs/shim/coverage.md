# Coverage

Which interface positions games were seen calling, and how far each one
is. Positions come only from recordings (`objects.md` and the raw logs
of the runs below); meanings only from `meanings.md` (ADR 0042). The
shim implements only confirmed meanings, so this table is also the
shim's to-do list. Nothing is implemented yet.

Status: **confirmed** (experiment matched, maintainer's OK), **candidate**
(fits a public documentation page), **not known**.

The tables are generated from the local raw logs (one stage 3 run per
game, 64-bit Windows, 2026-11-21; the maintainer's Cave Crawlers run is
experiment 1, which went into a game; the games recorded from 2026-11-22 on ran
with `GetAppID` answered by Reborn, ADR 0046). "Recorded by: agent" means an AI
agent on the maintainer's computer under ADR 0044 and 0045. Every game
also asked `CreateInterface` for `SteamClient017` and made no calls
through it. Since ADR 0056 the tables also count recordings of games
outside the M4 list ("List: other", the `extra` entries of
`tools/shim/games.json`, from experiment runs), and since ADR 0071 the
popular games ("List: popular", the `popular` entries,
[`popular-games.md`](popular-games.md); recorded with the official
client's answers only, no shadow or answer mode); "What this shows so
far" below is about the 20 M4 games.

## Games

| Game | Code | `SteamClient` | Recorded by | List |
| --- | --- | --- | --- | --- |
| Cave Crawlers (2143030) | CC | `SteamClient020` | maintainer | M4 |
| Bongo Cat (3419430) | BC | `SteamClient021` | maintainer | M4 |
| Coin Maker Simulator Demo (5191630) | CM | `SteamClient023` | maintainer | M4 |
| Baldi's Basics Classic Remastered (1712830) | BB | `SteamClient020` | agent | M4 |
| Linsips (4301370) | LS | `SteamClient023` | agent | M4 |
| Paper Lily - Chapter 1 (2220360) | PL | `SteamClient020` | agent | M4 |
| Please, Touch The Artwork 2 (2600140) | PT | `SteamClient020` | agent | M4 |
| An Arcade Full of Cats (2368470) | AC | `SteamClient021` | agent | M4 |
| Gravitas (1067310) | GR | `SteamClient018` | agent | M4 |
| Outcore: Desktop Adventure (1275670) | OC | `SteamClient020` | agent | M4 |
| Plant Therapy (2505120) | PY | `SteamClient020` | agent | M4 |
| Chronigma (4051150) | CH | `SteamClient021` | agent | M4 |
| The Thief, the Witch, the Toad, and the Mushroom. (2233770) | TW | `SteamClient020` | agent | M4 |
| One's Own Exile (3086720) | OE | `SteamClient021` | agent | M4 |
| Fallout Shelter (588430) | FS | `SteamClient021` | agent | M4 |
| HoloCure - Save the Fans! (2420510) | HC | `SteamClient020` | agent | M4 |
| Dark Deception (332950) | DD | `SteamClient019` | agent | M4 |
| UNBEATABLE [white label] (1290490) | UB | `SteamClient020` | agent | M4 |
| A Park Full of Cats (2610090) | PK | `SteamClient021` | agent | M4 |
| Cartapli : Fold Quest (4314560) | CA | `SteamClient023` | agent | M4 |
| VPet-Simulator (1920960) | VP | `SteamClient021` | agent | other |
| Pixel Puzzles Ultimate Jigsaw Puzzles (351030) | PP | `SteamClient021` | agent | other |
| Classic Marathon (2398450) | MA | `SteamClient021` | agent | other |
| Supermarket Simulator (2670630) | SS | `SteamClient021` | agent | popular |
| Supermarket Together (2709570) | ST | `SteamClient020` | agent | popular |
| Sons Of The Forest (1326470) | SF | `SteamClient021` | agent | popular |

## Positions by interface version

"Games" is how many of the games above called the interface at all.
Positions are listed in the order of their numbers.

| Interface version | Games | Positions called | Status |
| --- | --- | --- | --- |
| `STEAMAPPS_INTERFACE_VERSION008` | 14 | 7 (CC, PT, OC, SS); 4 (LS, FS); 0 (AC, GR, DD); 6 7 (PY); 0 7 (PK); 18 (MA); 6 (ST); 15 23 26 (SF) | confirmed: 0 BIsSubscribed, 4 GetCurrentGameLanguage (experiment 41, under A1 and A3), 7 BIsDlcInstalled or BIsSubscribedApp; candidate: 6 BIsSubscribedApp or BIsAppInstalled |
| `SteamClient018` | 1 | 0 1 2 3 4 5 6 7 9 12 23 34 | confirmed: 0 CreateSteamPipe, 1 BReleaseSteamPipe, 2 ConnectToGlobalUser, 3 CreateLocalUser, 4 ReleaseUser, 5 GetISteamUser, 6 GetISteamGameServer, 7 SetLocalIPBinding (experiments 24 and 45, under A1, A2, A3 and A4), 9 GetISteamUtils, 12 GetISteamGenericInterface, 23 BShutdownIfAllPipesClosed, 34 SetWarningMessageHook (experiment 45, under A1 and A2) |
| `SteamClient019` | 1 | 0 1 2 3 4 5 6 7 9 12 23 26 34 38 | confirmed: 0 CreateSteamPipe, 1 BReleaseSteamPipe, 2 ConnectToGlobalUser, 3 CreateLocalUser, 4 ReleaseUser, 5 GetISteamUser, 6 GetISteamGameServer, 7 SetLocalIPBinding (experiments 24 and 45, under A1, A2, A3 and A4), 9 GetISteamUtils, 12 GetISteamGenericInterface, 23 BShutdownIfAllPipesClosed, 26 GetISteamController, 34 SetWarningMessageHook (experiment 45, under A1 and A2) |
| `SteamClient020` | 10 | 0 1 2 4 5 12 23 34 (CC, OC, HC); 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 22 23 24 27 28 29 30 31 34 35 36 37 38 39 40 (BB, PT, ST); 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 23 24 27 28 29 30 31 34 35 36 37 38 39 40 (PL, PY); 0 2 5 12 34 (TW); 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 22 23 24 26 27 28 29 30 31 34 35 36 37 38 39 40 (UB) | confirmed: 0 CreateSteamPipe, 1 BReleaseSteamPipe, 2 ConnectToGlobalUser, 4 ReleaseUser, 5 GetISteam… (per interface), 8 GetISteam… (per interface), 9 GetISteamUtils, 10 GetISteam… (per interface), 11 GetISteam… (per interface), 12 GetISteamGenericInterface, 13 GetISteam… (per interface), 15 GetISteam… (per interface), 16 GetISteam… (per interface), 17 GetISteam… (per interface), 18 GetISteam… (per interface), 19 GetISteam… (per interface), 23 BShutdownIfAllPipesClosed, 24 GetISteam… (per interface), 26 GetISteam… (per interface), 27 GetISteam… (per interface), 28 GetISteam… (per interface), 29 GetISteam… (per interface), 30 GetISteam… (per interface), 31 GetISteam… (per interface), 34 SetWarningMessageHook (experiment 40, under A1 and A2), 35 GetISteam… (per interface), 36 GetISteam… (per interface), 37 GetISteam… (per interface), 38 GetISteam… (per interface), 39 GetISteam… (per interface), 40 GetISteam… (per interface) |
| `SteamClient021` | 11 | 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 19 22 23 24 26 27 28 29 32 33 34 35 36 37 38 (BC, CH, FS, SF); 0 1 2 4 5 12 23 32 (AC, OE, PK, VP, SS); 0 2 5 12 32 (PP, MA) | confirmed: 0 CreateSteamPipe, 1 BReleaseSteamPipe, 2 ConnectToGlobalUser, 4 ReleaseUser, 5 GetISteam… (per interface), 8 GetISteam… (per interface), 9 GetISteamUtils, 10 GetISteam… (per interface), 11 GetISteam… (per interface), 12 GetISteamGenericInterface, 13 GetISteam… (per interface), 15 GetISteam… (per interface), 16 GetISteam… (per interface), 17 GetISteam… (per interface), 18 GetISteam… (per interface), 19 GetISteam… (per interface), 23 BShutdownIfAllPipesClosed, 24 GetISteam… (per interface), 26 GetISteam… (per interface), 27 GetISteam… (per interface), 28 GetISteam… (per interface), 29 GetISteam… (per interface), 32 SetWarningMessageHook (experiment 40, under A1 and A2), 33 GetISteam… (per interface), 34 GetISteam… (per interface), 35 GetISteam… (per interface), 36 GetISteam… (per interface), 37 GetISteam… (per interface), 38 GetISteam… (per interface) |
| `SteamClient023` | 3 | 0 1 2 4 5 8 9 10 11 12 13 15 16 17 18 21 22 23 25 26 27 30 31 32 33 34 35 36 (CM, CA); 0 1 2 4 5 12 22 30 (LS) | confirmed: 0 CreateSteamPipe, 1 BReleaseSteamPipe, 2 ConnectToGlobalUser, 4 ReleaseUser, 5 GetISteam… (per interface), 8 GetISteam… (per interface), 9 GetISteamUtils, 10 GetISteam… (per interface), 11 GetISteam… (per interface), 12 GetISteamGenericInterface, 13 GetISteam… (per interface), 15 GetISteam… (per interface), 16 GetISteam… (per interface), 17 GetISteam… (per interface), 18 GetISteam… (per interface), 22 BShutdownIfAllPipesClosed, 23 GetISteam… (per interface), 25 GetISteam… (per interface), 26 GetISteam… (per interface), 27 GetISteam… (per interface), 30 SetWarningMessageHook (experiment 40, under A1 and A2), 31 GetISteam… (per interface), 32 GetISteam… (per interface), 33 GetISteam… (per interface), 34 GetISteam… (per interface), 35 GetISteam… (per interface), 36 GetISteam… (per interface) |
| `SteamController007` | 4 | 2 | confirmed: 2 RunFrame |
| `SteamController008` | 20 | 2 | confirmed: 2 RunFrame |
| `SteamFriends017` | 10 | 43 44 (CC); 0 (PL, AC, DD, UB, PK, SS); 3 4 36 37 (PT); 3 4 (FS); 0 43 (VP) | confirmed: 0 GetPersonaName (experiment 33, under A1), 3 GetFriendCount, 4 GetFriendByIndex, 43 SetRichPresence; candidate: 36 narrowed: GetLargeFriendAvatar (experiment 17), 37 RequestUserInformation, HasFriend or another (Steam ID, 0) call, 44 ClearRichPresence or GetPersonaName |
| `SteamFriends018` | 1 | 6 9 36 | candidate: 6 a text by Steam ID (GetFriendPersonaName, GetPlayerNickname and others), 9 one of many Steam ID functions returning 0, 36 RequestUserInformation, HasFriend or another (Steam ID, 0) call |
| `SteamGameServer012` | 2 | 0 (GR); 0 7 (DD) | confirmed: 0 InitGameServer (experiment 31, under A3) |
| `SteamInput001` | 4 | 2 | candidate: 2 narrowed: a RunFrame-like per-frame call (experiment 16; no separating experiment, loop iteration 34) |
| `SteamInput006` | 20 | 3 (BC, CM, LS, PL, PT, AC, PY, TW, FS, PK, CA, VP, PP, MA, SS, ST, SF); 0 3 6 (BB, CH, HC) | confirmed: 0 Init, 3 RunFrame; candidate: 6 narrowed: GetConnectedControllers, BNewDataAvailable or GetSessionInputConfigurationSettings (experiment 42) |
| `STEAMINVENTORY_INTERFACE_V003` | 2 | 1 6 20 21 (CC); 1 2 3 5 6 11 13 26 (BC) | confirmed: 1 GetResultItems (experiment 47, under A8, A9 and AS), 3 GetResultTimestamp, 21 GetItemDefinitionIDs (experiment 47, under A1 for Cave Crawlers and A3), 26 RequestPrices (experiment 34, under A1, A2 and A5); candidate: 5 DestroyResult, SendItemDropHeartbeat or StartUpdateProperties, 6 GetAllItems, GrantPromoItems, TriggerItemDrop or AddPromoItem (writes a result handle) (experiment 34: H3 mismatched in Cave Crawlers; experiment 47: H3 mismatched in Cave Crawlers, B2 and B3 in Bongo Cat; experiment 50: H1 to H3 mismatched in one Bongo Cat log without calls of 6), 11 a result handle at rdx (AddPromoItem, TriggerItemDrop, GrantPromoItems, ConsumeItem, TransferItemQuantity) or a no-argument call (experiment 47: B1 and B2 mismatched; experiment 50: not decided), 13 a result handle at rdx (AddPromoItems, GetItemsByID, DeserializeResult, a grant, drop, consume or transfer) or no handle (LoadItemDefinitions, GetNumItemsWithPrices, StartUpdateProperties, SendItemDropHeartbeat, GetItemsWithPrices) (experiment 47: B1 and B2 mismatched, 13's bytes at rdx unchanged; experiment 50: not decided), 20 LoadItemDefinitions or another call returning 1 (no separating read) |
| `SteamMatchMakingServers002` | 1 | 10 | candidate: 10 narrowed: a function taking only a server list or server query handle (CancelQuery, CancelServerQuery, GetServerCount, IsRefreshing, RefreshQuery or ReleaseRequest; under A1; no separating experiment, loop iteration 36) |
| `SteamNetworking005` | 1 | 7 | candidate: 7 narrowed: AllowP2PPacketRelay, AcceptP2PSessionWithUser, CloseP2PSessionWithUser, GetMaxPacketSize or GetSocketConnectionType (under A1; no separating experiment, loop iteration 36) |
| `STEAMREMOTESTORAGE_INTERFACE_VERSION014` | 1 | 0 1 13 15 21 22 | confirmed: 0 FileWrite, 1 FileRead, 15 GetFileSize; candidate: 13 FileExists, FilePersisted or FileForget; not ruled out: GetSyncPlatforms, FileWriteStreamOpen, SetSyncPlatforms (no separating experiment, loop iteration 25) |
| `STEAMREMOTESTORAGE_INTERFACE_VERSION016` | 4 | 13 (BC, LS); 22 (CA); 0 18 19 (VP) | confirmed: 0 FileWrite, 19 GetFileNameAndSize; candidate: 13 a function taking a file name (FileExists, FilePersisted, FileForget, FileDelete, GetFileSize and six others incl. FileReadAsync; FileWriteAsync likely ruled out; no separating experiment, loop iteration 25), 18 narrowed: GetFileCount (experiment 26) |
| `STEAMSCREENSHOTS_INTERFACE_VERSION003` | 2 | 3 | candidate: 3 narrowed: HookScreenshots (experiment 27; no separating experiment, loop iteration 32) |
| `STEAMTIMELINE_INTERFACE_V001` | 1 | 0 1 3 | not known |
| `STEAMUGC_INTERFACE_VERSION016` | 1 | 67 | not known |
| `STEAMUGC_INTERFACE_VERSION020` | 2 | 2 4 5 9 12 77 (VP); 74 (PP) | confirmed: 2 CreateQueryAllUGCRequest, 4 SendQueryUGCRequest, 5 GetQueryUGCResult, 9 GetQueryUGCPreviewURL, 12 GetQueryUGCStatistic; candidate: 77 narrowed: GetItemInstallInfo, GetItemDownloadInfo, GetItemState or another item-ID function returning false or 0 (experiment 26) |
| `STEAMUGC_INTERFACE_VERSION021` | 1 | 0 4 21 24 25 26 42 | not known |
| `SteamUser020` | 5 | 2 12 (CC, OC); 2 (GR, DD, UB) | confirmed: 2 GetSteamID (experiment 38, under A1); candidate: 12 narrowed: GetVoiceOptimalSampleRate (experiment 18; no separating experiment, loop iteration 31) |
| `SteamUser021` | 3 | 2 (BB, PL); 1 2 (HC) | candidate: 1 BLoggedOn, another no-argument bool, GetHSteamUser or others (one call); confirmed: 2 GetSteamID (experiment 48, under A1) |
| `SteamUser022` | 1 | 2 | candidate: 2 GetSteamID (experiment 48 round 2 not decided: The Thief, its only recorded caller, now calls SteamUser023) |
| `SteamUser023` | 17 | 1 2 (BC, AC, OE, FS, PK, PP); 2 (CM, LS, PT, PY, CH, CA, MA, ST, SF); 2 12 (VP, SS) | candidate: 1 BLoggedOn, another no-argument bool or GetHSteamUser, 12 narrowed: GetVoiceOptimalSampleRate (experiment 26; no separating experiment, loop iteration 31); confirmed: 2 GetSteamID (experiment 38, under A1) |
| `STEAMUSERSTATS_INTERFACE_VERSION011` | 3 | 0 4 6 10 12 (CC); 0 14 15 (OC); 0 (DD) | confirmed: 0 RequestCurrentStats, 10 StoreStats, 12 GetAchievementDisplayAttribute, 14 GetNumAchievements (experiment 32, under A1 and A3), 15 GetAchievementName (experiment 32); candidate: 4 SetStat, 6 GetAchievement, GetStat or GetGlobalStat |
| `STEAMUSERSTATS_INTERFACE_VERSION012` | 8 | 0 (PT, TW, HC); 0 10 (AC, PK); 0 6 10 14 15 (OE); 0 2 6 23 29 (FS); 0 6 (SF) | confirmed: 0 RequestCurrentStats, 14 GetNumAchievements (experiment 32, under A1 and A3), 15 GetAchievementName (experiment 32), 23 FindLeaderboard (experiment 32), 29 DownloadLeaderboardEntriesForUsers (experiment 32, under A2); candidate: 6 narrowed: GetAchievement or a function that writes nothing at r8 (experiment 43), 10 narrowed: StoreStats, ResetAllStats or GetTrophySpaceRequiredBeforeInstall (experiment 13, corrected by the experiment 46 plan) |
| `STEAMUSERSTATS_INTERFACE_VERSION013` | 6 | 1 3 5 8 9 15 37 (BC); 22 37 39 (CM); 15 (LS); 5 15 (CA); 3 9 (VP); 1 3 5 9 22 23 30 (PP) | candidate: 1 narrowed: GetStat (experiment 39), 3 narrowed: SetStat (experiment 39), 5 narrowed: GetAchievement, GetStat or a function that writes nothing at r8 (experiment 43); confirmed: 9 StoreStats, 15 RequestUserStats, 22 FindLeaderboard (experiment 32), 23 GetLeaderboardName (experiment 32), 30 UploadLeaderboardScore (experiment 32, under A2), 37 RequestGlobalStats (experiment 44, under A1 and W1 to W3), 39 GetGlobalStat (experiment 44, under A1 and W1 to W3; overload not separated) |
| `SteamUtils009` | 5 | 9 14 (CC, OC, UB); 9 16 (GR); 9 14 16 (DD) | confirmed: 9 GetAppID, 14 GetCurrentBatteryPower, 16 SetWarningMessageHook (experiment 31, under A1 and A2) |
| `SteamUtils010` | 21 | 9 14 (BC, CM, BB, LS, PL, AC, PY, CH, PK, CA, PP, MA, SS, ST, SF); 5 6 9 14 34 (PT); 9 10 14 18 26 34 (TW); 9 23 (OE); 4 9 14 17 (FS); 9 14 34 (HC); 9 11 13 14 (VP) | confirmed: 4 GetIPCountry (experiment 51, under A1), 5 GetImageSize, 6 GetImageRGBA, 9 GetAppID, 13 GetAPICallResult, 14 GetCurrentBatteryPower, 18 BOverlayNeedsPresent (experiment 51, under A1 to A4), 23 GetSteamUILanguage (experiment 51, under A1); candidate: 10 narrowed: SetOverlayNotificationPosition, SetGameLauncherMode, SetVRHeadsetStreamingEnabled, SetOverlayNotificationInset or StartVRDashboard (experiment 51; no separating experiment), 11 narrowed: IsAPICallCompleted (experiment 26), 17 narrowed: InitFilterText, IsOverlayEnabled, GetConnectedUniverse, GetSteamHardwareDefaultConfig or a void call with a leftover 1 (experiment 51; no separating experiment), 26 narrowed: a function giving 0, false or nothing; SetWarningMessageHook ruled out (experiment 51; no separating experiment) |

Beyond these, the exported entry points (`entry-points.md`) and the
callback numbers seen through `Steam_BGetCallback` are needed by every
game; their meanings are not known yet either.

## What this shows so far

- Every one of the 20 games calls position 9 of `SteamUtils`
  (`GetAppID`, confirmed for `SteamUtils010`) and position 2 of
  `SteamUser` (in four versions).
- Twelve or more of the 20 use `SteamUtils010` (positions 9 and 14),
  `SteamController008` (2) and `SteamInput006` (3): the best next
  targets after `GetAppID`.
- These games use 4 to 10 interface versions each; most positions they
  call hand out objects at start.
- A position confirmed for one interface version is not confirmed for
  another (ADR 0042); `SteamUtils009` and `SteamUtils010` are recorded
  separately for that reason.
- Whether a game asks for objects at position 12 or at a position per
  interface depends on the game, not on the `SteamClient` version
  (`objects.md`).
