# 0069: Output bytes read before and after a listed call

- **Status:** Accepted (decided by the agent under the maintainer's
  delegation of 2026-11-23, ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0043 (a third way to read output bytes), ADR 0053

## Context

ADR 0043 lets the observation proxy read, for calls on its `READS` list,
the first 16 bytes at the address one argument register held, after the
call returns. ADR 0053 lets the agent add entries itself; ADR 0058 added
two more kinds of read.

The bytes after the return do not show whether the call wrote them.
Experiment 47 (`docs/shim/meanings.md`, `STEAMINVENTORY_INTERFACE_V003`)
needs exactly that:

- Position 1 has the candidates `GetResultItems` and `SerializeResult`,
  which write a number at `r9`, and functions with the same recorded
  shape that write nothing there (`GetResultStatus`,
  `GetResultItemProperty`, whose `r9` would be an input text). A number
  seen at `r9` after the call could be the game's own variable.
- In Cave Crawlers a result callback (4700) carries a handle that no
  call the proxy reads wrote. Whether position 20 wrote it at `r8`
  cannot be told from the bytes after the call alone: `r8` there is the
  same heap address the game passed to position 6 before, and its bytes
  could have held a small number already.

## Decision

A new read kind, `Read::OutputBytesAround(register)`: the same 16 bytes
at the same address as `Read::OutputBytes`, with the same rules
(`VirtualQuery` first, all 16 bytes readable, nothing followed), read
twice: as the call starts, before the official client runs, and after it
returns. The log line is `after <register>->[…] before […]` (or `not
readable` for either).

Everything else in ADR 0043 and ADR 0053 stays: entries only with a
candidate and an experiment plan committed before the runs, never for a
call whose candidates could hand back a ticket, a token, a password or an
account identifier, only for logged calls, raw logs stay on the
recorder's computer, values that may be account data never go into
`docs/shim/`, and the review pass of ADR 0051 checks each new entry.

The bytes before the call are the game's own memory at an address the
game passed, as the bytes after are when a call writes nothing. Reading
them twice adds no new kind of data, so the rule for which calls may be
listed does not change.

First entries (experiment 47): `STEAMINVENTORY_INTERFACE_V003` positions
6 at `rdx` and 1 at `r9` (each replacing its `OutputBytes` entry of
experiment 14), 11 and 13 at `rdx`, 20 and 21 at `r8`. Position 6 is
read twice because experiment 47 builds its predictions on the handle 6
writes: a handle 0 or 1 seen after the call at a stack address the game
reuses could be left over from earlier.

## Consequences

- An experiment can tell "the call wrote this" from "this was there"
  for an output pointer, which several open rows need.
- One more read of 16 bytes per listed call, on the game's thread, with
  no new `unsafe` code (it uses the existing `VirtualQuery`-checked read).
- Scripts that look for `after <register>->[` keep working: the line
  starts the same way.
