# 0062: Schema stat ID and bit in the achievement survey

- **Status:** Accepted (decided by the agent under the maintainer's
  delegation of 2026-11-23, ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0061 ("Where each part may go") with two more survey
  lines; changes the public API of `reborn-cm` (`Achievement`) and the
  shim protocol (0.4).
- **Touches:** red line 3 only in that the schema comes from the real
  account's session; nothing new is read from or written to the account,
  and no new request goes to Valve.

## Context

Experiment 36 (`docs/shim/meanings.md`) found that the official
`GetAchievementName(i)` returns the same names as Reborn's list, in
another order, in Outcore (3 fixed points of 29) and One's Own Exile (1
fixed point of 16). No allowed source documents the official order
(`docs/shim/meanings.md`, "Is the official order documented?", PR #60).

ADR 0061 allows a candidate order rule to be tested in a planned
experiment. Rules that come from the schema (sort by stat ID, by bit,
and so on) can only be tested if the survey also says where each of
Reborn's entries sits in the schema. Reborn's list is "every `bits`
entry of every stat, in schema document order" (`reborn_cm`,
`UserStats::achievements`), and today it keeps neither the stat ID nor
the bit.

## Decision

Decided by the agent under the maintainer's delegation of 2026-11-23
(ADR 0060).

1. **`reborn-cm`:** `Achievement` gains `stat_id: u32` and `bit: u32`,
   the stat key in the schema's `stats` object and the key in its `bits`
   object. Both are parsed as decimal numbers; a key that is not one is
   an error (`Error::StatsSchema`), as before for the stat key. Source:
   the schema layout in `docs/protocol/achievements.md` and the recorded
   fixture (`user_stats.bin`, all 28 entries in stat 2, bits 0 to 27).
2. **Shim protocol 0.4:** `AchievementName` gains
   `position: Option<SchemaPosition { stat_id, bit }>`, left out when
   `None`. A 0.3 peer ignores the field, and a 0.3 daemon's line reads as
   `None`. `Version::has_schema_positions()` gates it: the proxy drops
   positions from a daemon below 0.4, as it does for the persona name.
3. **Two survey lines,** written after the `shadow map:` line of ADR
   0061, with the same prefix, once per process:
   - (d) `shadow schema: 0:stat/bit 1:stat/bit …`, for each Reborn index
     *j* its stat ID and bit (at most 50 entries, the survey's limit);
   - (e) `shadow schema summary: stats K, ascending by stat then bit:
     yes|no`, the number of distinct stat IDs and whether Reborn's own
     order is strictly ascending by stat ID, then bit.

   Or one line `shadow schema: not logged, <why>`: no positions from
   `rebornd` (for example a daemon below 0.4), a list longer than 50, or,
   as a guard the code cannot reach today, positions that do not fit the
   list.

No name and no digest is logged, as in ADR 0061.

### Where each part may go

- **(e), the summary,** and the "not logged" reasons may go into
  `docs/shim/`, like the set counts.
- **(d), the `j:stat/bit` pairs,** stay in the local log next to the map,
  and in the experiment script's output on the recorder's computer
  (only with its `--local` flag). Together with the map they give the
  official order in schema terms, which is exactly what ADR 0061 keeps
  local while it might depend on the account.
- **Per-rule results** of an experiment (rule label, holds yes or no,
  how many indices differ) are counts and yes/no answers, and may go
  into `docs/shim/`.

## What the parts may reveal

- **Stat IDs and bits** describe the game's schema, not the account's
  progress: they come from the `schema` field of `ClientGetUserStats`,
  not from `achievement_blocks` or the stat values. This is the same
  assumption as ADR 0061 (no recording compares two accounts yet).
- **On their own,** the `j:stat/bit` pairs say how the schema document
  is laid out. Combined with the map, they say which schema entry the
  official client puts at index *i*. If the official order depended on
  the account (for example unlocked achievements first), that combination
  would encode the test account's unlock state. Hence (d) stays local.
- **The summary** says how many stats hold achievements and whether the
  schema document is sorted. Neither depends on the account.

## Rules for using the result

- As in ADR 0061: a rule that holds is a **candidate**, not an order
  Reborn adopts. A rule found in recorded games must then predict the
  official order for a game before that game is run, in its own planned
  experiment, before the shim or `rebornd` uses it.
- If one rule that uses the schema alone predicts the official order in
  every recorded game, that is the observation ADR 0061 asks for to show
  the order does not depend on the account. A later ADR may then let the
  pairs into `docs/shim/`. This ADR does not.
- Never unlock or change anything to see the order move (red line 4).

## Consequences

- `reborn-cm`'s public API changes (two public fields on `Achievement`).
  Every user in the workspace is updated in the same change.
- Protocol 0.4 stays compatible with 0.3 in both directions.
- Experiment 37 (`docs/shim/meanings.md`) can test candidate rules per
  game. The experiment 36 logs have no schema lines, so the rules can
  only be checked on new runs.
- No new message type and no new Valve request (red line 8): the
  positions travel in the `StatsReceived` event `rebornd` already sends.
