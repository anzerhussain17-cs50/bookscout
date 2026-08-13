"""
models.py — Data model for a single book entry.

Uses a dataclass so each book is a clean, typed Python object
that can easily be converted to a dictionary for JSON serialisation.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Book:
    """Represents a single scraped book record."""

    title: str
    price: Optional[float]          # Numeric price in GBP (£ removed)
    availability: Optional[str]     # e.g. "In stock"
    rating: Optional[int]           # 1-5 as integer
    category: Optional[str]         # Genre / category label
    product_url: str                # Absolute URL to the book detail page
    upc: Optional[str]              # Universal Product Code from detail page
    description: Optional[str]      # Book description from detail page

    def to_dict(self) -> dict:
        """Return a plain dictionary representation of the book.

        Returns:
            dict: All fields as a plain Python dictionary.
        """
        return asdict(self)
