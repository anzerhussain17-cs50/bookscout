"""
main.py — Entry point for the BookScout command-line tool.

Run:
    python main.py                              # scrape 50 books (default)
    python main.py --limit 20                   # scrape 20 books
    python main.py --limit 50 --output data/books.json
"""

import argparse
import logging
import sys

from src.scraper import BookScraper


def setup_logging(verbose: bool = False) -> None:
    """Configure the root logger.

    Args:
        verbose: If True, show DEBUG-level messages too.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    """Define and parse command-line arguments.

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        prog="bookscout",
        description="BookScout — Scrape the top N books from books.toscrape.com",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        metavar="N",
        help="Number of books to scrape (default: 50).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/books.json",
        metavar="PATH",
        help="Output JSON file path (default: data/books.json).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose/debug logging.",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point: parse arguments, run scraper, save output."""
    args = parse_args()
    setup_logging(verbose=args.verbose)

    logger = logging.getLogger(__name__)
    logger.info("BookScout starting — limit=%d, output=%s", args.limit, args.output)

    if args.limit < 1:
        logger.error("--limit must be at least 1.")
        sys.exit(1)

    scraper = BookScraper(limit=args.limit)
    books = scraper.scrape_books()

    if not books:
        logger.error("No books were scraped. Check your network connection.")
        sys.exit(1)

    scraper.save_to_json(books, args.output)

    # Final summary printed to stdout.
    print()
    print("=" * 40)
    print(f"  Books scraped : {len(books)}")
    print(f"  Output file   : {args.output}")
    print("=" * 40)


if __name__ == "__main__":
    main()
