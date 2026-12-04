"""
Lightweight REST API and Static File Server for Smart Canteen Management System.
Supports PostgreSQL (via DATABASE_URL on Antideploy / local .env) and local MySQL fallback.
"""

from datetime import datetime
from decimal import Decimal
import http.server
import json
import os
import socket
import socketserver
import subprocess
import urllib.parse

from menu_catalog import EXISTING_ITEM_DEFAULTS, EXPANDED_MENU_ITEMS

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
ENV_FILE = os.path.join(ROOT_DIR, ".env")
NAV_BIN = os.path.join(BACKEND_DIR, "nav_cli.exe" if os.name == "nt" else "nav_cli")
HEAP_BIN = os.path.join(BACKEND_DIR, "menu_heap_cli.exe" if os.name == "nt" else "menu_heap_cli")


def load_dotenv(path):
    """Load key=value pairs from .env without overriding existing environment variables."""
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            if key:
                os.environ.setdefault(key, val)


load_dotenv(ENV_FILE)

PORT = int(os.environ.get("PORT", 8000))
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
MYSQL_BIN = os.environ.get("MYSQL_BIN", r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe")
DB_USER = os.environ.get("MYSQL_USER", "root")
DB_PASS = os.environ.get("CANTEEN_DB_PASSWORD")
DB_NAME = os.environ.get("MYSQL_DATABASE", "smart_canteen")
USE_POSTGRES = bool(DATABASE_URL)


def get_lan_ip():
    """Return the machine's local network IPv4 address for phone-scannable QR URLs."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras


def serialize_value(val):
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d %H:%M:%S")
    return val


def run_pg_query(query, params=None, fetch=True):
    """Execute a parameterized query against PostgreSQL and return rows as dicts."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                if not fetch or cur.description is None:
                    return []
                rows = []
                for row in cur.fetchall():
                    rows.append({k: serialize_value(v) for k, v in dict(row).items()})
                return rows
    finally:
        conn.close()


def run_mysql_query(query, fetch=True):
    """Execute a SQL query against local MySQL Server using batch mode."""
    if DB_PASS is None:
        raise RuntimeError("Set DATABASE_URL (Postgres) or CANTEEN_DB_PASSWORD (MySQL)")

    sql = f"USE {DB_NAME};\n{query};\n"
    cmd = [MYSQL_BIN, "-u", DB_USER, f"-p{DB_PASS}", "--batch", "--raw", "--default-character-set=utf8mb4"]

    res = subprocess.run(cmd, input=sql, capture_output=True, text=True, check=False)
    filtered_stderr = "\n".join(
        line for line in res.stderr.splitlines()
        if "Using a password on the command line interface can be insecure" not in line
    ).strip()

    if res.returncode != 0:
        raise RuntimeError(f"MySQL Error: {filtered_stderr}")

    if not fetch:
        return []

    lines = res.stdout.strip().splitlines()
    if not lines:
        return []

    headers = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line:
            continue
        parts = line.split("\t")
        rows.append({h: (parts[i] if i < len(parts) else "") for i, h in enumerate(headers)})
    return rows


def run_query(pg_sql, mysql_sql=None, params=None, fetch=True):
    if USE_POSTGRES:
        return run_pg_query(pg_sql, params=params, fetch=fetch)
    return run_mysql_query(mysql_sql if mysql_sql is not None else pg_sql, fetch=fetch)


def ensure_pg_schema():
    """Create PostgreSQL tables if missing and seed demo records on first boot."""
    if not USE_POSTGRES:
        return

    ddl = """
    CREATE TABLE IF NOT EXISTS users (
        user_id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(150) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL DEFAULT 'student',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS menu (
        food_id SERIAL PRIMARY KEY,
        food_name VARCHAR(150) NOT NULL,
        category VARCHAR(80) NOT NULL DEFAULT 'General',
        price NUMERIC(10, 2) NOT NULL,
        available INTEGER NOT NULL DEFAULT 1,
        prep_time_mins INTEGER NULL,
        is_veg INTEGER NOT NULL DEFAULT 1,
        image_url TEXT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    ALTER TABLE menu ADD COLUMN IF NOT EXISTS prep_time_mins INTEGER NULL;
    ALTER TABLE menu ADD COLUMN IF NOT EXISTS is_veg INTEGER NOT NULL DEFAULT 1;
    ALTER TABLE menu ADD COLUMN IF NOT EXISTS image_url TEXT NULL;
    ALTER TABLE menu ADD COLUMN IF NOT EXISTS created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;

    CREATE TABLE IF NOT EXISTS orders (
        order_id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        order_type VARCHAR(100) NOT NULL DEFAULT 'Meal',
        priority INTEGER NOT NULL DEFAULT 0,
        status VARCHAR(30) NOT NULL DEFAULT 'pending',
        payment_method VARCHAR(50) NOT NULL DEFAULT 'Cash',
        payment_status VARCHAR(50) NOT NULL DEFAULT 'Pending',
        total_price NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        status_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    ALTER TABLE orders ADD COLUMN IF NOT EXISTS status_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;

    CREATE TABLE IF NOT EXISTS order_items (
        item_id SERIAL PRIMARY KEY,
        order_id INTEGER NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
        item_name VARCHAR(150) NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 1,
        price NUMERIC(10, 2) NOT NULL
    );

    CREATE TABLE IF NOT EXISTS food_popularity (
        food_name VARCHAR(150) PRIMARY KEY,
        order_count INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS campus_walk_times (
        edge_key VARCHAR(30) PRIMARY KEY,
        from_node VARCHAR(20) NOT NULL,
        to_node VARCHAR(20) NOT NULL,
        graph_weight INTEGER NOT NULL,
        walk_time_mins INTEGER NULL
    );

    CREATE TABLE IF NOT EXISTS canteen_settings (
        setting_key VARCHAR(60) PRIMARY KEY,
        setting_value VARCHAR(100) NOT NULL
    );
    """

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(ddl)

                cur.execute("SELECT COUNT(*) FROM users")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        """
                        INSERT INTO users (user_id, name, email, password, role) VALUES
                            (1, 'Prathamesh', 'prathamesh@vit.edu', 'pass123', 'student'),
                            (2, 'Canteen Admin', 'admin@canteen.com', 'admin123', 'admin'),
                            (3, 'Prof. Kulkarni', 'faculty@vit.edu', 'faculty123', 'faculty')
                        ON CONFLICT DO NOTHING
                        """
                    )
                    cur.execute("SELECT setval(pg_get_serial_sequence('users', 'user_id'), COALESCE((SELECT MAX(user_id) FROM users), 1))")

                cur.execute("SELECT COUNT(*) FROM menu")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        """
                        INSERT INTO menu (food_id, food_name, category, price, available) VALUES
                            (1, 'Vada Pav', 'Snacks', 20.00, 1),
                            (2, 'Samosa Plate', 'Snacks', 30.00, 1),
                            (3, 'Misal Pav', 'Breakfast', 55.00, 1),
                            (4, 'Poha', 'Breakfast', 25.00, 1),
                            (5, 'Masala Dosa', 'South Indian', 60.00, 1),
                            (6, 'Idli Sambar', 'South Indian', 40.00, 1),
                            (7, 'Veg Cheese Sandwich', 'Fast Food', 50.00, 1),
                            (8, 'Schezwan Fried Rice', 'Meals', 85.00, 1),
                            (9, 'Veg Mini Thali', 'Meals', 100.00, 1),
                            (10, 'Paneer Tikka Roll', 'Rolls', 75.00, 1),
                            (11, 'Cold Coffee', 'Beverages', 45.00, 1),
                            (12, 'Masala Chai', 'Beverages', 15.00, 1)
                        ON CONFLICT DO NOTHING
                        """
                    )
                    cur.execute("SELECT setval(pg_get_serial_sequence('menu', 'food_id'), COALESCE((SELECT MAX(food_id) FROM menu), 1))")

                cur.execute("SELECT COUNT(*) FROM food_popularity")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        """
                        INSERT INTO food_popularity (food_name, order_count) VALUES
                            ('Vada Pav', 18),
                            ('Masala Dosa', 14),
                            ('Misal Pav', 12),
                            ('Cold Coffee', 11),
                            ('Paneer Tikka Roll', 8),
                            ('Masala Chai', 15)
                        ON CONFLICT DO NOTHING
                        """
                    )

                cur.execute("SELECT COUNT(*) FROM orders")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        """
                        INSERT INTO orders (order_id, user_id, order_type, priority, status, payment_method, payment_status, total_price) VALUES
                            (1, 1, 'Vada Pav x2, Masala ', 0, 'completed', 'Online / UPI', 'Paid', 55.00),
                            (2, 1, 'Misal Pav x1', 0, 'pending', 'Cash', 'Pending', 55.00),
                            (3, 3, 'Masala Dosa x1, Cold', 3, 'pending', 'Online / UPI', 'Pending', 105.00)
                        ON CONFLICT DO NOTHING
                        """
                    )
                    cur.execute(
                        """
                        INSERT INTO order_items (item_id, order_id, item_name, quantity, price) VALUES
                            (1, 1, 'Vada Pav', 2, 20.00),
                            (2, 1, 'Masala Chai', 1, 15.00),
                            (3, 2, 'Misal Pav', 1, 55.00),
                            (4, 3, 'Masala Dosa', 1, 60.00),
                            (5, 3, 'Cold Coffee', 1, 45.00)
                        ON CONFLICT DO NOTHING
                        """
                    )
                    cur.execute("SELECT setval(pg_get_serial_sequence('orders', 'order_id'), COALESCE((SELECT MAX(order_id) FROM orders), 1))")
                    cur.execute("SELECT setval(pg_get_serial_sequence('order_items', 'item_id'), COALESCE((SELECT MAX(item_id) FROM order_items), 1))")

                # Seed 10 confirmed campus edges with default walking times (customizable by Admin)
                cur.execute(
                    """
                    INSERT INTO campus_walk_times (edge_key, from_node, to_node, graph_weight, walk_time_mins) VALUES
                        ('B1-SA', 'B1', 'SA', 2, 1),
                        ('SA-B3', 'SA', 'B3', 3, 2),
                        ('B1-BC', 'B1', 'BC', 3, 1),
                        ('BC-B3', 'BC', 'B3', 4, 2),
                        ('B3-B4', 'B3', 'B4', 1, 2),
                        ('B4-CANTEEN', 'B4', 'CANTEEN', 3, 3),
                        ('BC-KC', 'BC', 'KC', 3, 2),
                        ('KC-CANTEEN', 'KC', 'CANTEEN', 6, 4),
                        ('KC-B2', 'KC', 'B2', 1, 1),
                        ('B2-CANTEEN', 'B2', 'CANTEEN', 5, 3)
                    ON CONFLICT (edge_key) DO NOTHING
                    """
                )

                cur.execute(
                    """
                    INSERT INTO canteen_settings (setting_key, setting_value) VALUES
                        ('safety_buffer_mins', '2')
                    ON CONFLICT (setting_key) DO NOTHING
                    """
                )

                # One-time backfill of initial provisional prep times for the 12 existing menu items
                cur.execute("SELECT setting_value FROM canteen_settings WHERE setting_key = 'provisional_prep_seeded'")
                if cur.fetchone() is None:
                    provisional_times = [
                        ("Vada Pav", 3),
                        ("Samosa Plate", 3),
                        ("Misal Pav", 6),
                        ("Poha", 4),
                        ("Masala Dosa", 8),
                        ("Idli Sambar", 4),
                        ("Veg Cheese Sandwich", 6),
                        ("Schezwan Fried Rice", 10),
                        ("Veg Mini Thali", 9),
                        ("Paneer Tikka Roll", 8),
                        ("Cold Coffee", 3),
                        ("Masala Chai", 3),
                    ]
                    for fname, pmins in provisional_times:
                        cur.execute(
                            "UPDATE menu SET prep_time_mins = %s WHERE food_name = %s AND prep_time_mins IS NULL",
                            (pmins, fname),
                        )
                    cur.execute(
                        "INSERT INTO canteen_settings (setting_key, setting_value) VALUES ('provisional_prep_seeded', '1') ON CONFLICT (setting_key) DO NOTHING"
                    )

                # One-time expanded menu migration: keep existing items, update missing categories/images, insert new items with NULL prep_time_mins
                cur.execute("SELECT setting_value FROM canteen_settings WHERE setting_key = 'expanded_menu_seeded_v1'")
                if cur.fetchone() is None:
                    for fname, (cat, veg, img_url) in EXISTING_ITEM_DEFAULTS.items():
                        cur.execute(
                            """
                            UPDATE menu
                            SET category = %s,
                                is_veg = COALESCE(is_veg, %s),
                                image_url = COALESCE(NULLIF(image_url, ''), %s)
                            WHERE LOWER(food_name) = LOWER(%s)
                            """,
                            (cat, veg, img_url, fname),
                        )

                    cur.execute("UPDATE menu SET created_at = CURRENT_TIMESTAMP - INTERVAL '1 day'")

                    cur.execute("SELECT LOWER(food_name) FROM menu")
                    existing_names = {row[0] for row in cur.fetchall()}

                    cur.execute("SELECT COALESCE(MAX(food_id), 0) FROM menu")
                    next_fid = int(cur.fetchone()[0]) + 1

                    for fname, cat, prc, veg, img_url in EXPANDED_MENU_ITEMS:
                        if fname.lower() in existing_names:
                            continue
                        cur.execute(
                            """
                            INSERT INTO menu (food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url, created_at)
                            VALUES (%s, %s, %s, %s, 1, NULL, %s, %s, CURRENT_TIMESTAMP - INTERVAL '1 day')
                            """,
                            (next_fid, fname, cat, prc, veg, img_url),
                        )
                        existing_names.add(fname.lower())
                        next_fid += 1

                    cur.execute("SELECT setval(pg_get_serial_sequence('menu', 'food_id'), COALESCE((SELECT MAX(food_id) FROM menu), 1))")
                    cur.execute(
                        "INSERT INTO canteen_settings (setting_key, setting_value) VALUES ('expanded_menu_seeded_v1', '1') ON CONFLICT (setting_key) DO NOTHING"
                    )
    finally:
        conn.close()


def ensure_cpp_nav_binary():
    """Compile nav_cli from C++ sources if not present."""
    if os.path.isfile(NAV_BIN):
        return NAV_BIN
    src_cli = os.path.join(BACKEND_DIR, "nav_cli.cpp")
    src_graph = os.path.join(BACKEND_DIR, "data_structures", "CampusGraph.cpp")
    src_prep = os.path.join(BACKEND_DIR, "data_structures", "OrderPrepCalculator.cpp")
    res = subprocess.run(
        ["g++", "-std=c++11", src_cli, src_graph, src_prep, "-o", NAV_BIN],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not os.path.isfile(NAV_BIN):
        raise RuntimeError(f"Failed to compile C++ navigation binary: {res.stderr}")
    return NAV_BIN


def run_cpp_nav(args):
    """Thin bridge: execute C++ nav_cli and return parsed JSON."""
    nav_bin = ensure_cpp_nav_binary()
    res = subprocess.run([nav_bin] + args, capture_output=True, text=True, check=False)
    output = res.stdout.strip()
    if not output:
        raise RuntimeError(res.stderr.strip() or "Empty response from C++ navigation binary")
    return json.loads(output)


def ensure_cpp_heap_binary():
    """Compile menu_heap_cli from C++ Max Heap sources if not present."""
    if os.path.isfile(HEAP_BIN):
        return HEAP_BIN
    src_cli = os.path.join(BACKEND_DIR, "menu_heap_cli.cpp")
    src_heap = os.path.join(BACKEND_DIR, "data_structures", "MenuPriceHeap.cpp")
    res = subprocess.run(
        ["g++", "-std=c++11", src_cli, src_heap, "-o", HEAP_BIN],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not os.path.isfile(HEAP_BIN):
        raise RuntimeError(f"Failed to compile C++ Max Heap binary: {res.stderr}")
    return HEAP_BIN


def clean_tsv_field(value):
    return str(value if value is not None else "").replace("\t", " ").replace("\r", " ").replace("\n", " ")


def run_cpp_menu_heap(rows):
    """Pass menu records via stdin to C++ MenuPriceHeap and return C++-sorted JSON."""
    heap_bin = ensure_cpp_heap_binary()
    lines = []
    for r in rows:
        avail_int = 1 if int(r.get("available", 1)) == 1 else 0
        veg_int = 1 if int(r.get("is_veg", 1)) == 1 else 0
        pt = r.get("prep_time_mins")
        prep_int = int(pt) if pt not in (None, "", "NULL") and int(pt) > 0 else 0
        lines.append("\t".join([
            str(int(r["food_id"])),
            clean_tsv_field(r.get("food_name", "")),
            clean_tsv_field(r.get("category", "")),
            str(float(r["price"])),
            str(avail_int),
            str(veg_int),
            clean_tsv_field(r.get("image_url") or ""),
            str(prep_int),
            clean_tsv_field(r.get("created_at") or ""),
        ]))

    stdin_data = "\n".join(lines) + ("\n" if lines else "")
    res = subprocess.run([heap_bin], input=stdin_data, capture_output=True, text=True, check=False)
    output = res.stdout.strip()
    if res.returncode != 0 or not output:
        raise RuntimeError(res.stderr.strip() or output or "C++ Max Heap sorting failed")
    parsed = json.loads(output)
    if not parsed.get("success"):
        raise RuntimeError(parsed.get("error") or "C++ Max Heap returned an error")
    return parsed


def format_menu_rows(rows):
    for r in rows:
        r["food_id"] = int(r["food_id"])
        r["price"] = float(r["price"])
        r["available"] = int(r.get("available", 1)) == 1
        r["is_veg"] = int(r.get("is_veg", 1)) == 1
        r["image_url"] = (r.get("image_url") or "").strip() or None
        pt = r.get("prep_time_mins")
        if pt in (None, "", "NULL"):
            r["prep_time_mins"] = None
        else:
            pt_int = int(pt)
            r["prep_time_mins"] = pt_int if pt_int > 0 else None
    return rows


def get_walk_spec_and_buffer():
    """Read configured edge walking times and safety buffer from DB without modifying graph weights."""
    rows = run_query("SELECT edge_key, walk_time_mins FROM campus_walk_times")
    pairs = []
    for r in rows:
        wt = r.get("walk_time_mins")
        if wt not in (None, "", "NULL"):
            try:
                wt_int = int(wt)
                if wt_int > 0:
                    pairs.append(f"{r['edge_key']}={wt_int}")
            except Exception:
                pass
    buf_rows = run_query("SELECT setting_value FROM canteen_settings WHERE setting_key = 'safety_buffer_mins' LIMIT 1")
    safety_buffer = 2
    if buf_rows:
        try:
            safety_buffer = max(0, int(buf_rows[0]["setting_value"]))
        except Exception:
            safety_buffer = 2
    return ",".join(pairs), safety_buffer


def validate_menu_payload(body, require_prep=False):
    name = str(body.get("name", "")).strip()
    category = str(body.get("category", "")).strip()
    if not name:
        return None, "Food name cannot be empty."
    if not category:
        return None, "Category is mandatory."

    try:
        price = float(body.get("price"))
        if price < 0:
            return None, "Price must be valid and non-negative."
    except Exception:
        return None, "Price must be a valid number."

    raw_prep = body.get("prep_time_mins")
    if raw_prep in (None, "", "NULL"):
        if require_prep:
            return None, "Preparation time in minutes is mandatory when adding a new item."
        prep_time = None
    else:
        try:
            prep_time = int(raw_prep)
            if prep_time <= 0:
                return None, "Preparation time must be a positive number."
        except Exception:
            return None, "Preparation time must be a positive whole number."

    image_url = str(body.get("image_url") or "").strip()
    if image_url:
        lower_url = image_url.lower()
        is_http = lower_url.startswith("http://") or lower_url.startswith("https://")
        is_local = lower_url.startswith("images/") or lower_url.startswith("/images/")
        if not (is_http or is_local):
            return None, "Image URL must start with http://, https://, or images/."
        if is_http and not urllib.parse.urlparse(image_url).netloc:
            return None, "Please provide a valid Image URL."
    else:
        image_url = None

    return {
        "name": name,
        "category": category,
        "price": price,
        "prep_time_mins": prep_time,
        "image_url": image_url,
        "available": 1 if body.get("available", True) else 0,
        "is_veg": 1 if body.get("is_veg", True) else 0,
    }, None


class ReusableThreadingTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class CanteenApiHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def _allowed_origin(self):
        origin = self.headers.get("Origin", "").strip()
        if not origin:
            return None
        app_url = os.environ.get("APP_URL", "").rstrip("/")
        allowed = {
            f"http://localhost:{PORT}",
            f"http://127.0.0.1:{PORT}",
        }
        if app_url:
            allowed.add(app_url)
        if origin in allowed:
            return origin
        return None

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        allowed_origin = self._allowed_origin()
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Vary", "Origin")
        super().end_headers()

    def send_json_response(self, data, status_code=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _hydrate_order_items(self, orders):
        for o in orders:
            o["order_id"] = int(o["order_id"])
            o["user_id"] = int(o["user_id"])
            o["priority"] = int(o["priority"])
            o["total_price"] = float(o["total_price"])
            o["payment_method"] = o.get("payment_method") or "Cash"
            o["payment_status"] = o.get("payment_status") or "Pending"

            items = run_query(
                "SELECT item_id, item_name, quantity, price FROM order_items WHERE order_id = %s ORDER BY item_id ASC",
                f"SELECT item_id, item_name, quantity, price FROM order_items WHERE order_id = {o['order_id']}",
                params=(o["order_id"],),
            )
            for item in items:
                item["item_id"] = int(item["item_id"])
                item["quantity"] = int(item["quantity"])
                item["price"] = float(item["price"])
            o["items"] = items
        return orders

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Reject dotfiles or hidden path segments
        if any(part.startswith(".") for part in path.split("/") if part):
            self.send_json_response({"success": False, "error": "Forbidden"}, 403)
            return

        if path == "/health":
            self.send_json_response({"success": True, "status": "ok"})
            return

        if path.startswith("/api/"):
            try:
                if path == "/api/health":
                    rows = run_query("SELECT 1 AS status")
                    self.send_json_response({
                        "success": True,
                        "database": "connected",
                        "engine": "postgres" if USE_POSTGRES else "mysql",
                        "data": rows,
                    })

                elif path == "/api/server-info":
                    self.send_json_response({"success": True, "lan_ip": get_lan_ip(), "port": PORT})

                elif path == "/api/orders/payment-status":
                    query_params = urllib.parse.parse_qs(parsed.query)
                    order_id = query_params.get("order_id", [None])[0]
                    if not order_id:
                        self.send_json_response({"success": False, "error": "order_id is required"}, 400)
                        return
                    oid = int(order_id)
                    rows = run_query(
                        """
                        SELECT o.order_id, o.user_id, u.name AS student_name, o.order_type, o.status,
                               o.payment_method, o.payment_status, o.total_price, o.created_at
                        FROM orders o
                        LEFT JOIN users u ON o.user_id = u.user_id
                        WHERE o.order_id = %s
                        LIMIT 1
                        """,
                        f"""
                        SELECT o.order_id, o.user_id, u.name AS student_name, o.order_type, o.status,
                               o.payment_method, o.payment_status, o.total_price, o.created_at
                        FROM orders o
                        LEFT JOIN users u ON o.user_id = u.user_id
                        WHERE o.order_id = {oid}
                        LIMIT 1
                        """,
                        params=(oid,),
                    )
                    if not rows:
                        self.send_json_response({"success": False, "error": "Order not found"}, 404)
                        return
                    order = rows[0]
                    order["order_id"] = int(order["order_id"])
                    order["user_id"] = int(order["user_id"])
                    order["total_price"] = float(order["total_price"])
                    self.send_json_response({"success": True, "order": order})

                elif path == "/api/menu":
                    rows = run_query(
                        "SELECT food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url, created_at FROM menu ORDER BY food_id ASC"
                    )
                    format_menu_rows(rows)
                    self.send_json_response({"success": True, "menu": rows})

                elif path == "/api/menu/sorted-high-to-low":
                    query_params = urllib.parse.parse_qs(parsed.query)
                    cat = query_params.get("category", ["All"])[0].strip()
                    q = query_params.get("q", [""])[0].strip().lower()
                    veg_only = query_params.get("veg", ["0"])[0].strip().lower() in ("1", "true")
                    avail_only = query_params.get("available", ["0"])[0].strip().lower() in ("1", "true")
                    price_range = query_params.get("price_range", ["all"])[0].strip().lower()

                    rows = run_query(
                        "SELECT food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url, created_at FROM menu ORDER BY food_id ASC"
                    )

                    # Apply only active filters in Python (NO sorting here; C++ Max Heap sorts)
                    filtered = []
                    for r in rows:
                        r_cat = str(r.get("category", ""))
                        r_name = str(r.get("food_name", ""))
                        r_price = float(r["price"])
                        r_avail = int(r.get("available", 1)) == 1
                        r_veg = int(r.get("is_veg", 1)) == 1

                        if cat and cat.lower() != "all" and r_cat.lower() != cat.lower():
                            continue
                        if q and q not in r_name.lower() and q not in r_cat.lower():
                            continue
                        if veg_only and not r_veg:
                            continue
                        if avail_only and not r_avail:
                            continue
                        if price_range == "under40" and not (r_price < 40):
                            continue
                        if price_range == "40to80" and not (40 <= r_price <= 80):
                            continue
                        if price_range == "above80" and not (r_price > 80):
                            continue
                        filtered.append(r)

                    cpp_sorted = run_cpp_menu_heap(filtered)
                    self.send_json_response(cpp_sorted)

                elif path == "/api/navigation/route":
                    query_params = urllib.parse.parse_qs(parsed.query)
                    start_node = query_params.get("start", [""])[0].strip()
                    if not start_node:
                        self.send_json_response({"success": False, "message": "Starting node is required"}, 400)
                        return
                    walk_spec, _ = get_walk_spec_and_buffer()
                    cpp_args = [start_node] + (["--walk", walk_spec] if walk_spec else [])
                    cpp_result = run_cpp_nav(cpp_args)
                    status_code = 200 if cpp_result.get("success") else 400
                    self.send_json_response(cpp_result, status_code)

                elif path == "/api/navigation/config":
                    edges = run_query(
                        "SELECT edge_key, from_node, to_node, graph_weight, walk_time_mins FROM campus_walk_times ORDER BY edge_key ASC"
                    )
                    for e in edges:
                        e["graph_weight"] = int(e["graph_weight"])
                        wt = e.get("walk_time_mins")
                        e["walk_time_mins"] = int(wt) if wt not in (None, "", "NULL") and int(wt) > 0 else None
                    _, safety_buffer = get_walk_spec_and_buffer()
                    self.send_json_response({"success": True, "edges": edges, "safety_buffer_mins": safety_buffer})

                elif path == "/api/orders":
                    query_params = urllib.parse.parse_qs(parsed.query)
                    user_id = query_params.get("user_id", [None])[0]

                    if user_id:
                        uid = int(user_id)
                        orders = run_query(
                            """
                            SELECT o.order_id, o.user_id, u.name AS student_name, o.order_type, o.priority, o.status,
                                   o.payment_method, o.payment_status, o.total_price, o.created_at,
                                   FLOOR(EXTRACT(EPOCH FROM (NOW() - COALESCE(o.status_updated_at, o.created_at))) / 60)::INT AS elapsed_status_mins
                            FROM orders o
                            LEFT JOIN users u ON o.user_id = u.user_id
                            WHERE o.user_id = %s
                            ORDER BY o.order_id DESC
                            """,
                            f"""
                            SELECT o.order_id, o.user_id, u.name as student_name, o.order_type, o.priority, o.status,
                                   o.payment_method, o.payment_status, o.total_price, o.created_at,
                                   TIMESTAMPDIFF(MINUTE, COALESCE(o.status_updated_at, o.created_at), NOW()) AS elapsed_status_mins
                            FROM orders o
                            LEFT JOIN users u ON o.user_id = u.user_id
                            WHERE o.user_id = {uid}
                            ORDER BY o.order_id DESC
                            """,
                            params=(uid,),
                        )
                    else:
                        orders = run_query(
                            """
                            SELECT o.order_id, o.user_id, u.name AS student_name, o.order_type, o.priority, o.status,
                                   o.payment_method, o.payment_status, o.total_price, o.created_at,
                                   FLOOR(EXTRACT(EPOCH FROM (NOW() - COALESCE(o.status_updated_at, o.created_at))) / 60)::INT AS elapsed_status_mins
                            FROM orders o
                            LEFT JOIN users u ON o.user_id = u.user_id
                            ORDER BY o.order_id DESC
                            """
                        )

                    self._hydrate_order_items(orders)
                    for o in orders:
                        try:
                            o["elapsed_status_mins"] = max(0, int(o.get("elapsed_status_mins") or 0))
                        except Exception:
                            o["elapsed_status_mins"] = 0
                    self.send_json_response({"success": True, "orders": orders})

                elif path == "/api/queues":
                    pending = run_query(
                        """
                        SELECT o.order_id, o.user_id, u.name AS student_name, o.order_type, o.priority, o.status,
                               o.payment_method, o.payment_status, o.total_price, o.created_at
                        FROM orders o
                        LEFT JOIN users u ON o.user_id = u.user_id
                        WHERE o.status = 'pending'
                        ORDER BY o.order_id ASC
                        """
                    )
                    self._hydrate_order_items(pending)
                    normal = []
                    priority = []
                    for o in pending:
                        if o["priority"] > 0:
                            priority.append(o)
                        else:
                            normal.append(o)

                    priority.sort(key=lambda x: (-x["priority"], x["order_id"]))
                    self.send_json_response({"success": True, "normal_queue": normal, "priority_queue": priority})

                elif path == "/api/popularity":
                    rows = run_query("SELECT food_name, order_count FROM food_popularity ORDER BY order_count DESC")
                    for r in rows:
                        r["order_count"] = int(r["order_count"])
                    self.send_json_response({"success": True, "popularity": rows})

                else:
                    self.send_json_response({"success": False, "error": "Not Found"}, 404)
            except Exception as exc:
                self.send_json_response({"success": False, "error": str(exc)}, 500)
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            body = json.loads(post_data)
        except Exception:
            body = {}

        try:
            if path == "/api/auth/login":
                email = body.get("email", "").strip()
                password = body.get("password", "").strip()
                rows = run_query(
                    "SELECT user_id, name, email, role FROM users WHERE email = %s AND password = %s LIMIT 1",
                    f"SELECT user_id, name, email, role FROM users WHERE email = '{email.replace(chr(39), chr(39)*2)}' AND password = '{password.replace(chr(39), chr(39)*2)}' LIMIT 1",
                    params=(email, password),
                )
                if rows:
                    user = rows[0]
                    user["user_id"] = int(user["user_id"])
                    self.send_json_response({"success": True, "user": user})
                else:
                    self.send_json_response({"success": False, "error": "Invalid email or password"}, 401)

            elif path == "/api/auth/register":
                name = body.get("name", "").strip()
                email = body.get("email", "").strip()
                password = body.get("password", "").strip()
                role = body.get("role", "student").strip().lower()

                if not email or not password or not name:
                    self.send_json_response({"success": False, "error": "Name, email and password are required"}, 400)
                    return

                if role not in ("student", "faculty"):
                    role = "student"

                clean_name = name.replace("'", "''")
                clean_email = email.replace("'", "''")
                clean_pass = password.replace("'", "''")

                existing = run_query(
                    "SELECT user_id FROM users WHERE email = %s LIMIT 1",
                    f"SELECT user_id FROM users WHERE email = '{clean_email}' LIMIT 1",
                    params=(email,),
                )
                if existing:
                    self.send_json_response({"success": False, "error": "An account with this email already exists"}, 400)
                    return

                if USE_POSTGRES:
                    new_user_rows = run_pg_query(
                        "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s) RETURNING user_id, name, email, role",
                        params=(name, email, password, role),
                    )
                else:
                    run_mysql_query(
                        f"INSERT INTO users (name, email, password, role) VALUES ('{clean_name}', '{clean_email}', '{clean_pass}', '{role}')",
                        fetch=False,
                    )
                    new_user_rows = run_mysql_query(
                        f"SELECT user_id, name, email, role FROM users WHERE email = '{clean_email}' LIMIT 1"
                    )

                if new_user_rows:
                    user = new_user_rows[0]
                    user["user_id"] = int(user["user_id"])
                    self.send_json_response({"success": True, "user": user})
                else:
                    self.send_json_response({"success": False, "error": "Failed to create user account"}, 500)

            elif path == "/api/orders/place":
                user_id = int(body.get("user_id", 1))
                requested_priority = int(body.get("priority", 0))
                items = body.get("items", [])

                if not items:
                    self.send_json_response({"success": False, "error": "No items in order"}, 400)
                    return

                total_plates = sum(int(i.get("quantity", 1)) for i in items)
                if any(int(i.get("quantity", 1)) <= 0 for i in items) or total_plates <= 0:
                    self.send_json_response({"success": False, "error": "Item quantity must be at least 1"}, 400)
                    return

                if total_plates > 50:
                    self.send_json_response(
                        {
                            "success": False,
                            "code": "ADVANCE_ORDER_REQUIRED",
                            "error": f"Order has {total_plates} plates (exceeds the 50-plate instant limit). You have to give an advance order for such requirements.",
                        },
                        400,
                    )
                    return

                user_rows = run_query(
                    "SELECT role FROM users WHERE user_id = %s LIMIT 1",
                    f"SELECT role FROM users WHERE user_id = {user_id} LIMIT 1",
                    params=(user_id,),
                )
                if not user_rows:
                    self.send_json_response({"success": False, "error": "User does not exist"}, 401)
                    return

                user_role = user_rows[0].get("role", "student").lower()
                if user_role in ("faculty", "admin"):
                    priority = requested_priority if requested_priority > 0 else 3
                else:
                    priority = 0

                total_price = sum(float(i.get("price", 0)) * int(i.get("quantity", 1)) for i in items)
                summary_parts = [f"{i.get('food_name')} x{i.get('quantity')}" for i in items]
                order_type = ", ".join(summary_parts)[:20] if summary_parts else "Meal"

                payment_method = body.get("payment_method", "Cash")
                if payment_method not in ("Cash", "Online / UPI"):
                    payment_method = "Cash"
                payment_status = "Pending"

                if USE_POSTGRES:
                    inserted = run_pg_query(
                        """
                        INSERT INTO orders (user_id, order_type, priority, status, total_price, payment_method, payment_status)
                        VALUES (%s, %s, %s, 'pending', %s, %s, %s)
                        RETURNING order_id
                        """,
                        params=(user_id, order_type, priority, total_price, payment_method, payment_status),
                    )
                    order_id = int(inserted[0]["order_id"])

                    for itm in items:
                        fname = str(itm.get("food_name", ""))
                        qty = int(itm.get("quantity", 1))
                        prc = float(itm.get("price", 0))
                        run_pg_query(
                            "INSERT INTO order_items (order_id, item_name, quantity, price) VALUES (%s, %s, %s, %s)",
                            params=(order_id, fname, qty, prc),
                            fetch=False,
                        )
                        run_pg_query(
                            """
                            INSERT INTO food_popularity (food_name, order_count)
                            VALUES (%s, %s)
                            ON CONFLICT (food_name) DO UPDATE
                            SET order_count = food_popularity.order_count + EXCLUDED.order_count
                            """,
                            params=(fname, qty),
                            fetch=False,
                        )
                else:
                    order_sql = f"""
                    INSERT INTO orders (user_id, order_type, priority, status, total_price, payment_method, payment_status)
                    VALUES ({user_id}, '{order_type.replace("'", "''")}', {priority}, 'pending', {total_price}, '{payment_method}', '{payment_status}');
                    SELECT LAST_INSERT_ID() as order_id;
                    """
                    rows = run_mysql_query(order_sql)
                    order_id = None
                    for r in rows:
                        if "order_id" in r:
                            order_id = int(r["order_id"])
                            break
                    if not order_id:
                        max_row = run_mysql_query("SELECT MAX(order_id) as order_id FROM orders")
                        order_id = int(max_row[0]["order_id"])

                    for itm in items:
                        fname = itm.get("food_name", "").replace("'", "''")
                        qty = int(itm.get("quantity", 1))
                        prc = float(itm.get("price", 0))
                        run_mysql_query(
                            f"INSERT INTO order_items (order_id, item_name, quantity, price) VALUES ({order_id}, '{fname}', {qty}, {prc})",
                            fetch=False,
                        )
                        run_mysql_query(
                            f"INSERT INTO food_popularity (food_name, order_count) VALUES ('{fname}', {qty}) ON DUPLICATE KEY UPDATE order_count = order_count + {qty}",
                            fetch=False,
                        )

                self.send_json_response({
                    "success": True,
                    "order_id": order_id,
                    "priority": priority,
                    "total_price": total_price,
                    "payment_method": payment_method,
                    "payment_status": payment_status,
                    "status": "pending",
                })

            elif path == "/api/orders/update-payment":
                order_id = int(body.get("order_id"))
                new_payment_status = body.get("payment_status", "Paid").strip()
                admin_id = int(body.get("admin_id", 0))

                if admin_id > 0:
                    admin_check = run_query(
                        "SELECT role FROM users WHERE user_id = %s LIMIT 1",
                        f"SELECT role FROM users WHERE user_id = {admin_id} LIMIT 1",
                        params=(admin_id,),
                    )
                    if not admin_check or admin_check[0].get("role") != "admin":
                        self.send_json_response(
                            {"success": False, "error": "Unauthorized: Only Canteen Staff/Admin can confirm payments."},
                            403,
                        )
                        return

                if new_payment_status not in ("Paid", "Pending", "Unpaid / Remaining"):
                    new_payment_status = "Paid"

                run_query(
                    "UPDATE orders SET payment_status = %s WHERE order_id = %s",
                    f"UPDATE orders SET payment_status = '{new_payment_status}' WHERE order_id = {order_id}",
                    params=(new_payment_status, order_id),
                    fetch=False,
                )
                self.send_json_response({"success": True, "order_id": order_id, "payment_status": new_payment_status})

            elif path == "/api/orders/confirm-upi":
                order_id = int(body.get("order_id"))
                rows = run_query(
                    "SELECT order_id, payment_status FROM orders WHERE order_id = %s LIMIT 1",
                    f"SELECT order_id, payment_status FROM orders WHERE order_id = {order_id} LIMIT 1",
                    params=(order_id,),
                )
                if not rows:
                    self.send_json_response({"success": False, "error": "Order not found"}, 404)
                    return
                run_query(
                    "UPDATE orders SET payment_status = 'Paid', payment_method = 'Online / UPI' WHERE order_id = %s",
                    f"UPDATE orders SET payment_status = 'Paid', payment_method = 'Online / UPI' WHERE order_id = {order_id}",
                    params=(order_id,),
                    fetch=False,
                )
                self.send_json_response({"success": True, "order_id": order_id, "payment_status": "Paid"})

            elif path == "/api/orders/process-next":
                queue_type = body.get("queue", "any")
                if queue_type == "priority":
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' AND priority > 0 ORDER BY priority DESC, order_id ASC LIMIT 1"
                elif queue_type == "normal":
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' AND priority = 0 ORDER BY order_id ASC LIMIT 1"
                else:
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' ORDER BY CASE WHEN priority > 0 THEN 0 ELSE 1 END, priority DESC, order_id ASC LIMIT 1"

                rows = run_query(sql)
                if not rows:
                    self.send_json_response({"success": False, "error": "No pending orders in queue"}, 404)
                    return

                next_order_id = int(rows[0]["order_id"])
                run_query(
                    "UPDATE orders SET status = 'completed' WHERE order_id = %s",
                    f"UPDATE orders SET status = 'completed' WHERE order_id = {next_order_id}",
                    params=(next_order_id,),
                    fetch=False,
                )
                self.send_json_response({"success": True, "processed_order_id": next_order_id, "status": "completed"})

            elif path == "/api/orders/cancel":
                order_id = int(body.get("order_id"))
                check = run_query(
                    "SELECT status, created_at, EXTRACT(EPOCH FROM (NOW() - created_at))::INT AS elapsed_sec FROM orders WHERE order_id = %s",
                    f"SELECT status, created_at, TIMESTAMPDIFF(SECOND, created_at, NOW()) as elapsed_sec FROM orders WHERE order_id = {order_id}",
                    params=(order_id,),
                )
                if not check:
                    self.send_json_response({"success": False, "error": "Order not found"}, 404)
                    return

                order_status = check[0]["status"]
                if order_status != "pending":
                    self.send_json_response({"success": False, "error": f"Cannot cancel order with status '{order_status}'"}, 400)
                    return

                try:
                    elapsed = int(check[0].get("elapsed_sec", 0))
                except Exception:
                    elapsed = 0

                if elapsed > 60:
                    self.send_json_response(
                        {
                            "success": False,
                            "error": f"Cancellation window expired ({elapsed}s elapsed). Orders can only be cancelled within 60 seconds of placement.",
                        },
                        400,
                    )
                    return

                run_query(
                    "UPDATE orders SET status = 'cancelled' WHERE order_id = %s",
                    f"UPDATE orders SET status = 'cancelled' WHERE order_id = {order_id}",
                    params=(order_id,),
                    fetch=False,
                )
                self.send_json_response({
                    "success": True,
                    "order_id": order_id,
                    "status": "cancelled",
                    "message": "Order cancelled within 1-minute window",
                })

            elif path == "/api/orders/restore":
                order_id = int(body.get("order_id"))
                run_query(
                    "UPDATE orders SET status = 'pending' WHERE order_id = %s",
                    f"UPDATE orders SET status = 'pending' WHERE order_id = {order_id}",
                    params=(order_id,),
                    fetch=False,
                )
                self.send_json_response({"success": True, "order_id": order_id, "status": "pending"})

            elif path == "/api/orders/update-status":
                order_id = int(body.get("order_id"))
                new_status = body.get("status", "preparing").strip().lower()
                admin_id = int(body.get("admin_id", 0))

                if admin_id > 0:
                    admin_check = run_query(
                        "SELECT role FROM users WHERE user_id = %s LIMIT 1",
                        f"SELECT role FROM users WHERE user_id = {admin_id} LIMIT 1",
                        params=(admin_id,),
                    )
                    if not admin_check or admin_check[0].get("role") != "admin":
                        self.send_json_response({"success": False, "error": "Unauthorized: Only Admin can update order status."}, 403)
                        return

                if new_status not in ("pending", "preparing", "ready", "completed", "cancelled"):
                    self.send_json_response({"success": False, "error": "Invalid order status"}, 400)
                    return

                run_query(
                    "UPDATE orders SET status = %s, status_updated_at = NOW() WHERE order_id = %s",
                    f"UPDATE orders SET status = '{new_status}', status_updated_at = NOW() WHERE order_id = {order_id}",
                    params=(new_status, order_id),
                    fetch=False,
                )
                self.send_json_response({"success": True, "order_id": order_id, "status": new_status})

            elif path == "/api/orders/estimate":
                start_node = str(body.get("start", "B1")).strip()
                order_status = str(body.get("order_status", "pending")).strip().lower()
                elapsed_mins = int(body.get("elapsed_mins", 0))
                req_items = body.get("items", [])

                menu_rows = run_query("SELECT food_name, prep_time_mins FROM menu")
                prep_lookup = {}
                for mr in menu_rows:
                    pt = mr.get("prep_time_mins")
                    prep_lookup[mr["food_name"].strip().lower()] = int(pt) if pt not in (None, "", "NULL") and int(pt) > 0 else 0

                item_tokens = []
                for itm in req_items:
                    name = str(itm.get("food_name") or itm.get("item_name") or "").replace("|", " ").replace(";;", " ").strip()
                    qty = max(1, int(itm.get("quantity", 1)))
                    pmins = prep_lookup.get(name.lower(), 0)
                    item_tokens.append(f"{name}|{qty}|{pmins}")

                walk_spec, safety_buffer = get_walk_spec_and_buffer()
                cpp_args = [
                    "--estimate",
                    "--start", start_node,
                    "--status", order_status,
                    "--elapsed", str(max(0, elapsed_mins)),
                    "--buffer", str(safety_buffer),
                    "--walk", walk_spec,
                    "--items", ";;".join(item_tokens),
                ]
                cpp_result = run_cpp_nav(cpp_args)
                cpp_result["success"] = True
                self.send_json_response(cpp_result)

            elif path == "/api/navigation/walk-times":
                admin_id = int(body.get("admin_id", 0))
                if admin_id > 0:
                    admin_check = run_query(
                        "SELECT role FROM users WHERE user_id = %s LIMIT 1",
                        f"SELECT role FROM users WHERE user_id = {admin_id} LIMIT 1",
                        params=(admin_id,),
                    )
                    if not admin_check or admin_check[0].get("role") != "admin":
                        self.send_json_response({"success": False, "error": "Unauthorized: Admin access required."}, 403)
                        return

                edges = body.get("edges", [])
                for edge in edges:
                    ekey = str(edge.get("edge_key", "")).strip().upper()
                    wt = edge.get("walk_time_mins")
                    wt_val = int(wt) if wt not in (None, "", "NULL") and int(wt) > 0 else None
                    if ekey:
                        if USE_POSTGRES:
                            run_pg_query(
                                "UPDATE campus_walk_times SET walk_time_mins = %s WHERE edge_key = %s",
                                params=(wt_val, ekey),
                                fetch=False,
                            )
                        else:
                            sql_wt = str(wt_val) if wt_val is not None else "NULL"
                            run_mysql_query(
                                f"UPDATE campus_walk_times SET walk_time_mins = {sql_wt} WHERE edge_key = '{ekey.replace(chr(39), '')}'",
                                fetch=False,
                            )

                if "safety_buffer_mins" in body:
                    buf_val = max(0, int(body.get("safety_buffer_mins", 2)))
                    if USE_POSTGRES:
                        run_pg_query(
                            """
                            INSERT INTO canteen_settings (setting_key, setting_value)
                            VALUES ('safety_buffer_mins', %s)
                            ON CONFLICT (setting_key) DO UPDATE SET setting_value = EXCLUDED.setting_value
                            """,
                            params=(str(buf_val),),
                            fetch=False,
                        )
                    else:
                        run_mysql_query(
                            f"INSERT INTO canteen_settings (setting_key, setting_value) VALUES ('safety_buffer_mins', '{buf_val}') ON DUPLICATE KEY UPDATE setting_value = '{buf_val}'",
                            fetch=False,
                        )

                self.send_json_response({"success": True, "message": "Walking times and safety buffer saved."})

            elif path == "/api/menu/add":
                cleaned, err = validate_menu_payload(body, require_prep=True)
                if err:
                    self.send_json_response({"success": False, "error": err}, 400)
                    return

                max_id_row = run_query("SELECT COALESCE(MAX(food_id), 0) + 1 AS next_id FROM menu")
                next_id = int(max_id_row[0]["next_id"]) if max_id_row else 1

                if USE_POSTGRES:
                    run_pg_query(
                        """
                        INSERT INTO menu (food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                        """,
                        params=(
                            next_id,
                            cleaned["name"],
                            cleaned["category"],
                            cleaned["price"],
                            cleaned["available"],
                            cleaned["prep_time_mins"],
                            cleaned["is_veg"],
                            cleaned["image_url"],
                        ),
                        fetch=False,
                    )
                    run_pg_query(
                        "SELECT setval(pg_get_serial_sequence('menu', 'food_id'), COALESCE((SELECT MAX(food_id) FROM menu), 1))",
                        fetch=False,
                    )
                else:
                    name = cleaned["name"].replace("'", "''")
                    cat = cleaned["category"].replace("'", "''")
                    prep_sql = str(cleaned["prep_time_mins"]) if cleaned["prep_time_mins"] is not None else "NULL"
                    img_sql = "'" + cleaned["image_url"].replace("'", "''") + "'" if cleaned["image_url"] else "NULL"
                    run_mysql_query(
                        f"INSERT INTO menu (food_id, food_name, category, price, available, prep_time_mins, is_veg, image_url) VALUES ({next_id}, '{name}', '{cat}', {cleaned['price']}, {cleaned['available']}, {prep_sql}, {cleaned['is_veg']}, {img_sql})",
                        fetch=False,
                    )
                self.send_json_response({"success": True, "message": f"Item added successfully with ID #{next_id}"})

            elif path == "/api/menu/update":
                fid = int(body.get("food_id"))
                cleaned, err = validate_menu_payload(body, require_prep=False)
                if err:
                    self.send_json_response({"success": False, "error": err}, 400)
                    return

                name = cleaned["name"].replace("'", "''")
                cat = cleaned["category"].replace("'", "''")
                prep_sql = str(cleaned["prep_time_mins"]) if cleaned["prep_time_mins"] is not None else "NULL"
                img_sql = "'" + cleaned["image_url"].replace("'", "''") + "'" if cleaned["image_url"] else "NULL"
                run_query(
                    """
                    UPDATE menu
                    SET food_name = %s, category = %s, price = %s, available = %s,
                        prep_time_mins = %s, is_veg = %s, image_url = %s
                    WHERE food_id = %s
                    """,
                    f"UPDATE menu SET food_name = '{name}', category = '{cat}', price = {cleaned['price']}, available = {cleaned['available']}, prep_time_mins = {prep_sql}, is_veg = {cleaned['is_veg']}, image_url = {img_sql} WHERE food_id = {fid}",
                    params=(
                        cleaned["name"],
                        cleaned["category"],
                        cleaned["price"],
                        cleaned["available"],
                        cleaned["prep_time_mins"],
                        cleaned["is_veg"],
                        cleaned["image_url"],
                        fid,
                    ),
                    fetch=False,
                )
                self.send_json_response({"success": True, "message": "Item updated successfully"})

            elif path == "/api/menu/toggle-availability":
                fid = int(body.get("food_id"))
                avail = 1 if body.get("available", True) else 0
                run_query(
                    "UPDATE menu SET available = %s WHERE food_id = %s",
                    f"UPDATE menu SET available = {avail} WHERE food_id = {fid}",
                    params=(avail, fid),
                    fetch=False,
                )
                self.send_json_response({"success": True, "food_id": fid, "available": avail == 1})

            elif path == "/api/menu/delete":
                fid = int(body.get("food_id"))
                if USE_POSTGRES:
                    conn = psycopg2.connect(DATABASE_URL)
                    try:
                        with conn:
                            with conn.cursor() as cur:
                                cur.execute("DELETE FROM menu WHERE food_id = %s", (fid,))
                                cur.execute(
                                    """
                                    WITH ranked AS (
                                        SELECT food_id AS old_id, ROW_NUMBER() OVER (ORDER BY food_id ASC) AS new_id
                                        FROM menu
                                    )
                                    UPDATE menu m
                                    SET food_id = -r.new_id
                                    FROM ranked r
                                    WHERE m.food_id = r.old_id
                                    """
                                )
                                cur.execute("UPDATE menu SET food_id = -food_id WHERE food_id < 0")
                                cur.execute(
                                    "SELECT setval(pg_get_serial_sequence('menu', 'food_id'), COALESCE((SELECT MAX(food_id) FROM menu), 1))"
                                )
                    finally:
                        conn.close()
                else:
                    run_mysql_query(f"DELETE FROM menu WHERE food_id = {fid}", fetch=False)
                    resequence_sql = """
                    SET @new_id = 0;
                    UPDATE menu SET food_id = (@new_id := @new_id + 1) ORDER BY food_id ASC;
                    """
                    run_mysql_query(resequence_sql, fetch=False)

                self.send_json_response({"success": True, "message": "Item deleted and menu IDs resequenced successfully"})

            else:
                self.send_json_response({"success": False, "error": "Not Found"}, 404)

        except Exception as exc:
            self.send_json_response({"success": False, "error": str(exc)}, 500)


def main():
    ensure_pg_schema()
    os.chdir(FRONTEND_DIR)
    engine_label = "PostgreSQL (DATABASE_URL)" if USE_POSTGRES else f"MySQL ({DB_NAME})"
    with ReusableThreadingTCPServer(("0.0.0.0", PORT), CanteenApiHandler) as httpd:
        print("=======================================================")
        print("  Smart Canteen Management Web Server & REST API       ")
        print(f"  Listening on: http://0.0.0.0:{PORT}")
        print(f"  Database Engine: {engine_label}")
        print("=======================================================")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopping...")
            httpd.server_close()


if __name__ == "__main__":
    main()
