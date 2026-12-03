#include <iostream>
#include <string>
#include <limits>
#include <iomanip>
#include <cstdlib>
#include "data_structures/MenuLinkedList.h"
#include "data_structures/OrderQueue.h"
#include "data_structures/PriorityOrderQueue.h"
#include "data_structures/FoodHashTable.h"
#include "data_structures/OrderUndoStack.h"
#include "data_structures/CampusGraph.h"
#include "database/Database.h"

using namespace std;

void clearInput() {
    cin.clear();
    cin.ignore(numeric_limits<streamsize>::max(), '\n');
}

int main() {
    const char* dbPassword = std::getenv("CANTEEN_DB_PASSWORD");
    if (dbPassword == nullptr) {
        cerr << "[Warning] CANTEEN_DB_PASSWORD is not set; MySQL sync will be unavailable.\n";
    }
    Database db("localhost", "root", dbPassword ? dbPassword : "", "smart_canteen");

    MenuLinkedList menu;
    OrderQueue normalQueue;
    PriorityOrderQueue priorityQueue;
    FoodHashTable popularityTable;
    OrderUndoStack undoStack;
    CampusGraph campusGraph;

    cout << "\n===============================================================\n";
    cout << "        SMART CANTEEN MANAGEMENT SYSTEM (DS & MySQL)          \n";
    cout << "===============================================================\n";

    // 1. Live Database Sync on Launch
    cout << "[1/3] Connecting to MySQL Database ('smart_canteen')...\n";
    if (!db.testConnection()) {
        cout << "[Warning] MySQL connection failed! Operating in offline DS mode.\n";
    }

    cout << "[2/3] Hydrating In-Memory Data Structures from MySQL...\n";
    db.loadMenu(menu);
    db.loadOrders(normalQueue, priorityQueue);
    db.loadPopularity(popularityTable);
    cout << "[3/3] Ready!\n";

    int choice = 0;
    int currentOrderId = 500;

    while (true) {
        cout << "\n===============================================================\n";
        cout << "                      MAIN MENU - SELECT ACTION                \n";
        cout << "===============================================================\n";
        cout << " 1. Display Canteen Menu (Singly Linked List)\n";
        cout << " 2. Search Menu Item by ID (Linked List Search)\n";
        cout << " 3. Place Standard Student Order (FIFO Queue)\n";
        cout << " 4. Place VIP / Faculty Order (Priority Queue)\n";
        cout << " 5. View Order Queues (Normal & Priority)\n";
        cout << " 6. Serve Next Order (Dequeue + MySQL Sync)\n";
        cout << " 7. Cancel An Order (Queue Search & Node Unlink)\n";
        cout << " 8. Undo Last Order Action (LIFO Stack Rollback)\n";
        cout << " 9. View Food Popularity Analytics (Hash Table with Chaining)\n";
        cout << " 10. Add New Item to Menu (Linked List + MySQL)\n";
        cout << " 11. Campus Navigation to Canteen (Graph + Dijkstra)\n";
        cout << " 12. Exit System\n";
        cout << "---------------------------------------------------------------\n";
        cout << "Enter your choice (1-12): ";

        if (!(cin >> choice)) {
            cout << "Invalid input. Please enter a valid number.\n";
            clearInput();
            continue;
        }

        if (choice == 12) {
            cout << "\nThank you for using Smart Canteen Management System!\n";
            break;
        }

        switch (choice) {
            case 1: {
                menu.displayMenu();
                break;
            }
            case 2: {
                int searchId;
                cout << "Enter Food ID to search: ";
                cin >> searchId;
                menu.searchItem(searchId);
                break;
            }
            case 3: {
                clearInput();
                string studentName, itemName;
                int qty;
                double price;

                cout << "Enter Student Name: ";
                getline(cin, studentName);
                cout << "Enter Food Item Name: ";
                getline(cin, itemName);
                cout << "Enter Quantity: ";
                cin >> qty;
                if (qty <= 0) {
                    cout << "\n>> [INVALID] Quantity must be at least 1.\n";
                    break;
                }
                if (qty > 50) {
                    cout << "\n>> [ADVANCE ORDER REQUIRED] Orders above 50 plates cannot be placed instantly.\n"
                         << ">> You have to give an advance order for such requirements.\n";
                    break;
                }
                cout << "Enter Total Price (Rs): ";
                cin >> price;

                int orderId = ++currentOrderId;
                normalQueue.enqueue(orderId, studentName, itemName, qty, price);
                db.saveOrder(orderId, 1, itemName, 0, price, "pending");
                
                popularityTable.addFood(itemName);
                for (int i = 0; i < qty; i++) popularityTable.incrementPopularity(itemName);
                db.syncPopularity(itemName, popularityTable.getPopularity(itemName));

                undoStack.push({ACTION_ADD_ORDER, orderId, studentName, itemName, qty, price, 0});

                cout << "\n>> [SUCCESS] Standard Order #" << orderId << " placed in FIFO Queue & saved to MySQL!\n";
                break;
            }
            case 4: {
                clearInput();
                string facultyName, itemName;
                int qty, priority;
                double price;

                cout << "Enter Faculty/VIP Name: ";
                getline(cin, facultyName);
                cout << "Enter Food Item Name: ";
                getline(cin, itemName);
                cout << "Enter Quantity: ";
                cin >> qty;
                if (qty <= 0) {
                    cout << "\n>> [INVALID] Quantity must be at least 1.\n";
                    break;
                }
                if (qty > 50) {
                    cout << "\n>> [ADVANCE ORDER REQUIRED] Orders above 50 plates cannot be placed instantly.\n"
                         << ">> You have to give an advance order for such requirements.\n";
                    break;
                }
                cout << "Enter Total Price (Rs): ";
                cin >> price;
                cout << "Enter Priority Level (1-5, where 5 is highest): ";
                cin >> priority;

                int orderId = ++currentOrderId;
                priorityQueue.enqueue(orderId, facultyName, itemName, qty, price, priority);
                db.saveOrder(orderId, 3, itemName, priority, price, "pending");

                popularityTable.addFood(itemName);
                for (int i = 0; i < qty; i++) popularityTable.incrementPopularity(itemName);
                db.syncPopularity(itemName, popularityTable.getPopularity(itemName));

                undoStack.push({ACTION_ADD_ORDER, orderId, facultyName, itemName, qty, price, priority});

                cout << "\n>> [SUCCESS] Priority Order #" << orderId << " (P-" << priority << ") placed in Priority Queue & saved to MySQL!\n";
                break;
            }
            case 5: {
                cout << "\n--- FIFO Standard Orders ---";
                normalQueue.displayOrders();
                cout << "\n--- Priority VIP Orders ---";
                priorityQueue.displayOrders();
                break;
            }
            case 6: {
                // Priority Queue gets served first
                if (!priorityQueue.isEmpty()) {
                    cout << "\n>> Processing Next Order from PRIORITY Queue:";
                    priorityQueue.peek();
                    priorityQueue.dequeue();
                } else if (!normalQueue.isEmpty()) {
                    cout << "\n>> Processing Next Order from STANDARD FIFO Queue:";
                    normalQueue.peek();
                    normalQueue.dequeue();
                } else {
                    cout << "\nNo pending orders in any queue!\n";
                }
                break;
            }
            case 7: {
                int cancelId;
                cout << "Enter Order ID to Cancel: ";
                cin >> cancelId;

                bool cancelled = normalQueue.cancelOrder(cancelId);
                if (!cancelled) {
                    cancelled = priorityQueue.cancelOrder(cancelId);
                }

                if (cancelled) {
                    db.updateOrderStatus(cancelId, "cancelled");
                    cout << ">> [SUCCESS] Order #" << cancelId << " marked as cancelled in MySQL!\n";
                }
                break;
            }
            case 8: {
                OrderAction lastAction;
                if (undoStack.pop(lastAction)) {
                    cout << "\n>> Undoing Last Order #" << lastAction.orderId << " (" << lastAction.itemName << " for " << lastAction.studentName << ")...\n";
                    if (lastAction.priority > 0) {
                        priorityQueue.cancelOrder(lastAction.orderId);
                    } else {
                        normalQueue.cancelOrder(lastAction.orderId);
                    }
                    db.updateOrderStatus(lastAction.orderId, "undone");
                    cout << ">> [SUCCESS] Order #" << lastAction.orderId << " rolled back successfully!\n";
                } else {
                    cout << "\nUndo stack is empty! No actions to rollback.\n";
                }
                break;
            }
            case 9: {
                popularityTable.displayPopularity();
                break;
            }
            case 10: {
                clearInput();
                int newId;
                string foodName, category;
                double price;

                cout << "Enter New Food ID: ";
                cin >> newId;
                clearInput();
                cout << "Enter Food Name: ";
                getline(cin, foodName);
                cout << "Enter Category (Snacks/Breakfast/Meals/Beverages/etc.): ";
                getline(cin, category);
                cout << "Enter Price (Rs): ";
                cin >> price;

                menu.insert(newId, foodName, category, price);
                db.saveMenuItem(newId, foodName, category, price);
                cout << "\n>> [SUCCESS] Item '" << foodName << "' added to Linked List and MySQL Database!\n";
                break;
            }
            case 11: {
                clearInput();
                campusGraph.displayLocations();
                string startLoc;
                cout << "Enter Starting Node ID (e.g. B1, SA, B3, B4, BC, KC, B2): ";
                getline(cin, startLoc);
                RouteResult route = campusGraph.findShortestRouteToCanteen(startLoc);
                campusGraph.displayRoute(route);
                break;
            }
            default:
                cout << "Invalid choice! Please select between 1 and 12.\n";
        }
    }

    return 0;
}




