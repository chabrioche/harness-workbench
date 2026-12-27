# Architecture

```text
outlay/
  cli.py        reads the command line and shows the errors
  commands/     one module per command: reads the options, calls the rest, prints
  banks/        one module per bank: turns a file into expenses
  services/     the rules of the workshop: import, categories, totals, VAT
  storage/      the SQLite database, and its migrations
  reports/      turns totals into text
  exports/      writes files for other programs
```

A command may call everything. `reports/` and `services/totals.py` only take values and return values.

## Adding a bank

Write a module in `outlay/banks/` with `NAME`, `matches(first_line)` and `read(text, source)`, and add it to `BANKS`. An
expense is positive, a refund negative, whatever the bank does.

## Changing the database

Add a script at the end of `MIGRATIONS`. The databases in use are brought up to date when they are opened, so a script
that was released is never edited.
