"""
utils.py — Helper utilities for BookScout.

Contains small, focused functions for:
  - Resolving relative URLs to absolute URLs
  - Converting word-based ratings ("Three") to integers
  - Cleaning price strings to float values
  - Normalising whitespace in text fields
"""

import re
from typing import Optional
from urllib.parse import urljoin


# Mapping from the text labels used on books.toscrape.com to integers.
RATING_MAP: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}


def make_absolute_url(base_url: str, relative_url: str) -> str:
    """Convert a relative URL to an absolute URL.

    Uses urllib.parse.urljoin which handles edge cases such as
    paths starting with '/' or '../'.

    Args:
        base_url: The base URL of the website (e.g. 'https://books.toscrape.com/').
        relative_url: The relative path found in an <a href> attribute.

    Returns:
        A fully-qualified absolute URL string.

    Example:
        >>> make_absolute_url('https://books.toscrape.com/', '../../../a-light-in-the-attic_1000/index.html')
        'https://books.toscrape.com/a-light-in-the-attic_1000/index.html'
    """
    return urljoin(base_url, relative_url)


def parse_price(price_text: str) -> Optional[float]:
    """Extract a numeric float from a price string like '£12.99'.

    Args:
        price_text: Raw price string, possibly containing currency symbols.

    Returns:
        A float price value, or None if parsing fails.

    Example:
        >>> parse_price('£12.99')
        12.99
        >>> parse_price('Unavailable')
        None
    """
    if not price_text:
        return None
    # Keep only digits and the decimal point.
    cleaned = re.sub(r"[^\d.]", "", price_text.strip())
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_rating(rating_word: str) -> Optional[int]:
    """Convert a word-based star rating to an integer.

    books.toscrape.com encodes ratings as CSS class names like
    'star-rating Three'.

    Args:
        rating_word: The word portion of the star-rating class,
                     e.g. 'Three', 'One', 'Five'.

    Returns:
        An integer between 1 and 5, or None if the word is unrecognised.

    Example:
        >>> parse_rating('Three')
        3
        >>> parse_rating('unknown')
        None
    """
    if not rating_word:
        return None
    return RATING_MAP.get(rating_word.lower())


def normalise_text(text: Optional[str]) -> Optional[str]:
    """Collapse multiple whitespace characters into a single space and strip.

    Args:
        text: Raw string that may contain newlines or extra spaces.

    Returns:
        Cleaned string, or None if the input is None or becomes empty.

    Example:
        >>> normalise_text('  Hello\\n  World  ')
        'Hello World'
    """
    if text is None:
        return None
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned if cleaned else None
