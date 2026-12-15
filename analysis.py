
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns
import re
import unicodedata
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
CHARTS_DIR = BASE_DIR / "charts"

DATA_DIR.mkdir(exist_ok=True)
CHARTS_DIR.mkdir(exist_ok=True)


# 1. Load and clean datasets
def load_data(filename):

    df = pd.read_csv(DATA_DIR / filename)

    # Remove products without names
    df = df.dropna(subset=["product_name"])

    # Remove refurbished products and bundles
    df = df[~df["product_name"].str.contains(
        r"reconditionn|refurbished|occasion|\s\+\s",
        case=False,
        na=False
    )].copy()

    # Convert numerical columns
    for column in ["price_eur", "rating", "review_count"]:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Remove invalid prices
    df = df[df["price_eur"] > 0]

    # Remove duplicate products
    df = df.drop_duplicates(
        subset=["product_url"]
    )

    return df


# 2. Standardize product names
def normalize_name(name):

    name = name.lower()

    # Remove French accents
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode()

    # Remove unnecessary words
    name = re.sub(r"\bsmartphone\b", "", name)

    # Separate RAM from storage and retain storage
    name = re.sub(
        r"\b\d+\s*(?:go|gb)\s*/\s*(\d+)\s*(?:go|gb)\b",
        r"\1gb",
        name
    )

    # Standardize storage units
    name = re.sub(
        r"(\d+)\s*(go|gb)\b",
        r"\1gb",
        name
    )

    # Standardize model names
    name = re.sub(
        r"note\s*(\d+)",
        r"note \1",
        name
    )

    # Remove explicitly labelled RAM
    name = re.sub(
        r"\b\d+gb\s*ram\b",
        "",
        name
    )

    # Remove unnecessary punctuation
    name = re.sub(
        r"[^a-z0-9+ ]",
        " ",
        name
    )

    # Standardize word order
    return " ".join(sorted(name.split()))


# 3. Match products
def compare_products(ldlc, electro):

    ldlc = ldlc.copy()
    electro = electro.copy()

    ldlc["match_key"] = ldlc["product_name"].apply(
        normalize_name
    )

    electro["match_key"] = electro["product_name"].apply(
        normalize_name
    )

    # Exclude ambiguous matches
    ldlc = ldlc.drop_duplicates(
        subset=["match_key"],
        keep=False
    )

    electro = electro.drop_duplicates(
        subset=["match_key"],
        keep=False
    )

    # Match products from both websites
    comparison = pd.merge(
        ldlc,
        electro,
        on="match_key",
        suffixes=("_ldlc", "_electro")
    )

    # Calculate price differences
    comparison["price_difference"] = (
        comparison["price_eur_ldlc"]
        - comparison["price_eur_electro"]
    ).round(2)

    # Calculate potential savings
    comparison["potential_savings"] = (
        comparison["price_difference"].abs()
    )

    # Identify the cheaper website
    comparison["cheapest_website"] = comparison[
        "price_difference"
    ].apply(
        lambda x: "Electro Depot" if x > 0
        else "LDLC" if x < 0
        else "Same Price"
    )

    # Matches require specification verification
    comparison["match_status"] = "Needs verification"

    comparison = comparison.sort_values(
        "potential_savings",
        ascending=False
    )

    return comparison


# 4. Generate charts
def generate_charts(combined, comparison):

    sns.set_theme(style="whitegrid")

    # Chart 1: Product count
    plt.figure(figsize=(8, 5))

    sns.countplot(
        data=combined,
        x="website"
    )

    plt.title("Number of Smartphones by Website")
    plt.xlabel("Website")
    plt.ylabel("Number of Products")
    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "product_count.png"
    )

    plt.close()

    # Chart 2: Price distribution
    plt.figure(figsize=(9, 5))

    sns.boxplot(
        data=combined,
        x="website",
        y="price_eur"
    )

    plt.title("Smartphone Price Distribution")
    plt.ylabel("Price (EUR)")
    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "price_distribution.png"
    )

    plt.close()

    # Chart 3: Product availability
    plt.figure(figsize=(9, 5))

    sns.countplot(
        data=combined,
        x="website",
        hue="availability"
    )

    plt.title("Smartphone Availability")
    plt.ylabel("Number of Products")
    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "availability.png"
    )

    plt.close()

    # Chart 4: Average price by website
    plt.figure(figsize=(8, 5))

    sns.barplot(
        data=combined,
        x="website",
        y="price_eur",
        errorbar=None
    )

    plt.title("Average Catalogue Price")
    plt.ylabel("Average Price (EUR)")
    plt.tight_layout()

    plt.savefig(
        CHARTS_DIR / "average_price.png"
    )

    plt.close()

    # Chart 5: Candidate product savings
    if not comparison.empty:

        top_products = comparison.head(10)

        plt.figure(figsize=(12, 6))

        sns.barplot(
            data=top_products,
            x="potential_savings",
            y="product_name_ldlc",
            hue="cheapest_website"
        )

        plt.title("Potential Savings - Candidate Matches")
        plt.xlabel("Potential Savings (EUR)")
        plt.ylabel("Smartphone")
        plt.tight_layout()

        plt.savefig(
            CHARTS_DIR / "price_savings.png"
        )

        plt.close()


# 5. Main program
def main():

    # Load original datasets
    ldlc = load_data(
        "ldlc_products_complete.csv"
    )

    electro = load_data(
        "electrodepot_products_final.csv"
    )

    # Standardize website names
    ldlc["website"] = "LDLC"
    electro["website"] = "Electro Depot"

    # Combine both datasets
    combined = pd.concat(
        [ldlc, electro],
        ignore_index=True
    )

    # Compare matching products
    comparison = compare_products(
        ldlc,
        electro
    )

    # Save cleaned datasets inside data folder
    combined.to_csv(
        DATA_DIR / "combined_products.csv",
        index=False
    )

    comparison.to_csv(
        DATA_DIR / "price_comparison.csv",
        index=False
    )

    # Generate visualizations
    generate_charts(
        combined,
        comparison
    )

    # Display results
    print("\n" + "=" * 50)
    print("DATA ANALYSIS COMPLETED")
    print("=" * 50)

    print("LDLC products:", len(ldlc))
    print("Electro Depot products:", len(electro))
    print("Total cleaned products:", len(combined))
    print("Candidate matches:", len(comparison))

    print("\nPRICE STATISTICS")

    print(
        combined.groupby("website")["price_eur"]
        .agg(["min", "max", "mean", "median"])
        .round(2)
    )

    print("\nAVAILABILITY SUMMARY")

    print(pd.crosstab(
        combined["website"],
        combined["availability"]
    ))

    print("\nPRICE COMPARISON")

    print(comparison[[
        "product_name_ldlc",
        "price_eur_ldlc",
        "price_eur_electro",
        "potential_savings",
        "cheapest_website"
    ]].to_string(index=False))

    print("\nCSV files and charts saved successfully.")

    print("\nData folder:", DATA_DIR)
    print("Charts folder:", CHARTS_DIR)


if __name__ == "__main__":
    main()
