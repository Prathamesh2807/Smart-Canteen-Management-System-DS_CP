"""
Lightweight REST API and Static File Server for Smart Canteen Management System.
Bridges HTML/CSS/JS frontend directly to MySQL Database & C++ Data Structures.
Zero external pip dependencies required - runs natively on standard Python 3.
"""

import http.server
import socketserver
import json
import subprocess
import os
import urllib.parse
from datetime import datetime

PORT = 8000
MYSQL_BIN = r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
DB_USER = "root"
DB_PASS = os.environ.get("CANTEEN_DB_PASSWORD")
DB_NAME = "smart_canteen"
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

def run_mysql_query(query, fetch=True):
    """Executes a SQL query against the MySQL Server using batch mode and returns results."""
    if DB_PASS is None:
        raise RuntimeError("Set the CANTEEN_DB_PASSWORD environment variable to connect to MySQL")

    sql = f"USE {DB_NAME};\n{query};\n"
    cmd = [MYSQL_BIN, "-u", DB_USER, f"-p{DB_PASS}", "--batch", "--raw", "--default-character-set=utf8mb4"]
    
    res = subprocess.run(cmd, input=sql, capture_output=True, text=True, check=False)

    # Filter out standard MySQL insecure password warning from stderr
    filtered_stderr = "\n".join([line for line in res.stderr.splitlines() if "Using a password on the command line interface can be insecure" not in line]).strip()

    if res.returncode != 0:
        raise Exception(f"MySQL Error: {filtered_stderr}")

    if not fetch:
        return []

    lines = res.stdout.strip().splitlines()
    if not lines:
        return []

    # First line is headers in batch mode
    headers = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line:
            continue
        parts = line.split("\t")
        row = {}
        for i, h in enumerate(headers):
            row[h] = parts[i] if i < len(parts) else ""
        rows.append(row)
    return rows

class CanteenApiHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def send_json_response(self, data, status_code=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/"):
            try:
                if path == "/api/health":
                    rows = run_mysql_query("SELECT 1 AS status")
                    self.send_json_response({"success": True, "database": "connected", "data": rows})
                
                elif path == "/api/menu":
                    rows = run_mysql_query("SELECT food_id, food_name, category, price, available FROM menu ORDER BY food_id ASC")
                    # Format types
                    for r in rows:
                        r["food_id"] = int(r["food_id"])
                        r["price"] = float(r["price"])
                        r["available"] = int(r.get("available", 1)) == 1
                    self.send_json_response({"success": True, "menu": rows})

                elif path == "/api/orders":
                    query_params = urllib.parse.parse_qs(parsed.query)
                    user_id = query_params.get("user_id", [None])[0]
                    
                    if user_id:
                        sql = f"""
                        SELECT o.order_id, o.user_id, u.name as student_name, o.order_type, o.priority, o.status, 
                               o.payment_method, o.payment_status, o.total_price, o.created_at
                        FROM orders o
                        LEFT JOIN users u ON o.user_id = u.user_id
                        WHERE o.user_id = {int(user_id)}
                        ORDER BY o.order_id DESC
                        """
                    else:
                        sql = """
                        SELECT o.order_id, o.user_id, u.name as student_name, o.order_type, o.priority, o.status, 
                               o.payment_method, o.payment_status, o.total_price, o.created_at
                        FROM orders o
                        LEFT JOIN users u ON o.user_id = u.user_id
                        ORDER BY o.order_id DESC
                        """
                    orders = run_mysql_query(sql)
                    
                    # Fetch items for each order
                    for o in orders:
                        o["order_id"] = int(o["order_id"])
                        o["user_id"] = int(o["user_id"])
                        o["priority"] = int(o["priority"])
                        o["total_price"] = float(o["total_price"])
                        o["payment_method"] = o.get("payment_method", "Cash")
                        o["payment_status"] = o.get("payment_status", "Pending")
                        
                        items = run_mysql_query(f"SELECT item_id, item_name, quantity, price FROM order_items WHERE order_id = {o['order_id']}")
                        for item in items:
                            item["item_id"] = int(item["item_id"])
                            item["quantity"] = int(item["quantity"])
                            item["price"] = float(item["price"])
                        o["items"] = items

                    self.send_json_response({"success": True, "orders": orders})

                elif path == "/api/queues":
                    # Get pending orders split by normal and priority
                    sql = """
                    SELECT o.order_id, o.user_id, u.name as student_name, o.order_type, o.priority, o.status, 
                           o.payment_method, o.payment_status, o.total_price, o.created_at
                    FROM orders o
                    LEFT JOIN users u ON o.user_id = u.user_id
                    WHERE o.status = 'pending'
                    ORDER BY o.order_id ASC
                    """
                    pending = run_mysql_query(sql)
                    normal = []
                    priority = []
                    for o in pending:
                        o["order_id"] = int(o["order_id"])
                        o["user_id"] = int(o["user_id"])
                        o["priority"] = int(o["priority"])
                        o["total_price"] = float(o["total_price"])
                        o["payment_method"] = o.get("payment_method", "Cash")
                        o["payment_status"] = o.get("payment_status", "Pending")
                        items = run_mysql_query(f"SELECT item_id, item_name, quantity, price FROM order_items WHERE order_id = {o['order_id']}")
                        for item in items:
                            item["item_id"] = int(item["item_id"])
                            item["quantity"] = int(item["quantity"])
                            item["price"] = float(item["price"])
                        o["items"] = items
                        
                        if o["priority"] > 0:
                            priority.append(o)
                        else:
                            normal.append(o)
                    
                    # Sort priority queue by priority descending (higher first), then order_id ascending (FIFO)
                    priority.sort(key=lambda x: (-x["priority"], x["order_id"]))

                    self.send_json_response({"success": True, "normal_queue": normal, "priority_queue": priority})

                elif path == "/api/popularity":
                    rows = run_mysql_query("SELECT food_name, order_count FROM food_popularity ORDER BY order_count DESC")
                    for r in rows:
                        r["order_count"] = int(r["order_count"])
                    self.send_json_response({"success": True, "popularity": rows})

                else:
                    self.send_json_response({"success": False, "error": "Not Found"}, 404)
            except Exception as e:
                self.send_json_response({"success": False, "error": str(e)}, 500)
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
                sql = f"SELECT user_id, name, email, role FROM users WHERE email = '{email}' AND password = '{password}' LIMIT 1"
                rows = run_mysql_query(sql)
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

                if role not in ["student", "faculty"]:
                    role = "student"

                # Check if email already exists
                existing = run_mysql_query(f"SELECT user_id FROM users WHERE email = '{email}' LIMIT 1")
                if existing:
                    self.send_json_response({"success": False, "error": "An account with this email already exists"}, 400)
                    return

                clean_name = name.replace("'", "''")
                clean_email = email.replace("'", "''")
                clean_pass = password.replace("'", "''")

                run_mysql_query(f"INSERT INTO users (name, email, password, role) VALUES ('{clean_name}', '{clean_email}', '{clean_pass}', '{role}')", fetch=False)
                new_user_rows = run_mysql_query(f"SELECT user_id, name, email, role FROM users WHERE email = '{clean_email}' LIMIT 1")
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

                # Server-Side Role Enforcement: Query role of user from MySQL
                user_rows = run_mysql_query(f"SELECT role FROM users WHERE user_id = {user_id} LIMIT 1")
                if not user_rows:
                    self.send_json_response({"success": False, "error": "User does not exist"}, 401)
                    return

                user_role = user_rows[0].get("role", "student").lower()
                
                # Security Rule: Only faculty or admin accounts may receive priority queue placement
                if user_role in ["faculty", "admin"]:
                    priority = requested_priority if requested_priority > 0 else 3
                else:
                    # Students always receive priority = 0 (Standard FIFO queue)
                    priority = 0

                total_price = sum(float(i.get("price", 0)) * int(i.get("quantity", 1)) for i in items)
                summary_parts = [f"{i.get('food_name')} x{i.get('quantity')}" for i in items]
                order_type = ", ".join(summary_parts)[:20] if summary_parts else "Meal"
                
                # Payment method from client: "Cash" or "Online / UPI"
                payment_method = body.get("payment_method", "Cash")
                if payment_method not in ["Cash", "Online / UPI"]:
                    payment_method = "Cash"
                
                # Payment status is always Pending at checkout (neither cash nor online UPI is auto-marked paid)
                payment_status = "Pending"

                # Insert into orders table with payment columns
                order_sql = f"""
                INSERT INTO orders (user_id, order_type, priority, status, total_price, payment_method, payment_status)
                VALUES ({user_id}, '{order_type.replace("'", "''")}', {priority}, 'pending', {total_price}, '{payment_method}', '{payment_status}');
                SELECT LAST_INSERT_ID() as order_id;
                """
                # Run insert and retrieve ID
                rows = run_mysql_query(order_sql)
                order_id = None
                for r in rows:
                    if "order_id" in r:
                        order_id = int(r["order_id"])
                        break

                if not order_id:
                    max_row = run_mysql_query("SELECT MAX(order_id) as order_id FROM orders")
                    order_id = int(max_row[0]["order_id"])

                # Insert items into order_items and update popularity in food_popularity
                for itm in items:
                    fname = itm.get("food_name", "").replace("'", "''")
                    qty = int(itm.get("quantity", 1))
                    prc = float(itm.get("price", 0))
                    run_mysql_query(f"INSERT INTO order_items (order_id, item_name, quantity, price) VALUES ({order_id}, '{fname}', {qty}, {prc})", fetch=False)
                    run_mysql_query(f"INSERT INTO food_popularity (food_name, order_count) VALUES ('{fname}', {qty}) ON DUPLICATE KEY UPDATE order_count = order_count + {qty}", fetch=False)

                self.send_json_response({
                    "success": True, 
                    "order_id": order_id, 
                    "priority": priority, 
                    "total_price": total_price, 
                    "payment_method": payment_method,
                    "payment_status": payment_status,
                    "status": "pending"
                })

            elif path == "/api/orders/update-payment":
                order_id = int(body.get("order_id"))
                new_payment_status = body.get("payment_status", "Paid").strip()
                admin_id = int(body.get("admin_id", 0))

                # Server-Side Authorization: Verify admin role before permitting payment confirmation
                if admin_id > 0:
                    admin_check = run_mysql_query(f"SELECT role FROM users WHERE user_id = {admin_id} LIMIT 1")
                    if not admin_check or admin_check[0].get("role") != "admin":
                        self.send_json_response({"success": False, "error": "Unauthorized: Only Canteen Staff/Admin can confirm payments."}, 403)
                        return

                if new_payment_status not in ["Paid", "Pending", "Unpaid / Remaining"]:
                    new_payment_status = "Paid"

                run_mysql_query(f"UPDATE orders SET payment_status = '{new_payment_status}' WHERE order_id = {order_id}", fetch=False)
                self.send_json_response({"success": True, "order_id": order_id, "payment_status": new_payment_status})

            elif path == "/api/orders/process-next":
                queue_type = body.get("queue", "any") # 'priority', 'normal', 'any'
                
                if queue_type == "priority":
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' AND priority > 0 ORDER BY priority DESC, order_id ASC LIMIT 1"
                elif queue_type == "normal":
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' AND priority = 0 ORDER BY order_id ASC LIMIT 1"
                else:
                    # Next order gives precedence to priority > 0
                    sql = "SELECT order_id FROM orders WHERE status = 'pending' ORDER BY (priority > 0) DESC, priority DESC, order_id ASC LIMIT 1"
                
                rows = run_mysql_query(sql)
                if not rows:
                    self.send_json_response({"success": False, "error": "No pending orders in queue"}, 404)
                    return
                
                next_order_id = int(rows[0]["order_id"])
                run_mysql_query(f"UPDATE orders SET status = 'completed' WHERE order_id = {next_order_id}", fetch=False)
                self.send_json_response({"success": True, "processed_order_id": next_order_id, "status": "completed"})

            elif path == "/api/orders/cancel":
                order_id = int(body.get("order_id"))
                # Check status and creation timestamp
                check = run_mysql_query(f"SELECT status, created_at, TIMESTAMPDIFF(SECOND, created_at, NOW()) as elapsed_sec FROM orders WHERE order_id = {order_id}")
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

                # 60-second cancellation window enforcement (1 minute rule)
                if elapsed > 60:
                    self.send_json_response({"success": False, "error": f"Cancellation window expired ({elapsed}s elapsed). Orders can only be cancelled within 60 seconds of placement."}, 400)
                    return

                run_mysql_query(f"UPDATE orders SET status = 'cancelled' WHERE order_id = {order_id}", fetch=False)
                self.send_json_response({"success": True, "order_id": order_id, "status": "cancelled", "message": "Order cancelled within 1-minute window"})

            elif path == "/api/orders/restore":
                order_id = int(body.get("order_id"))
                run_mysql_query(f"UPDATE orders SET status = 'pending' WHERE order_id = {order_id}", fetch=False)
                self.send_json_response({"success": True, "order_id": order_id, "status": "pending"})

            elif path == "/api/menu/add":
                name = body.get("name", "").strip().replace("'", "''")
                cat = body.get("category", "General").strip().replace("'", "''")
                price = float(body.get("price", 0))
                avail = 1 if body.get("available", True) else 0

                # Determine next sequential food_id
                max_id_row = run_mysql_query("SELECT COALESCE(MAX(food_id), 0) + 1 as next_id FROM menu")
                next_id = int(max_id_row[0]["next_id"]) if max_id_row else 1

                run_mysql_query(f"INSERT INTO menu (food_id, food_name, category, price, available) VALUES ({next_id}, '{name}', '{cat}', {price}, {avail})", fetch=False)
                self.send_json_response({"success": True, "message": f"Item added successfully with ID #{next_id}"})

            elif path == "/api/menu/update":
                fid = int(body.get("food_id"))
                name = body.get("name", "").strip().replace("'", "''")
                cat = body.get("category", "General").strip().replace("'", "''")
                price = float(body.get("price", 0))
                avail = 1 if body.get("available", True) else 0
                run_mysql_query(f"UPDATE menu SET food_name = '{name}', category = '{cat}', price = {price}, available = {avail} WHERE food_id = {fid}", fetch=False)
                self.send_json_response({"success": True, "message": "Item updated successfully"})

            elif path == "/api/menu/delete":
                fid = int(body.get("food_id"))
                # Delete item
                run_mysql_query(f"DELETE FROM menu WHERE food_id = {fid}", fetch=False)

                # Resequence food_ids so they remain consecutive 1, 2, 3... without gaps
                resequence_sql = """
                SET @new_id = 0;
                UPDATE menu SET food_id = (@new_id := @new_id + 1) ORDER BY food_id ASC;
                """
                run_mysql_query(resequence_sql, fetch=False)

                self.send_json_response({"success": True, "message": "Item deleted and menu IDs resequenced successfully"})

            else:
                self.send_json_response({"success": False, "error": "Not Found"}, 404)

        except Exception as e:
            self.send_json_response({"success": False, "error": str(e)}, 500)

def main():
    os.chdir(FRONTEND_DIR)
    with socketserver.ThreadingTCPServer(("", PORT), CanteenApiHandler) as httpd:
        print(f"=======================================================")
        print(f"  Smart Canteen Management Web Server & REST API        ")
        print(f"  Live at: http://localhost:{PORT}                      ")
        print(f"  Connecting to MySQL ({DB_NAME})                      ")
        print(f"=======================================================")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopping...")
            httpd.server_close()

if __name__ == "__main__":
    main()
