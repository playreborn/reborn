# 0072: Any in-game input that serves the shim

- **Status:** Accepted (decided by the maintainer, 2026-12-01; details
  marked below decided by the agent under ADR 0060)
- **Date:** 2026-12-01
- **Amends:** ADR 0071 ("Input"), and the input limits of ADR 0044,
  ADR 0049 and ADR 0060 (decision 3) as they apply to game runs

## Context

ADR 0044 forbade any keyboard, mouse or controller input to a game.
ADR 0049 allowed input "only to reach the screen a run needs", or to
carry out a planned experiment. ADR 0060 used it "to get past launchers,
title screens and dialogs". ADR 0071 ("Input") then limited the popular
games to input on the way to the main menu: "no new game, no loading a
save, no settings changes in the game".

In experiment 58 (`docs/shim/meanings.md`) Forza Horizon 5 stayed at its
title screen. By the agent's prior knowledge (not seen in that run), its
Start continues into the open world with the save, so the agent did not
press it, and the game was recorded as "menu not reached". Calls a game
makes only after its title screen, in a save or in play, cannot be
observed this way, and the shim needs them.

On 2026-12-01 the maintainer said:

> "Du darfst in forza auch auf spielen klicken. Bzw du darfst alles
> machen was den shim weiter bringt, obs spielen, klicken in game ist
> oder sonst was, egal in welchem spiel."

(In English: "You may also click Play in Forza. Or rather, you may do
anything that moves the shim forward, whether that is playing, clicking
in the game or anything else, no matter in which game.")

## Problem

Which in-game input may the agent give during a game run from now on,
and what stays forbidden whatever the maintainer's words could be read
to cover?

## Alternatives considered

1. **Allow only the Start or Play press in Forza Horizon 5.** The
   narrowest reading of the first sentence; it ignores the second
   sentence, which names every game and every kind of input.
2. **Allow any in-game input in any game run that serves the shim,
   stated in the plan, and keep every rule that protects the account,
   other people and the red lines.** Chosen.
3. **Read "alles" as lifting every rule of a run** (agreements,
   sign-ins, purchases, anti-cheat, online play). Rejected: the
   maintainer spoke about input in games ("spielen, klicken in game");
   the red lines of `AGENTS.md` cannot be lifted by anyone (ADR 0060
   decision 2), and agreements, money and accounts were never part of
   input. *(agent)*

## Decision

Option 2, decided by the maintainer on 2026-12-01. Points marked
*(agent)* were decided by the agent under the maintainer's delegation of
2026-11-23 (ADR 0060); the maintainer can reverse them.

### 1. What is allowed

From now on a plan in `docs/shim/meanings.md` may let the agent give any
in-game input in any game run (keyboard, mouse or controller, sent the
ordinary way as ADR 0049 says), including:

- pressing Start, Play, Continue or "press any key" on a title screen or
  in a game's own launcher;
- loading or continuing a save, or starting a new game;
- playing: moving, driving, using menus inside the game, for as long as
  the run's time limit allows;

when it serves the shim, that is, when it is meant to reach call sites
(positions, callbacks or interfaces a game calls only after its title
screen, in a save or in play) or to carry out a planned experiment.

This replaces, for game runs, ADR 0044's "never sends keyboard, mouse
or controller input to a game", ADR 0071's "Input" section ("none,
except … on the way to the main menu … no new game, no loading a
save"), the purpose limit of ADR 0049 ("only to reach the screen a run
needs") and ADR 0060 decision 3's "never to play in a way that unlocks
achievements or changes stats", which now reads as section 3 below
says: the agent never aims at an achievement or stat unless a plan
names it (ADR 0049), never forces one, and what the game itself writes during normal play is the game's
own write (red line 4, as ADR 0049 already says). *(agent: ADR 0060
decision 3 is named because playing at all can unlock an achievement;
the maintainer's words cover playing.)* It covers games of every list:
M4, popular and `extra`. Clicks in the official client stay as ADR
0044, 0049 and 0070 say; ADR 0072 is about input in games.

### 2. The plan states the input *(agent)*

Each plan names, per game, which input it uses (for example "Enter once
at the title screen, then Enter on a notice with a single continue
button, nothing else"), when, and what the agent does if the game shows
something the plan did not expect. Input a plan does not name is not
given. A run's result records the input that was given. The reason: a
plan written before the run keeps the run reviewable and repeatable
(ADR 0042, `LOOP.md` step 4), and "everything that serves the shim" is
too wide to judge during a run.

### 3. What stays unchanged

ADR 0072 lifts input limits only. Unchanged, for every game and every
run:

- the red lines of `AGENTS.md` section 2;
- the agent never accepts an EULA, an agreement, a privacy notice or a
  data-collection consent, of the game, its launcher or the official
  client;
- it never buys anything or pays, and never opens a store or payment
  screen to do so;
- it never signs in, creates an account, or links an account, of Steam
  or any other service;
- it never confirms a Windows administrator (UAC) prompt;
- it never runs a game with an anti-cheat (ADR 0049, ADR 0071);
- it never joins an online session, a server or a lobby with other
  players, and sends no messages to people (chat, invitations, friend
  requests, emotes aimed at a player). *(agent: a limit the agent keeps
  from ADR 0049 ("no multiplayer or online play") and ADR 0071, not one
  the maintainer set as a standing limit; the maintainer can lift it.)*
- it never changes game or client settings, except what a plan names,
  and only for that run (the plan says how the setting is put back).
  *(agent: a limit the agent keeps from ADR 0071 ("no settings changes
  in the game") and ADR 0070, not one the maintainer set as a standing
  limit; the maintainer can lift it.)*
- it never forces achievements or stats: no cheats, console commands,
  memory edits or anything other than normal play (ADR 0049). What the
  game itself writes during normal play (an achievement, a stat, a
  save) is the game's own write (red line 4);
- screenshots are looked at and then deleted, and nothing personal goes
  into the repository (ADR 0044).

A screen that asks for one of these (an agreement, a consent, a payment,
a sign-in, a link, an administrator prompt, an online session) stays a
stop exactly as ADR 0071 section 4 and ADR 0070 say: nothing is entered
or clicked in it.

### 4. Links that are not clicked *(agent)*

A sign-in or account link or button that a game or launcher shows on a
screen (for example "sign in" beside a Play button) is not a stop while
the agent does not click it and no prompt is shown: it is neither a
prompt nor a signed-in state, which are the stops of ADR 0071 section 4
("Sign-in states during a run"). The agent never clicks it. A window,
dialog or overlay that asks to sign in, create or link an account (even
one with a "skip" or "later" button) stays a stop, and so does an
indicator that a third-party account is signed in or connected when the
game's entry in `popular-games.md` does not allow it. This settles the
question experiment 58's review left open (Cyberpunk 2077's launcher).

### 5. Online games *(agent)*

Some games connect to their online services on their own after their
title screen. Where the maintainer allowed a game's online sign-in (for
now only Forza Horizon 5, `popular-games.md`), the game going online by
itself is the game's own doing, as ADR 0071 already says ("may go
online with the maintainer's Xbox account"). The agent still never picks
an online, multiplayer, co-op, convoy, session, lobby or server option,
never answers an invitation, and never interacts with another player.
A plan for such a game says what it does if the game asks the agent to
choose (for example: it chooses nothing, and the game is a stop).

### 6. Limits

ADR 0044's 10 minutes per run and ADR 0049's at most 30 minutes for a
planned experiment that names a longer run apply; ADR 0052's gap of 1
minute between starts and ADR 0060's forced kill of a game that does not
close apply as well. Runs are never made for play time, trading cards,
drops or anything of value (red line 5).

## Consequences

- Calls that games make only after their title screen, in a save or in
  play become observable without the maintainer, in every game.
- A popular game counts as recorded only by its plan's counting rule;
  a plan may now define "past the title screen" instead of "the main
  menu" for a game whose title screen leads straight into a save.
- Playing may write to the test account's saves, achievements and
  stats, and for Forza Horizon 5 possibly to data the game keeps with
  the Xbox account the maintainer signed in with (which account a save
  belongs to there is not known). These are the game's own writes; the
  agent never aims at them except where a plan names it.
- Everything that needs consent, money, an account or other people
  stays with the maintainer, exactly as before.
