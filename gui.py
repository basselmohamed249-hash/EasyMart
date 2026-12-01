from database import get_order_number
from theme import Theme
from database import delete_order, clear_orders
import customtkinter as ctk
from dialogs import MessageBox as messagebox, Toast
from pathlib import Path
import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from database import DB_PATH, open_database
from PIL import Image
from cart import Cart
from database import (
    get_products, save_order,
    get_orders, get_order_details
)

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

ctk.ThemeManager.theme["CTkOptionMenu"].update({
    "fg_color": Theme.PRIMARY,
    "button_color": Theme.PRIMARY_HOVER,
    "button_hover_color": Theme.NAVY
})

ctk.ThemeManager.theme["CTkComboBox"].update({
    "button_color": Theme.PRIMARY,
    "button_hover_color": Theme.PRIMARY_HOVER
})

NAVY = Theme.NAVY
BG = Theme.BG
WHITE = Theme.WHITE
GRAY = Theme.GRAY
GREEN = Theme.SUCCESS
BORDER = Theme.BORDER

ASSETS = Path(__file__).parent / "assets"


def money(value):
    return f"{value:,.2f} EGP"


def format_quantity(quantity, unit):
    if unit == "g":
        if quantity >= 1000:
            return f"{quantity / 1000:g} kg"
        return f"{quantity} g"
    return f"{quantity} pcs"


class EasyMart(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("EasyMart - Shop Made Simple")
        self.geometry("1280x800")
        self.minsize(950, 650)
        self.configure(fg_color=BG)

        self.cart = Cart()
        self.products = get_products()
        self.category = "All"
        self.images = {}
        self.page = 0
        self.page_size = 12
        self.search_job = None
        self.subcategory = "All"
        self.sort_mode = "Default"

        with open_database() as conn:
            self.metadata = {
                row[0]: row[1]
                for row in conn.execute(
                    "SELECT id, subcategory FROM products"
                )
            }

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(
            self, width=220,
            corner_radius=0, fg_color=Theme.NAVY
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.content = ctk.CTkFrame(
            self, fg_color=BG, corner_radius=0
        )
        self.content.grid(row=0, column=1, sticky="nsew")

        logo = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )
        logo.pack(pady=(35, 0))

        self.label(
            logo, "Easy", 30, WHITE, True
        ).pack(side="left")

        self.label(
            logo, "Mart", 30, "#34D399", True
        ).pack(side="left")

        self.label(
            self.sidebar, "Shop Made Simple", 12, Theme.SIDEBAR_TEXT
        ).pack(pady=(0, 40))

        self.nav_buttons = {}

        for name, command in [
            ("Products", self.show_products),
            ("Shopping Cart", self.show_cart),
            ("Order History", self.show_orders)
        ]:
            button = self.button(
                self.sidebar, name, command
            )
            button.pack(fill="x", padx=15, pady=6)
            self.nav_buttons[name] = button



        self.show_products()

    def label(self, parent, text, size=14,
              color=NAVY, bold=False):
        return ctk.CTkLabel(
            parent,
            text=text,
            text_color=color,
            font=("Segoe UI", size,
                  "bold" if bold else "normal")
        )

    def button(self, parent, text, command):
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            fg_color=Theme.PRIMARY,
            hover_color=Theme.PRIMARY_HOVER,
            height=38,
            corner_radius=8,
            font=("Segoe UI", 13)
        )

    def card(self, parent):
        return ctk.CTkFrame(
            parent,
            fg_color=WHITE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )

    def refresh_cart_count(self):
        self.nav_buttons["Shopping Cart"].configure(
            text=f"Shopping Cart ({self.cart.count()})"
        )

    def clear_page(self, title, subtitle, active):
        if self.search_job is not None:
            self.after_cancel(self.search_job)
            self.search_job = None
        for widget in self.content.winfo_children():
            widget.destroy()

        for name, button in self.nav_buttons.items():
            button.configure(
                fg_color=Theme.PRIMARY if name == active else "transparent",
                text_color=WHITE if name == active else Theme.SIDEBAR_TEXT,
                hover_color=Theme.PRIMARY_HOVER if name == active else "#294A75"
            )

        self.refresh_cart_count()

        header = ctk.CTkFrame(
            self.content, fg_color="transparent"
        )
        header.pack(fill="x", padx=30, pady=(25, 15))

        self.label(
            header, title, 30, NAVY, True
        ).pack(anchor="w")

        self.label(
            header, subtitle, 14, GRAY
        ).pack(anchor="w")

    def show_products(self):
        self.clear_page(
            "Discover Products",
            "Find everything you need in one place.",
            "Products"
        )

        self.category = "All"
        self.page = 0
        self.subcategory = "All"
        self.sort_mode = "Default"

        self.search = ctk.CTkEntry(
            self.content,
            placeholder_text="Search products...",
            height=42,
            fg_color=WHITE,
            border_color=BORDER
        )
        self.search.pack(fill="x", padx=30, pady=8)
        self.search.bind(
            "<KeyRelease>",
            lambda event: self.schedule_search()
        )

        filters = ctk.CTkFrame(
            self.content, fg_color="transparent"
        )
        filters.pack(fill="x", padx=30, pady=10)

        for category in [
            "All", "Electronics", "Clothing", "Food"
        ]:
            self.button(
                filters, category,
                lambda c=category: self.set_category(c)
            ).pack(side="left", padx=(0, 10))

        options = ctk.CTkFrame(
            self.content, fg_color="transparent"
        )
        options.pack(fill="x", padx=30, pady=5)

        self.submenu = ctk.CTkOptionMenu(
            options,
            values=["All"],
            command=self.set_subcategory
        )
        self.submenu.pack(side="left", padx=(0, 10))

        self.sortmenu = ctk.CTkOptionMenu(
            options,
            values=[
                "Default",
                "Price: Low to High",
                "Price: High to Low",
                "Name: A-Z"
            ],
            command=self.set_sort
        )
        self.sortmenu.pack(side="right")

        self.pagination = ctk.CTkFrame(
            self.content, fg_color="transparent"
        )
        self.pagination.pack(
            side="bottom", fill="x", padx=30, pady=12
        )

        self.prev_button = self.button(
            self.pagination, "Previous",
            lambda: self.change_page(-1)
        )
        self.prev_button.pack(side="left")

        self.next_button = self.button(
            self.pagination, "Next",
            lambda: self.change_page(1)
        )
        self.next_button.pack(side="right")

        self.page_label = self.label(
            self.pagination, "", 14, GRAY
        )
        self.page_label.pack(expand=True)

        self.update_subcategories()

        self.product_grid = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        self.product_grid.pack(
            fill="both", expand=True, padx=20, pady=10
        )

        for column in range(3):
            self.product_grid.grid_columnconfigure(
                column, weight=1
            )

        self.render_products()

    def set_category(self, category):
        self.category = category
        self.page = 0
        self.update_subcategories()
        self.render_products()

    def update_subcategories(self):
        categories = sorted({
            self.metadata.get(p.id) or "General"
            for p in self.products
            if self.category == "All"
            or type(p).__name__ == self.category
        })

        self.subcategory = "All"
        self.submenu.configure(
            values=["All"] + categories
        )
        self.submenu.set("All")

    def set_subcategory(self, value):
        self.subcategory = value
        self.page = 0
        self.render_products()

    def set_sort(self, value):
        self.sort_mode = value
        self.page = 0
        self.render_products()

    def schedule_search(self):
        if self.search_job is not None:
            self.after_cancel(self.search_job)

        self.search_job = self.after(
            300, self.apply_search
        )

    def apply_search(self):
        self.search_job = None
        self.page = 0
        self.render_products()

    def change_page(self, direction):
        self.page = max(0, self.page + direction)
        self.render_products()

    def render_products(self):
        canvas = self.product_grid._parent_canvas
        canvas.yview_moveto(0)
        canvas.after_idle(
            lambda: canvas.yview_moveto(0)
            if canvas.winfo_exists() else None
        )

        for widget in self.product_grid.winfo_children():
            widget.destroy()

        search = self.search.get().lower()

        products = [
            p for p in self.products
            if search in p.name.lower()
            and (
                self.category == "All"
                or type(p).__name__ == self.category
            )
        ]

        if self.subcategory != "All":
            products = [
                p for p in products
                if (self.metadata.get(p.id) or "General")
                == self.subcategory
            ]

        if self.sort_mode == "Price: Low to High":
            products.sort(
                key=lambda p: p.get_price_after_discount()
            )
        elif self.sort_mode == "Price: High to Low":
            products.sort(
                key=lambda p: p.get_price_after_discount(),
                reverse=True
            )
        elif self.sort_mode == "Name: A-Z":
            products.sort(key=lambda p: p.name.lower())

        total = len(products)
        pages = max(
            1, (total + self.page_size - 1)
            // self.page_size
        )

        self.page = min(self.page, pages - 1)

        self.page_label.configure(
            text=f"Page {self.page + 1} of {pages} | {total} products"
        )

        self.prev_button.configure(
            state="normal" if self.page > 0 else "disabled"
        )
        self.next_button.configure(
            state="normal"
            if self.page < pages - 1 else "disabled"
        )

        start = self.page * self.page_size
        products = products[start:start + self.page_size]

        if not products:
            self.label(
                self.product_grid,
                "No products found.", 18, GRAY
            ).grid(row=0, column=0, pady=40)
            return

        for index, product in enumerate(products):
            card = self.card(self.product_grid)
            card.grid(
                row=index // 3,
                column=index % 3,
                padx=8, pady=8, sticky="nsew"
            )

            image_path = ASSETS / f"{product.id}.png"

            if image_path.exists():
                if product.id not in self.images:
                    self.images[product.id] = ctk.CTkImage(
                        light_image=Image.open(image_path),
                        size=(150, 110)
                    )

                ctk.CTkLabel(
                    card, text="",
                    image=self.images[product.id]
                ).pack(pady=15)
            else:
                placeholder = ctk.CTkFrame(
                    card, height=110, fg_color=BG
                )
                placeholder.pack(
                    fill="x", padx=15, pady=15
                )
                placeholder.pack_propagate(False)

                self.label(
                    placeholder,
                    type(product).__name__,
                    18, GRAY, True
                ).pack(expand=True)

            category = type(product).__name__
            discount = {
                "Electronics": 10,
                "Clothing": 20,
                "Food": 5
            }[category]

            self.label(
                card, f"{category} | {discount}% OFF",
                12, GREEN
            ).pack(anchor="w", padx=15)

            self.label(
                card, product.name, 15, NAVY, True
            ).pack(anchor="w", padx=15, pady=5)

            self.label(
                card, money(product.price) + "/" + product.unit, 12, GRAY
            ).pack(anchor="w", padx=15)

            self.label(
                card,
                money(product.get_price_after_discount()) + "/" + product.unit,
                20, NAVY, True
            ).pack(anchor="w", padx=15)

            self.button(
                card, "Select Weight" if product.sold_by_weight else "Add to Cart",
                lambda p=product: self.add_product(p)
            ).pack(fill="x", padx=15, pady=15)

    def add_product(self, product):
        if product.sold_by_weight:
            self.select_weight(product)
            return

        self.cart.add(product)
        self.refresh_cart_count()
        Toast.show(self, product.name)

    def select_weight(self, product, current=None):
        window = ctk.CTkToplevel(self)
        window.title("Select Weight")
        window.geometry("420x540")
        window.configure(fg_color=BG)
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()

        self.label(
            window, product.name, 24, NAVY, True
        ).pack(pady=(25, 10))

        self.label(
            window,
            money(product.get_price_after_discount()) + "/kg",
            18, GREEN, True
        ).pack(pady=5)

        unit = ctk.StringVar(value="kg")
        weight = ctk.StringVar(
            value=str(current / 1000) if current else "0"
        )

        self.label(window, "Enter Weight").pack(pady=(15, 5))

        ctk.CTkEntry(
            window, textvariable=weight, height=42
        ).pack(fill="x", padx=30, pady=5)

        ctk.CTkSegmentedButton(
            window, values=["g", "kg"],
            variable=unit
        ).pack(pady=10)

        def grams():
            try:
                value = Decimal(weight.get().strip())

                if not value.is_finite() or value <= 0:
                    raise ValueError()

                if unit.get() == "kg":
                    value *= 1000

                if value > 100000 or value != value.to_integral_value():
                    raise ValueError()

                return int(value)
            except (InvalidOperation, ValueError):
                raise ValueError(
                    "Enter a valid weight from 1g to 100kg."
                )

        def preset(value):
            try:
                existing = Decimal(weight.get().strip() or "0")
                if not existing.is_finite() or existing < 0:
                    raise ValueError()
            except (InvalidOperation, ValueError):
                existing = Decimal(0)

            increment = Decimal(value)

            if unit.get() == "kg":
                increment /= Decimal(1000)

            weight.set(format(existing + increment, "f"))

        options = ctk.CTkFrame(window, fg_color="transparent")
        options.pack(pady=10)

        for label, value in [
            ("+250g", 250), ("+500g", 500), ("+1kg", 1000)
        ]:
            ctk.CTkButton(
                options, text=label, width=95,
                command=lambda v=value: preset(v)
            ).pack(side="left", padx=4)

        ctk.CTkButton(
            window,
            text="Reset Weight",
            fg_color=Theme.DANGER,
            hover_color=Theme.DANGER_HOVER,
            command=lambda: weight.set("0")
        ).pack(pady=5)

        price_label = self.label(
            window, "", 22, GREEN, True
        )
        price_label.pack(pady=15)

        def refresh(*args):
            try:
                price_label.configure(
                    text=money(product.calculate_price(grams()))
                )
            except ValueError:
                price_label.configure(text="Invalid weight")

        weight.trace_add("write", refresh)
        previous_unit = unit.get()

        def convert_unit(*args):
            nonlocal previous_unit

            new_unit = unit.get()

            if new_unit == previous_unit:
                return

            try:
                value = Decimal(weight.get().strip())

                if not value.is_finite():
                    raise ValueError()

                if previous_unit == "kg" and new_unit == "g":
                    value *= Decimal(1000)

                elif previous_unit == "g" and new_unit == "kg":
                    value /= Decimal(1000)

                weight.set(format(value, "f"))

            except (InvalidOperation, ValueError):
                weight.set("0")

            previous_unit = new_unit
            refresh()

        unit.trace_add("write", convert_unit)

        def confirm():
            try:
                quantity = grams()
            except ValueError as error:
                messagebox.showerror(
                    "Invalid Weight", str(error), parent=window
                )
                return

            if current is None:
                self.cart.add(product, quantity)
            else:
                self.cart.update_quantity(product.id, quantity)

            window.destroy()
            self.refresh_cart_count()

            if current is not None:
                self.show_cart()
            else:
                Toast.show(self, product.name)

        self.button(
            window,
            "Update Weight" if current is not None else "Add to Cart",
            confirm
        ).pack(fill="x", padx=30, pady=10)

        self.button(
            window, "Cancel", window.destroy
        ).pack(fill="x", padx=30, pady=5)

        refresh()

    def summary(self, parent):
        frame = self.card(parent)
        frame.pack(fill="x", padx=30, pady=10)

        for text, value in [
            ("Subtotal", self.cart.subtotal()),
            ("Discount", self.cart.discount()),
            ("Total", self.cart.total())
        ]:
            row = ctk.CTkFrame(
                frame, fg_color="transparent"
            )
            row.pack(fill="x", padx=20, pady=8)

            self.label(
                row, text, 16, NAVY, text == "Total"
            ).pack(side="left")

            self.label(
                row, money(value), 16,
                GREEN if text == "Discount" else NAVY,
                text == "Total"
            ).pack(side="right")

    def show_cart(self):
        self.clear_page(
            "Shopping Cart",
            "Review your selected products.",
            "Shopping Cart"
        )

        if not self.cart.items:
            self.label(
                self.content, "Your cart is empty.",
                24, GRAY
            ).pack(pady=60)

            self.button(
                self.content, "Start Shopping",
                self.show_products
            ).pack()
            return

        items = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        items.pack(
            fill="both", expand=True, padx=30, pady=10
        )

        for item in self.cart.items.values():
            product = item["product"]
            quantity = item["quantity"]

            row = self.card(items)
            row.pack(fill="x", pady=6)

            self.label(
                row, product.name, 16, NAVY, True
            ).pack(side="left", padx=15, pady=20)

            self.button(
                row, "Remove",
                lambda p=product: self.remove_product(p.id)
            ).pack(side="right", padx=10)

            self.label(
                row,
                money(product.calculate_price(quantity)),
                15, NAVY, True
            ).pack(side="right", padx=15)

            if product.sold_by_weight:
                self.button(
                    row, "Edit Weight",
                    lambda p=product, q=quantity:
                        self.select_weight(p, q)
                ).pack(side="right", padx=5)

                self.label(
                    row, format_quantity(quantity, "g")
                ).pack(side="right", padx=5)

            else:
                ctk.CTkButton(
                    row, text="+", width=32,
                    command=lambda p=product, q=quantity:
                        self.change_quantity(p.id, q + 1)
                ).pack(side="right", padx=5)

                self.label(
                    row, str(quantity)
                ).pack(side="right", padx=5)

                ctk.CTkButton(
                    row, text="-", width=32,
                    command=lambda p=product, q=quantity:
                        self.change_quantity(p.id, q - 1)
                ).pack(side="right", padx=5)

        self.summary(self.content)

        self.button(
            self.content, "Proceed to Checkout",
            self.show_checkout
        ).pack(fill="x", padx=30, pady=10)

        self.button(
            self.content, "Continue Shopping",
            self.show_products
        ).pack(fill="x", padx=30, pady=(0, 20))

    def change_quantity(self, product_id, quantity):
        self.cart.update_quantity(product_id, quantity)
        self.show_cart()

    def remove_product(self, product_id):
        self.cart.remove(product_id)
        self.show_cart()

    def show_checkout(self):
        if not self.cart.items:
            self.show_cart()
            return

        self.clear_page(
            "Checkout",
            "Complete your order.",
            "Shopping Cart"
        )

        checkout_area = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent"
        )
        checkout_area.pack(fill="both", expand=True)

        form = self.card(checkout_area)
        form.pack(fill="x", padx=30, pady=10)

        self.label(
            form, "Customer Information", 20, NAVY, True
        ).pack(anchor="w", padx=20, pady=(20, 10))

        self.label(
            form, "Full Name *", 14, NAVY, True
        ).pack(anchor="w", padx=20, pady=(5, 3))

        self.customer_name = ctk.CTkEntry(
            form,
            height=42,
            placeholder_text="Enter your full name",
            border_color=BORDER
        )
        self.customer_name.pack(fill="x", padx=20, pady=5)

        self.label(
            form, "Mobile Number *", 14, NAVY, True
        ).pack(anchor="w", padx=20, pady=(10, 3))

        self.mobile_number = ctk.CTkEntry(
            form,
            height=42,
            placeholder_text="01XXXXXXXXX",
            border_color=BORDER
        )
        self.mobile_number.pack(fill="x", padx=20, pady=5)

        self.label(
            form, "Delivery Address *", 18, NAVY, True
        ).pack(anchor="w", padx=20, pady=(20, 8))

        self.address = ctk.CTkTextbox(
            form, height=80,
            border_width=1, border_color=BORDER
        )
        self.address.pack(fill="x", padx=20, pady=5)

        self.label(
            form, "Payment Method", 18, NAVY, True
        ).pack(anchor="w", padx=20, pady=(20, 10))

        self.payment = ctk.StringVar(
            value="Cash on Delivery"
        )

        for method in ["Cash on Delivery", "Visa Demo"]:
            ctk.CTkRadioButton(
                form, text=method,
                variable=self.payment, value=method
            ).pack(anchor="w", padx=20, pady=8)

        self.label(
            form,
            "Visa is simulated. No real payment is processed.",
            12, GRAY
        ).pack(anchor="w", padx=20, pady=(5, 20))

        self.summary(checkout_area)

        self.button(
            checkout_area, "Place Order",
            self.place_order
        ).pack(fill="x", padx=30, pady=10)

        self.button(
            checkout_area, "Back to Cart",
            self.show_cart
        ).pack(fill="x", padx=30, pady=5)

    def place_order(self):
        try:
            order_id = save_order(
                self.cart,
                self.address.get("1.0", "end").strip(),
                self.payment.get(),
                customer_name=self.customer_name.get(),
                mobile_number=self.mobile_number.get()
            )
        except Exception as error:
            messagebox.showerror(
                "Checkout Error", str(error), parent=self
            )
            return

        self.cart.clear()
        self.refresh_cart_count()

        messagebox.showinfo(
            "Order Confirmed",
            f"Your order #EM-{get_order_number(order_id):04d} "
            "has been placed successfully!", parent=self
        )

        self.show_orders()

    def show_orders(self):
        self.clear_page(
            "Order History",
            "All your orders in one place.",
            "Order History"
        )

        orders = get_orders()

        self.label(
            self.content,
            f"Total Orders: {len(orders)}",
            15, GREEN, True
        ).pack(side="bottom", pady=(10, 20))

        if orders:
            ctk.CTkButton(
                self.content,
                text="Clear All Orders",
                fg_color=Theme.DANGER,
                hover_color=Theme.DANGER_HOVER,
                command=self.confirm_clear_orders
            ).pack(anchor="e", padx=30, pady=10)

        if not orders:
            self.label(
                self.content, "No orders yet.",
                24, GRAY
            ).pack(pady=60)

            self.button(
                self.content, "Start Shopping",
                self.show_products
            ).pack()
            return

        container = ctk.CTkScrollableFrame(
            self.content, fg_color="transparent"
        )
        container.pack(
            fill="both", expand=True, padx=30, pady=10
        )

        for order in orders:
            card = self.card(container)
            card.pack(fill="x", pady=8)

            self.label(
                card, f"Order #EM-{order['display_number']:04d}",
                20, NAVY, True
            ).pack(anchor="w", padx=20, pady=(15, 5))

            self.label(
                card, order["date"], 12, GRAY
            ).pack(anchor="w", padx=20)

            self.label(
                card, "Confirmed", 13, GREEN
            ).pack(anchor="w", padx=20, pady=5)

            self.label(
                card,
                f"Customer: {order['customer_name'] or 'Not provided'}"
            ).pack(anchor="w", padx=20, pady=3)

            self.label(
                card,
                f"Mobile: {order['mobile_number'] or 'Not provided'}"
            ).pack(anchor="w", padx=20, pady=3)

            self.label(
                card, f"Address: {order['address']}"
            ).pack(anchor="w", padx=20)

            self.label(
                card, f"Payment: {order['payment_method']}"
            ).pack(anchor="w", padx=20)

            self.label(
                card, money(order["total"]),
                20, NAVY, True
            ).pack(anchor="w", padx=20, pady=5)

            ctk.CTkButton(
                card,
                text="Delete Order",
                fg_color=Theme.DANGER,
                hover_color=Theme.DANGER_HOVER,
                command=lambda oid=order["id"]:
                    self.confirm_delete_order(oid)
            ).pack(anchor="e", padx=20, pady=5)

            self.button(
                card, "View Details",
                lambda o=order: self.show_details(o)
            ).pack(anchor="e", padx=20, pady=15)

    def confirm_delete_order(self, order_id):

        if messagebox.askyesno(
            "Delete Order",
            f"Delete order #EM-{get_order_number(order_id):04d} permanently?",
            parent=self
        ):
            delete_order(order_id)
            self.show_orders()

    def confirm_clear_orders(self):

        if messagebox.askyesno(
            "Clear Order History",
            "Delete all orders permanently?",
            parent=self
        ):
            clear_orders()
            self.show_orders()

    def show_details(self, order):
        window = ctk.CTkToplevel(self)
        window.title("Order Details")
        window.geometry("580x650")
        window.configure(fg_color=BG)
        window.resizable(False, False)

        header = ctk.CTkFrame(
            window, fg_color=NAVY,
            corner_radius=0
        )
        header.pack(fill="x")

        ctk.CTkLabel(
            header,
            text="EasyMart | Order Details",
            text_color="white",
            font=("Segoe UI", 18, "bold")
        ).pack(pady=15)
        window.transient(self)

        self.label(
            window, f"Order #EM-{order['display_number']:04d}",
            24, NAVY, True
        ).pack(pady=20)

        items = ctk.CTkScrollableFrame(window)
        items.pack(
            fill="both", expand=True, padx=20, pady=10
        )

        for item in get_order_details(order["id"]):
            self.label(
                items,
                f"{item['product_name']} | " +
                format_quantity(item["quantity"], item["quantity_unit"])
            ).pack(anchor="w", padx=10, pady=(10, 0))

            self.label(
                items,
                money(float(
                    (Decimal(str(item["unit_price"]))
                     * Decimal(item["quantity"])
                     / (1000 if item["quantity_unit"] == "g" else 1))
                    .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                )),
                14, GREEN
            ).pack(anchor="w", padx=10)

        self.label(
            window,
            f"Customer: {order['customer_name'] or 'Not provided'}"
        ).pack(pady=3)

        self.label(
            window,
            f"Mobile: {order['mobile_number'] or 'Not provided'}"
        ).pack(pady=3)

        self.label(
            window, f"Address: {order['address']}"
        ).pack(pady=5)

        self.label(
            window, f"Payment: {order['payment_method']}"
        ).pack(pady=5)

        self.label(
            window, f"Total: {money(order['total'])}",
            20, NAVY, True
        ).pack(pady=10)

        self.button(
            window, "Close", window.destroy
        ).pack(pady=10)
