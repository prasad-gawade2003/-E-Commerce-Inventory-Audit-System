# E-Commerce Inventory & Audit System

A clean Python-based inventory and analytics demo built with SQLite. This project simulates a small e-commerce backend and demonstrates advanced SQL concepts including triggers, audit logging, nested subqueries, joins, and analytics in a lightweight local application.

## Installation

1. Install Python 3 if needed:
   - Download from https://www.python.org/downloads/
   - Enable “Add Python to PATH” during installation

2. Clone the repository:
   ```bash
   git clone https://github.com/prasad-gawade2003/-E-Commerce-Inventory-Audit-System.git
   cd E-Commerce
3. Run the script:
   python ecommerce_system.py

   
Usage

•	The script creates a local SQLite database file named ecommerce.db.

•	It initializes the database schema, seeds sample data, applies trigger logic, and runs analytics queries.

•	Output is printed to the console as formatted tables.


Features

•	SQLite schema for:

o	Categories

o	Users

o	Products

o	Orders

o	Order_Items

o	Audit_Log

•	Automatic stock decrement when an order item is created

•	Audit logging for product price changes

•	Sample data generation for users, products, and orders


•	Analytical reports:

o	Monthly sales

o	High-value customers

o	Category revenue with tax

o	Price change audit log

o	Current stock levels

o	Top products per category


Database schema

•	Categories

o	category_id, name, description

•	Users

o	user_id, username, email, full_name, created_at

•	Products

o	product_id, category_id, name, sku, price, stock_quantity, created_at

•	Orders

o	order_id, user_id, status, created_at

•	Order_Items

o	item_id, order_id, product_id, quantity, unit_price

•	Audit_Log

o	log_id, table_name, record_id, action, field_changed, old_value, new_value, changed_at


Notes on triggers and audit logging

•	trg_decrement_stock

o	Fires after inserting a new Order_Items row

o	Checks available stock before applying the order

o	Decreases Products.stock_quantity by the ordered quantity

o	Prevents orders when stock is insufficient

•	trg_audit_price_change

o	Fires after updating Products.price

o	Records the change in Audit_Log

o	Captures old and new price values for auditing


Notes

•	Uses Python standard library only

•	No external dependencies required

•	Database file is created locally in the repository folder
