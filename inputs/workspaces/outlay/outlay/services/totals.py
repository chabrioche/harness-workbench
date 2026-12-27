from collections import defaultdict

from ..dates import month_of


def by_category(expenses):
    """The total of each category, in cents."""
    totals = defaultdict(int)
    for expense in expenses:
        totals[expense.category] += expense.cents
    return dict(totals)


def by_category_and_month(expenses):
    """The total of each category for each month: {category: {month: cents}}."""
    totals = defaultdict(lambda: defaultdict(int))
    for expense in expenses:
        totals[expense.category][month_of(expense.day)] += expense.cents
    return {category: dict(months) for category, months in totals.items()}
