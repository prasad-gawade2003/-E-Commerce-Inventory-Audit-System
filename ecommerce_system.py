"""
=============================================================
  E-Commerce Inventory & Audit System
  Advanced SQL with Python + SQLite
  Features: Triggers, Audit Log, Functions, Nested Subqueries,
            Joins, Constraints
=============================================================
"""

import sqlite3
import random
import datetime
import os

DB_PATH = "ecommerce.db"
TAX_RATE = 0.18   # 18 % GST


# ─────────────────────────────────────────────
# 1. DATABASE INITIALISATION
# ─────────────────────────────────────────────

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn):
    """Create all tables with proper constraints."""
    conn.executescript("""
    -- ── CATEGORIES ──────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Categories (
        category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        name          TEXT    NOT NULL UNIQUE,
        description   TEXT
    );

    -- ── USERS ───────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Users (
        user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT    NOT NULL UNIQUE,
        email         TEXT    NOT NULL UNIQUE,
        full_name     TEXT    NOT NULL,
        created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
    );

    -- ── PRODUCTS ────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Products (
        product_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id     INTEGER NOT NULL REFERENCES Categories(category_id),
        name            TEXT    NOT NULL,
        sku             TEXT    NOT NULL UNIQUE,
        price           REAL    NOT NULL CHECK (price > 0),
        stock_quantity  INTEGER NOT NULL DEFAULT 0
                                CHECK (stock_quantity >= 0),
        created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
    );

    -- ── ORDERS ──────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Orders (
        order_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL REFERENCES Users(user_id),
        status      TEXT    NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending','confirmed','shipped','delivered','cancelled')),
        created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
    );

    -- ── ORDER ITEMS ─────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Order_Items (
        item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id    INTEGER NOT NULL REFERENCES Orders(order_id),
        product_id  INTEGER NOT NULL REFERENCES Products(product_id),
        quantity    INTEGER NOT NULL CHECK (quantity > 0),
        unit_price  REAL    NOT NULL CHECK (unit_price > 0)
    );

    -- ── AUDIT LOG ───────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS Audit_Log (
        log_id        INTEGER PRIMARY KEY AUTOINCREMENT,
        table_name    TEXT    NOT NULL,
        record_id     INTEGER NOT NULL,
        action        TEXT    NOT NULL,
        field_changed TEXT,
        old_value     TEXT,
        new_value     TEXT,
        changed_at    TEXT    NOT NULL DEFAULT (datetime('now'))
    );
    """)
    conn.commit()
    print("[✓] Schema created.")


# ─────────────────────────────────────────────
# 2. TRIGGERS
# ─────────────────────────────────────────────

def create_triggers(conn):
    """
    Trigger 1 – Decrease stock when an Order_Item is inserted.
    Trigger 2 – Log price changes in Products to Audit_Log.
    """

    # ── Trigger 1: Stock Decrement ───────────────────────────
    conn.executescript("""
    DROP TRIGGER IF EXISTS trg_decrement_stock;

    CREATE TRIGGER trg_decrement_stock
    AFTER INSERT ON Order_Items
    FOR EACH ROW
    BEGIN
        -- Raise error if not enough stock
        SELECT RAISE(ABORT, 'Insufficient stock for product.')
        WHERE (SELECT stock_quantity FROM Products WHERE product_id = NEW.product_id) < NEW.quantity;

        UPDATE Products
        SET    stock_quantity = stock_quantity - NEW.quantity
        WHERE  product_id = NEW.product_id;
    END;
    """)

    # ── Trigger 2: Price Audit ───────────────────────────────
    conn.executescript("""
    DROP TRIGGER IF EXISTS trg_audit_price_change;

    CREATE TRIGGER trg_audit_price_change
    AFTER UPDATE OF price ON Products
    FOR EACH ROW
    WHEN OLD.price <> NEW.price
    BEGIN
        INSERT INTO Audit_Log (table_name, record_id, action, field_changed, old_value, new_value)
        VALUES ('Products', OLD.product_id, 'UPDATE', 'price',
                CAST(OLD.price AS TEXT), CAST(NEW.price AS TEXT));
    END;
    """)

    conn.commit()
    print("[✓] Triggers created.")


# ─────────────────────────────────────────────
# 3. PYTHON FUNCTION → Category Revenue
#    (SQLite has no stored procedures; we use a
#     registered Python UDF + a helper function)
# ─────────────────────────────────────────────

def category_revenue_with_tax(conn, category_name: str) -> dict:
    """
    Calculate total revenue (+ tax) for a given category.
    Demonstrates the 'Function / Stored Procedure' concept.
    """
    sql = """
    SELECT
        c.name                                         AS category,
        SUM(oi.quantity * oi.unit_price)               AS gross_revenue,
        ROUND(SUM(oi.quantity * oi.unit_price) * :tax, 2) AS tax_amount,
        ROUND(SUM(oi.quantity * oi.unit_price) * (1 + :tax), 2) AS total_with_tax
    FROM  Order_Items  oi
    JOIN  Orders       o  ON o.order_id    = oi.order_id
    JOIN  Products     p  ON p.product_id  = oi.product_id
    JOIN  Categories   c  ON c.category_id = p.category_id
    WHERE c.name = :cat
      AND o.status NOT IN ('cancelled')
    GROUP BY c.name
    """
    row = conn.execute(sql, {"cat": category_name, "tax": TAX_RATE}).fetchone()
    if row:
        return dict(row)
    return {"category": category_name, "gross_revenue": 0, "tax_amount": 0, "total_with_tax": 0}


# ─────────────────────────────────────────────
# 4. SEED DATA
# ─────────────────────────────────────────────

CATEGORIES = [
    ("Electronics",   "Gadgets and devices"),
    ("Clothing",      "Apparel and accessories"),
    ("Home & Kitchen","Household items"),
    ("Books",         "Physical and digital books"),
    ("Sports",        "Sports and outdoor equipment"),
]

PRODUCTS = [
    # (name, sku, price, stock, category_index[0-based])
    ("Wireless Earbuds",      "SKU-E001", 2499,  80, 0),
    ("Mechanical Keyboard",   "SKU-E002", 4999, 45, 0),
    ("4K Monitor 27\"",       "SKU-E003",22999,  20, 0),
    ("USB-C Hub 7-in-1",      "SKU-E004", 1899,  60, 0),
    ("Running Shoes",         "SKU-C001", 3299, 120, 1),
    ("Denim Jacket",          "SKU-C002", 2799,  75, 1),
    ("Yoga Pants",            "SKU-C003", 1499, 100, 1),
    ("Air Fryer 5L",          "SKU-H001", 5499,  35, 2),
    ("Stainless Steel Bottle","SKU-H002",  699, 200, 2),
    ("Blender Pro",           "SKU-H003", 3199,  40, 2),
    ("Python Crash Course",   "SKU-B001",  599, 150, 3),
    ("Clean Code",            "SKU-B002",  799, 130, 3),
    ("Atomic Habits",         "SKU-B003",  549, 170, 3),
    ("Resistance Bands Set",  "SKU-S001",  899, 110, 4),
    ("Foam Roller",           "SKU-S002",  649,  90, 4),
    ("Dumbbell 10kg Pair",    "SKU-S003", 1799,  50, 4),
]

USERS = [
    ("alice_w",    "alice@example.com",    "Alice Williams"),
    ("bob_m",      "bob@example.com",      "Bob Martinez"),
    ("charlie_k",  "charlie@example.com",  "Charlie Kim"),
    ("diana_p",    "diana@example.com",    "Diana Patel"),
    ("edward_l",   "edward@example.com",   "Edward Liu"),
    ("fatima_r",   "fatima@example.com",   "Fatima Rahman"),
    ("george_n",   "george@example.com",   "George Nair"),
    ("helen_c",    "helen@example.com",    "Helen Chen"),
    ("ivan_s",     "ivan@example.com",     "Ivan Sharma"),
    ("julia_f",    "julia@example.com",    "Julia Fernandez"),
]


def seed_data(conn):
    cur = conn.cursor()

    # Categories
    for name, desc in CATEGORIES:
        cur.execute("INSERT OR IGNORE INTO Categories (name, description) VALUES (?,?)", (name, desc))

    # Products (fetch category IDs)
    cat_ids = {row["name"]: row["category_id"]
               for row in conn.execute("SELECT category_id, name FROM Categories")}

    for name, sku, price, stock, cat_idx in PRODUCTS:
        cat_name = CATEGORIES[cat_idx][0]
        cur.execute("""
            INSERT OR IGNORE INTO Products (name, sku, price, stock_quantity, category_id)
            VALUES (?,?,?,?,?)
        """, (name, sku, price, stock, cat_ids[cat_name]))

    # Users
    for uname, email, fname in USERS:
        cur.execute("""
            INSERT OR IGNORE INTO Users (username, email, full_name)
            VALUES (?,?,?)
        """, (uname, email, fname))

    conn.commit()

    # ── Generate Orders over the last 6 months ───────────────
    user_ids    = [r["user_id"]    for r in conn.execute("SELECT user_id FROM Users")]
    product_ids = [r["product_id"] for r in conn.execute("SELECT product_id FROM Products")]
    statuses    = ["confirmed", "shipped", "delivered", "delivered", "delivered"]

    random.seed(42)
    today = datetime.date.today()

    for _ in range(120):
        uid = random.choice(user_ids)
        days_ago = random.randint(0, 180)
        order_date = (today - datetime.timedelta(days=days_ago)).isoformat()
        status = random.choice(statuses)

        cur.execute(
            "INSERT INTO Orders (user_id, status, created_at) VALUES (?,?,?)",
            (uid, status, order_date)
        )
        oid = cur.lastrowid

        # 1-4 items per order
        n_items = random.randint(1, 4)
        chosen_products = random.sample(product_ids, min(n_items, len(product_ids)))

        for pid in chosen_products:
            row = conn.execute(
                "SELECT price, stock_quantity FROM Products WHERE product_id=?", (pid,)
            ).fetchone()
            if row["stock_quantity"] < 1:
                continue
            qty = random.randint(1, min(3, row["stock_quantity"]))
            try:
                cur.execute(
                    "INSERT INTO Order_Items (order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
                    (oid, pid, qty, row["price"])
                )
                conn.commit()   # commit per item so trigger fires & stock updates
            except sqlite3.IntegrityError:
                conn.rollback()

    print("[✓] Seed data inserted (users, products, orders, order_items).")


def seed_price_changes(conn):
    """Simulate a few price updates to populate the Audit_Log."""
    price_updates = [
        ("SKU-E001", 2299),
        ("SKU-E001", 2199),
        ("SKU-H001", 5999),
        ("SKU-B001",  649),
        ("SKU-S003", 1999),
    ]
    for sku, new_price in price_updates:
        conn.execute("UPDATE Products SET price=? WHERE sku=?", (new_price, sku))
    conn.commit()
    print("[✓] Price changes applied (Audit_Log populated via trigger).")


# ─────────────────────────────────────────────
# 5. ANALYTICAL QUERIES
# ─────────────────────────────────────────────

def separator(title):
    width = 70
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def fmt_table(rows, headers):
    """Simple fixed-width table printer (no external deps)."""
    col_widths = [len(h) for h in headers]
    data = [list(map(str, r)) for r in rows]
    for row in data:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))

    def fmt_row(row):
        return "  " + "  │  ".join(cell.ljust(col_widths[i]) for i, cell in enumerate(row))

    divider = "  " + "──┼──".join("─" * w for w in col_widths)
    print(fmt_row(headers))
    print(divider)
    for row in data:
        print(fmt_row(row))


# ── Query A: Monthly Sales Report (INNER + LEFT JOIN) ─────────
def query_monthly_sales_report(conn):
    separator("QUERY A ─ Monthly Sales Report  (INNER + LEFT JOIN)")
    sql = """
    SELECT
        strftime('%Y-%m', o.created_at)          AS month,
        p.name                                    AS product_name,
        c.name                                    AS category,
        SUM(oi.quantity)                          AS total_units_sold,
        ROUND(SUM(oi.quantity * oi.unit_price),2) AS revenue_inr
    FROM  Orders      o
    INNER JOIN Order_Items  oi ON oi.order_id   = o.order_id
    INNER JOIN Products     p  ON p.product_id  = oi.product_id
    LEFT  JOIN Categories   c  ON c.category_id = p.category_id
    WHERE o.status NOT IN ('cancelled')
    GROUP BY month, p.product_id
    ORDER BY month DESC, revenue_inr DESC
    LIMIT 20
    """
    rows = conn.execute(sql).fetchall()
    headers = ["Month", "Product", "Category", "Units Sold", "Revenue (₹)"]
    fmt_table([list(r) for r in rows], headers)


# ── Query B: High-Value Customers (Nested Subquery) ───────────
def query_high_value_customers(conn):
    separator("QUERY B ─ High-Value Customers  (Nested Subquery)")
    sql = """
    -- Users who have spent more than the platform's average order value
    SELECT
        u.username,
        u.full_name,
        COUNT(DISTINCT o.order_id)                     AS total_orders,
        ROUND(SUM(oi.quantity * oi.unit_price), 2)     AS lifetime_spend_inr,
        ROUND(AVG(order_totals.order_value), 2)        AS avg_order_value_inr
    FROM Users u
    JOIN Orders o      ON o.user_id    = u.user_id
    JOIN Order_Items oi ON oi.order_id = o.order_id
    JOIN (
        -- Sub-query: per-order totals for this user
        SELECT oi2.order_id,
               SUM(oi2.quantity * oi2.unit_price) AS order_value
        FROM   Order_Items oi2
        GROUP  BY oi2.order_id
    ) order_totals ON order_totals.order_id = o.order_id
    WHERE o.status NOT IN ('cancelled')
    GROUP BY u.user_id
    HAVING AVG(order_totals.order_value) > (
        -- Outer sub-query: platform-wide average order value
        SELECT AVG(platform_avg.order_value)
        FROM (
            SELECT SUM(oi3.quantity * oi3.unit_price) AS order_value
            FROM   Order_Items oi3
            JOIN   Orders o3 ON o3.order_id = oi3.order_id
            WHERE  o3.status NOT IN ('cancelled')
            GROUP  BY oi3.order_id
        ) platform_avg
    )
    ORDER BY lifetime_spend_inr DESC
    """
    rows = conn.execute(sql).fetchall()
    headers = ["Username", "Full Name", "Orders", "Lifetime Spend (₹)", "Avg Order (₹)"]
    fmt_table([list(r) for r in rows], headers)


# ── Query C: Category Revenue with Tax (Function) ─────────────
def query_category_revenue(conn):
    separator("QUERY C ─ Category Revenue with Tax  (Python UDF)")
    categories = [c[0] for c in CATEGORIES]
    headers = ["Category", "Gross Revenue (₹)", "Tax @ 18% (₹)", "Total incl. Tax (₹)"]
    rows = []
    for cat in categories:
        r = category_revenue_with_tax(conn, cat)
        rows.append([
            r["category"],
            r["gross_revenue"],
            r["tax_amount"],
            r["total_with_tax"],
        ])
    fmt_table(rows, headers)


# ── Query D: Audit Log – Price Changes ────────────────────────
def query_audit_log(conn):
    separator("QUERY D ─ Audit Log  (Trigger-populated price changes)")
    sql = """
    SELECT
        al.log_id,
        p.name          AS product_name,
        p.sku,
        al.old_value    AS old_price,
        al.new_value    AS new_price,
        al.changed_at
    FROM  Audit_Log al
    JOIN  Products  p  ON p.product_id = al.record_id
    WHERE al.table_name  = 'Products'
      AND al.field_changed = 'price'
    ORDER BY al.changed_at DESC
    """
    rows = conn.execute(sql).fetchall()
    headers = ["Log ID", "Product", "SKU", "Old Price (₹)", "New Price (₹)", "Changed At"]
    fmt_table([list(r) for r in rows], headers)


# ── Query E: Stock Levels after Trigger ───────────────────────
def query_stock_levels(conn):
    separator("QUERY E ─ Current Stock Levels  (Trigger decreased these)")
    sql = """
    SELECT
        p.sku,
        p.name,
        c.name          AS category,
        p.stock_quantity AS current_stock,
        COALESCE(SUM(oi.quantity), 0) AS total_sold
    FROM  Products    p
    LEFT  JOIN Categories   c  ON c.category_id = p.category_id
    LEFT  JOIN Order_Items  oi ON oi.product_id = p.product_id
    GROUP BY p.product_id
    ORDER BY total_sold DESC
    """
    rows = conn.execute(sql).fetchall()
    headers = ["SKU", "Product", "Category", "Stock Left", "Total Sold"]
    fmt_table([list(r) for r in rows], headers)


# ── Query F: Top Products by Revenue per Category ─────────────
def query_top_products_per_category(conn):
    separator("QUERY F ─ Top Product per Category  (Window-style Subquery)")
    sql = """
    SELECT
        ranked.category,
        ranked.product_name,
        ranked.total_revenue
    FROM (
        SELECT
            c.name                                        AS category,
            p.name                                        AS product_name,
            ROUND(SUM(oi.quantity * oi.unit_price), 2)   AS total_revenue,
            RANK() OVER (
                PARTITION BY c.category_id
                ORDER BY SUM(oi.quantity * oi.unit_price) DESC
            ) AS rnk
        FROM  Order_Items  oi
        JOIN  Products     p  ON p.product_id  = oi.product_id
        JOIN  Categories   c  ON c.category_id = p.category_id
        JOIN  Orders       o  ON o.order_id    = oi.order_id
        WHERE o.status NOT IN ('cancelled')
        GROUP BY c.category_id, p.product_id
    ) ranked
    WHERE rnk = 1
    ORDER BY total_revenue DESC
    """
    rows = conn.execute(sql).fetchall()
    headers = ["Category", "Top Product", "Revenue (₹)"]
    fmt_table([list(r) for r in rows], headers)


# ─────────────────────────────────────────────
# 6. MAIN
# ─────────────────────────────────────────────

def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"[i] Removed existing {DB_PATH}")

    conn = get_conn()

    print("\n─── Initialising Database ───")
    init_schema(conn)
    create_triggers(conn)

    print("\n─── Seeding Data ───")
    seed_data(conn)
    seed_price_changes(conn)

    print("\n─── Running Analytical Queries ───")
    query_monthly_sales_report(conn)
    query_high_value_customers(conn)
    query_category_revenue(conn)
    query_audit_log(conn)
    query_stock_levels(conn)
    query_top_products_per_category(conn)

    conn.close()
    print("\n[✓] All done. Database saved to:", DB_PATH)


if __name__ == "__main__":
    main()
