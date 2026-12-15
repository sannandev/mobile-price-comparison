
import requests
from bs4 import BeautifulSoup
import json
import csv
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from datetime import date
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = DATA_DIR / "electrodepot_products_final.csv"


# Website configuration
BASE_URL = "https://www.electrodepot.fr"

START_URL = BASE_URL + (
    "/smartphone-mobilite/"
    "smartphone-telephone/smartphone.html"
)

USER_AGENT = "AcademicPriceComparison/1.0"
HEADERS = {"User-Agent": USER_AGENT}

DELAY = 3
MAX_PAGES = 20

session = requests.Session()
session.headers.update(HEADERS)

robots = RobotFileParser()


# 1. Extract products from HTML
def scrape_page(html):

    soup = BeautifulSoup(html, "html.parser")

    container = soup.select_one(
        ".productlist-wrapper[data-vue-props]"
    )

    if not container:
        return [], None

    data = json.loads(container["data-vue-props"])

    products = []

    for entry in data["initialProducts"]:

        item = entry.get("item", {})

        # Ignore advertisements
        if item.get("itemType") != "PRODUCT":
            continue

        # Select products labelled as new
        if item.get("product_status") != "neuf":
            continue

        # Extract additional product attributes
        attributes = {}

        for attribute in item.get("attributeInfo", []):

            values = attribute.get("vals", [])

            if values:
                attributes[attribute["attributeName"]] = (
                    values[0].get("value")
                )

        # Determine online availability
        stock = attributes.get("stock")

        try:
            availability = (
                "In Stock" if float(stock) > 0
                else "Out of Stock"
            )

        except (ValueError, TypeError):
            availability = "Unknown"

        # Extract rating and reviews
        rating = item.get("rating")
        reviews = item.get("nombre_avis")

        rating = (
            float(rating) if rating
            else "No Rating Published"
        )

        reviews = (
            int(float(reviews)) if reviews
            else "Not Published"
        )

        # Store product information
        product = {
            "product_name": item.get("name", "Unknown"),
            "brand": item.get("brand", "Unknown"),
            "gtin": "Not Available",
            "price_eur": float(item["price"]),
            "availability": availability,
            "rating": rating,
            "review_count": reviews,
            "product_url": item.get("itemUrl", "Unknown"),
            "image_url": item.get("imageUrl", "Unknown"),
            "website": "Electro Depot",
            "extraction_date": date.today().isoformat()
        }

        products.append(product)

    # Find next catalogue page
    next_page = soup.select_one('link[rel="next"]')

    next_url = (
        next_page.get("href")
        if next_page else None
    )

    return products, next_url


# 2. Scrape catalogue pages
def scrape_catalogue():

    all_products = []
    visited = set()

    url = START_URL

    for page in range(1, MAX_PAGES + 1):

        if not url or url in visited:
            break

        if urlparse(url).netloc != urlparse(BASE_URL).netloc:
            break

        if not robots.can_fetch(USER_AGENT, url):
            print("Restricted by robots.txt:", url)
            break

        visited.add(url)

        print(f"\nScraping page {page}")

        time.sleep(DELAY)

        try:
            response = session.get(
                url,
                timeout=30,
                allow_redirects=False
            )

            print("HTTP Status:", response.status_code)

            if response.status_code != 200:
                print("Access restricted or request failed.")
                break

            products, next_url = scrape_page(
                response.text
            )

            all_products.extend(products)

            print("New smartphones found:", len(products))
            print("Total collected:", len(all_products))

            url = (
                urljoin(url, next_url)
                if next_url else None
            )

        except (
            requests.RequestException,
            ValueError,
            KeyError
        ) as error:

            print("Error:", error)
            break

    # Remove duplicate products
    unique_products = {}

    for product in all_products:

        unique_products[
            product["product_url"]
        ] = product

    return list(unique_products.values())


# 3. Save products to CSV
def save_csv(products):

    if not products:
        print("No products extracted.")
        return

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=products[0].keys()
        )

        writer.writeheader()
        writer.writerows(products)

    print("\n" + "=" * 50)
    print("SCRAPING FINISHED")
    print("=" * 50)

    print("Total unique products:", len(products))
    print("CSV saved:", OUTPUT_FILE)

    # Display data completeness
    print("\nDATA COMPLETENESS")

    missing = (
        None,
        "",
        "Unknown",
        "Not Available",
        "Not Published",
        "No Rating Published"
    )

    for field in products[0]:

        count = sum(
            product[field] not in missing
            for product in products
        )

        print(f"{field}: {count}/{len(products)}")

    # Display availability summary
    print("\nAVAILABILITY SUMMARY")

    for status in [
        "In Stock",
        "Out of Stock",
        "Unknown"
    ]:

        count = sum(
            product["availability"] == status
            for product in products
        )

        print(f"{status}: {count}")


# 4. Main program
def main():

    start = time.time()

    try:

        # Verify robots.txt
        response = session.get(
            BASE_URL + "/robots.txt",
            timeout=30
        )

        response.raise_for_status()

        robots.parse(
            response.text.splitlines()
        )

        # Extract products
        products = scrape_catalogue()

        # Save extracted data
        save_csv(products)

        # Calculate execution time
        duration = (time.time() - start) / 60

        print(
            "\nExecution time:",
            round(duration, 2),
            "minutes"
        )

    except requests.RequestException:

        print("Unable to verify robots.txt or complete request.")

    finally:

        session.close()


if __name__ == "__main__":
    main()
