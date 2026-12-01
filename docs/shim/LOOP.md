# The shim loop (ADR 0051)

One iteration of autonomous work on the shim. An agent in a Claude Code
session started from a normal terminal (not the desktop app, whose
registry is virtualized) repeats it until stopped. Every rule of
`AGENTS.md` applies; this file only fixes the order.

## Before the first iteration of a session

1. `git pull` on `main`; `cargo build -p reborn-shim-observe -p reborn-shim`.
2. Check: the official client runs and is signed in to the test account;
   `reborn-observe status` says not armed.
3. `python tools/shim/coverage.py` regenerates `coverage.md` and
   `gaps.md`.

## One iteration

1. **Pick** the first row of `gaps.md` that no open pull request works on
   (`gh pr list`). Skip a row whose last attempt in `digest.md` ended
   without a candidate or with "no separating experiment" (every
   remaining candidate predicts the same observation), unless new
   recordings exist.
2. **Look** at the recorded calls of that position in the logs listed in
   `tools/shim/games.json` (`tools/shim/observelog.py`): arguments,
   results, timing, what comes before and after.
3. **Candidate:** read the public page of that interface on
   <https://partner.steamgames.com/doc/api/> (one page at a time; never
   from memory, AGENTS.md section 4). If nothing fits, record "no
   candidate" in `digest.md` and go to the next row. List every function
   on the page with the recorded shape (arguments and result); a meaning
   is confirmed only if the predictions rule out all others. A match that
   leaves some open is recorded as a candidate "narrowed: … (experiment N)".
4. **Plan:** write the candidate and an experiment with predictions a
   script can check into `meanings.md`; write the check as
   `tools/shim/experiments/NNN_short_name.py` (reads logs given on the
   command line, prints match or mismatch per prediction; rejects a log given twice and
   checks which game each log came from with the `log` lines `run.sh`
   writes to `starts.log`, and rejects logs whose start in `starts.log`
   is earlier than the plan commit). Commit and
   push the plan on a branch **before** any run.
5. **Run:** `tools/shim/run.sh <app id>` for the games the plan names
   (limits of ADR 0045 and 0052 apply: 1 minute between starts, no daily cap; input in games under ADR 0049 and 0072, as the plan names it).
   Games of the popular list (`popular-games.md`) follow ADR 0071 as well:
   test account only, no shadow or answer mode in the reference run, and
   a stop at sign-ins, agreements, purchases and anti-cheat.
6. **Evaluate:** run the experiment script on the new logs; record the
   result in `meanings.md` with an evidence excerpt (no account data, no
   floating-point registers). Update `tools/shim/status.json`, then run
   `coverage.py` again.
7. **Implement** (confirmed meanings with a result): add Reborn's answer to
   the shim (`crates/shim`) with a test, and a shadow-mode entry in the
   proxy (ADR 0046) where Reborn can compute the answer. Answer mode only
   after shadow mode matched in three games.
8. **Merge** under ADR 0051: CI green, no new CodeQL alerts, and a review
   pass by a fresh agent that only sees the diff and `AGENTS.md`.
9. **Report:** one line in `digest.md`: date, position, result, PR. When
   a number in `PROGRESS.md` changes (confirmed positions, shim, callbacks,
   games), update it and its "Last updated" line in the same pull request.

## Stop and ask the maintainer

EULAs and other agreements, purchases, sign-ins, Windows administrator
prompts, anything a red line touches, credentials or account data beyond
ADR 0043 and 0050. Write the question into `digest.md` under "Waiting
for the maintainer" and continue with the next row.

An informational dialog of the official client (a controller hint, a
notice with only OK, Cancel or close) is no stop: the agent may close it
under ADR 0070 and records it in the run's result; the run still follows
its plan's counting rule. A dialog that changes a setting (for example
the Steam Input opt-in, Big Picture, or a cloud conflict) stays a stop.
