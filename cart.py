class Cart:
    def __init__(self):
        self.items = {}

    def add(self, product):
        if product.id in self.items:
            self.items[product.id]["quantity"] += 1
        else:
            self.items[product.id] = {
                "product": product,
                "quantity": 1
            }

    def remove(self, product_id):
        self.items.pop(product_id, None)

    def update_quantity(self, product_id, quantity):
        if product_id in self.items:
            if quantity <= 0:
                self.remove(product_id)
            else:
                self.items[product_id]["quantity"] = quantity

    def subtotal(self):
        return round(sum(
            item["product"].price * item["quantity"]
            for item in self.items.values()
        ), 2)

    def total(self):
        return round(sum(
            item["product"].get_price_after_discount()
            * item["quantity"]
            for item in self.items.values()
        ), 2)

    def discount(self):
        return round(self.subtotal() - self.total(), 2)

    def count(self):
        return sum(
            item["quantity"] for item in self.items.values()
        )

    def clear(self):
        self.items.clear()
