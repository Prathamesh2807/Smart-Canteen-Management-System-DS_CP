# Smart Canteen Management System (DS Course Project)

A full-stack, data-structures-backed Smart Canteen Management System developed in **C++**, **MySQL**, **Python**, **HTML**, **CSS**, and **Vanilla JavaScript**.

---

## 🏗️ Architecture & Data Structures Mapping

| Real-World Canteen Feature | Data Structure / Algorithm | Technical Implementation |
|---|---|---|
| **Menu Catalog & Search** | **Singly Linked List** | [MenuLinkedList.cpp](file:///backend/data_structures/MenuLinkedList.cpp) for dynamic item insertion, deletion, and linear traversal. |
| **Standard Student Orders** | **FIFO Queue** | [OrderQueue.cpp](file:///backend/data_structures/OrderQueue.cpp) with front and rear pointers ensuring fair first-come, first-served order dispatch. |
| **VIP / Staff / Emergency Orders** | **Priority Queue** | [PriorityOrder.cpp](file:///backend/data_structures/PriorityOrder.cpp) maintaining priority-ordered node positioning. |
| **Trending Food Analytics** | **Hash Table with Chaining** | [FoodHashTable.cpp](file:///backend/data_structures/FoodHashTable.cpp) with polynomial hash mapping and dynamic collision resolution. |
| **Order Cancellation & Rollback** | **LIFO Stack** | [OrderUndoStack.h](file:///backend/data_structures/OrderUndoStack.h) tracking recent order mutations for quick undo rollback. |
| **Persistent Storage** | **MySQL Server 8.0** | [Database.cpp](file:///backend/database/Database.cpp) & [server.py](file:///backend/server.py) synchronizing all in-memory structures to disk. |

---

## 🚀 How to Build and Run

### Prerequisites
1. **MinGW GCC Compiler** (`g++`)
2. **MySQL Server 8.0** (running locally on default port 3306 with database `smart_canteen`)
3. **Python 3.x**

### Database Setup (First-Time)
Initialize the `smart_canteen` database, tables, and sample seed data using [schema.sql](file:///backend/database/schema.sql):
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p -e "SOURCE backend/database/schema.sql"
```

### Quick Launch (One-Click)
Set the MySQL password in the current PowerShell session, then run the root launcher:
```powershell
$env:CANTEEN_DB_PASSWORD = "your MySQL password"
.\start_canteen.bat
```

### Manual Launch Steps
1. **Compile and Test C++ Backend**:
   ```powershell
   cd backend
   g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp database/Database.cpp -o test.exe
   .\test.exe
   ```

2. **Start REST API & Web Server**:
   ```powershell
   python server.py
   ```

3. **Open in Browser**:
   Visit [http://localhost:8000](http://localhost:8000)

---

## 🔑 Demo Login Credentials

- **Student User**: `prathamesh@vit.edu` / `pass123`
- **Canteen Admin / Staff**: `admin@canteen.com` / `admin123`
