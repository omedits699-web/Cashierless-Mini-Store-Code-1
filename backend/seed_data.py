"""Sample products, loaded once when the store has no products yet.

Format: (barcode, name, category, price, stock)
Barcodes are 5 digits. Edit this list before the first run (or delete database/store.db to reload it).
New products can also be added any time from the Admin panel -> Add Stock; they are saved in the database.
"""
SEED_PRODUCTS = [
    ("10001", "Body Lotion",       "Personal Care", 18.00, 20),
    ("10002", "Mineral Water 1.5L", "Drinks",         2.00, 48),
    ("10003", "Potato Chips",      "Snacks",         2.50, 35),
    ("10004", "Fresh Milk 1L",     "Dairy",         6.50, 24),
    ("10005", "Chocolate Bar",     "Snacks",        4.00, 30),
    ("10006", "Orange Juice 1L",   "Drinks",        7.50, 18),
    ("10007", "Sandwich Bread",    "Bakery",        4.50, 15),
    ("10008", "Tea Biscuits",      "Snacks",         2.00, 40),
    ("10009", "Dish Soap",         "Household",     9.00, 12),
    ("10010", "Shampoo 200ml",     "Personal Care", 19.00,  4),
]
