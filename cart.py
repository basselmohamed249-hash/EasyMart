class Cart:
    def __init__(self):
        self.items = {}

    def add(self, product, quantity=None):
        if quantity is None:
            quantity = 1000 if product.sold_by_weight else 1

        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Invalid quantity.")

        if product.id in self.items:
            self.items[product.id]["quantity"] += quantity
        else:
            self.items[product.id] = {
                "product": product,
                "quantity": quantity
            }

    def remove(self, product_id):
        self.items.pop(product_id, None)

    def update_quantity(self, product_id, quantity):
        if type(quantity) is not int:
            raise ValueError("Invalid quantity.")

        if product_id in self.items:
            if quantity <= 0:
                self.remove(product_id)
            else:
                self.items[product_id]["quantity"] = quantity

    def subtotal(self):
        return round(sum(
            item["product"].calculate_price(
                item["quantity"], discounted=False
            )
            for item in self.items.values()
        ), 2)

    def total(self):
        return round(sum(
            item["product"].calculate_price(
                item["quantity"]
            )
            for item in self.items.values()
        ), 2)

    def discount(self):
        return round(self.subtotal() - self.total(), 2)

    def count(self):
        return sum(
            1 if item["product"].sold_by_weight
            else item["quantity"]
            for item in self.items.values()
        )

    def clear(self):
        self.items.clear()
