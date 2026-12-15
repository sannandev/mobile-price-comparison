
# MobileCompare

## Web Scraping Project – ESILV

**Academic Year:** 2026–2027  
**Course:** Web Scraping  
**Student:** Sannan Sarwar DEV  

---

## 1. Project Overview

MobileCompare is a smartphone price comparison application
that collects and analyzes product information from two
French online retailers:

- LDLC
- Electro Dépôt

The application allows users to explore smartphone listings
and compare prices, ratings and product availability through
an interactive HTML dashboard.

## 2. Motivation

Smartphone prices vary across online retailers.
Manually visiting multiple websites to compare products
can be time-consuming.

The objective of this project is to automate data collection,
identify comparable smartphone listings and help users
discover potential savings through a single interface.

## 3. Selected Websites

### LDLC

https://www.ldlc.com/

LDLC was selected because it offers a large catalogue of
smartphones with detailed product information.

### Electro Dépôt

https://www.electrodepot.fr/

Electro Dépôt was selected because it offers smartphones
at competitive prices, providing an interesting comparison
with LDLC.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Scraping and data processing |
| Requests | HTTP requests |
| BeautifulSoup | HTML parsing |
| JSON | Structured data extraction |
| Regular Expressions | Price extraction and normalization |
| Pandas | Data cleaning and analysis |
| Matplotlib | Data visualization |
| Seaborn | Statistical charts |
| CSV | Data storage |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Search, filtering and sorting |
| Docker | Application containerization |

## 5. Scraping Strategy

Both websites are scraped using Requests and BeautifulSoup.

### LDLC

- Extract structured JSON-LD data.
- Parse HTML using CSS selectors.
- Extract embedded prices using regular expressions.
- Navigate catalogue pages using pagination.
- Recover missing information from product detail pages.
- Remove duplicate product URLs.

### Electro Dépôt

- Parse HTML using BeautifulSoup.
- Extract embedded JSON from data-vue-props.
- Extract product attributes and availability.
- Navigate catalogue pages using pagination.
- Remove duplicate product URLs.

Selenium was not required because the necessary product
information was accessible through HTML and embedded data.

## 6. Extracted Data

The following attributes are collected when available:

- Product name
- Brand
- GTIN
- Price in EUR
- Availability
- Rating
- Number of reviews
- Product URL
- Image URL
- Retailer name
- Extraction date

## 7. Data Storage

CSV files are used for data storage because they are
lightweight, portable and easy to process with Pandas.

A separate database server is not required for the
current project size.

Raw and processed datasets are stored in the data folder.

## 8. Data Cleaning and Product Matching

The data processing pipeline includes:

- Removing products without names.
- Filtering identifiable refurbished products and bundles.
- Removing duplicate product URLs.
- Converting numerical values.
- Removing invalid prices.
- Normalizing product names.
- Removing accents and unnecessary punctuation.
- Standardizing storage units.
- Normalizing model names.
- Excluding ambiguous product matches.
- Calculating price differences and potential savings.

Products are matched using normalized product names.

These matches are considered candidate matches because
complete product specifications and GTIN information
are not available for every product.

## 9. Project Results

| Metric | Result |
|---|---:|
| Raw LDLC listings | 362 |
| Raw Electro Dépôt listings | 65 |
| Total raw listings | 427 |
| Cleaned LDLC listings | 354 |
| Cleaned Electro Dépôt listings | 51 |
| Total cleaned listings | 405 |
| Candidate product matches | 23 |
| Generated charts | 5 |

Among the 23 candidate matches:

- Electro Dépôt had a lower listed price in 22 cases.
- LDLC had a lower listed price in 1 case.
- The maximum potential price difference was EUR 80.96.

These results represent the collected dataset and do not
necessarily reflect the entire market or current prices.

## 10. Data Visualization

The following charts are generated using Matplotlib
and Seaborn:

1. Number of products by retailer.
2. Smartphone price distribution.
3. Product availability.
4. Average catalogue price.
5. Potential savings for candidate matches.

All visualizations are stored in the charts folder.

Average catalogue prices should not be interpreted as
direct like-for-like price comparisons because the
retailers offer different product selections.

## 11. Interactive Dashboard

The MobileCompare dashboard provides:

- Product search.
- Brand and retailer filtering.
- Availability filtering.
- Sorting by price, name or price difference.
- Saved phones stored in the browser.
- Side-by-side price comparisons.
- Product images.
- Ratings and review counts.
- Direct links to retailer product pages.
- Highlighting of lower listed prices.

The dashboard is generated as a standalone HTML file
with embedded product data using `dashboard.template`.

It can be opened directly in a browser without
installing Streamlit or running a Python server.

External product images require an internet connection.

## 12. Project Structure

    MobileCompare/
    |
    |-- scrapers/
    |   |-- ldlc_scraper.py
    |   |-- electrodepot_scraper.py
    |
    |-- data/
    |   |-- ldlc_products_complete.csv
    |   |-- electrodepot_products_final.csv
    |   |-- combined_products.csv
    |   |-- price_comparison.csv
    |
    |-- charts/
    |   |-- product_count.png
    |   |-- price_distribution.png
    |   |-- availability.png
    |   |-- average_price.png
    |   |-- price_savings.png
    |
    |-- analysis.py
    |-- generate_dashboard.py
    |-- index.html
    |-- requirements.txt
    |-- Dockerfile
    |-- .dockerignore
    |-- README.md

## 13. Running the Project

### Option 1: Open the HTML Dashboard

Open index.html directly in a web browser.

No installation is required to view the existing dashboard.

### Option 2: Run with Docker

Docker Desktop must be installed and running.

Build the Docker image:

    docker build -t mobilecompare .

Run the Docker container:

    docker run --rm --name mobilecompare -p 127.0.0.1:8000:8000 mobilecompare

Open the following address in a browser:

    http://localhost:8000

Stop the container using Ctrl+C.

### Option 3: Run Locally with Python

Install the required dependencies:

    pip install -r requirements.txt

Process the existing datasets:

    python analysis.py

Regenerate the HTML dashboard:

    python generate_dashboard.py

Open index.html in a web browser.

The existing datasets are included, so scraping does
not need to be repeated to demonstrate the project.

## 14. Dockerization

The project uses a Python 3.12 slim Docker image.

The Dockerfile installs the required Python libraries,
copies the project files and starts an HTTP server
on port 8000.

The .dockerignore file excludes unnecessary local
files, virtual environments and temporary files.

Docker provides an isolated and portable environment
for running the project.

## 15. Challenges and Limitations

The main challenges encountered were:

- Different website structures.
- Missing product attributes.
- Prices stored in embedded JavaScript.
- Inconsistent smartphone naming conventions.
- Missing GTIN information.
- Incomplete product availability information.
- Website access restrictions.

LDLC restricted access during product detail extraction.
The scraper stopped further requests and preserved the
data already collected.

Product matching is based on normalized names rather
than fully verified technical specifications.

Prices and availability represent a snapshot of the
extraction date. Shipping costs are not included.

## 16. Responsible Web Scraping

The project implements:

- robots.txt checks.
- A descriptive User-Agent.
- Delays between requests.
- Request timeouts.
- Duplicate removal.
- Handling of restricted access.
- No collection of personal customer information.

The project was developed for academic purposes.

Website terms and permissions must be verified before
repeating large-scale collection or publicly
redistributing the collected data.

## 17. Future Improvements

Possible improvements include:

- GTIN-based product matching.
- Improved product specification verification.
- Additional retailers.
- Historical price tracking.
- Price change notifications.
- Database integration.
- Improved product condition classification.

## 18. Conclusion

MobileCompare demonstrates a complete web scraping
and data analysis pipeline, from website data extraction
to cleaning, storage, product matching, visualization
and dashboard development.

The project combines multiple scraping techniques
with practical data analysis and Docker containerization
to provide a portable smartphone price comparison
application.
