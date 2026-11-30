import json
import sqlite3
from pathlib import Path
from collections import Counter
from database import initialize_database, DB_PATH

BASE = Path(__file__).parent

CATEGORY_MAP = {
    "smartphones": "Electronics",
    "laptops": "Electronics",
    "tablets": "Electronics",
    "mobile-accessories": "Electronics",
    "mens-watches": "Electronics",
    "womens-watches": "Electronics",

    "mens-shirts": "Clothing",
    "mens-shoes": "Clothing",
    "tops": "Clothing",
    "womens-dresses": "Clothing",
    "womens-shoes": "Clothing",
    "womens-bags": "Clothing",
    "sunglasses": "Clothing",

    "groceries": "Food"
}

initialize_database()

with open(BASE / "products.json", encoding="utf-8-sig") as file:
    data = json.load(file)

counts = Counter()

with sqlite3.connect(DB_PATH) as conn:
    columns = [
        row[1] for row in
        conn.execute("PRAGMA table_info(products)")
    ]

    if "subcategory" not in columns:
        conn.execute("""
            ALTER TABLE products
            ADD COLUMN subcategory TEXT DEFAULT 'General'
        """)

    if "image_url" not in columns:
        conn.execute("""
            ALTER TABLE products
            ADD COLUMN image_url TEXT DEFAULT ''
        """)

    if "description" not in columns:
        conn.execute("""
            ALTER TABLE products
            ADD COLUMN description TEXT DEFAULT ''
        """)

    for product in data["products"]:
        subcategory = product["category"]

        if subcategory not in CATEGORY_MAP:
            continue

        category = CATEGORY_MAP[subcategory]
        product_id = 1000 + product["id"]
        price = round(product["price"] * 50, 2)

        conn.execute("""
            INSERT OR IGNORE INTO products
            (id, name, price, category,
             subcategory, image_url, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            product_id,
            product["title"],
            price,
            category,
            subcategory,
            product.get("thumbnail", ""),
            product.get("description", "")
        ))

        counts[category] += 1

    total = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

print("DATASET IMPORT COMPLETED")

for category, count in counts.items():
    print(f"{category}: {count}")

print(f"Dataset products: {sum(counts.values())}")
print(f"Total store products: {total}")
