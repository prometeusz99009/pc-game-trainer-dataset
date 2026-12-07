# PC Game Trainer Dataset

**399 PC game trainers, 10,259 documented cheat options, one CSV row each.**

Every row was read from a published trainer page and describes what that page actually
documents: the game, how many cheat options the trainer exposes, the game build it was
tested against, the date it was last verified, and the named cheats themselves.

This exists because every other trainer site publishes hotkeys inside prose. If you want
to answer "how many options does the median trainer have" or "how stale are these files",
you have to scrape HTML first. This is that scrape, already done.

## Files

| File | What it is |
|---|---|
| `trainers.csv` | The dataset — 399 rows, 10 columns |
| `STATS.md` | The summary numbers, regenerated with the data |
| `build_dataset.py` | The script that produced the CSV from the source pages |

## Columns

| Column | Type | Example |
|---|---|---|
| `game` | string | `Icarus` |
| `options` | int | `27` |
| `game_version` | string | `v1.1.0-v3.0.15+` |
| `last_verified` | date `YYYY.MM.DD` | `2026.06.17` |
| `archive` | string, may be empty | `Icarus.v3.0-v3.0.15.Plus.27.Trainer.zip` |
| `size` | string, may be empty | `898 KB` |
| `option_list` | `;`-separated strings | `Infinite Health; Infinite Oxygen; ...` |
| `url` | URL | source page |
| `post_id` | int | WordPress post id |
| `published` | date `YYYY-MM-DD` | `2026-11-11` |
| `steam_appid` | Steam app id, resolved by exact name match (empty when unmatched) |
| `last_announcement` | Date of that app's most recent Steam announcement (ISO) |
| `announcement_title` | Title of that announcement, so the date is checkable |

Rows are sorted by game title. Missing values are empty, never `NULL` or `-1`.

## Quick start

```python
import csv

rows = list(csv.DictReader(open('trainers.csv')))

# trainers verified this year
fresh = [r for r in rows if r['last_verified'].startswith('2026')]

# biggest trainers
big = sorted(rows, key=lambda r: int(r['options'] or 0), reverse=True)[:10]

# does any trainer expose "One Hit Kill"?
ohk = [r['game'] for r in rows if 'one hit kill' in r['option_list'].lower()]
```

```bash
# from the shell, no dependencies
mlr --icsv --opprint sort -nr options trainers.csv | head -20
```

## Accuracy

- `options` and `game_version` are parsed from the summary bar each page renders, so they
  match what a reader sees. Every row with a parseable option count carries both.
- `last_verified` is the date the build was confirmed working, **not** the publish date.
  Those differ by years on old entries, which is the point of the column.
- `archive` is only populated where the page states a filename. It is deliberately empty
  elsewhere rather than guessed.
- `option_list` covers all 399 rows. It is truncated at 600 characters where a trainer
  documents a very long hotkey table.

Nothing here is estimated, inferred or scraped from a third party. If a value is missing,
the source page did not state it.

## Attribution

Data collected from the trainer pages at `gamecheats.alwaysdata.net`. If you use this,
please link to the page it came from:

```
PC Game Trainer Dataset — https://gamecheats.alwaysdata.net/trainer/pc-game-trainer-dataset/
```

MIT licence for the CSV itself. The underlying game titles and cheat names belong to
their respective publishers and trainer authors.

## Regenerating

```bash
python3 build_dataset.py     # rewrites trainers.csv from the live pages
```

The script pulls every post through the WordPress REST API, parses the two page shapes the
templates use, and writes the CSV sorted by title. It has no dependencies outside the
Python standard library.

## Where this data comes from

Three sites, all public:

| Site | What is there |
|---|---|
| [gamecheats.alwaysdata.net](https://gamecheats.alwaysdata.net/) | 410 single-player PC game trainers, with option counts |
| [pcgamevault.alwaysdata.net](https://pcgamevault.alwaysdata.net/) | 100% save-games, FPS boost configs, PC mods |
| [craftvault.alwaysdata.net](https://craftvault.alwaysdata.net/) | Minecraft mods, modpacks, shaders, texture packs |

This CSV is a snapshot of the trainer pages on gamecheats. It is regenerated from
the live site, not hand-written.
