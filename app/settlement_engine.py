from decimal import Decimal

from app.currency_utils import as_money


def _paise(amount):
    return int(Decimal(str(amount)) * 100)


def _split(total, count):
    """Split paise into whole rupees; leftover rupees go to the earliest names."""
    rupees, paise = divmod(total, 100)
    base, extra = divmod(rupees, count)
    shares = [(base + (1 if index < extra else 0)) * 100 for index in range(count)]
    # Paise cannot make a whole rupee, so the next name in order takes them.
    shares[extra] += paise
    return shares


def _paise_balances(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        total = _paise(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += total
        for person, share in zip(participants, _split(total, len(participants)), strict=True):
            balances[person] -= share
    return balances


def balances_for(expenses, members):
    return {name: paise / 100 for name, paise in _paise_balances(expenses, members).items()}


def settle(expenses, members):
    balances = _paise_balances(expenses, members)
    # Member order, so transfers come out in the order people are listed.
    debtors = [[-amount, name] for name, amount in balances.items() if amount < 0]
    creditors = [[amount, name] for name, amount in balances.items() if amount > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        paid = min(debtors[i][0], creditors[j][0])
        rendered = as_money(f"{paid // 100}.{paid % 100:02d}")
        transfers.append({"from": debtors[i][1], "to": creditors[j][1], "amount": rendered})
        debtors[i][0] -= paid
        creditors[j][0] -= paid
        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1
    return transfers
