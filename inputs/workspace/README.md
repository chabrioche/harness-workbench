# outlay

Keeps the expenses of Atelier Brume: it reads the files of the banks, gives each payment a category, and
writes the summary of the month.

It needs Python 3.11 or later, and nothing else. The computer of the shop in Annecy still runs version 1.3, on the
branch `1.x`.

```sh
python3 -m outlay import data/*-2026-11.csv
python3 -m outlay summary 2026-11
python3 -m outlay summary 2026-11 --out november.txt
```

The database, `outlay.db`, is not in the repository: import the files of `data/` to build it. The same file can be
imported twice, only what is new is added.

## Commands

| Command | What it does |
| --- | --- |
| `import FILE...` | Adds the expenses of bank files |
| `summary MONTH` | Writes the total of each category for a month |
| `year YEAR` | Shows the total of each category for each month |
| `search TEXT` | Shows the expenses whose label contains a text |
| `rules` | Shows the labels that no rule of `data/rules.csv` knows |
| `export spreadsheet MONTH` | Writes `data/2026-11-spreadsheet.csv`, with semicolons and decimal commas |
| `export archive MONTH` | Writes `data/2026-11-archive.json`, for a closed month only |
| `close MONTH` | Refuses any new expense in a month |
| `status` | Shows what the database contains |

| Option | Command | Effect | Default |
| --- | --- | --- | --- |
| `--out FILE` | `summary` | File in which the summary is written | `reports/2026-11-summary.txt` |
| `--db FILE` | all, before the command | Database to use | the one of `outlay.toml` |
| `--config FILE` | all, before the command | File of the settings | `outlay.toml` |

## Files

- `outlay.toml` holds the settings. Its paths start from its own folder.
- `data/` holds the files of the banks, one per month, and `rules.csv`, which gives the category of a label.
- [docs/banks.md](docs/banks.md) describes the file of each bank.
- [docs/architecture.md](docs/architecture.md) says where each thing is.
- [docs/errata.md](docs/errata.md) lists the known defects of each version.

## Tests

```sh
python3 -m unittest
```

`python3 tools/check_vat.py` compares the VAT with the exact one. It prints a line for each of the 3,000 amounts
that it tries, then the number of differences.
