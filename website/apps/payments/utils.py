from decimal import Decimal


def cents_to_display(unit_amount: int) -> str:
    """
    Convert a Stripe unit amount (smallest currency unit) to a display string.
    Whole amounts omit decimals: 900 → "9", 1200 → "12".
    Fractional amounts keep 2 decimal places: 999 → "9.99".
    """
    amount = Decimal(unit_amount) / 100
    return str(int(amount)) if amount % 1 == 0 else f"{amount:.2f}"
