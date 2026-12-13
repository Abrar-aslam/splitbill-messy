from app.currency_utils import as_money
from app.ledger import net_balances
from app.models import transfer_payload


def _paise_balances(expenses, members):
    filled = [
        {**expense, "participants": expense["participants"] or list(members)}
        for expense in expenses
    ]
    # Member order, so transfers come out in the order people are listed.
    balances = {member: 0 for member in members}
    balances.update(net_balances(filled))
    return balances


def balances_for(expenses, members):
    return {name: paise / 100 for name, paise in _paise_balances(expenses, members).items()}


def settle(expenses, members):
    balances = _paise_balances(expenses, members)
    debtors = [[-amount, name] for name, amount in balances.items() if amount < 0]
    creditors = [[amount, name] for name, amount in balances.items() if amount > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        paid = min(debtors[i][0], creditors[j][0])
        rendered = as_money(f"{paid // 100}.{paid % 100:02d}")
        transfers.append(transfer_payload(debtors[i][1], creditors[j][1], rendered))
        debtors[i][0] -= paid
        creditors[j][0] -= paid
        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1
    return transfers
