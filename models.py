from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP

WEIGHT_PRODUCT_IDS = frozenset({
    1016, 1017, 1019, 1021, 1024, 1025, 1026,
    1030, 1031, 1033, 1035, 1037, 1038, 1040
})


class Product(ABC):
    def __init__(self, product_id, name, price):
        self.__id = product_id
        self.__name = name
        self.__price = price

    @property
    def id(self):
        return self.__id

    @property
    def name(self):
        return self.__name

    @property
    def price(self):
        return self.__price

    @property
    def sold_by_weight(self):
        return self.id in WEIGHT_PRODUCT_IDS

    @property
    def unit(self):
        return "kg" if self.sold_by_weight else "piece"

    def calculate_price(self, quantity, discounted=True):
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Quantity must be a positive integer.")

        price = (
            self.get_price_after_discount()
            if discounted else self.price
        )

        amount = Decimal(quantity)

        if self.sold_by_weight:
            amount /= Decimal(1000)

        return float(
            (Decimal(str(price)) * amount).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        )

    @abstractmethod
    def get_price_after_discount(self):
        pass


class Electronics(Product):
    def get_price_after_discount(self):
        return round(self.price * 0.90, 2)


class Clothing(Product):
    def get_price_after_discount(self):
        return round(self.price * 0.80, 2)


class Food(Product):
    def get_price_after_discount(self):
        return round(self.price * 0.95, 2)
