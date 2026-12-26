# The files of the banks

Each file is named after its bank and its month.

## Norbank

`norbank-2026-11.csv`, the main account: `Date;Libellé;Montant;Référence`. Dates like `05/11/2026`, amounts with a comma
and a space between the thousands. A payment is negative.

## Crelia

`crelia-2026-11.csv`, the two cards: `date,merchant,debit,credit,operation`. Dates like `2026-11-05`, amounts with a dot. A
refund is in the column `credit`.

## Postalis

`postalis-2026-11.csv`, the account of the shop: `Date;Libellé;Débit;Crédit`, after three lines about the account. The file
is in Windows-1252, and has no reference for a payment.

## Cash

`cash-2026-11.csv`, typed by Sophie: `date,category,label,amount`. The only file that already has the categories. Dates
like `2026-11-05`, amounts with a dot.
