# 0070: Closing harmless dialogs of the official client

- **Status:** Accepted (decided by the maintainer, 2026-12-01)
- **Date:** 2026-12-01
- **Amends:** ADR 0044

## Context

ADR 0044 limits the agent's clicks in the official client to adding free
games and the install dialog, and says that any dialog of the official
client stops the run and "is left for the maintainer". ADR 0049 added the
Play button of an owned game; ADR 0060 handed the maintainer's decisions
to the agent, but kept agreements, purchases, sign-ins and the account
with the maintainer.

During experiment 56 (`docs/shim/meanings.md`) the official client showed
a dialog "Grab your controller!" when Aperture Desk Job was started (the
game needs a controller; the dialog had only Cancel and OK). The agent
stopped as ADR 0044 requires and left the dialog open. The maintainer
closed it on 2026-12-01 and said that the agent may close such dialogs
itself in future.

## Problem

Which dialogs of the official client may the agent close itself, and what
does closing one mean for the run it happened in?

## Alternatives considered

1. **Leave every dialog to the maintainer (ADR 0044 as it is).** Safe,
   but an informational dialog stays open on the maintainer's screen until
   they come back, and later runs cannot start cleanly.
2. **Close informational dialogs, keep every decision with the
   maintainer.** The agent closes a dialog that only informs; anything
   that asks for a decision about agreements, money, the account or
   settings stays a stop.
3. **Let the agent answer any dialog under ADR 0060.** Rejected: ADR 0060
   itself keeps agreements, purchases and sign-ins with the maintainer,
   and a dialog that changes settings or the account acts on the
   account (red lines 3 and 4 are close).

## Decision

Option 2, decided by the maintainer on 2026-12-01.

**Allowed:** during a run under ADR 0044, the agent may close or cancel
an informational dialog of the official client: a controller hint (such
as "Grab your controller!"), or an information or error notice that
offers only OK, Cancel or a close button. It uses the dialog's Cancel or
close button where there is one, otherwise OK. The dialog qualifies only
if none of its buttons changes a setting, the account, an agreement or a
payment; when the agent cannot tell, the dialog is not closed.

**Not allowed (unchanged stops):** agreements and EULAs, payments and
purchases, account and sign-in dialogs (including Steam Guard and
linking), Windows administrator prompts, and anything that changes a
setting of the official client, the game or the account (for example a
dialog offering to turn Steam Input on for a controller type, or a cloud
conflict that asks which files to keep). These are left open; the agent
stops as ADR 0044 says and writes the question into `digest.md`.

**Recording and counting:** every closed dialog is recorded in the run's
result in `docs/shim/meanings.md` (its title or a short description, the
button used, and when it appeared), never with account data. Closing a
dialog does not make a run count: the run still follows its plan's
counting and stop rules. A plan may say in advance what a closed dialog
means for its runs (for example: the run does not count, the game is not
started again this round); where it says nothing, a dialog at a game's
launch still stops that game and a dialog of the official client still
stops the experiment, now with the dialog closed instead of left open.

Everything else in ADR 0044, 0049 and 0060 stays as it is. Screenshots
taken to find and judge a dialog follow ADR 0044 (looked at, deleted,
never committed).

## Consequences

- An informational dialog no longer waits on the maintainer's screen;
  the next run can start on a clean screen.
- Decisions about agreements, money, the account and settings stay with
  the maintainer exactly as before.
- A run with a closed dialog is still judged by its plan, so closing a
  dialog never turns a stopped run into evidence.
