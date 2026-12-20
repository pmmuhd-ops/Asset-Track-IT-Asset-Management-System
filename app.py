from datetime import date
from io import StringIO
import csv
import os
import sqlite3

from flask import Flask, jsonify, render_template, request, Response, g

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "assettrack.db")

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_tag TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    brand TEXT DEFAULT '',
    model TEXT DEFAULT '',
    serial_number TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Available',
    condition TEXT NOT NULL DEFAULT 'Good',
    location TEXT DEFAULT '',
    assigned_to TEXT DEFAULT '',
    purchase_date TEXT DEFAULT '',
    warranty_expiry TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS maintenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    maintenance_date TEXT NOT NULL,
    description TEXT NOT NULL,
    cost REAL NOT NULL DEFAULT 0,
    performed_by TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(asset_id) REFERENCES assets(id) ON DELETE CASCADE
);
"""

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    count = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
    if count == 0:
        sample = [
            ("AT-1001", "Dell Latitude 5440", "Laptop", "Dell", "Latitude 5440", "DL5440-001", "Assigned", "Good", "Riyadh HQ", "Alex Morgan", "2025-02-10", "2028-02-10", "Primary workstation"),
            ("AT-1002", "HP LaserJet Pro", "Printer", "HP", "M404dn", "HPM404-882", "Available", "Good", "Store 01", "", "2024-08-14", "2025-08-14", ""),
            ("AT-1003", "Cisco Catalyst Switch", "Networking", "Cisco", "C9200L", "CSW-9200-17", "Maintenance", "Needs repair", "Server Room", "", "2023-11-03", "2026-11-03", "Intermittent port issue"),
            ("AT-1004", "Zebra Barcode Scanner", "POS", "Zebra", "DS2208", "ZB-2208-41", "Assigned", "Good", "Store 02", "Sam Taylor", "2025-05-22", "2027-05-22", ""),
        ]
        db.executemany("""INSERT INTO assets
            (asset_tag,name,category,brand,model,serial_number,status,condition,location,assigned_to,purchase_date,warranty_expiry,notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", sample)
        db.execute("""INSERT INTO maintenance (asset_id,maintenance_date,description,cost,performed_by)
                      VALUES (3, ?, 'Investigate intermittent network port', 85, 'IT Support')""", (date.today().isoformat(),))
    db.commit()
    db.close()

def clean_payload(data):
    allowed = ["asset_tag", "name", "category", "brand", "model", "serial_number",
               "status", "condition", "location", "assigned_to", "purchase_date",
               "warranty_expiry", "notes"]
    return {key: str(data.get(key, "") or "").strip() for key in allowed}

@app.route("/")
def index():
    return render_template("index.html")

@app.get("/api/assets")
def list_assets():
    db = get_db()
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    category = request.args.get("category", "").strip()
    sql = "SELECT * FROM assets WHERE 1=1"
    params = []
    if q:
        like = f"%{q}%"
        sql += """ AND (asset_tag LIKE ? OR name LIKE ? OR category LIKE ? OR brand LIKE ?
                   OR model LIKE ? OR serial_number LIKE ? OR assigned_to LIKE ? OR location LIKE ?)"""
        params.extend([like] * 8)
    if status:
        sql += " AND status = ?"
        params.append(status)
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY updated_at DESC, id DESC"
    rows = db.execute(sql, params).fetchall()
    return jsonify([dict(row) for row in rows])

@app.get("/api/dashboard")
def dashboard():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
    assigned = db.execute("SELECT COUNT(*) FROM assets WHERE status='Assigned'").fetchone()[0]
    available = db.execute("SELECT COUNT(*) FROM assets WHERE status='Available'").fetchone()[0]
    maintenance = db.execute("SELECT COUNT(*) FROM assets WHERE status='Maintenance'").fetchone()[0]
    warranty = db.execute("""SELECT COUNT(*) FROM assets
        WHERE warranty_expiry != '' AND date(warranty_expiry) BETWEEN date('now') AND date('now','+60 day')""").fetchone()[0]
    recent = db.execute("""SELECT m.*, a.asset_tag, a.name AS asset_name
        FROM maintenance m JOIN assets a ON a.id=m.asset_id
        ORDER BY m.maintenance_date DESC, m.id DESC LIMIT 5""").fetchall()
    categories = db.execute("SELECT category, COUNT(*) AS count FROM assets GROUP BY category ORDER BY count DESC").fetchall()
    return jsonify({
        "total": total, "assigned": assigned, "available": available,
        "maintenance": maintenance, "warranty_soon": warranty,
        "recent_maintenance": [dict(r) for r in recent],
        "categories": [dict(r) for r in categories]
    })

@app.post("/api/assets")
def create_asset():
    data = clean_payload(request.get_json(silent=True) or {})
    required = ["asset_tag", "name", "category"]
    if any(not data[k] for k in required):
        return jsonify({"error": "Asset tag, asset name and category are required."}), 400
    try:
        db = get_db()
        cur = db.execute("""INSERT INTO assets
            (asset_tag,name,category,brand,model,serial_number,status,condition,location,assigned_to,
             purchase_date,warranty_expiry,notes,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)""",
            tuple(data[k] for k in ["asset_tag","name","category","brand","model","serial_number",
                                    "status","condition","location","assigned_to","purchase_date","warranty_expiry","notes"]))
        db.commit()
        return jsonify(dict(db.execute("SELECT * FROM assets WHERE id=?", (cur.lastrowid,)).fetchone())), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "That asset tag already exists. Use a unique asset tag."}), 409

@app.put("/api/assets/<int:asset_id>")
def update_asset(asset_id):
    data = clean_payload(request.get_json(silent=True) or {})
    if not data["asset_tag"] or not data["name"] or not data["category"]:
        return jsonify({"error": "Asset tag, asset name and category are required."}), 400
    keys = list(data.keys())
    try:
        db = get_db()
        cur = db.execute("UPDATE assets SET " + ",".join(f"{k}=?" for k in keys) +
                         ", updated_at=CURRENT_TIMESTAMP WHERE id=?", [data[k] for k in keys] + [asset_id])
        if cur.rowcount == 0:
            return jsonify({"error": "Asset not found."}), 404
        db.commit()
        return jsonify(dict(db.execute("SELECT * FROM assets WHERE id=?", (asset_id,)).fetchone()))
    except sqlite3.IntegrityError:
        return jsonify({"error": "That asset tag is already in use."}), 409

@app.delete("/api/assets/<int:asset_id>")
def delete_asset(asset_id):
    db = get_db()
    cur = db.execute("DELETE FROM assets WHERE id=?", (asset_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Asset not found."}), 404
    return jsonify({"message": "Asset deleted."})

@app.get("/api/assets/<int:asset_id>/maintenance")
def list_maintenance(asset_id):
    rows = get_db().execute("SELECT * FROM maintenance WHERE asset_id=? ORDER BY maintenance_date DESC, id DESC",
                            (asset_id,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/api/assets/<int:asset_id>/maintenance")
def add_maintenance(asset_id):
    data = request.get_json(silent=True) or {}
    maintenance_date = str(data.get("maintenance_date") or date.today().isoformat()).strip()
    description = str(data.get("description") or "").strip()
    performed_by = str(data.get("performed_by") or "").strip()
    try:
        cost = float(data.get("cost") or 0)
        if cost < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Cost must be a valid non-negative number."}), 400
    if not description:
        return jsonify({"error": "Maintenance description is required."}), 400
    db = get_db()
    if not db.execute("SELECT id FROM assets WHERE id=?", (asset_id,)).fetchone():
        return jsonify({"error": "Asset not found."}), 404
    db.execute("""INSERT INTO maintenance (asset_id,maintenance_date,description,cost,performed_by)
                  VALUES (?,?,?,?,?)""", (asset_id, maintenance_date, description, cost, performed_by))
    db.commit()
    return jsonify({"message": "Maintenance record added."}), 201

@app.get("/api/export.csv")
def export_csv():
    rows = get_db().execute("SELECT * FROM assets ORDER BY asset_tag").fetchall()
    output = StringIO()
    fields = ["asset_tag","name","category","brand","model","serial_number","status","condition",
              "location","assigned_to","purchase_date","warranty_expiry","notes"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({field: row[field] for field in fields})
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=assettrack-assets.csv"})

@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return "Page not found", 404

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
