"""
test_parser.py — Unit tests for src/parser.py and src/utils.py.

All tests use stored HTML fixtures — no live network requests are made.
Run with:  pytest tests/test_parser.py -v
"""

import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from src.parser import (
    parse_book_links_from_catalog,
    find_next_page_url,
    parse_book_detail,
    _extract_title,
    _extract_price,
    _extract_rating,
    _extract_category,
    _extract_upc,
    _extract_description,
    _extract_availability,
)
from src.utils import make_absolute_url, parse_price, parse_rating, normalise_text

# ---------------------------------------------------------------------------
# Fixture loader
# ---------------------------------------------------------------------------

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "book_listing.html"


def load_fixture(section_id: str) -> BeautifulSoup:
    """Load and parse the HTML fixture, returning the specified section.

    Args:
        section_id: The id attribute of the <section> to extract.

    Returns:
        BeautifulSoup object scoped to that section.
    """
    html = FIXTURE_PATH.read_text(encoding="utf-8")
    full_soup = BeautifulSoup(html, "html.parser")
    section = full_soup.find("section", {"id": section_id})
    assert section is not None, f"Fixture section #{section_id} not found."
    # Wrap in a new soup so selectors work as if it were a full page.
    return BeautifulSoup(str(section), "html.parser")


# ---------------------------------------------------------------------------
# Tests: utils.py
# ---------------------------------------------------------------------------

class TestMakeAbsoluteUrl:
    def test_relative_path(self):
        result = make_absolute_url(
            "https://books.toscrape.com/catalogue/page-1.html",
            "../a-light-in-the-attic_1000/index.html",
        )
        assert result.startswith("https://books.toscrape.com/")
        assert "a-light-in-the-attic" in result

    def test_already_absolute(self):
        url = "https://books.toscrape.com/catalogue/some-book/index.html"
        result = make_absolute_url("https://books.toscrape.com/", url)
        assert result == url

    def test_root_relative(self):
        result = make_absolute_url("https://books.toscrape.com/", "/catalogue/page-2.html")
        assert result == "https://books.toscrape.com/catalogue/page-2.html"

    def test_double_dot_resolved(self):
        result = make_absolute_url(
            "https://books.toscrape.com/catalogue/page-3.html",
            "page-4.html",
        )
        assert result == "https://books.toscrape.com/catalogue/page-4.html"


class TestParsePrice:
    def test_pound_symbol_removed(self):
        assert parse_price("£12.99") == pytest.approx(12.99)

    def test_no_symbol(self):
        assert parse_price("53.74") == pytest.approx(53.74)

    def test_returns_none_for_garbage(self):
        assert parse_price("Unavailable") is None

    def test_returns_none_for_empty(self):
        assert parse_price("") is None

    def test_integer_price(self):
        assert parse_price("£10") == pytest.approx(10.0)


class TestParseRating:
    def test_three(self):
        assert parse_rating("Three") == 3

    def test_case_insensitive(self):
        assert parse_rating("FIVE") == 5

    def test_one(self):
        assert parse_rating("one") == 1

    def test_unknown_returns_none(self):
        assert parse_rating("Six") is None

    def test_empty_returns_none(self):
        assert parse_rating("") is None


class TestNormaliseText:
    def test_strips_leading_trailing(self):
        assert normalise_text("  hello  ") == "hello"

    def test_collapses_internal_spaces(self):
        assert normalise_text("hello   world") == "hello world"

    def test_handles_newlines(self):
        assert normalise_text("hello\n  world") == "hello world"

    def test_none_input(self):
        assert normalise_text(None) is None

    def test_empty_string_returns_none(self):
        assert normalise_text("   ") is None


# ---------------------------------------------------------------------------
# Tests: parser.py — catalog page
# ---------------------------------------------------------------------------

class TestCatalogParsing:
    BASE = "https://books.toscrape.com/catalogue/page-1.html"

    def test_returns_two_links(self):
        soup = load_fixture("catalog-fixture")
        links = parse_book_links_from_catalog(soup, self.BASE)
        assert len(links) == 2

    def test_links_are_absolute(self):
        soup = load_fixture("catalog-fixture")
        links = parse_book_links_from_catalog(soup, self.BASE)
        for link in links:
            assert link.startswith("https://")

    def test_next_page_found(self):
        soup = load_fixture("catalog-fixture")
        next_url = find_next_page_url(soup, self.BASE)
        assert next_url is not None
        assert "page-2" in next_url

    def test_next_page_none_on_last_page(self):
        # A minimal soup with no pagination element.
        html = "<html><body><p>no pager here</p></body></html>"
        soup = BeautifulSoup(html, "html.parser")
        assert find_next_page_url(soup, self.BASE) is None


# ---------------------------------------------------------------------------
# Tests: parser.py — detail page field extraction
# ---------------------------------------------------------------------------

class TestDetailParsing:
    def setup_method(self):
        self.soup = load_fixture("detail-fixture")

    def test_extract_title(self):
        title = _extract_title(self.soup)
        assert title == "Sharp Objects"

    def test_extract_price(self):
        price = _extract_price(self.soup)
        assert price == pytest.approx(47.82)

    def test_extract_rating(self):
        rating = _extract_rating(self.soup)
        assert rating == 4

    def test_extract_category(self):
        category = _extract_category(self.soup)
        assert category == "Mystery"

    def test_extract_upc(self):
        upc = _extract_upc(self.soup)
        assert upc == "a897fe39b1053632"

    def test_extract_description(self):
        desc = _extract_description(self.soup)
        assert desc is not None
        assert "journalist" in desc.lower()

    def test_extract_availability(self):
        avail = _extract_availability(self.soup)
        assert avail == "In stock"

    def test_parse_book_detail_returns_book(self):
        from src.models import Book
        book = parse_book_detail(self.soup, "https://books.toscrape.com/catalogue/sharp-objects/index.html")
        assert isinstance(book, Book)
        assert book.title == "Sharp Objects"
        assert book.price == pytest.approx(47.82)
        assert book.rating == 4
        assert book.upc == "a897fe39b1053632"


# ---------------------------------------------------------------------------
# Tests: parser.py — graceful handling of missing fields
# ---------------------------------------------------------------------------

class TestMissingFieldHandling:
    def setup_method(self):
        self.soup = load_fixture("missing-fixture")

    def test_title_still_extracted(self):
        title = _extract_title(self.soup)
        assert title == "Incomplete Book"

    def test_price_returns_none(self):
        assert _extract_price(self.soup) is None

    def test_rating_returns_none(self):
        assert _extract_rating(self.soup) is None

    def test_upc_returns_none(self):
        assert _extract_upc(self.soup) is None

    def test_description_returns_none(self):
        assert _extract_description(self.soup) is None

    def test_parse_book_detail_does_not_raise(self):
        """Even with incomplete HTML, parse_book_detail must not raise."""
        from src.models import Book
        book = parse_book_detail(self.soup, "https://example.com/incomplete")
        assert isinstance(book, Book)
        assert book.price is None
        assert book.rating is None
