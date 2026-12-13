"""Post each expense into a journal and net the balances."""

from decimal import Decimal


def _paise(amount):
    return int(Decimal(str(amount)) * 100)


def _shares(leftovers, total, participants):
    """Split paise into whole rupees, rotating the leftover rupees."""
    rupees, paise = divmod(total, 100)
    base, extra = divmod(rupees, len(participants))
    shares = [base * 100 for _ in participants]
    # sorted() is stable, so ties go to the earlier name on this expense.
    order = sorted(range(len(participants)), key=lambda i: leftovers.get(participants[i], 0))
    for index in order[:extra]:
        shares[index] += 100
        leftovers[participants[index]] = leftovers.get(participants[index], 0) + 1
    # Paise are not a leftover rupee: the earliest name takes them, uncounted.
    shares[0] += paise
    return shares


def net_balances(expenses: list[dict]) -> dict[str, int]:
    """Return non-zero balances in paise, replaying expenses in recorded order."""
    leftovers = {}
    totals = {}
    for expense in expenses:
        participants = expense["participants"]
        total = _paise(expense["amount"])
        totals[expense["payer"]] = totals.get(expense["payer"], 0) + total
        shares = _shares(leftovers, total, participants)
        for person, share in zip(participants, shares, strict=True):
            totals[person] = totals.get(person, 0) - share
    return {name: paise for name, paise in totals.items() if paise}
