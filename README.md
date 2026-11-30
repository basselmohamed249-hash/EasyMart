# EasyMart - Desktop Shopping Application

## Project Overview

EasyMart is a desktop shopping application developed
using Python and Object-Oriented Programming principles.

It provides a graphical interface for browsing products,
managing a shopping cart, placing orders, and viewing
order history.

## Technologies

- Python
- CustomTkinter
- Pillow
- SQLite
- PyInstaller
- unittest

## Features

- 120 products with images
- Product categories and subcategories
- Product search, sorting and pagination
- Category-based discounts
- Shopping cart management
- Automatic price and discount calculation
- Customer name and mobile number validation
- Delivery address
- Cash on Delivery and simulated Visa payment
- Order history and order details
- Order deletion
- Persistent local database
- Desktop shortcut

## OOP Concepts

- Encapsulation
- Abstraction
- Inheritance
- Polymorphism

## Project Structure

| File | Responsibility |
|---|---|
| main.py | Application entry point |
| models.py | Product classes and discount logic |
| cart.py | Shopping cart operations |
| database.py | Database management |
| gui.py | Graphical user interface |
| dialogs.py | Custom dialogs and notifications |
| theme.py | Application colors and styling |
| test_store.py | Automated tests |
| assets/ | Product images and application icon |
| products.json | Product data source |
| import_products.py | Product import utility |
| download_images.py | Product image utility |
| easymart.db | Local SQLite database |
| catalog.db | Clean catalog database for distribution |

## Installation

Install Python and run:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

```bash
python main.py
```

## Automated Testing

```bash
python -m unittest discover -v
```

Latest verified result: 37 tests passed.

## Windows Executable

A Windows executable was built using PyInstaller.
Execution may require trusted code signing depending
on Windows security settings.

## Limitations

- Local desktop application
- No online payment processing
- Visa payment is simulated
- No online user authentication
- Customer data is stored locally
- Intended for educational demonstration

## Academic Purpose

This project demonstrates Object-Oriented Programming,
graphical user interfaces, database management,
input validation, and software testing.
