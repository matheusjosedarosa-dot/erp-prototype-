PRAGMA foreign_keys = ON;
CREATE TABLE stores (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, address TEXT, timezone TEXT, is_matriz INTEGER DEFAULT 0);
CREATE TABLE products (id INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT, name TEXT, description TEXT, category TEXT, price REAL, cost REAL, unit TEXT, active INTEGER DEFAULT 1, available_in_catalog INTEGER DEFAULT 1);
CREATE TABLE stock_levels (id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER, store_id INTEGER, quantity REAL DEFAULT 0, reserved REAL DEFAULT 0, UNIQUE(product_id, store_id));
CREATE TABLE store_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, requesting_store_id INTEGER, source_store_id INTEGER, product_id INTEGER, qty REAL, type TEXT, status TEXT, created_at TEXT);
CREATE TABLE sales (id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER, source_store_id INTEGER, total REAL, status TEXT, created_at TEXT);
CREATE TABLE sale_items (id INTEGER PRIMARY KEY AUTOINCREMENT, sale_id INTEGER, product_id INTEGER, qty REAL, price REAL, discount REAL);