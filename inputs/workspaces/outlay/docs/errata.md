# Errata

The known defects of the released versions. One that is open has a way around it.

## E-01: An amount of a thousand or more stops the program

- Versions: 1.1.0 to 1.3.0
- State: Fixed in 1.3.1 and 2.0.0

Norbank writes `1 284,50`, with a space that the program did not accept. Found on the file of August.

## E-02: A refund of Crelia is counted as a payment

- Versions: 1.3.0, 1.3.1, 2.0.0
- State: Fixed in 1.3.2 and 2.0.1

The column `credit` was read like the column `debit`. The summaries of June, August and September were too high, and were
written again.

## E-03: Two equal payments on the same day count once

- Versions: 2.0.0
- State: Fixed in 2.0.1

Without a reference, the second one looked like the same payment imported twice.

## E-04: Postalis changes a label, and the payment is added twice

- Versions: 2.3.0
- State: Open
- Way around: Import the file of Postalis once the month is over.

Postalis gives no reference, so a payment is recognised by its day, its label and its amount. The bank sometimes
completes a label a few days later.

## E-05: A file in Windows-1252 stops the program with a traceback

- Versions: 1.0.0 to 2.2.0
- State: Fixed in 2.3.0, will not be fixed in 1.3
- Way around: Save the file as UTF-8 first.

The program only read UTF-8. The shop in Annecy receives no other file.

## E-06: `search` does not find an accented capital

- Versions: 2.2.0 and later
- State: Open
- Way around: Search for a part of the label without the accented letter, such as `milie`.

SQLite only knows the capitals of ASCII: `search émilie` does not find `Fleurs d'Émilie`.

## E-07: `rules.csv` saved by a spreadsheet stops the import with `KeyError: 'text'`

- Versions: 1.1.0 and later
- State: Open
- Way around: Save it as CSV UTF-8 without a mark, with commas.

The spreadsheet of Sophie adds a mark at the start of the file, or puts semicolons between the columns.
