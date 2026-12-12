# Maths of sport: learning notes

User-led learning on the mathematics and statistics of sport, football first. These are working notes, not a book. Propose a book structure (under `books/maths-of-sport/`) only when the user asks.

## Notes

- `reference/`: one concept or fact cluster per file. Define every symbol, give discrete and continuous forms where both exist, then the plain-English meaning. Mark each number as measured (say how: code, data, version) or modelled.
- `sessions/<yyyy-mm-dd>.md`: what the user asked, what they can now explain, open questions.
- `README.md`: the index of `reference/` files and the open retrieval questions.
- Write a fact into `reference/` only after checking it numerically or against a primary source; until then keep it in the session file marked unverified.
- Show where a method carries over to other sports (paired comparisons, rankings, counts, margins) when it does.

## Sources

- `sources/football-manager/` is a gitignored clone of the private `leonpjvaughan/football-manager` repository. Refresh it with `git -C sources/football-manager pull --ff-only`. Its models live in `src/fmstats/models/`, its maths walkthroughs in `notebooks/maths/`.
- `~/Work/Obsidian.notes/maths/` documents each technique the football-manager repository uses (`index.md` first). Read it in place and never edit it.
- `~/Work/sports-stats/docs/proposal.md` sets out how football, American football, rugby and cycling reduce to the same estimation problems.

## Public-repository limits

This repository is public and the football-manager one is private.

- Never commit anything under `sources/`, and never add the clone as a submodule.
- Describe the mathematics in your own words. Do not paste the private code, its save-field layouts, or numbers derived from Football Manager saves. For worked numbers, use synthetic data or openly licensed real data, and cite it.
- Ask the user before publishing anything drawn from the private repository beyond the general method.
