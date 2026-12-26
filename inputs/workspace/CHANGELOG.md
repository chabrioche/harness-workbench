# Changelog

## Unreleased

- Added: The monthly budgets can be read from a file. No command uses them yet

## 2.3.0 — 2026-12-09

- Added: The files of Postalis can be read, in Windows-1252
- Added: `status` gives the last import

## 2.2.0 — 2026-11-20

- Added: The archive gives the VAT that the month includes
- Added: `search` shows the expenses whose label contains a text
- Added: `year` shows each category for each month
- Added: `rules` shows the labels that no rule knows
- Changed: The short form of an option, such as `--ou`, is refused

## 2.1.0 — 2026-10-26

- Added: `close` refuses any new expense in a month
- Added: `export archive` writes a closed month as a JSON file

## 1.3.2 — 2026-10-08

- Fixed: A refund of Crelia was counted as a payment

## 2.0.1 — 2026-10-07

- Fixed: A refund of Crelia was counted as a payment
- Fixed: Two equal payments on the same day counted once

## 2.0.0 — 2026-09-21

- Changed: The expenses are kept in a database: `import` adds the files, then `summary` and `export` take a month
- Changed: The settings are in `outlay.toml`
- Fixed: An amount of a thousand or more stopped the program
- Added: `status` shows what the database contains

## 1.3.1 — 2026-09-03

- Fixed: An amount of a thousand or more stopped the program

## 1.3.0 — 2026-07-21

- Added: The files of Crelia can be read

## 1.2.0 — 2026-06-16

- Added: `spreadsheet` writes a copy with semicolons and decimal commas

## 1.1.0 — 2026-05-22

- Added: The files of Norbank can be read, and `data/rules.csv` gives the category of a label

## 1.0.0 — 2026-05-04

- Added: `summary` gives the total of each category for the file of a month
