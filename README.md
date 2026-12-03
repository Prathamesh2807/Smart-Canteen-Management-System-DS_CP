# Smart Canteen Management System (DS Course Project)

A full-stack, data-structures-backed Smart Canteen Management System built with **C++**, **Python**, **MySQL 8.0 / PostgreSQL**, **HTML**, **CSS**, and **Vanilla JavaScript**.

---

## 🏗️ Architecture & Data Structures Mapping

| Real-World Canteen Feature | Data Structure / Algorithm | Technical Implementation |
|---|---|---|
| **Menu Catalog & Search** | **Singly Linked List** | [MenuLinkedList.cpp](file:///backend/data_structures/MenuLinkedList.cpp) for dynamic item insertion, deletion, and traversal. |
| **Standard Student Orders** | **FIFO Queue** | [OrderQueue.cpp](file:///backend/data_structures/OrderQueue.cpp) with front and rear pointers ensuring first-come, first-served dispatch. |
| **VIP / Faculty Orders** | **Priority Queue** | [PriorityOrder.cpp](file:///backend/data_structures/PriorityOrder.cpp) maintaining priority-ordered node positioning. |
| **Trending Food Analytics** | **Hash Table with Chaining** | [FoodHashTable.cpp](file:///backend/data_structures/FoodHashTable.cpp) with hash mapping and linked chaining collision resolution. |
| **Order Cancellation & Rollback** | **LIFO Stack** | [OrderUndoStack.h](file:///backend/data_structures/OrderUndoStack.h) tracking recent order actions for quick rollback. |
| **Price High → Low Menu Sorting** | **Max Heap** | [MenuPriceHeap.cpp](file:///backend/data_structures/MenuPriceHeap.cpp) + [menu_heap_cli.cpp](file:///backend/menu_heap_cli.cpp) ($O(n)$ `buildMaxHeap`, $O(n \log n)$ extraction with alphabetical & ID tie-breakers). |
| **Campus Navigation to Canteen** | **Undirected Graph + Dijkstra** | [CampusGraph.cpp](file:///backend/data_structures/CampusGraph.cpp) + [nav_cli.cpp](file:///backend/nav_cli.cpp) (8 campus nodes, 10 bidirectional edges, minimum-weight path). |
| **Prep Time & Smart Departure** | **C++ Estimation Engine** | [OrderPrepCalculator.cpp](file:///backend/data_structures/OrderPrepCalculator.cpp) for single/multi-item parallel prep estimates and conditional departure countdowns. |
| **Persistent Storage & REST API** | **PostgreSQL / MySQL 8.0** | [server.py](file:///backend/server.py) (PostgreSQL via `DATABASE_URL` or local MySQL fallback) & [Database.cpp](file:///backend/database/Database.cpp) (local MySQL C++ sync). |

---

## ✨ Key Features

- **Expanded 141-Item Menu & Food Photos:** 11 Indian canteen categories (*Breakfast, Maharashtrian Snacks, South Indian, Sandwiches & Burgers, Rolls & Frankie, Chinese, Maggi & Quick Bites, Meals & Thalis, Pizza, Beverages, Desserts & Sweets*) with local dish photographs in `frontend/images/food/` and fallback handling.
- **Redesigned Student Menu UI:** Instant search, horizontal scrollable category navigation, **Veg Only** & **Available Only** filters, price-range filtering, sorting (*Category Order*, *Price Low → High*, *Name A → Z*, and *Price High → Low* powered by C++ Max Heap), **Popular Right Now** (from live `food_popularity`), **Recently Added** (from `created_at`), and a **Night / Light** theme toggle.
- **50-Plate Instant Limit:** Orders above 50 plates trigger an advance-order notice in the cart, Python API, and C++ CLI.
- **Interactive Campus Map & Smart Departure:** Green-themed 8-node SVG campus map connected to C++ Dijkstra (`nav_cli`), plus C++ Smart Departure recommendations using Admin-configured edge walking times (kept separate from graph weights), safety buffer, and live order status (`pending` → `preparing` → `ready` → `completed`).
- **Admin Portal:** Full Menu CRUD with validation (name, price, category, positive prep time on add, image URL), search/filters, 1-click availability toggling, order queue dispatch, walking-time & buffer settings, and payment confirmation.
- **UPI QR Payment Flow:** Mobile pay page ([pay.html](file:///frontend/pay.html)) with live payment status polling.

---

## 🚀 How to Build and Run

### Prerequisites
1. **MinGW GCC Compiler** (`g++` with C++11 support)
2. **Python 3.x** (`pip install -r requirements.txt` for `psycopg2-binary` when using PostgreSQL)
3. **Database:** Either a `.env` file with `DATABASE_URL` (PostgreSQL) **or** local **MySQL Server 8.0** (`smart_canteen`)

### Database Setup (First-Time Local MySQL)
Initialize the `smart_canteen` database, tables, and seed data using [schema.sql](file:///backend/database/schema.sql):
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p -e "SOURCE backend/database/schema.sql"
```

### Quick Launch (One-Click on Windows)
Set your MySQL password (or keep `.env` with `DATABASE_URL` for PostgreSQL), then run [start_canteen.bat](file:///start_canteen.bat):
```powershell
$env:CANTEEN_DB_PASSWORD = "your MySQL password"
.\start_canteen.bat
```

### Manual Launch Steps
1. **Compile C++ Binaries (`main.exe`, `nav_cli.exe`, `menu_heap_cli.exe`):**
   ```powershell
   cd backend
   .\build.bat
   ```
   Or compile individually:
   ```powershell
   g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp database/Database.cpp -o main.exe
   g++ -std=c++11 nav_cli.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp -o nav_cli.exe
   g++ -std=c++11 menu_heap_cli.cpp data_structures/MenuPriceHeap.cpp -o menu_heap_cli.exe
   ```

2. **Start Web Server & REST API:**
   ```powershell
   python backend/server.py
   ```

3. **Open in Browser:**
   Visit [http://localhost:8000](http://localhost:8000)

---

## 🔑 Demo Login Credentials

- **Student User:** `prathamesh@vit.edu` / `pass123`
- **Faculty / VIP User:** `faculty@vit.edu` / `faculty123`
- **Canteen Admin / Staff:** `admin@canteen.com` / `admin123`
