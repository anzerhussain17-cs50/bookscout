# BookScout — Top 50 Books Web Scraper

A beginner-to-intermediate Python project that demonstrates web scraping, HTML parsing,
data extraction, normalization, error handling, and JSON storage using **requests** and
**BeautifulSoup4**.

> `books.toscrape.com` is a purpose-built, publicly accessible website designed for
> practising web scraping. No login, CAPTCHA bypass, or rate-limit circumvention is used.

---

## Features

| Feature | Status |
|---|---|
| Scrapes top N books (default 50) | ✅ |
| Extracts title, price, rating, availability, category, UPC, description | ✅ |
| Handles multi-page pagination | ✅ |
| Normalises data (price → float, rating → int, URLs → absolute) | ✅ |
| Saves structured JSON output | ✅ |
| Command-line interface (`--limit`, `--output`, `--verbose`) | ✅ |
| Structured logging | ✅ |
| Graceful error handling (no crashes on missing fields) | ✅ |
| Automated tests — 48 tests, zero live network calls | ✅ |

---

## Live Demo

The following output was produced by running the scraper against the live website.

### Step 1 — Fetch Catalog Page

```
GET https://books.toscrape.com/catalogue/page-1.html
HTTP 200 OK  |  31,706 bytes received
Books found on this page: 20 out of 20
```

The scraper downloads the HTML of a catalog page using `requests` and counts how
many `<article class="product_pod">` elements BeautifulSoup finds.

---

### Step 2 — Extract Book URLs

```
Extracted 20 URLs:

  1. https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html
  2. https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html
  3. https://books.toscrape.com/catalogue/soumission_998/index.html
  4. https://books.toscrape.com/catalogue/sharp-objects_997/index.html
  5. https://books.toscrape.com/catalogue/sapiens-a-brief-history-of-humankind_996/index.html
  ...
```

Relative `href` attributes from the HTML are converted to full absolute URLs using
`urllib.parse.urljoin`. The scraper collects URLs across multiple pages until the
requested limit is reached — then stops without downloading unnecessary pages.

---

### Step 3 — Parse Book Detail Pages

Each URL is visited individually. BeautifulSoup extracts all 8 fields:

```
[Book 1/3]  a-light-in-the-attic_1000
  Title        : A Light in the Attic
  Price        : GBP 51.77
  Rating       : 3/5  (CSS class "Three" converted to integer 3)
  Availability : In stock (22 available)
  Category     : Poetry
  UPC          : a897fe39b1053632
  Description  : It's hard to imagine a world without A Light in the Attic...

[Book 2/3]  tipping-the-velvet_999
  Title        : Tipping the Velvet
  Price        : GBP 53.74
  Rating       : 1/5  (CSS class "One" converted to integer 1)
  Availability : In stock (20 available)
  Category     : Historical Fiction
  UPC          : 90fa61229261140a
  Description  : "Erotic and absorbing...Written with starling power."...

[Book 3/3]  soumission_998
  Title        : Soumission
  Price        : GBP 50.10
  Rating       : 1/5
  Availability : In stock (20 available)
  Category     : Fiction
  UPC          : 6957f44c3847a760
  Description  : Dans une France assez proche de la notre...
```

If any field is missing from the page (e.g. no description), the scraper stores
`null` instead of crashing — so one bad page never stops the rest.

---

### Step 4 — JSON Output

After all 50 books are collected, the data is saved to `data/books.json`:

```json
{
  "scraped_at": "2024-05-24T10:41:00+00:00",
  "source": "https://books.toscrape.com/",
  "count": 50,
  "books": [
    {
      "title": "A Light in the Attic",
      "price": 51.77,
      "availability": "In stock (22 available)",
      "rating": 3,
      "category": "Poetry",
      "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
      "upc": "a897fe39b1053632",
      "description": "It's hard to imagine a world without A Light in the Attic..."
    },
    {
      "title": "Tipping the Velvet",
      "price": 53.74,
      "availability": "In stock (20 available)",
      "rating": 1,
      "category": "Historical Fiction",
      "product_url": "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html",
      "upc": "90fa61229261140a",
      "description": "Erotic and absorbing...Written with starling power..."
    }
  ]
}
```

### Final Summary

```
========================================
  Books scraped : 50
  Output file   : data/books.json
========================================
```

---

## How It Works

```
https://books.toscrape.com/
        |
        v
   HTTP Request (requests.Session + User-Agent header)
        |
        v
   HTML Response (~31 KB per page)
        |
        v
   BeautifulSoup Parser (html.parser)
        |
        |--- Catalog Page --> extract 20 book URLs --> next page?
        |                                              (stop at limit)
        |
        +--- Detail Page  --> extract title, price, rating,
                              availability, category, UPC,
                              description
                                   |
                                   v
                           Data Normalisation
                           price  : "£51.77"  --> 51.77 (float)
                           rating : "Three"   --> 3 (integer)
                           url    : "../x"    --> "https://..." (absolute)
                           text   : "  hi  "  --> "hi" (stripped)
                                   |
                                   v
                             data/books.json
                             (50 records, pretty-printed)
```

---

## Project Structure

```
bookscout/
├── src/
│   ├── __init__.py       # Package marker
│   ├── scraper.py        # BookScraper class - HTTP + orchestration
│   ├── parser.py         # BeautifulSoup parsing functions
│   ├── models.py         # Book dataclass
│   └── utils.py          # URL helpers, price/rating converters
│
├── tests/
│   ├── __init__.py
│   ├── fixtures/
│   │   └── book_listing.html   # Stored HTML for offline tests
│   ├── test_parser.py          # 37 tests for parser & utils
│   └── test_scraper.py         # 11 tests for BookScraper class
│
├── data/
│   └── books.json        # Scraped output (50 books)
│
├── main.py               # CLI entry point
├── requirements.txt      # Python dependencies
├── README.md
├── INTERVIEW_PREP.md     # Interview Q&A guide
├── .gitignore
└── LICENSE
```

---

## Tech Stack

| Library | Purpose |
|---|---|
| Python 3.10+ | Core language |
| `requests` | HTTP client — downloads HTML pages |
| `BeautifulSoup4` | HTML parser — extracts data from HTML |
| `json` | Serialises scraped data to JSON |
| `pytest` | Automated test framework |
| `argparse` | Command-line argument parsing |
| `logging` | Runtime logging |
| `urllib.parse` | URL resolution (relative → absolute) |
| `dataclasses` | Clean, typed `Book` model |

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/bookscout.git
cd bookscout
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Usage

```bash
# Scrape 50 books (default)
python main.py

# Scrape a custom number
python main.py --limit 20

# Specify output file
python main.py --limit 50 --output data/books.json

# Enable debug logging
python main.py --verbose
```

All options:

```
usage: bookscout [-h] [--limit N] [--output PATH] [--verbose]

  --limit N       Number of books to scrape (default: 50)
  --output PATH   Output JSON file path   (default: data/books.json)
  --verbose       Enable verbose/debug logging
```

---

## Output Fields

| Field | Type | Description |
|---|---|---|
| `title` | string | Book title |
| `price` | float | Price in GBP (£ symbol removed) |
| `availability` | string | Stock status |
| `rating` | integer | Star rating 1–5 |
| `category` | string | Genre / category |
| `product_url` | string | Full absolute URL |
| `upc` | string | Universal Product Code |
| `description` | string | Book description |

---

## Testing

Run all 48 tests (no internet connection required):

```bash
pytest -v
```

All tests use offline HTML fixtures from `tests/fixtures/` — no live HTTP requests.

```
tests/test_parser.py  -- 37 tests  (utils + parser + missing-field handling)
tests/test_scraper.py -- 11 tests  (BookScraper init, fetch, limit, JSON output)

48 passed in 0.51s
```

---

## Future Improvements

- **CSV export** — Save data to `.csv` in addition to JSON
- **SQLite database** — Store books in a local database for querying
- **Scheduled scraping** — Run automatically every day
- **Price-change tracking** — Detect when prices change between runs
- **Web dashboard** — Visualise scraped data with Flask or Streamlit
- **Data visualisation** — Charts of ratings distribution, price ranges

---

## Ethical Note

This project only scrapes [books.toscrape.com](https://books.toscrape.com/), a website
created specifically for web scraping practice. The scraper:

- Does not bypass any access controls
- Adds a 0.5 s delay between requests to avoid overloading the server
- Does not scrape personal data
- Uses a transparent User-Agent header

Always read a website's `robots.txt` and Terms of Service before scraping.

---

## License

MIT — see [LICENSE](LICENSE) for details.
