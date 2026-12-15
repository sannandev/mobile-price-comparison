
import requests
from bs4 import BeautifulSoup
import json
import re
import csv
import time

from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser
from datetime import date
from pathlib import Path


# 1. Configuration

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = DATA_DIR / "ldlc_products_complete.csv"

BASE_URL = "https://www.ldlc.com"

START_URL = BASE_URL + (
    "/telephonie/telephonie-portable/"
    "mobile-smartphone/c4416/"
)

HEADERS = {"User-Agent": "AcademicPriceComparison/1.0"}

MAX_PAGES = 8
DELAY = 3

session = requests.Session()
session.headers.update(HEADERS)

robots = RobotFileParser()
robots.set_url(BASE_URL + "/robots.txt")


# 2. Extract products from catalogue page

def scrape_page(html):

    soup = BeautifulSoup(html, "html.parser")
    products = []

    # Extract JSON-LD data
    for script in soup.select(
        'script[type="application/ld+json"]'
    ):

        try:
            data = json.loads(script.get_text())

        except json.JSONDecodeError:
            continue

        if not isinstance(data, dict):
            continue

        if data.get("@type") == "ItemList":

            for entry in data.get("itemListElement", []):

                item = entry.get("item", {})
                offer = item.get("offers", {})
                rating = item.get("aggregateRating", {})
                brand = item.get("brand", {})

                products.append({
                    "product_name": item.get("name"),
                    "brand": brand.get("name") if isinstance(brand, dict) else brand,
                    "gtin": item.get("gtin13"),
                    "price_eur": offer.get("price"),
                    "availability": offer.get("availability", "").split("/")[-1] or None,
                    "rating": rating.get("ratingValue"),
                    "review_count": rating.get("reviewCount"),
                    "product_url": item.get("url"),
                    "image_url": item.get("image"),
                    "website": "LDLC",
                    "extraction_date": date.today().isoformat()
                })

    # Extract HTML when JSON-LD is unavailable
    if not products:

        prices = {}

        blocks = re.split(
            r'data-offer-id="([^"]+)"\]\x27\);',
            html
        )

        for i in range(1, len(blocks), 2):

            product_id = blocks[i]

            match = re.search(
                r'\.price\x27\)\.outerHTML\s*=\s*\x27([^\x27]+)\x27',
                blocks[i + 1]
            )

            if match:

                price_soup = BeautifulSoup(
                    match.group(1),
                    "html.parser"
                )

                price_element = (
                    price_soup.select_one(".new-price")
                    or price_soup
                )

                price = price_element.get_text(strip=True)
                price = re.sub(r"\s+", "", price)
                price = price.replace("€", ".")

                try:
                    prices[product_id] = float(price)

                except ValueError:
                    pass

        # Extract product information
        for item in soup.select("li.pdt-item"):

            name = item.select_one("h3.title-3 a")
            image = item.select_one(".pic img")

            if not name or not name.get("href"):
                continue

            product_id = item.get("data-offer-id")

            # Extract rating
            rating = None

            rating_element = item.select_one(
                ".ratingClient span"
            )

            if rating_element:

                for css_class in rating_element.get(
                    "class", []
                ):

                    match = re.fullmatch(
                        r"star-(\d+)",
                        css_class
                    )

                    if match:

                        score = int(match.group(1))

                        if 1 <= score <= 10:
                            rating = score / 2

            # Extract review count
            review_count = None

            review_element = item.select_one(
                ".ratingClient a"
            )

            if review_element:

                match = re.search(
                    r"([\d\s]+)\s*avis",
                    review_element.get_text(strip=True)
                )

                if match:

                    review_count = int(
                        re.sub(
                            r"\s+",
                            "",
                            match.group(1)
                        )
                    )

            products.append({
                "product_name": name.get_text(strip=True),
                "brand": None,
                "gtin": None,
                "price_eur": prices.get(product_id),
                "availability": None,
                "rating": rating,
                "review_count": review_count,
                "product_url": urljoin(BASE_URL, name["href"]),
                "image_url": image.get("src") if image else None,
                "website": "LDLC",
                "extraction_date": date.today().isoformat()
            })

    # Find next page
    next_page = soup.select_one('link[rel="next"]')

    next_url = None

    if next_page and next_page.get("href"):

        next_url = urljoin(
            BASE_URL,
            next_page["href"]
        )

    return products, next_url


# 3. Scrape all catalogue pages

def scrape_catalogue():

    all_products = []
    visited = set()

    url = START_URL
    access_allowed = True

    for page in range(1, MAX_PAGES + 1):

        if not url or url in visited:
            break

        if not robots.can_fetch(
            HEADERS["User-Agent"],
            url
        ):

            print("Restricted by robots.txt")
            access_allowed = False
            break

        visited.add(url)

        print(f"\nScraping page {page}...")

        try:

            time.sleep(DELAY)

            response = session.get(
                url,
                timeout=30
            )

        except requests.RequestException as error:

            print("Request failed:", error)
            access_allowed = False
            break

        if response.status_code != 200:

            print(
                "Request failed:",
                response.status_code
            )

            access_allowed = False
            break

        products, url = scrape_page(
            response.text
        )

        print("Products extracted:", len(products))

        if not products:
            break

        all_products.extend(products)

    # Remove duplicate products
    unique = {}

    for product in all_products:

        if product["product_url"]:

            unique[
                product["product_url"]
            ] = product

    return list(unique.values()), access_allowed


# 4. Recover missing product information

def recover_details(products):

    required_fields = [
        "price_eur",
        "brand",
        "gtin",
        "availability",
        "rating",
        "review_count"
    ]

    for index, product in enumerate(
        products,
        start=1
    ):

        # Skip products with complete information
        if all(
            product.get(field) not in (None, "")
            for field in required_fields
        ):
            continue

        url = product["product_url"]

        if not robots.can_fetch(
            HEADERS["User-Agent"],
            url
        ):
            continue

        print(
            f"\n[{index}/{len(products)}] "
            f"Recovering: {product['product_name']}"
        )

        try:

            time.sleep(DELAY)

            response = session.get(
                url,
                timeout=30
            )

            # Stop if the website restricts access
            if response.status_code in (403, 429):

                print("Access restricted. Stopping.")
                break

            if response.status_code != 200:
                continue

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            # Recover price from HTML
            price = soup.select_one(
                "#productPriceStock"
            )

            if price and price.get("data-price"):

                product["price_eur"] = float(
                    price["data-price"]
                )

            # Extract JSON-LD product details
            for script in soup.select(
                'script[type="application/ld+json"]'
            ):

                try:
                    data = json.loads(
                        script.get_text()
                    )

                except json.JSONDecodeError:
                    continue

                if not isinstance(data, dict):
                    continue

                if data.get("@type") != "Product":
                    continue

                offer = data.get("offers", {})
                rating = data.get("aggregateRating", {})
                brand = data.get("brand", {})

                # Brand
                if isinstance(brand, dict):

                    if brand.get("name"):
                        product["brand"] = brand["name"]

                elif brand:

                    product["brand"] = brand

                # GTIN
                if data.get("gtin13"):

                    product["gtin"] = data["gtin13"]

                # Price
                if offer.get("price") is not None:

                    product["price_eur"] = float(
                        offer["price"]
                    )

                # Availability
                if offer.get("availability"):

                    product["availability"] = (
                        offer["availability"]
                        .split("/")[-1]
                    )

                # Rating
                if rating.get("ratingValue") is not None:

                    product["rating"] = float(
                        rating["ratingValue"]
                    )

                # Review count
                if rating.get("reviewCount") is not None:

                    product["review_count"] = int(
                        rating["reviewCount"]
                    )

                # No published aggregate rating
                if not rating:

                    if product["rating"] is None:

                        product["rating"] = (
                            "No Rating Published"
                        )

                    if product["review_count"] is None:

                        product["review_count"] = (
                            "Not Published"
                        )

                break

            print("Brand:", product["brand"])
            print("Price:", product["price_eur"])
            print("Availability:", product["availability"])
            print("Rating:", product["rating"])
            print("Reviews:", product["review_count"])

        except (
            requests.RequestException,
            ValueError
        ) as error:

            print("Error:", error)

    return products


# 5. Clean data and handle missing values

def clean_data(products):

    availability_status = {
        "InStock": "In Stock",
        "OutOfStock": "Out of Stock",
        "BackOrder": "Back Order",
        "PreOrder": "Pre Order",
        "LimitedAvailability": "Limited Availability",
        "SoldOut": "Sold Out",
        "Discontinued": "Discontinued",
        "OnlineOnly": "Online Only"
    }

    for product in products:

        # Format availability
        status = product["availability"]

        if status:

            product["availability"] = (
                availability_status.get(
                    status,
                    status
                )
            )

        else:

            product["availability"] = "Unknown"

        # Handle products with confirmed zero reviews
        if str(product["review_count"]) == "0":

            product["review_count"] = 0

            if product["rating"] in (
                None,
                "",
                "No Rating Published"
            ):

                product["rating"] = "No Rating"

        # Handle missing ratings
        if product["rating"] in (None, ""):

            product["rating"] = "Unknown"

        # Handle missing review counts
        if product["review_count"] in (None, ""):

            product["review_count"] = "Unknown"

        # Handle other missing fields
        for field in product:

            if product[field] in (None, ""):

                product[field] = "Not Available"

    return products


# 6. Save data to CSV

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
    print("SCRAPING COMPLETED")
    print("=" * 50)

    print("Total unique products:", len(products))
    print("CSV saved successfully!")
    print("File location:", OUTPUT_FILE)

    # Availability summary
    print("\nAVAILABILITY SUMMARY")

    statuses = {}

    for product in products:

        status = product["availability"]

        statuses[status] = (
            statuses.get(status, 0) + 1
        )

    for status, count in statuses.items():

        print(f"{status}: {count}")

    # Data completeness summary
    print("\nDATA COMPLETENESS")

    missing_values = (
        "Unknown",
        "Not Available",
        "Not Published",
        "No Rating Published"
    )

    for field in products[0]:

        count = sum(
            product[field] not in missing_values
            for product in products
        )

        print(f"{field}: {count}/{len(products)}")


# 7. Main function

def main():

    start_time = time.time()

    try:

        # Verify robots.txt
        robots.read()

        # Extract catalogue products
        products, access_allowed = scrape_catalogue()

        # Recover missing information
        if access_allowed:

            products = recover_details(products)

        # Clean extracted data
        products = clean_data(products)

        # Save CSV inside data folder
        save_csv(products)

        duration = time.time() - start_time

        print(
            f"\nExecution time: "
            f"{duration / 60:.2f} minutes"
        )

    finally:

        session.close()


if __name__ == "__main__":
    main()
