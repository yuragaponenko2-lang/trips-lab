import pytest

from trips_lab.transform import classify_payment, is_valid_trip, revenue_bucket, safe_float

"""Test safe_float function"""

@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # normal numbers, already numeric
        (12, 12.0),
        (0, 0.0),
        (12.5, 12.5),
        # normal numbers as strings
        ("12.5", 12.5),
        ("-0.1", -0.1),
        ("0", 0.0),
        # text with symbols / thousand separators / spaces
        ("$12.50", 12.5),
        ("1,234.5", 1234.5),
        ("$1,234.50", 1234.5),
        (" 18.40 ", 18.4),
        # garbage -> None (this is the real production part)
        (None, None),
        ("", None),
        ("   ", None),
        ("abc", None),
        ("N/A", None),
        ("1.234,5", None),  # european format: we do NOT support
        ("12,5", None),     # invalid format: we do NOT support
        ("1,234", 1234.0),   # thousands separator, no decimals
        ("5,20", None),      # ambiguous decimal -> rejected
        ("nan", None),       # would poison every SUM
        ("inf", None),
    ],
)

def test_safe_float(raw, expected):
    assert safe_float(raw) == expected

def test_safe_float__zero():
    assert safe_float("0") == 0.0
    assert safe_float("0") is not None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # real codes
        (1, "credit_card"),
        (2, "cash"),
        (3, "no_charge"),
        (4, "dispute"),
        (5, "unknown"),
        (6, "voided"),
        # same code, different types it may arrive as
        ("1", "credit_card"),      # str, raw CSV read
        (1.0, "credit_card"),      # float, promoted because of nulls
        ("1.0", "credit_card"),    # str that looks like a float
        # things that must NOT be guessed
        (0, "other"),              # Flex Fare - documented decision
        (1.9, "other"),            # broken code, not 1
        (99, "other"),
        (None, "other"),
        ("", "other"),
        ("cash", "other"),
    ],
)

def test_classify_payment(raw, expected):
    assert classify_payment(raw) == expected

@pytest.mark.parametrize(
    ("pickup", "dropoff", "distance", "amount", "expected"),
    [
        # valid
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "3.5", "18.40", True),
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", 3.5, 18.4, True),
        # distance problems
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "0", "18.40", False),
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "-0.1", "18.40", False),
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "abc", "18.40", False),
        # time problems
        ("2023-01-01 10:20:00", "2023-01-01 10:00:00", "3.5", "18.40", False),
        ("2023-01-01 10:00:00", "2023-01-01 10:00:00", "3.5", "18.40", False),
        ("2023-13-01 10:00:00", "2023-13-01 10:20:00", "3.5", "18.40", False),
        (None, "2023-01-01 10:20:00", "3.5", "18.40", False),
        # money problems
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "3.5", "", False),
        ("2023-01-01 10:00:00", "2023-01-01 10:20:00", "3.5", "nan", False),
    ],
)

def test_is_valid_trip(pickup, dropoff, distance, amount, expected):
    assert is_valid_trip(pickup, dropoff, distance, amount) == expected



@pytest.mark.parametrize(
    ("bucket_revenue_amount", "expected"),
    [
        (-12.40, "refund"), 
        (0, "<10"), 
        (9.99, "<10"), 
        (10, "10-50"), 
        (49.99, "10-50"),
        (50, "50-100"), 
        (99.99, "50-100"), 
        (100, ">=100"), 
        (1234.56, ">=100"),
        (None, "unknown"), 
        ("abc", "unknown")
    ]
)

def test_revenue_bucket(bucket_revenue_amount, expected):
    assert revenue_bucket(bucket_revenue_amount) == expected    