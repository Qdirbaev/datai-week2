"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


def parse_amount(value) -> Decimal | None:
    """Parse a money value using the rules in DATASET.md."""
    if value is None:
        return None
    # Numbers can go straight to Decimal
    if type(value) == int or type(value) == Decimal:
        number = Decimal(value)
        if not number.is_finite() or number.as_tuple().exponent < -2:
            raise ValueError(value)
        return Decimal(f"{number:.2f}")
    # Other inputs must be text
    if not isinstance(value, str):
        raise ValueError(value)

    # Make the text easy to check
    text = value.strip().lower()
    if text in ("", "-", "n/a", "na", "null", "none"):
        return None

    # Remove currency names and spaces
    for word in ("so'm", "som", "uzs", "usd", "kzt", "$"):
        text = text.replace(word, "")
    text = "".join(text.split())

    # Save the minus sign for later
    negative = False
    if text and text[0] == "-":
        negative = True
    if negative:
        text = text[1:]

    # Find the mark between whole money and cents
    decimal = ""
    if "." in text and "," in text:
        for char in text:
            if char == "." or char == ",":
                decimal = char
    elif text.count(".") == 1 and 1 <= len(text.split(".")[1]) <= 2:
        decimal = "."
    elif text.count(",") == 1 and 1 <= len(text.split(",")[1]) <= 2:
        decimal = ","

    # Use zero cents when there is no decimal part
    cents = "00"
    if decimal:
        pieces = text.split(decimal)
        whole = decimal.join(pieces[:-1])
        cents = pieces[-1]
        if len(cents) > 2 or not cents.isascii() or not cents.isdigit():
            raise ValueError(value)
    else:
        whole = text

    # Check groups like 1,000 or 1,000,000
    parts = whole.replace(",", ".").split(".")
    if not parts[0].isascii() or not parts[0].isdigit():
        raise ValueError(value)
    if len(parts) > 1 and len(parts[0]) > 3:
        raise ValueError(value)
    for part in parts[1:]:
        if len(part) != 3 or not part.isascii() or not part.isdigit():
            raise ValueError(value)

    # Make one digit into two cents digits
    if len(cents) == 1:
        cents += "0"
    amount = "".join(parts) + "." + cents
    if negative:
        amount = "-" + amount
    return Decimal(amount)


def parse_datetime(value) -> dt.datetime | None:
    """Return a naive datetime in Tashkent time."""
    # Empty input has no date
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    if not isinstance(value, str):
        raise ValueError(value)

    # Tashkent is five hours ahead of UTC
    text = value.strip()
    tashkent = dt.timezone(dt.timedelta(hours=5))

    # A long number means seconds since 1970
    if text.isascii() and text.isdigit() and 9 <= len(text) <= 11:
        try:
            return dt.datetime.fromtimestamp(int(text), dt.timezone.utc).astimezone(tashkent).replace(tzinfo=None)
        except (OverflowError, OSError) as error:
            raise ValueError(value) from error

    # Z means UTC time
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"

    # Move ISO time to Tashkent when it has a timezone
    if len(text) >= 19 and text[4:5] == "-" and text[7:8] == "-":
        try:
            result = dt.datetime.fromisoformat(text)
            if result.tzinfo:
                return result.astimezone(tashkent).replace(tzinfo=None)
            return result
        except ValueError:
            raise ValueError(value) from None

    # Try the other date and time styles one by one
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
                    "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M",
                    "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M"):
        try:
            return dt.datetime.strptime(text, pattern)
        except ValueError:
            pass
    raise ValueError(value)


def parse_date(value) -> dt.date | None:
    """Read a promised delivery date."""
    # Empty input has no date
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    if not isinstance(value, str):
        raise ValueError(value)

    # Try each allowed date style
    text = value.strip()
    for pattern in ("%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    raise ValueError(value)

def parse_weight(value) -> float | None:
    """Return parcel weight in kilograms."""
    if value is None or value == "":
        return None
    # Other inputs must be text
    if not isinstance(value, str):
        raise ValueError(value)

    # Make the text easy to check
    text = value.strip().lower()
    if text == "":
        return None

    # Remove the unit before reading the number
    grams = False
    if text.endswith("kg"):
        text = text[:-2].strip()
    elif text.endswith("g"):
        grams = True
        text = text[:-1].strip()

    # Python reads a dot in decimal numbers
    text = text.replace(",", ".")
    try:
        if text.count(".") > 1 or any(c not in "0123456789." for c in text):
            raise ValueError
        weight = float(text)
    except ValueError:
        raise ValueError(value) from None

    # One thousand grams make one kilogram
    if grams:
        weight = weight / 1000
    return round(weight, 3)


def normalize_phone(value) -> str | None:
    """Return an Uzbek phone number."""
    if value is None:
        return None

    # Keep the digits from the phone number
    digits = ""
    for char in str(value):
        if char in "0123456789":
            digits += char

    # Add the country code when it is missing
    if len(digits) == 12 and digits[:3] == "998":
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    if len(digits) == 10 and digits[0] == "8":
        return "+998" + digits[1:]
    return None
