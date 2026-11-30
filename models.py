
from abc import ABC, abstractmethod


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
