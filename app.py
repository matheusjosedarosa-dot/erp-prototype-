from flask import Flask, render_template, request, redirect, url_for, g, jsonify
import sqlite3, os, datetime
DB = os.path.join(os.path.dirname(__file__), "erp.db")

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB)
        db.row_factory = sqlite3.Row
    return db

def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute(sql, args=()):
    cur = get_db().cursor()
    cur.execute(sql, args)
    get_db().commit()
    return cur.lastrowid

app = Flask(__name__)

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

@app.route("/")
def index():
    stores = query("SELECT * FROM stores")
    return render_template("index.html", stores=stores)

@app.route("/store/<int:store_id>/catalog")
def catalog(store_id):
    products = query("SELECT * FROM products WHERE available_in_catalog=1")
    store = query("SELECT * FROM stores WHERE id=?", (store_id,), one=True)
    return render_template("catalog.html", products=products, store=store)

@app.route("/store/<int:store_id>/request", methods=["POST"])
def create_request(store_id):
    product_id = request.form["product_id"]
    qty = float(request.form["qty"])
    src = query("SELECT id FROM stores WHERE is_matriz=1", one=True)
    source_store_id = src["id"]
    execute("INSERT INTO store_requests (requesting_store_id, source_store_id, product_id, qty, type, status, created_at) VALUES (?, ?, ?, ?, 'estoque', 'pending', ?)", (store_id, source_store_id, product_id, qty, datetime.datetime.utcnow().isoformat()))
    return redirect(url_for("catalog", store_id=store_id))

@app.route("/store/<int:store_id>/sale", methods=["POST"])
def create_sale(store_id):
    product_id = int(request.form["product_id"])
    qty = float(request.form["qty"])
    src = query("SELECT id FROM stores WHERE is_matriz=1", one=True)
    source_store_id = src["id"]
    total = 0.0
    p = query("SELECT price FROM products WHERE id=?", (product_id,), one=True)
    if p:
        total = float(p["price"]) * qty
    sale_id = execute("INSERT INTO sales (store_id, source_store_id, total, status, created_at) VALUES (?, ?, ?, 'pending', ?)", (store_id, source_store_id, total, datetime.datetime.utcnow().isoformat()))
    execute("INSERT INTO sale_items (sale_id, product_id, qty, price, discount) VALUES (?, ?, ?, ?, 0)", (sale_id, product_id, qty, float(p["price"])))
    return redirect(url_for("catalog", store_id=store_id))

@app.route("/admin/requests")
def admin_requests():
    reqs = query("SELECT r.*, p.name as product_name, s_req.name as requesting_store, s_src.name as source_store FROM store_requests r JOIN products p ON p.id=r.product_id JOIN stores s_req ON s_req.id=r.requesting_store_id JOIN stores s_src ON s_src.id=r.source_store_id ORDER BY r.created_at DESC")
    return render_template("admin_requests.html", reqs=reqs)

@app.route("/admin/requests/<int:req_id>/approve", methods=["POST"])
def approve_request(req_id):
    r = query("SELECT * FROM store_requests WHERE id=?", (req_id,), one=True)
    if not r:
        return "not found", 404
    execute("UPDATE store_requests SET status='approved' WHERE id=?", (req_id,))
    cur = query("SELECT * FROM stock_levels WHERE product_id=? AND store_id=?", (r["product_id"], r["source_store_id"]), one=True)
    if cur:
        newqty = float(cur["quantity"]) - float(r["qty"])
        execute("UPDATE stock_levels SET quantity=? WHERE id=?", (newqty, cur["id"]))
    cur2 = query("SELECT * FROM stock_levels WHERE product_id=? AND store_id=?", (r["product_id"], r["requesting_store_id"]), one=True)
    if cur2:
        new2 = float(cur2["quantity"]) + float(r["qty"])
        execute("UPDATE stock_levels SET quantity=? WHERE id=?", (new2, cur2["id"]))
    else:
        execute("INSERT INTO stock_levels (product_id, store_id, quantity, reserved) VALUES (?, ?, ?, 0)", (r["product_id"], r["requesting_store_id"], r["qty"]))
    return redirect(url_for("admin_requests"))

@app.route("/admin/sales")
def admin_sales():
    sales = query("SELECT s.*, st.name as store_name, src.name as source_name FROM sales s JOIN stores st ON st.id=s.store_id JOIN stores src ON src.id=s.source_store_id ORDER BY s.created_at DESC")
    return render_template("admin_sales.html", sales=sales)

@app.route("/api/store/<int:store_id>/catalog")
def api_catalog(store_id):
    products = query("SELECT * FROM products WHERE available_in_catalog=1")
    return jsonify([dict(p) for p in products])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
