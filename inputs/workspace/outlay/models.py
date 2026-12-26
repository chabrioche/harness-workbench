from dataclasses import dataclass


@dataclass(frozen=True)
class Expense:
    """A payment. A refund is a negative one."""

    day: str
    label: str
    cents: int
    bank: str
    reference: str = ""  # given by the bank, empty when it gives none
    category: str = ""


@dataclass(frozen=True)
class Rule:
    """Each label that contains this text gets this category."""

    text: str
    category: str
