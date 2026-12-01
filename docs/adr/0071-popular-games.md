# 0071: A second game list: popular games

- **Status:** Accepted (decided by the maintainer, 2026-12-01; details
  marked below decided by the agent under ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0044, ADR 0049, ADR 0052, ADR 0056

## Context

M4's goal is the 20 games of `docs/shim/m4-games.md`, fixed by the
maintainer on 2026-11-22. All of them are free games, picked because the
test account could add them and they are small enough for agent runs.
`m4-games.md` already noted that widely played paid games "could join
later through Steam Families, which the maintainer has not set up".

On 2026-12-01 the maintainer said that Reborn should run well-known,
popular games too, not only the 20 M4 games, and named examples:
Cyberpunk 2077, Forza Horizon, Rust, Satisfactory and Supermarket
Simulator. Many such games are owned by the maintainer's main account
and already installed on the maintainer's computer. The maintainer has
set up Steam Family Sharing so that the test account can borrow them.
The licences the test account then uses come from Valve's servers;
nothing is fabricated (red line 3).

The rules so far do not fit these games:

- ADR 0044 allows runs only of games "that the test account owns", and
  ADR 0052 only "for a game on the M4 list or one a planned experiment
  needs".
- ADR 0056 decision 3 counts recordings of other games as `extra`
  entries of `tools/shim/games.json`: helpers for experiments, not a
  goal of their own.
- Popular games are large (tens of GB), often need a third-party account
  or a launcher, are often multiplayer, and some ship an anti-cheat.
  ADR 0049 and `m4-games.md` say games with anti-cheat are never run
  with the observation proxy.

## Problem

How do popular games enter the project's records and the loop's order of
work, and under which rules may the agent record them with borrowed
licences without crossing a red line?

## Alternatives considered

1. **Put them on the M4 list.** Rejected: the list is fixed and defines
   the milestone; many popular games are not single-player, not below
   10 GB, or need accounts, so M4 would stop being reachable.
2. **Record them as `extra` entries (ADR 0056).** Simple, but `extra`
   games are means to an experiment. Popular games are a goal the
   maintainer named; they need their own progress line and must weigh in
   the order of work.
3. **A second goal list, "popular", beside M4**, with its own counts and
   its own recording rules. Chosen.

## Decision

Option 3, decided by the maintainer on 2026-12-01. Points marked
*(agent)* were decided by the agent under the maintainer's delegation of
2026-11-23 (ADR 0060); the maintainer can reverse them.

### 1. The list and where it lives

- **Planned games and their state** live in
  [`docs/shim/popular-games.md`](../shim/popular-games.md): every game
  on the list with its app ID, local facts (installed, 64-bit, anti-cheat
  found in its install folder) and its state (planned, recorded, not
  observed and why, or stopped for the maintainer).
- **Recordings** go into `tools/shim/games.json` under a new key
  `popular`, with the same five fields as `games` and `extra`. An entry
  is added only together with its reference recording; planned games
  and games that do not run stay in `popular-games.md` only. Each game is
  in exactly one of `games`, `extra` and `popular`. *(agent)* One file
  rather than a separate `popular.json`: `coverage.py` and the experiment
  scripts already read `games.json`, the entries have exactly the same
  shape, and the key says which list a game is on; a second file would
  need a second loader and a cross-file check that a game is in one list
  only. `coverage.py` now checks the file's shape (known keys, five
  fields, unique codes and app IDs across the three lists) before it
  reads any log.

### 2. Counts

- `coverage.md`'s game table gets a column "List" (`M4`, `popular`,
  `other`) instead of "M4 list".
- `gaps.md` gets the columns "M4" and "Popular" (how many games of each
  list call the position) next to "Games" (all recorded games), and a
  line "Of these, called by the popular games: …; confirmed: …; open: …"
  under the M4 line.
- `docs/shim/PROGRESS.md` gets a section "Popular games" with its own
  counts. M4's percentages keep counting the 20 M4 games only.

### 3. Order of `gaps.md` *(agent)*

Open positions are sorted by status (unknown before candidates, as
before), then by the number of **goal games** that call them, M4 and
popular together, then by the number of all recorded games (so `extra`
recordings still count, ADR 0056), then by interface and position.

Reasons: a game of either list that stops at a position is the same
failure of a goal the maintainer set, so one game counts one; weights
between the lists would be invented numbers. `extra` games are helpers
for experiments; a position only they call should not overtake one a
goal game needs, but it stays in the list and still breaks ties. Today
this keeps the first row of `gaps.md` unchanged and moves the nine
unknown positions that only `extra` games call below the unknown
positions the M4 games call.

### 4. Recording rules for popular games

These rules add to ADR 0044, 0045, 0049, 0052, 0060 and 0070; where they
are stricter, they win.

- **Account and licences.** Runs only with the test account, checked
  before each run as today (`tools/shim/check_account.py` in `run.sh`).
  A game the test account borrows through Steam Families counts as a game
  the test account may run (amends ADR 0044, "only games that the test
  account owns"): the licence comes from Valve. The agent never signs in
  to the main account, never switches accounts, never asks to borrow a
  game, and never opens or changes the family settings (members,
  sharing, restrictions). For the same reason a game the test account
  borrows counts as one "the test account owns" for ADR 0049's Play
  button rule (amends ADR 0049): the agent may press Play for a game on
  this list that the official client offers the test account to play. If the official client says a borrowed game is
  not available (for example because the lender is playing at the same
  time, which Valve may block), the agent stops for that game, notes it
  in `popular-games.md` and leaves it for a later session; it does not
  retry in a loop (red line 8).
- **Purpose.** One reference run per game (stage 3 of ADR 0038: start,
  reach the main menu, close normally). The game's row in
  `popular-games.md` is the written purpose that ADR 0044 asks for
  (amends ADR 0052, "only for a game on the M4 list or one a planned
  experiment needs"). Further runs of a popular game only for an
  experiment in `docs/shim/meanings.md` that names it, under the same
  rules.
- **Mode.** *(agent)* The reference run forwards every call to the
  official client: `run.sh` with `NOAPP=1`, no shadow or answer mode.
  The first look at a large, untested game should change nothing it
  sees, it saves the requests `rebornd` makes for a shadow run (red
  line 8), and the shadow ownership comparison would compare against
  Reborn's licence list, of which it is not known whether it includes
  borrowed licences (see Consequences).
- **Input.** None, except what ADR 0049 and 0060 allow to get past a
  launcher, a settings or language window or a title screen on the way
  to the main menu, and closing an informational dialog of the official
  client under ADR 0070. The run ends at the main menu: no new game, no
  loading a save, no settings changes in the game, no multiplayer or
  online menu, no server browser, never joining a server, never online
  play. A launcher that requires a sign-in or account creation is a
  stop.
- **Stops, left for the maintainer** (written into `popular-games.md`
  and into "Waiting for the maintainer" in `digest.md`): any purchase or
  payment screen; any sign-in, account creation or linking of a
  third-party account (for example Xbox or Microsoft, Ubisoft, EA, Epic,
  Rockstar), unless the maintainer allowed it for that game (see the
  next point); any EULA or other agreement, of the game or the official
  client; a Windows administrator prompt (for example installing a
  service or a runtime at first start). The agent closes the game
  normally if it can, disarms and goes on with the next game.
- **Third-party accounts and agreements named on the store page.** If
  the store page (read once before the first run, see "Anti-cheat")
  names a required third-party account (for example Xbox or Microsoft,
  Epic or EOS account linking, Ubisoft, EA, Rockstar) or a separate
  EULA, the game is recorded as "stopped" in `popular-games.md` before
  any run, unless the maintainer has allowed it for that game. Such an
  allowance is recorded per game in `popular-games.md`, with the date
  and the maintainer's words; nothing else counts as one. On
  2026-12-01 the maintainer allowed Forza Horizon 5 (1551360): the
  maintainer signed in to the Xbox account for it in person and said
  so ("Ich habe die Anmeldung für Forza mitgemacht"). No other game is
  allowed yet.
- **Sign-in states during a run.** If a game shows, during a run, a
  signed-in or online state that was not allowed for it, or any
  sign-in, account creation or account linking prompt, the agent closes
  the game (a normal close request first, then ADR 0060's forced kill
  if it does not close) and the run stops; the game is recorded as
  "stopped" in `popular-games.md`. Nothing is entered into or clicked in
  such a prompt, not even to dismiss it. The allowed Forza Horizon 5 run
  may go online with the maintainer's Xbox account; that is the
  maintainer's decision. The agent still never joins a session, never
  opens a multiplayer or online menu, and sends no input beyond what
  "Input" above allows.
- **Anti-cheat.** An anti-cheat is never bypassed, disabled, removed,
  renamed or tricked, and a game's anti-cheat launcher is never skipped
  by starting its executable directly. Before the first run the agent
  checks the game's install folder for an anti-cheat (folders or
  installers named for Easy Anti-Cheat, BattlEye or similar) and reads
  its store page once (as `m4-games.md` did) for a named anti-cheat, a
  third-party account or a EULA. *(agent)* A game where either shows an
  anti-cheat is not run with the proxy at all and is recorded as "not
  observed: anti-cheat" (ADR 0049, `m4-games.md`: a foreign DLL in such a
  process could put the account at risk; with a borrowed game that risk
  might also reach the lender's account, and the rules of Valve and the
  anti-cheat vendors for that are not known to us). If a game shows an
  anti-cheat only at the run (refuses to start, or exits with an
  anti-cheat message), the agent closes it normally if it is still
  running, disarms, records it as unsupported for observation, and never
  retries it.
- **DRM.** Red line 1 as always: a game whose DRM refuses to start is
  recorded as unsupported; nothing is looked at or worked around.
- **Size and files.** Games already installed are used as installed:
  the agent does not verify, move, repair or uninstall them, and writes
  nothing into their install folders. A new install, or an update the
  official client requires before a start, follows ADR 0044's 10 GB
  limit (the size the client shows), unless the maintainer allows more
  for a named game in `popular-games.md`. A larger one is a stop.
- **Limits.** ADR 0052's gap of 1 minute between starts and ADR 0044's
  10 minutes per run apply. Popular games load slowly; `run.sh`'s wait
  may be raised within those 10 minutes. ADR 0060's forced kill after
  two minutes applies to a game that does not close.

### 5. Selection

- The maintainer's named examples come first. They are in
  `popular-games.md` with their app IDs and local facts, read on
  2026-12-01 from the official client's app manifests (app ID, name,
  `StateFlags`, size on disk only) and file names in the install
  folders. The maintainer said "Forza Horizon"; the one installed is
  Forza Horizon 5.
- Further candidates come only from games the maintainer names, or from
  local data: installed in the official client's library with
  `StateFlags` 4 (fully installed), 64-bit (`steam_api64.dll`, as in
  `m4-games.md`), and available to the test account. No popularity
  charts or store searches are scraped for them (red line 5).
- A 32-bit game is noted for M5, as in `m4-games.md`.

## Consequences

- The maintainer's wish becomes visible in the loop: positions popular
  games call rise in `gaps.md` with every recording, next to the M4
  ones, and `PROGRESS.md` shows the popular list's own progress.
- M4's list, goal and percentages do not change.
- Popular games add large, little-known engines and launchers to the
  recordings; many will stop at a sign-in, an agreement or an
  anti-cheat. Those stops are recorded, not worked around, so the list
  will show honestly which popular games Reborn cannot observe.
- **Running popular games on the shim needs more than this ADR.** In
  shim mode the shim answers `BIsSubscribed` from `rebornd`'s licence
  list (ADR 0055). That list has only been checked for licences the
  account owns; whether and how a borrowed licence shows in it is not
  known (AGENTS.md section 4: no guessing). Supporting borrowed licences
  needs its own ADR with a source, and must take the licence from Valve,
  never assume it (red line 3). `docs/plan.md` lists Steam
  Families/Family Sharing under "later / maybe" (section 5.2).
- The lender's account is never acted on; at most a borrowed game is
  unavailable while the lender plays, and that only delays a run.
