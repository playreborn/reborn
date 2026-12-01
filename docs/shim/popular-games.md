# Popular games

The second game list beside M4 (ADR 0071): well-known games the
maintainer wants Reborn to run. The test account borrows them through
Steam Families; the licences come from Valve (red line 3). M4's list
(`m4-games.md`) and goal do not change.

This file holds the **planned** games and the state of each. A game gets
an entry in the `popular` list of `tools/shim/games.json` only together
with its reference recording; from then on it counts in `coverage.md`,
`gaps.md` and the "Popular games" section of `PROGRESS.md`.

## Rules in short

The full rules are in ADR 0071, section 4, with input under ADR 0072.
In short: the test account only; one reference run per game, all calls
forwarded (`NOAPP=1`); any in-game input that serves the shim (Start or
Play, a save, a new game, playing), as the plan names it (ADR 0072);
never joining an online session, server or lobby with other players,
and no messages to people. A
purchase, a sign-in or linking of any third-party account, an agreement
or an administrator prompt is a stop for the maintainer. A required
third-party account or separate EULA named on the store page makes the
game "stopped" before any run, unless the maintainer allowed it for that
game (see "Allowed by the maintainer" below). A signed-in or online
state that was not allowed, or any sign-in prompt, during a run: the
game is closed (normal close, then ADR 0060), the run stops, and nothing
is entered or clicked in the prompt. An anti-cheat
found in the install folder or on the store page means the game is not
run with the proxy; one that shows only at the run makes the game
unsupported for observation, with no retry. Installed games are used as
installed; new installs and required updates stay within 10 GB unless
the maintainer allows more for a game here. The agent never touches the
family settings.

## The list

Local facts read on 2026-12-01 from the official client's app manifests
(app ID, name, `StateFlags`, size on disk only) and file names in the
install folders. "Anti-cheat in install folder" means a folder or
installer named for an anti-cheat was found there. Store pages were read
once each on 2026-12-01 for experiment 58 (`meanings.md`): only the
feature list and the notice for third-party accounts and agreements.

| # | App | Name | Installed | Size on disk | 64-bit | Anti-cheat in install folder | Store page checked | State |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1091500 | Cyberpunk 2077 | yes (`StateFlags` 4) | 73 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, Family Sharing, no anti-cheat named; **requires agreement to a 3rd-party EULA** | planned: the proxy log was of `REDlauncher.exe` (experiment 58); after the launcher's Play button `Cyberpunk2077.exe` crashed before it loaded the Steam API; EULA allowed below; experiment 59: a start without the proxy first, to see whether it crashes regardless |
| 2 | 1551360 | Forza Horizon 5 | yes (`StateFlags` 4) | 190 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, online PvP and co-op, Family Sharing, no anti-cheat named; requires a 3rd-party account (Xbox Live; allowed below) and **agreement to a 3rd-party EULA** | planned: menu not reached in experiment 58 (wait 120 s); it stayed at its title screen, whose Start (by the agent's prior knowledge, not seen) continues into the save (not pressed); sign-in and EULA allowed below; experiment 59 presses Start (ADR 0072) |
| 3 | 252490 | Rust | yes (`StateFlags` 4) | 56 GB | yes (`steam_api64.dll`) | `EasyAntiCheat` folder with an installer | not needed | not observed: anti-cheat (ADR 0071); not run |
| 4 | 526870 | Satisfactory | yes (`StateFlags` 4) | 30 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, online co-op, cross-platform multiplayer, Family Sharing; no anti-cheat, third-party account or EULA named | planned (experiment 59): experiment 58 stopped at the game's own data-collection consent dialog, which the maintainer has since closed in person (below), and its first `[S_API]` process was the stub `FactoryGameSteam.exe`; if the dialog shows again it is a stop |
| 5 | 2670630 | Supermarket Simulator | yes (`StateFlags` 4) | 2.2 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, online co-op, Family Sharing; no anti-cheat, third-party account or EULA named | recorded (experiment 58) |
| 6 | 1326470 | Sons Of The Forest | yes (`StateFlags` 4) | 16 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, online co-op, Family Sharing; no anti-cheat, third-party account or EULA named | recorded (experiment 58) |
| 7 | 2709570 | Supermarket Together | yes (`StateFlags` 4) | 12 GB | yes (`steam_api64.dll`) | none found | 2026-12-01: single-player, online co-op, Family Sharing; no anti-cheat, third-party account or EULA named | recorded (experiment 58) |

The maintainer named "Forza Horizon"; Forza Horizon 5 is the one
installed. Sons Of The Forest and Supermarket Together were added on
2026-12-01 for experiment 58 from local data (installed, `StateFlags` 4,
`steam_api64.dll`; ADR 0071, section 5). All seven are installed, so the
10 GB limit applies only to an update the official client requires
before a start.

**Mod files.** The install folders of Supermarket Simulator (`bepinex`,
`doorstop_config.ini`, `winhttp.dll`, `mlloader`,
`vortex.deployment.json`) and Cyberpunk 2077 (`mods`, `red4ext`,
`vortex.deployment.json`) hold files named for mod loaders or a mod
manager (file names only; nothing was opened). Installed games are used
as installed (ADR 0071): nothing is disabled, moved or written. A
recording of such a game may contain calls that installed mods make,
not only the game's own; the result of its run says so.

States: **planned** (not run yet), **recorded** (reference run done,
entry in `games.json`), **not observed: …** (not run, with the reason),
**unsupported: …** (a run showed an anti-cheat or DRM refusal; not
retried), **stopped: …** (waiting for the maintainer, for example a
sign-in, an agreement, a larger update or a borrowed game not
available).

## Allowed by the maintainer

Third-party accounts or agreements the maintainer has allowed for a
named game (ADR 0071, section 4), and dialogs of a game the maintainer
has dealt with in person. Only an entry here counts as an allowance.

| App | Name | Allowed | Date | Maintainer's words |
| --- | --- | --- | --- | --- |
| 1551360 | Forza Horizon 5 | the Xbox (Microsoft) account sign-in; the maintainer signed in in person | 2026-12-01 | "Ich habe die Anmeldung für Forza mitgemacht" |
| 1551360 | Forza Horizon 5 | the separate third-party EULA; accepted by the maintainer (account and place not stated) | 2026-12-01 | "Ich hab die eula von cyberpunk und forza angenommen" |
| 1091500 | Cyberpunk 2077 | the separate third-party EULA; accepted by the maintainer (account and place not stated) | 2026-12-01 | "Ich hab die eula von cyberpunk und forza angenommen" |
| 526870 | Satisfactory | the game's own data-collection consent dialog (seen in experiment 58); handled by the maintainer in person; which choice the maintainer made is not stated | 2026-12-01 | "Den Dialog von Satisfactory habe ich geschlossen, das sollte sich also erledigt haben." |

No other game is allowed yet. The agent itself still never accepts an
agreement or a consent: an EULA, other agreement, privacy notice or
data-collection consent shown during a run stays a stop (ADR 0060, 0071,
0072). The Satisfactory entry records only that the maintainer dealt
with the dialog in person; it does not let the agent answer it. If the
dialog shows again, that run is a stop. The Forza Horizon 5 run may go
online with the maintainer's Xbox account; that is the maintainer's
decision. The agent still never joins a session, server or lobby with
other players, never picks an online or multiplayer option, and gives
only the input its plan names (ADR 0072).

## Adding a game

Further candidates come only from games the maintainer names, or from
local data: installed with `StateFlags` 4, 64-bit, available to the test
account through Steam Families (ADR 0071, section 5). Add a row here
first, with the same local facts; a 32-bit game is noted for M5.
