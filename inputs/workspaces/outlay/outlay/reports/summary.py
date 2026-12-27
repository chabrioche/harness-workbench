from .. import money


def format_summary(totals):
    """One line per category, in alphabetical order, then the total."""
    lines = [f"{category}: {money.show(cents)}" for category, cents in sorted(totals.items())]
    lines.append(f"total: {money.show(sum(totals.values()))}")
    return "\n".join(lines) + "\n"
