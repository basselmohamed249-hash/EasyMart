import unittest
import tempfile
import sqlite3
from pathlib import Path

import database
from models import Product, Electronics, Clothing, Food
from cart import Cart


class TestProducts(unittest.TestCase):

    def test_abstraction(self):
        with self.assertRaises(TypeError):
            Product(1, "Test", 100)

    def test_electronics_discount(self):
        p = Electronics(1, "Headphones", 1000)
        self.assertAlmostEqual(p.get_price_after_discount(), 900)

    def test_clothing_discount(self):
        p = Clothing(2, "Shirt", 1000)
        self.assertAlmostEqual(p.get_price_after_discount(), 800)

    def test_food_discount(self):
        p = Food(3, "Coffee", 1000)
        self.assertAlmostEqual(p.get_price_after_discount(), 950)

    def test_inheritance(self):
        self.assertIsInstance(Electronics(1, "Test", 100), Product)
        self.assertIsInstance(Clothing(2, "Test", 100), Product)
        self.assertIsInstance(Food(3, "Test", 100), Product)

    def test_encapsulation(self):
        p = Electronics(1, "Headphones", 1000)
        self.assertEqual(p.id, 1)
        self.assertEqual(p.name, "Headphones")
        self.assertEqual(p.price, 1000)

    def test_polymorphism(self):
        products = [
            Electronics(1, "A", 100),
            Clothing(2, "B", 100),
            Food(3, "C", 100)
        ]

        prices = [
            p.get_price_after_discount()
            for p in products
        ]

        self.assertEqual(prices, [90, 80, 95])


class TestCart(unittest.TestCase):

    def setUp(self):
        self.cart = Cart()
        self.product = Electronics(1, "Headphones", 1000)

    def test_empty_cart(self):
        self.assertEqual(self.cart.count(), 0)
        self.assertEqual(self.cart.total(), 0)

    def test_add_product(self):
        self.cart.add(self.product)
        self.assertEqual(self.cart.count(), 1)

    def test_add_same_product(self):
        self.cart.add(self.product)
        self.cart.add(self.product)
        self.assertEqual(self.cart.count(), 2)

    def test_remove_product(self):
        self.cart.add(self.product)
        self.cart.remove(self.product.id)
        self.assertEqual(self.cart.count(), 0)

    def test_update_quantity(self):
        self.cart.add(self.product)
        self.cart.update_quantity(self.product.id, 3)
        self.assertEqual(self.cart.count(), 3)

    def test_zero_quantity(self):
        self.cart.add(self.product)
        self.cart.update_quantity(self.product.id, 0)
        self.assertEqual(self.cart.count(), 0)

    def test_subtotal(self):
        self.cart.add(self.product)
        self.assertAlmostEqual(self.cart.subtotal(), 1000)

    def test_total(self):
        self.cart.add(self.product)
        self.assertAlmostEqual(self.cart.total(), 900)

    def test_discount(self):
        self.cart.add(self.product)
        self.assertAlmostEqual(self.cart.discount(), 100)

    def test_multiple_products(self):
        self.cart.add(self.product)
        self.cart.add(Clothing(2, "Shirt", 500))
        self.assertAlmostEqual(self.cart.total(), 1300)

    def test_clear_cart(self):
        self.cart.add(self.product)
        self.cart.clear()
        self.assertEqual(self.cart.count(), 0)


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        original_path = database.DB_PATH
        self.addCleanup(
            setattr, database, "DB_PATH", original_path
        )

        database.DB_PATH = Path(self.temp.name) / "test.db"

        database.initialize_database()

        self.cart = Cart()
        self.product = database.get_products()[0]
        self.cart.add(self.product)

    def create_order(self):
        return database.save_order(
            self.cart,
            "Test Address",
            "Cash on Delivery", "Test Customer", "01012345678"
        )

    def test_products_exist(self):
        self.assertGreater(len(database.get_products()), 0)

    def test_save_order(self):
        order_id = self.create_order()
        self.assertGreater(order_id, 0)

    def test_get_orders(self):
        self.create_order()
        self.assertEqual(len(database.get_orders()), 1)

    def test_order_details(self):
        order_id = self.create_order()
        details = database.get_order_details(order_id)

        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]["quantity"], 1)

    def test_order_total(self):
        self.create_order()
        order = database.get_orders()[0]

        self.assertAlmostEqual(
            order["total"], self.cart.total()
        )

    def test_empty_cart_rejected(self):
        with self.assertRaises(ValueError):
            database.save_order(
                Cart(), "Test Address", "Cash on Delivery", "Test Customer", "01012345678"
            )

    def test_empty_address_rejected(self):
        with self.assertRaises(ValueError):
            database.save_order(
                self.cart, "", "Cash on Delivery", "Test Customer", "01012345678"
            )

    def test_invalid_payment_rejected(self):
        with self.assertRaises(ValueError):
            database.save_order(
                self.cart, "Test Address", "Invalid", "Test Customer", "01012345678"
            )

    def test_visa_demo(self):
        order_id = database.save_order(
            self.cart, "Test Address", "Visa Demo", "Test Customer", "01012345678"
        )
        self.assertGreater(order_id, 0)

    def test_delete_order(self):
        order_id = self.create_order()
        database.delete_order(order_id)

        self.assertEqual(len(database.get_orders()), 0)
        self.assertEqual(
            len(database.get_order_details(order_id)), 0
        )

    def test_delete_only_selected_order(self):
        first = self.create_order()
        second = self.create_order()

        database.delete_order(first)

        orders = database.get_orders()

        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]["id"], second)

    def test_clear_all_orders(self):
        self.create_order()
        self.create_order()

        database.clear_orders()

        self.assertEqual(len(database.get_orders()), 0)

        with database.open_database() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM order_details"
            ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_clear_orders_preserves_products(self):
        before = len(database.get_products())

        self.create_order()
        database.clear_orders()

        self.assertEqual(
            len(database.get_products()), before
        )



    def test_customer_information(self):
        self.create_order()
        order = database.get_orders()[0]
        self.assertEqual(
            order["customer_name"], "Test Customer"
        )
        self.assertEqual(
            order["mobile_number"], "01012345678"
        )

    def test_missing_customer_name(self):
        with self.assertRaises(ValueError):
            database.save_order(
                self.cart, "Test Address",
                "Cash on Delivery", "", "01012345678"
            )

    def test_missing_mobile_number(self):
        with self.assertRaises(ValueError):
            database.save_order(
                self.cart, "Test Address",
                "Cash on Delivery", "Test Customer", ""
            )

    def test_invalid_mobile_number(self):
        for mobile in ("123", "01912345678", "abcdefghijk"):
            with self.subTest(mobile=mobile):
                with self.assertRaises(ValueError):
                    database.save_order(
                        self.cart, "Test Address",
                        "Cash on Delivery",
                        "Test Customer", mobile
                    )

    def test_reuse_order_number(self):
        first = self.create_order()
        second = self.create_order()
        third = self.create_order()

        database.delete_order(second)
        new_order = self.create_order()

        self.assertEqual(
            database.get_order_number(new_order), 2
        )
        self.assertEqual(
            database.get_order_number(third), 3
        )

    def test_reset_order_number(self):
        self.create_order()
        database.clear_orders()

        order_id = self.create_order()

        self.assertEqual(
            database.get_order_number(order_id), 1
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
