# 0068: The account's Steam ID in the shim

- **Status:** Accepted (decided by the agent under the maintainer's
  delegation of 2026-11-23, ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0055 (a new account-data message: the account's Steam
  ID handed to a shim-mode run; ADR 0063, "Not decided here", left it to
  an amendment of ADR 0055 after experiment 38 matched)
- **Touches:** red line 3 (the ID must come from the real account),
  AGENTS.md section 5 (account data in logs, files and fixtures), the
  public API of `reborn-shim-protocol` (one request, one response, one
  type, protocol 0.6) and LOOP.md step 7 (answer mode in the shim).
  Login, tokens and the keyring are not touched.

## Context

Experiment 38 (repeat, 2026-12-01; `docs/shim/meanings.md`) ran with the
official client and `rebornd` signed in to the test account and
**matched** in Dark Deception, Gravitas (`SteamUser020`) and A Park Full
of Cats (`SteamUser023`):

- every logged call of `SteamUser020` and `SteamUser023` position 2
  returned the address the caller passed in `rdx`, and right after the
  return the 8 bytes there were the account's own Steam ID as `rebornd`
  has it from its Valve session (compared by SHA-256 only, ADR 0063),
  read as a little-endian 64-bit number (assumption A2 of the plan);
- so both positions are confirmed as "`GetSteamID` (experiment 38,
  under A1)": of the 32 functions on Valve's public `ISteamUser` page
  (<https://partner.steamgames.com/doc/api/ISteamUser>), only
  `GetSteamID` returns "the Steam ID of the account currently logged
  into the Steam client", and only it returns a class, which fits the
  recorded hidden return pointer;
- bytes 12..20 of callback 0x44d (`UserStatsReceived_t`) are the
  account's own Steam ID and bytes 4..8 are zero.

`SteamUser021` and `022` position 2 are compared by the same code but
were not run, so they stay candidates. The shadow comparison has now
matched in three games, which is what LOOP.md step 7 asks before answer
mode in the shim ("answer mode only after shadow mode matched in three
games"); ADR 0046's own answer-mode rule needs the maintainer's OK,
which under ADR 0060 the agent gives and records here.

What the shim lacks is the value: the shim has no account data of its
own, and ADR 0063 decided only a comparison, in which the ID never
reaches the game's process. ADR 0063 left open: "Handing the account's
Steam ID to a shim so that it can answer `GetSteamID`, or write 0x44d
bytes 12..20 … decided by an amendment of ADR 0055 with its own
review." Nothing about Valve's side changes: the official client hands
every game the account's Steam ID through this call, so a game in shim
mode learns nothing it would not learn from the official client.

What `rebornd` already has: `reborn_cm::Session::steam_id`, set at logon
from Valve's logon response (`crates/cm/src/session.rs`); ADR 0055
already lists it ("The account's Steam ID: yes"). Getting it sends no
request to Valve.

## Problem

How does the shim answer `GetSteamID` with the account's real Steam ID,
so that

- the ID comes only from `rebornd`'s real Valve session and is never
  invented, defaulted or taken from the official client's files (red
  line 3, ADR 0055 "Source");
- a game never gets the ID of an account other than the one it was
  launched for, and gets none when Reborn is not signed in;
- the ID never reaches a log, a file, a fixture, a prompt or a commit
  (AGENTS.md section 5), and is never handed to a process `rebornd` did
  not launch (the observation proxy's shadow sessions included);
- an older `rebornd` is never sent a message it does not know?

## Alternatives considered

1. **A field in `Session`, the answer to `Hello`.** One message, and the
   shim could answer locally. But every shim-mode run would get the ID
   up front, also games that never ask; `Session` is logged today
   (`?response` in `rebornd`'s hello line), so the field
   would need a redacting type there too; a sign-out or an account
   switch during the run could no longer stop the answer; and
   `answer_hello` also serves `ShadowHello`, so the shadow path would
   have to be kept from it by hand. Rejected.
2. **A per-call request, `SteamId`, answered from the run.** One small
   read per call (Dark Deception calls position 2 five to seven times a
   run, Fallout Shelter 15 times; all local), answered only for a
   launched shim-mode run, with the current Valve session checked each
   time. Chosen.
3. **The same, answered from the current Valve session only** (no
   value kept with the run). Simpler, but while `rebornd` reconnects
   (ADR 0025) or a sign-in holds its session slot, every call would get
   `Offline` and the shim would stop the game, although ownership keeps
   being answered from the run's set in that time (ADR 0055, "Connection
   lost during the run"). Rejected; the check against the current
   session (below) keeps what it would protect.
4. **Cache the ID in the shim after the first answer.** Saves a few
   local round trips, but a sign-out or an account switch during the run
   would no longer reach the game. Rejected; the shim asks per call, as
   for `BIsSubscribed`.
5. **Answer `GetSteamID` from the proxy (answer mode in the
   observation proxy).** ADR 0046 forbids answer mode in the proxy for
   account data; ADR 0063 says "never". Rejected.
6. **Wait for `SteamUser021` and `022` too.** They were not run; LOOP.md
   asks for a match in three games, which `020` and `023` have. They are
   left as stops, not waited for.

## Decision

Decided by the agent under the maintainer's delegation of 2026-11-23
(ADR 0060), taking the conservative option where account data is
involved.

### Protocol 0.6 (`reborn-shim-protocol`)

- `Request::SteamId` (no fields) and `Response::SteamId { steam_id }`,
  with `SteamId`, a 64-bit number on the wire whose `Debug` prints
  `SteamId(<redacted>)` and which has no `Display` (AGENTS.md section
  5). Messages are only added; nothing else changes.
- `PROTOCOL_VERSION` goes to 0.6; `Version::has_steam_id` says whether a
  daemon knows the request. The shim sends it only when the daemon's
  `Session::version` says 0.6 or later; with an older daemon (which
  would close the connection on the unknown line) the shim stops the
  game with "rebornd speaks protocol 0.x, the Steam ID needs 0.6".
- `SteamId` is a read: it writes nothing (`Request::writes` false), and
  the shim may send it again after one reconnect (`resendable`), like
  `AppOwnership`.

### What `rebornd` answers

- **Only on the session of a process `rebornd` launched in shim mode,
  while that process runs** (the connection's run, ADR 0047). Every
  other connection gets `NotAllowed`: no session, a run started without
  shim mode, a run that ended, and **every shadow session** (the proxy
  never gets the ID, ADR 0046 and 0063).
- **The value:** the Steam ID of the Valve session the game was launched
  in, taken at the shim-mode launch from `reborn_cm::Session::steam_id`
  together with the ownership set and kept in memory with the run (never
  written, dropped when the game exits). No request goes to Valve, at
  launch or per call (red line 8).
- **Checked against the Valve session now, per call:**
  - signed out (`NotSignedIn`): refused; the shim stops the game rather
    than answer without a signed-in account. "Signed out" is the daemon's
    signed-out flag (set by a sign-out, a refused login, or Steam ending
    the session without a reconnect; cleared only when a session is
    stored), and it wins over everything below: also while a sign-in
    holds the session slot (perhaps for another account) or a reconnect
    is still running after the sign-out, the answer is `NotSignedIn`;
  - another account's session (the ID differs): `NotAllowed`; a game is
    never handed an account other than the one it was launched for;
  - the same account: answered;
  - otherwise no session readable now (`Offline`): the daemon is
    reconnecting (ADR 0025), a sign-in or a short read holds the session
    slot, or a session was forgotten after an error, each without the
    signed-out flag. Answered from the run, as ownership is during a
    lost connection (ADR 0055). The ID is the launch session's real ID;
    nothing is invented, and the check runs again on the next call.
- Logged: only "shim Steam ID request answered" (debug) or "… refused"
  with the reason. Never the ID, the account number, or the response.

### What the shim answers

- `SteamUser020` and `SteamUser023` get objects, handed out by text as
  every `SteamClient` getter position of the shim already does
  (`docs/shim/objects.md` recorded positions 5 and 12 of `020` and `023`
  asking for them; the getters of `018` and `019` hand out by text too,
  experiment 24). **Only position 2** is answered; every other
  position stops the game. `SteamUser021` and `022` get no object.
- Position 2 (`GetSteamID`), as recorded: `rcx` the object, `rdx` the
  address the caller passes; the shim sends `SteamId`, writes the 8 bytes
  of the answer as a little-endian 64-bit number to the address in `rdx`
  and returns that address. `r8` and `r9` are not taken (never used in
  the 554 recorded calls). A null address, no session, an older daemon,
  `Unavailable`, any other response or a failed request **stops the
  game** with a log line that never holds the ID (ADR 0055, "Honest
  failure"). The shim asks per call and keeps nothing.

### Not decided here

- **Callback 0x44d bytes 12..20.** Experiment 38 confirmed them as the
  account's Steam ID, and this ADR's message is the value the shim will
  write there. But the shim builds no 0x44d yet (nothing turns
  `StatsReceived` into callbacks, ADR 0055 stage 0), so writing them is
  left to the change that builds the callback; it needs no further ADR
  for the Steam ID itself, only its own plan for the rest of the bytes
  (20..24 are unexplained).
- `SteamUser021` and `022` position 2: a later run of experiment 38's
  plan on those versions, then the same answer.
- A Steam ID of **another** user (for example a `RequestUserStats`
  argument or a friend's ID): not covered; each needs its own decision.

### Red-line check

- **Red line 3 (never fabricate):** the only value the shim ever writes
  is the one `rebornd` got from Valve at logon; without a signed-in
  session of the same account the game stops. No default, no constant,
  no file of the official client.
- **Red line 2, login and tokens:** untouched; the ID is not a secret
  that signs anything in, and no token crosses the shim channel.
- **Red line 4:** a read; nothing is written to the account.
- **Red line 8:** no new request to Valve.
- **AGENTS.md section 5:** the ID lives only in `rebornd`'s memory (the
  Valve session and the run) and in the game's process (as the official
  client would put it there); `SteamId` redacts `Debug`; tests use a
  made-up value and assert that it is not in the captured log.

## Consequences

- Answer mode for `GetSteamID` in shim mode, for `SteamUser020` and
  `023`; games that call it no longer stop there (they still stop at the
  next unanswered position).
- `reborn-shim-protocol` is at 0.6. A 0.5 shim keeps working with a 0.6
  daemon (minor versions only add messages); a 0.6 shim with a 0.5
  daemon stops at `GetSteamID` with a clear line.
- The game's process holds the account's Steam ID, as with the official
  client. The proxy's shadow sessions still never get it.
- The decision can be reversed by the maintainer at any time (ADR 0060);
  removing the two slots returns the stop.
