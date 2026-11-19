import math
from datetime import datetime

def safe_float(value: str | float | None) -> float | None:
    """Convert a money/measure string to float, or None if it cannot be trusted.

    US format only: "$1,234.50" -> 1234.5.
    Rejected (-> None): None, blanks, non-numeric text, European "1.234,5",
    ambiguous decimals "5,20", and non-finite values (nan, inf).
    """
    if value is None:
        return None

    s = str(value).replace("$", "").strip()
    if s == "":
        return None

    if "," in s and "." in s:                        # both separators present
        if s.rfind(",") > s.rfind("."):              # comma last -> "1.234,5" EU
            return None
        s = s.replace(",", "")                       # "1,234.50" -> US thousands

    elif "," in s:                                   # only a comma
        tail = s.rsplit(",", 1)[1]
        if len(tail) != 3 or not tail.isdigit():     # "5,20" -> ambiguous
            return None
        s = s.replace(",", "")

    try:
        result = float(s)
    except ValueError:
        return None
    return result if math.isfinite(result) else None  # nan/inf poison every SUM


_PAYMENT_METHODS = {
    1: "credit_card",
    2: "cash",
    3: "no_charge",
    4: "dispute",
    5: "unknown",
    6: "voided",
}

def classify_payment(value: str | int | float | None) -> str:
    number = safe_float(value)
    if number is None or not number.is_integer():
        return "other"
    return _PAYMENT_METHODS.get(int(number), "other")

def is_valid_trip(
    pickup: str | None,
    dropoff: str | None,
    trip_distance: str | float | None,
    total_amount: str | float | None,
) -> bool:
    distance = safe_float(trip_distance)
    if distance is None or distance <= 0:
        return False

    if safe_float(total_amount) is None:
        return False
    
    try:
        pickup_dt = datetime.fromisoformat(pickup)
        dropoff_dt = datetime.fromisoformat(dropoff)
    except (TypeError, ValueError):
        return False

    return dropoff_dt > pickup_dt


def revenue_bucket(amount: float | None) -> str:
    amount = safe_float(amount)
    if amount is None:
        return "unknown"
    if amount < 0:
        return "refund"
    if amount < 10:
        return "<10"
    elif amount < 50:
        return "10-50"
    elif amount < 100:
        return "50-100"
    else:
        return ">=100"