# Write the card

1. `inputs/card.toml` holds what only the author knows, and comes filled in for the example. When the
   harness is another one, replace all of it. Ask the user for the owner and the license: never
   guess them.
2. If a finished and graded campaign already tested this version of the harness, use `./hwb card`, which is
   free. Otherwise, first use `./hwb run`, then `./hwb judge`: agree on the cost of each one.
3. The card has a column "Without harness" when a baseline matches. It is optional: propose it with its
   cost, then use `./hwb card` again.
