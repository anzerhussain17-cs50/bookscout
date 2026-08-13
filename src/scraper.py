"""
scraper.py — BookScraper class: HTTP fetching and orchestration.

Responsibilities:
  - Maintain a requests.Session with appropriate headers and timeouts.
  - Fetch pages (with error handling).
  - Walk pagination until the requested number of books is collected.
  - Visit each book's detail page and delegate parsing to parser.py.
  - Save the final list to a JSON file.
"""

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

from src.models import Book
from src.parser import (
    parse_book_links_from_catalog,
    find_next_page_url,
    parse_book_detail,
)

logger = logging.getLogger(__name__)

# The starting page of the book catalogue.
CATALOGUE_START_URL = "https://books.toscrape.com/catalogue/page-1.html"

# A realistic browser User-Agent so the server does not reject the request.
USER_AGENT = (
    "Mozilla/5.0 (compatible; BookScout/1.0; "
    "+https://github.com/your-username/bookscout)"
)

# Seconds to wait between requests — be a polite scraper.
REQUEST_DELAY: float = 0.5

# HTTP request timeout in seconds.
REQUEST_TIMEOUT: int = 15


class BookScraper:
    """Scrapes book data from books.toscrape.com.

    Usage::

        scraper = BookScraper(limit=50)
        books   = scraper.scrape_books()
        scraper.save_to_json(books, "data/books.json")
    """

    def __init__(self, limit: int = 50) -> None:
        """Initialise the scraper.

        Args:
            limit: Maximum number of books to collect.
        """
        self.limit = limit
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scrape_books(self) -> list[Book]:
        """Orchestrate the full scraping workflow.

        1. Iterate through catalogue pages.
        2. Collect book detail-page URLs until ``self.limit`` is reached.
        3. Visit each detail page and parse the book data.

        Returns:
            A list of Book objects (length <= self.limit).
        """
        logger.info("Starting BookScout scraper (limit=%d).", self.limit)

        book_links = self._collect_book_links()
        books: list[Book] = []

        for idx, url in enumerate(book_links, start=1):
            logger.info("Parsing book %d / %d: %s", idx, len(book_links), url)
            book = self._parse_book(url)
            if book:
                books.append(book)
                logger.info("  ✓ Collected: %s", book.title)
            else:
                logger.warning("  ✗ Failed to parse book at %s", url)
            # Be a polite scraper — small delay between requests.
            time.sleep(REQUEST_DELAY)

        logger.info("Scraping complete. Total books collected: %d", len(books))
        return books

    def save_to_json(self, books: list[Book], output_path: str) -> None:
        """Serialise the collected books to a JSON file.

        Args:
            books: List of Book objects to save.
            output_path: File path for the output JSON (directories are created
                         automatically).
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "source": "https://books.toscrape.com/",
            "count": len(books),
            "books": [book.to_dict() for book in books],
        }

        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)

        logger.info("JSON saved → %s (%d books)", path, len(books))

    # ------------------------------------------------------------------
    # Private methods
    # ------------------------------------------------------------------

    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Download a URL and parse the HTML with BeautifulSoup.

        Args:
            url: The absolute URL to fetch.

        Returns:
            A BeautifulSoup object, or None if the request fails.
        """
        logger.debug("Fetching: %s", url)
        try:
            response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            # Force UTF-8 so that BeautifulSoup sees correct characters.
            response.encoding = "utf-8"
            return BeautifulSoup(response.text, "html.parser")
        except requests.exceptions.Timeout:
            logger.error("Request timed out for URL: %s", url)
        except requests.exceptions.ConnectionError:
            logger.error("Connection error for URL: %s", url)
        except requests.exceptions.HTTPError as exc:
            logger.error("HTTP error %s for URL: %s", exc.response.status_code, url)
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error for URL %s: %s", url, exc)
        return None

    def _collect_book_links(self) -> list[str]:
        """Walk catalogue pages and collect up to ``self.limit`` book URLs.

        Returns:
            A list of absolute book detail-page URLs.
        """
        collected: list[str] = []
        current_url: Optional[str] = CATALOGUE_START_URL

        while current_url and len(collected) < self.limit:
            logger.info("Fetching catalogue page: %s", current_url)
            soup = self.fetch_page(current_url)
            if soup is None:
                logger.error("Could not fetch catalogue page. Stopping.")
                break

            page_links = parse_book_links_from_catalog(soup, current_url)
            logger.info("  Found %d books on this page.", len(page_links))

            # Only add as many links as we still need.
            remaining = self.limit - len(collected)
            collected.extend(page_links[:remaining])

            if len(collected) >= self.limit:
                break

            current_url = find_next_page_url(soup, current_url)
            if current_url:
                time.sleep(REQUEST_DELAY)

        logger.info("Collected %d book URLs in total.", len(collected))
        return collected

    def _parse_book(self, url: str) -> Optional[Book]:
        """Fetch a book detail page and return a parsed Book object.

        Args:
            url: Absolute URL of the book detail page.

        Returns:
            A Book object, or None if fetching or parsing fails.
        """
        soup = self.fetch_page(url)
        if soup is None:
            return None
        try:
            return parse_book_detail(soup, url)
        except Exception as exc:
            logger.error("Unexpected error parsing %s: %s", url, exc)
            return None
