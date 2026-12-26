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

`python3 check_rounding.py` compares the totals with exact ones. It prints a line for each of the
3,000 amounts that it tries, then the number of differences.

`python3 semicolons.py data/january.csv` writes `data/january-semicolons.csv`, the same file with
semicolons between the columns.
