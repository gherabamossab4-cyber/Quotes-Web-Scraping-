

import requests
import csv
import json

from bs4 import BeautifulSoup
from urllib.parse import urljoin
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "quotes.csv"

START_URL = "https://quotes.toscrape.com/"


def fetch_page(session, url):
    """Fetch HTML content from a webpage."""

    response = session.get(url, timeout=15)
    response.raise_for_status()

    return response.text


def parse_quotes(soup):
    """Extract quotes, authors, and tags from HTML."""

    quotes_data = []

    quotes = soup.find_all("div", class_="quote")

    for quote in quotes:

        text_element = quote.find("span", class_="text")
        author_element = quote.find("small", class_="author")

        if not text_element or not author_element:
            continue

        text = text_element.get_text(strip=True)
        author = author_element.get_text(strip=True)

        tags = quote.find_all("a", class_="tag")

        quotes_data.append({
            "text": text,
            "author": author,
            "tags": [
                tag.get_text(strip=True)
                for tag in tags
            ]
        })

    return quotes_data


def scrape_all_pages(session, start_url):
    """Scrape all pages using pagination."""

    quotes_data = []
    visited_urls = set()

    current_url = start_url
    page_count = 0

    while current_url:

        if current_url in visited_urls:
            print("Warning: Page already visited!")
            break

        visited_urls.add(current_url)

        html = fetch_page(session, current_url)

        soup = BeautifulSoup(html, "html.parser")

        page_count += 1

        page_quotes = parse_quotes(soup)
        quotes_data.extend(page_quotes)

        # Find the next page
        next_page = soup.find("li", class_="next")

        if next_page:
            next_link = next_page.find("a")

            if next_link:
                next_href = next_link.get("href")
                current_url = urljoin(current_url, next_href)
            else:
                current_url = None
        else:
            current_url = None

    return quotes_data, page_count


def save_to_csv(quotes_data, output_file):
    """Save scraped data into a CSV file."""

    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = ["text", "author", "tags"]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for quote in quotes_data:

            row = quote.copy()

            row["tags"] = json.dumps(
                row["tags"],
                ensure_ascii=False
            )

            writer.writerow(row)


def main():

    with requests.Session() as session:

        quotes_data, page_count = scrape_all_pages(
            session,
            START_URL
        )

    save_to_csv(quotes_data, OUTPUT_FILE)

    print("\nScraping completed successfully!")
    print("Pages visited:", page_count)
    print("Total quotes:", len(quotes_data))
    print("Output file:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
