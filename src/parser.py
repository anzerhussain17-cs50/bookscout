"""
parser.py — HTML parsing logic for BookScout.

Separates the HTML-reading concern from the HTTP-fetching concern in scraper.py.
All functions accept a BeautifulSoup object and return plain Python values so
they are easy to unit-test without making any network requests.
"""

import logging
from typing import Optional

from bs4 import BeautifulSoup, Tag

from src.models import Book
from src.utils import make_absolute_url, parse_price, parse_rating, normalise_text

logger = logging.getLogger(__name__)

# Base URL used when converting relative hrefs to absolute URLs.
BASE_URL = "https://books.toscrape.com/"


def parse_book_links_from_catalog(soup: BeautifulSoup, page_url: str) -> list[str]:
    """Extract all book detail-page URLs from a catalog listing page.

    books.toscrape.com renders each book as an <article class="product_pod">
    element that contains an <a href="..."> pointing to the detail page.

    Args:
        soup: Parsed HTML of a catalog page.
        page_url: Absolute URL of the catalog page (used to resolve relative hrefs).

    Returns:
        A list of absolute URLs, one per book on this page.
    """
    links: list[str] = []
    articles = soup.select("article.product_pod")
    for article in articles:
        anchor = article.select_one("h3 > a")
        if anchor and anchor.get("href"):
            relative_href = anchor["href"]
            # Catalog pages are under /catalogue/, so resolve from that base.
            absolute = make_absolute_url(page_url, relative_href)
            links.append(absolute)
    return links


def find_next_page_url(soup: BeautifulSoup, current_page_url: str) -> Optional[str]:
    """Return the URL of the next catalog page, or None if on the last page.

    The pagination widget contains a <li class="next"><a href="..."> element.

    Args:
        soup: Parsed HTML of the current catalog page.
        current_page_url: Absolute URL of the current page.

    Returns:
        Absolute URL of the next page, or None.
    """
    next_li = soup.select_one("li.next > a")
    if next_li and next_li.get("href"):
        return make_absolute_url(current_page_url, next_li["href"])
    return None


def parse_book_detail(soup: BeautifulSoup, product_url: str) -> Book:
    """Parse a book's detail page and return a populated Book object.

    Handles missing fields gracefully: each field extraction is wrapped so
    that a missing element yields None rather than raising an exception.

    Args:
        soup: Parsed HTML of the book detail page.
        product_url: Absolute URL of this book's detail page.

    Returns:
        A Book dataclass instance.
    """
    title = _extract_title(soup)
    price = _extract_price(soup)
    availability = _extract_availability(soup)
    rating = _extract_rating(soup)
    category = _extract_category(soup)
    upc = _extract_upc(soup)
    description = _extract_description(soup)

    return Book(
        title=title or "Unknown",
        price=price,
        availability=availability,
        rating=rating,
        category=category,
        product_url=product_url,
        upc=upc,
        description=description,
    )


# ---------------------------------------------------------------------------
# Private field-extraction helpers
# ---------------------------------------------------------------------------

def _extract_title(soup: BeautifulSoup) -> Optional[str]:
    """Extract the book title from the <h1> tag."""
    try:
        h1 = soup.select_one("div.product_main > h1")
        return normalise_text(h1.get_text()) if h1 else None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract title: %s", exc)
        return None


def _extract_price(soup: BeautifulSoup) -> Optional[float]:
    """Extract and parse the book price."""
    try:
        price_tag = soup.select_one("p.price_color")
        raw = price_tag.get_text() if price_tag else None
        return parse_price(raw)
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract price: %s", exc)
        return None


def _extract_availability(soup: BeautifulSoup) -> Optional[str]:
    """Extract availability text, e.g. 'In stock'."""
    try:
        avail_tag = soup.select_one("p.availability")
        return normalise_text(avail_tag.get_text()) if avail_tag else None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract availability: %s", exc)
        return None


def _extract_rating(soup: BeautifulSoup) -> Optional[int]:
    """Extract the star rating as an integer by reading the CSS class."""
    try:
        rating_tag = soup.select_one("p.star-rating")
        if rating_tag:
            # The second class is the word, e.g. ['star-rating', 'Three']
            classes = rating_tag.get("class", [])
            if len(classes) >= 2:
                return parse_rating(classes[1])
        return None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract rating: %s", exc)
        return None


def _extract_category(soup: BeautifulSoup) -> Optional[str]:
    """Extract the book category from the breadcrumb navigation."""
    try:
        # Breadcrumb: Home > Category > Book Title
        crumbs = soup.select("ul.breadcrumb li")
        # The second-to-last crumb is the category.
        if len(crumbs) >= 3:
            return normalise_text(crumbs[-2].get_text())
        return None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract category: %s", exc)
        return None


def _extract_upc(soup: BeautifulSoup) -> Optional[str]:
    """Extract the UPC code from the product information table."""
    try:
        rows = soup.select("table.table-striped tr")
        for row in rows:
            header = row.select_one("th")
            value = row.select_one("td")
            if header and value and header.get_text(strip=True).lower() == "upc":
                return normalise_text(value.get_text())
        return None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract UPC: %s", exc)
        return None


def _extract_description(soup: BeautifulSoup) -> Optional[str]:
    """Extract the book description paragraph."""
    try:
        # The description is the first <p> after the <div id="product_description">
        desc_div = soup.select_one("div#product_description")
        if desc_div:
            sibling = desc_div.find_next_sibling("p")
            if sibling:
                return normalise_text(sibling.get_text())
        return None
    except Exception as exc:  # pragma: no cover
        logger.debug("Could not extract description: %s", exc)
        return None
