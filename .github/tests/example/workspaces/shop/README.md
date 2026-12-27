# expenses

Adds up the expenses of a CSV file by category.

```sh
python3 expenses.py data/january.csv
python3 expenses.py data/january.csv --out january.txt
```

| Option | Effect | Default |
| --- | --- | --- |
| `--out` | File in which the summary is written | `summary.txt` |

Run the tests with `python3 -m unittest`.
