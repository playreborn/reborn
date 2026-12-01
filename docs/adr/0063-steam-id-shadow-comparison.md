# 0063: Comparing the account's Steam ID in the shadow (`SteamUser` position 2 and callback 0x44d)

- **Status:** Accepted (decided by the agent under the maintainer's
  delegation of 2026-11-23, ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0043 and ADR 0053 (a read of 8 bytes that are expected
  to be an account identifier, which their rule leaves to "its own
  ADR"), ADR 0046 (a shadow comparison for a candidate, as ADR 0056 did
  for the persona name) and ADR 0055 stage 0 (the comparison of callback
  0x44d bytes 12..20 with the account's own Steam ID)
- **Touches:** AGENTS.md section 5 (account data in logs), the public
  API of `reborn-shim-protocol` (one request, one response, protocol
  0.5). Red line 3 only in that the value compared comes from the
  real account's Valve session; nothing is fabricated, written or sent
  to Valve.

## Context

### `SteamUser020` to `023` position 2

`docs/shim/gaps.md` lists position 2 of `SteamUser020`, `021`, `022` and
`023` as candidate `GetSteamID`; 13 recorded games call it on `023`
alone. The candidate list from the public page
(<https://partner.steamgames.com/doc/api/ISteamUser>, re-read on
2026-12-01) is in `docs/shim/meanings.md` ("`SteamUser020` to `023`
position 2: candidate `GetSteamID`, no experiment"). The section ends:
the void functions on the page are ruled out only by the bytes the call
writes to the address in `rdx`, which would be the account's Steam ID,
and ADR 0043 and 0053 do not allow a read entry for that.
`docs/shim/digest.md` lists it under "Waiting for the maintainer".

**The recorded shape** (every `observe-*.log` in Reborn's data folder,
read with `tools/shim/observelog.py` on 2026-12-01; only shapes and
counts, no register value):

| What | Recorded |
| --- | --- |
| Logs with a call of position 2 | 140, of 22 games (all of `tools/shim/games.json`), on `SteamUser020`, `021`, `022` and `023` |
| Calls | 554 |
| Result | in **all 554** calls `rax` at the return equals `rdx` at the call |
| `rdx` | an address on the game's stack (as `meanings.md` describes it), different between call sites, 8-byte aligned in all 554 calls |
| `r8`, `r9` | not used by any candidate; values that vary between games |
| Text at `rdx` before the call | in 3 calls (Pixel Puzzles) the proxy's ASCII rule found a printable text there: leftover stack bytes that the call then overwrites |
| Hidden return pointer | the shape of one: the result is the caller's own stack address it passed in `rdx`. Microsoft's x64 calling convention describes returning a value through an address the caller passes, given back in `rax` (<https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention>, "Return values"). Which rule makes an 8-byte class go this way is **not** taken from a source; the hidden-pointer reading rests on the 554 recorded calls alone. A wrong reading gives a mismatch, never a false match |
| Timing | the first call 53 to 105 ms after the proxy loaded, right after the game got the `SteamUser` object (the call before it is `SteamClient0xx` position 5, 30 or 32); later calls in some games (Dark Deception at about 1.3 s and later, Fallout Shelter 15 calls, Cave Crawlers 6) |

The page has 32 functions. Only `GetSteamID` returns a class
(`CSteamID`, "the Steam ID of the account currently logged into the
Steam client") and so fits a hidden return pointer. The page does not
say how a `CSteamID` is laid out in memory.

### Callback 0x44d bytes 12..20

Experiment 21 confirmed 0x44d as `UserStatsReceived_t` (24 bytes: app ID
0..4, `EResult` 8..12, and in 12..20 the same 8 bytes in every game,
"read as the user's Steam ID"). Its review asked that, before the shim
writes this field, an experiment compare bytes 12..20 with the account's
own Steam ID, printing only match or mismatch; ADR 0055 stage 0 repeats
it. The stats shadow (experiment 30) deliberately does not read bytes
12..20. Bytes 4..8 (the rest of the 64-bit game ID) were never checked,
and bytes 20..24 are unexplained. ADR 0050 already logs the first 64
payload bytes of 0x44d **locally** (`PAYLOAD_LISTED`); in the 41 local
logs that have them (45 callbacks, 12 games), bytes 4..8 are zero every
time, and bytes 20..24 are zero in some runs and not in others, also
between runs of one game (counts only; no value is quoted).

## Problem

How can the proxy tell whether the 8 bytes at the address `SteamUser`
position 2 returns, and bytes 12..20 of 0x44d, are the account's own
Steam ID, without the ID, or anything from which it can be recovered,
ever reaching a log, a file in the repository, a prompt or any host
other than the recorder's computer?

## Alternatives considered

1. **A `READS` entry that logs the 8 bytes locally** (as ADR 0050 does
   for the 0x44d payload), and a script that compares them with
   `rebornd`'s Steam ID. Puts one more copy of the ID into every local
   log, and the script would need `rebornd`'s ID in a file or on its
   command line. Rejected.
2. **Compare inside the log only:** the 8 bytes at position 2 against
   0x44d bytes 12..20 or against the Steam ID argument of
   `STEAMUSERSTATS_INTERFACE_VERSION013` position 15 (`RequestUserStats`,
   which held the account's own ID). Needs the same local read as
   option 1, shows only that two official values agree, not that they
   are the account's ID from Reborn's own data (ADR 0046), and the games
   that deliver 0x44d on `…011` do not call `…013` 15. Rejected.
3. **The proxy sends a SHA-256 of the 8 bytes to `rebornd`, which
   compares it with the SHA-256 of its own Steam ID and answers only
   whether they are equal** (the persona-name pattern of ADR 0056). The
   proxy never learns `rebornd`'s ID; `rebornd` learns nothing it does
   not already have. Chosen.
4. **`rebornd` sends its digest to the proxy, which compares.** Moves a
   digest of the ID into the game's process, which the chosen option
   avoids. Rejected as the less conservative direction.
5. **Send the 8 bytes without hashing.** `rebornd` already knows the ID
   and the pipe is local, so the hash adds little secrecy (below). It
   keeps the message the same shape as the persona name and keeps the
   raw ID out of any trace of the line. Not chosen; the digest is
   treated as the ID itself.
6. **Answer `GetSteamID` in the shim without confirming it.** Against
   AGENTS.md section 4. Rejected.

## Decision

Decided by the agent under the maintainer's delegation of 2026-11-23
(ADR 0060), choosing the conservative option where account data is
involved.

### What the proxy may read

1. **`SteamUser020`, `021`, `022`, `023` position 2**, only for calls
   that are logged anyway (the first 50, then every 10 000th), only in
   a shadow session (`reborn-observe arm --app`):
   - right after the official client returns, on the game's thread,
     and **only if `rax` equals the `rdx` the call started with** (the
     recorded shape; otherwise the note says so and nothing is read);
   - the **8 bytes at that address**, only if `VirtualQuery` shows all 8
     readable in one region. Nothing beyond them is read, and no address
     found there is followed.
2. **Callback 0x44d** (as already recognised for the stats shadow,
   `stats_received_at`): payload bytes 12..20, when the payload size the
   header gives is at least 20 and the range is readable (ADR 0050's
   rules). The stats shadow's own comparison stays as it is.

The 8 bytes are hashed with SHA-256 at once; the copy is zeroed. Only the
digest leaves the game's thread, to the proxy's shadow worker, and from
there only over the read-only shadow session to `rebornd`
(`CompareSteamId`). It is never logged, never written to a file and never
sent anywhere else. The call line of position 2 shows only `rcx` and `rdx` (no
`r8`, `r9`, `xmm` registers and no register texts: a leftover value
could be the ID, and the leftover text at `rdx` before the call could be
anything); the return line shows `rax`, an address, and hides `xmm0`,
since the official function may copy the value through it (review of
PR #70).

The reads also happen when no app ID was given (`reborn-observe arm`
without `--app`); the worker then drops the digest with `shadow: no app
ID given` and sends nothing, as for the persona name (ADR 0056).

### What `rebornd` does

Only on a shadow session that still lasts: it takes the account's Steam
ID of the current Valve session (`reborn_cm::Session::steam_id`, set at
logon; no request is sent), hashes its 8 bytes in little-endian order
with SHA-256, and answers `SteamIdCompared { matches }`. Without a Valve
session it answers `NotSignedIn` or `Offline`; on any other connection
`NotAllowed`. It logs neither the ID, the digests nor the result.

**Little-endian is an assumption** of the comparison, not a source: the
page does not describe `CSteamID`'s memory layout. If it is laid out
differently, both comparisons give a mismatch, never a false match.

### What is logged

Per compared call, one shadow line: `shadow match`, `shadow mismatch`,
`shadow mismatch (<why>)` (the result is not the address `rdx` held, no 8
readable bytes, a payload shorter than 20 bytes), `shadow: no Reborn
answer (<why>)`, `shadow: skipped, <why>`, `shadow: no app ID given` or
`shadow: no worker thread`. A 0x44d that answers a request for
**another** user's stats (`RequestUserStats`) carries that user's ID and
gives `shadow mismatch`; such a mismatch says nothing about the meaning
of bytes 12..20 (the three games of experiment 38 ask only for their own
stats). Nothing else is added: bytes 4..8 and 20..24
of 0x44d are already in the local log (ADR 0050) and the experiment
script reads them there.

### Protocol

`reborn-shim-protocol` gets `Request::CompareSteamId { sha256 }` and
`Response::SteamIdCompared { matches }` in protocol 0.5 (0.4 is ADR
0062's schema positions), sent only to a daemon that says 0.5 or later
(an older one closes the connection on an unknown line). Messages are only added; nothing else
changes.

### What may go into `docs/shim/`, commits, pull requests and prompts

- **Yes:** the recorded shape (equal or not, aligned or not, counts,
  timing), the kind and count of each shadow note, and for 0x44d bytes
  4..8 and 20..24 only "zero" or "not zero" per callback and "equal" or
  "not equal" across the callbacks of one run.
- **No:** any Steam ID or account ID, any digest of one, any register
  value or byte that may be one (the address's content, bytes 12..20,
  the value of bytes 20..24), the leftover text at `rdx`, and the
  account's name. Raw logs and `rebornd`'s log stay on the recorder's
  computer, as before.

### What a digest reveals

A SHA-256 of a 64-bit Steam ID can be reversed by trying every
candidate: the account part is 32 bits, the rest a handful of known
values. So the digest is **treated as the ID itself**: `Debug` redacts
it, it exists only in memory, and only `rebornd` gets it. The hash is
not a protection; the protection is that only a yes or no ever comes
back and is logged.

### Not decided here

- Handing the account's Steam ID **to a shim** so that it can answer
  `GetSteamID`, or write 0x44d bytes 12..20. That needs the experiment
  of this ADR to match first, and then a protocol field (for example in
  `Session`), decided by an amendment of ADR 0055 with its own review.
- Answer mode for `GetSteamID` in the proxy: never (ADR 0046's limits
  are unchanged; a Steam ID is account data).

## Consequences

- Experiment 38 (`docs/shim/meanings.md`) can rule out the void
  functions of the page and confirm `GetSteamID` for the versions it
  runs (under its assumption A1), and can confirm 0x44d bytes 12..20 as
  the account's own Steam ID and bytes 4..8 as zero.
- No new request to Valve (red line 8): the ID is the one the Valve
  session already has.
- A small amount more read-only `unsafe` code in the proxy, under ADR
  0051's review rules for the shim tools.
- Raw logs gain nothing new; the account's ID was already in them
  (0x44d payloads, `RequestUserStats` arguments) and stays local.
