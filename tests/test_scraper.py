"""
test_scraper.py — Unit tests for src/scraper.py (BookScraper class).

Uses unittest.mock to replace HTTP calls so no live network is needed.
Run with:  pytest tests/test_scraper.py -v
"""

from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest
from bs4 import BeautifulSoup

from src.scraper import BookScraper
from src.models import Book


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "book_listing.html"


def _make_response(html: str, status_code: int = 200) -> MagicMock:
    """Build a mock requests.Response with the given HTML body."""
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.text = html
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


def _catalog_html() -> str:
    """Return a tiny catalog HTML page with two books and no next-page link."""
    return """
    <html><body>
      <article class="product_pod">
        <h3><a href="book-one_1/index.html">Book One</a></h3>
      </article>
      <article class="product_pod">
        <h3><a href="book-two_2/index.html">Book Two</a></h3>
      </article>
    </body></html>
    """


def _detail_html(title: str = "Test Book") -> str:
    """Return a minimal book detail page HTML."""
    return f"""
    <html><body>
      <ul class="breadcrumb">
        <li><a href="/">Home</a></li>
        <li><a href="/fiction">Fiction</a></li>
        <li>{title}</li>
      </ul>
      <div class="product_main">
        <h1>{title}</h1>
        <p class="price_color">£19.99</p>
        <p class="star-rating Two"></p>
        <p class="availability instock">In stock</p>
      </div>
      <div id="product_description"></div>
      <p>A great book about something interesting.</p>
      <table class="table table-striped">
        <tr><th>UPC</th><td>abc123</td></tr>
      </table>
    </body></html>
    """


# ---------------------------------------------------------------------------
# Test: BookScraper initialisation
# ---------------------------------------------------------------------------

class TestBookScraperInit:
    def test_default_limit(self):
        scraper = BookScraper()
        assert scraper.limit == 50

    def test_custom_limit(self):
        scraper = BookScraper(limit=10)
        assert scraper.limit == 10

    def test_session_has_user_agent(self):
        scraper = BookScraper()
        assert "BookScout" in scraper.session.headers.get("User-Agent", "")


# ---------------------------------------------------------------------------
# Test: fetch_page
# ---------------------------------------------------------------------------

class TestFetchPage:
    def test_returns_soup_on_success(self):
        scraper = BookScraper(limit=5)
        mock_response = _make_response("<html><body><h1>Test</h1></body></html>")
        with patch.object(scraper.session, "get", return_value=mock_response):
            soup = scraper.fetch_page("https://example.com/")
        assert soup is not None
        assert soup.find("h1").text == "Test"

    def test_returns_none_on_connection_error(self):
        import requests
        scraper = BookScraper(limit=5)
        with patch.object(scraper.session, "get", side_effect=requests.ConnectionError):
            soup = scraper.fetch_page("https://unreachable.invalid/")
        assert soup is None

    def test_returns_none_on_timeout(self):
        import requests
        scraper = BookScraper(limit=5)
        with patch.object(scraper.session, "get", side_effect=requests.Timeout):
            soup = scraper.fetch_page("https://unreachable.invalid/")
        assert soup is None

    def test_returns_none_on_http_error(self):
        import requests
        scraper = BookScraper(limit=5)
        mock_resp = _make_response("Not found", status_code=404)
        http_error = requests.HTTPError(response=mock_resp)
        mock_resp.raise_for_status.side_effect = http_error
        with patch.object(scraper.session, "get", return_value=mock_resp):
            soup = scraper.fetch_page("https://example.com/missing")
        assert soup is None


# ---------------------------------------------------------------------------
# Test: scrape_books respects limit
# ---------------------------------------------------------------------------

class TestScrapeBooksLimit:
    @patch("src.scraper.time.sleep", return_value=None)  # Skip delays in tests
    def test_limit_respected(self, mock_sleep):
        """Scraper should stop collecting once the limit is reached."""
        scraper = BookScraper(limit=2)

        catalog_response = _make_response(_catalog_html())
        detail_response_1 = _make_response(_detail_html("Book One"))
        detail_response_2 = _make_response(_detail_html("Book Two"))

        call_count = {"n": 0}
        responses = [catalog_response, detail_response_1, detail_response_2]

        def fake_get(url, **kwargs):
            resp = responses[call_count["n"]]
            call_count["n"] += 1
            return resp

        with patch.object(scraper.session, "get", side_effect=fake_get):
            books = scraper.scrape_books()

        assert len(books) == 2
        assert books[0].title == "Book One"
        assert books[1].title == "Book Two"

    @patch("src.scraper.time.sleep", return_value=None)
    def test_limit_of_one(self, mock_sleep):
        """With limit=1, only the first book should be collected."""
        scraper = BookScraper(limit=1)

        catalog_response = _make_response(_catalog_html())
        detail_response = _make_response(_detail_html("Book One"))

        responses = [catalog_response, detail_response]
        call_count = {"n": 0}

        def fake_get(url, **kwargs):
            resp = responses[call_count["n"]]
            call_count["n"] += 1
            return resp

        with patch.object(scraper.session, "get", side_effect=fake_get):
            books = scraper.scrape_books()

        assert len(books) == 1


# ---------------------------------------------------------------------------
# Test: save_to_json
# ---------------------------------------------------------------------------

class TestSaveToJson:
    def test_json_structure(self, tmp_path):
        import json
        scraper = BookScraper(limit=2)
        books = [
            Book(
                title="Test Book",
                price=9.99,
                availability="In stock",
                rating=3,
                category="Fiction",
                product_url="https://books.toscrape.com/test",
                upc="abc123",
                description="A test book.",
            )
        ]
        output = tmp_path / "test_output.json"
        scraper.save_to_json(books, str(output))

        with open(output, encoding="utf-8") as fh:
            data = json.load(fh)

        assert "scraped_at" in data
        assert "source" in data
        assert data["count"] == 1
        assert len(data["books"]) == 1
        assert data["books"][0]["title"] == "Test Book"
        assert data["books"][0]["price"] == pytest.approx(9.99)

    def test_creates_parent_directories(self, tmp_path):
        import json
        scraper = BookScraper(limit=1)
        books = [
            Book("T", 1.0, "In stock", 1, "X", "https://x.com", "u", "d")
        ]
        nested = tmp_path / "deep" / "nested" / "out.json"
        scraper.save_to_json(books, str(nested))
        assert nested.exists()
