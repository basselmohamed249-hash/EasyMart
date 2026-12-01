import re

from contextlib import contextmanager


@contextmanager
def open_database():
    conn = sqlite3.connect(DB_PATH)

    try:
        with conn:
            yield conn
    finally:
        conn.close()


import sqlite3
from pathlib import Path
from models import Electronics, Clothing, Food


import sys
import os
import shutil

RESOURCE_DIR = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "EasyMart"
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    DB_PATH = DATA_DIR / "easymart.db"

    if not DB_PATH.exists():
        template = RESOURCE_DIR / "catalog.db"
        if not template.is_file():
            raise FileNotFoundError("Missing catalog.db")
        shutil.copy2(template, DB_PATH)
else:
    DB_PATH = RESOURCE_DIR / "easymart.db"

    if not DB_PATH.exists():
        template = RESOURCE_DIR / "catalog.db"
        if template.is_file():
            shutil.copy2(template, DB_PATH)



def initialize_database():
    with open_database() as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                category TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT DEFAULT CURRENT_TIMESTAMP,
                address TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                subtotal REAL NOT NULL,
                discount REAL NOT NULL,
                total REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                unit_price REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(id),
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
        """)

        columns = {
            row[1] for row in
            conn.execute("PRAGMA table_info(products)")
        }

        for name, default in [
            ("subcategory", "General"),
            ("image_url", ""),
            ("description", "")
        ]:
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE products ADD COLUMN "
                    f"{name} TEXT DEFAULT '{default}'"
                )

        detail_columns = {
            row[1] for row in
            conn.execute("PRAGMA table_info(order_details)")
        }

        if "quantity_unit" not in detail_columns:
            conn.execute(
                "ALTER TABLE order_details ADD COLUMN "
                "quantity_unit TEXT NOT NULL DEFAULT 'piece'"
            )

        order_columns = {
            row[1] for row in
            conn.execute("PRAGMA table_info(orders)")
        }

        for field in ("customer_name", "mobile_number"):
            if field not in order_columns:
                conn.execute(
                    f"ALTER TABLE orders ADD COLUMN "
                    f"{field} TEXT NOT NULL DEFAULT ''"
                )

        if "display_number" not in order_columns:
            conn.execute(
                "ALTER TABLE orders ADD COLUMN display_number INTEGER"
            )

        used = {
            row[0] for row in conn.execute(
                "SELECT display_number FROM orders "
                "WHERE display_number IS NOT NULL"
            )
        }

        for row in conn.execute(
            "SELECT id FROM orders "
            "WHERE display_number IS NULL ORDER BY id"
        ).fetchall():
            number = 1
            while number in used:
                number += 1

            conn.execute(
                "UPDATE orders SET display_number = ? WHERE id = ?",
                (number, row[0])
            )
            used.add(number)

        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_orders_display_number ON orders(display_number)"
        )

        products = [
            (1, "Wireless Headphones", 1500, "Electronics"),
            (2, "Portable Speaker", 900, "Electronics"),
            (3, "Smart Watch", 2000, "Electronics"),
            (4, "Cotton Hoodie", 850, "Clothing"),
            (5, "Classic T-Shirt", 500, "Clothing"),
            (6, "Denim Jeans", 1000, "Clothing"),
            (7, "Classic Granola", 200, "Food"),
            (8, "Roasted Coffee", 280, "Food"),
            (9, "Chocolate Cookies", 120, "Food")
        ]

        conn.executemany("""
            INSERT OR IGNORE INTO products
            (id, name, price, category)
            VALUES (?, ?, ?, ?)
        """, products)


def get_products():
    classes = {
        "Electronics": Electronics,
        "Clothing": Clothing,
        "Food": Food
    }

    with open_database() as conn:
        rows = conn.execute(
            "SELECT id, name, price, category FROM products"
        ).fetchall()

    return [
        classes[category](pid, name, price)
        for pid, name, price, category in rows
    ]


def save_order(
    cart, address, payment_method,
    customer_name="", mobile_number=""
):
    customer_name = customer_name.strip()
    mobile_number = mobile_number.strip()

    if not customer_name:
        raise ValueError("Full name is required.")

    if len(customer_name) > 100:
        raise ValueError("Name is too long.")

    if not re.fullmatch(r"01[0125][0-9]{8}", mobile_number):
        raise ValueError(
            "Enter a valid Egyptian mobile number (11 digits)."
        )

    address = address.strip()

    if not address:
        raise ValueError("Delivery address is required.")

    if not cart.items:
        raise ValueError("Your cart is empty.")

    if payment_method not in ("Cash on Delivery", "Visa Demo"):
        raise ValueError("Invalid payment method.")

    with open_database() as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute("BEGIN IMMEDIATE")

        used = {
            row[0] for row in conn.execute(
                "SELECT display_number FROM orders"
            )
        }

        number = 1

        while number in used:
            number += 1

        cursor = conn.execute("""
            INSERT INTO orders
            (display_number, customer_name, mobile_number,
             address, payment_method, subtotal, discount, total)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            number,
            customer_name,
            mobile_number,
            address,
            payment_method,
            cart.subtotal(),
            cart.discount(),
            cart.total()
        ))

        order_id = cursor.lastrowid

        for item in cart.items.values():
            product = item["product"]

            conn.execute("""
                INSERT INTO order_details
                (order_id, product_id, product_name,
                 quantity, unit_price, quantity_unit)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                product.id,
                product.name,
                item["quantity"],
                product.get_price_after_discount(),
                "g" if product.sold_by_weight else "piece"
            ))

    return order_id


def get_orders():
    with open_database() as conn:
        conn.row_factory = sqlite3.Row

        return conn.execute("""
            SELECT * FROM orders ORDER BY id DESC
        """).fetchall()


def get_order_details(order_id):
    with open_database() as conn:
        conn.row_factory = sqlite3.Row

        return conn.execute("""
            SELECT * FROM order_details
            WHERE order_id = ?
        """, (order_id,)).fetchall()


def delete_order(order_id):
    with open_database() as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute(
            "DELETE FROM order_details WHERE order_id = ?",
            (order_id,)
        )

        conn.execute(
            "DELETE FROM orders WHERE id = ?",
            (order_id,)
        )


def clear_orders():
    with open_database() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM order_details")
        conn.execute("DELETE FROM orders")


def get_order_number(order_id):
    with open_database() as conn:
        row = conn.execute(
            "SELECT display_number FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()

    if row is None:
        raise ValueError("Order not found.")

    return row[0]
