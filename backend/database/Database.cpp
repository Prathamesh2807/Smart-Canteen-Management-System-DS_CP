#include "Database.h"
#include <iostream>
#include <sstream>
#include <fstream>
#include <cstdlib>
#include <cstdio>
#include <iomanip>
#include <windows.h>

using namespace std;

Database::Database(const string& host, const string& user, const string& password, const string& dbName)
    : host(host), user(user), password(password), dbName(dbName) {
    // Default location for MySQL 8.0 on Windows
    mysqlBinPath = "\"C:\\Program Files\\MySQL\\MySQL Server 8.0\\bin\\mysql.exe\"";
}

bool Database::executeCommand(const string& query, string& output) {
    output = "";
    
    // Create a temporary script file to avoid shell escaping issues with complex characters
    char tempPath[MAX_PATH];
    GetTempPathA(MAX_PATH, tempPath);
    string queryFilePath = string(tempPath) + "canteen_query.sql";
    string outFilePath = string(tempPath) + "canteen_out.txt";

    ofstream qFile(queryFilePath.c_str());
    if (!qFile.is_open()) {
        return false;
    }
    qFile << "USE " << dbName << ";\n";
    qFile << query << "\n";
    qFile.close();

    // Construct execution command line with outer quotes for Windows cmd.exe quoting rules
    stringstream cmd;
    cmd << "\"" << mysqlBinPath << " -u " << user << " -p\"" << password << "\" --batch --raw --skip-column-names < \"" 
        << queryFilePath << "\" > \"" << outFilePath << "\" 2>&1\"";

    int ret = system(cmd.str().c_str());

    // Read back the command output
    ifstream outFile(outFilePath.c_str());
    if (outFile.is_open()) {
        stringstream buffer;
        buffer << outFile.rdbuf();
        output = buffer.str();
        outFile.close();
    }

    // Clean up temporary files
    remove(queryFilePath.c_str());
    remove(outFilePath.c_str());

    return (ret == 0);
}

bool Database::testConnection() {
    string out;
    bool success = executeCommand("SELECT 1;", out);
    if (success && out.find("1") != string::npos) {
        cout << "[Database] Successfully connected to MySQL server ('" << dbName << "')." << endl;
        return true;
    } else {
        cout << "[Database] Connection test failed! Error details:\n" << out << endl;
        return false;
    }
}

bool Database::loadMenu(MenuLinkedList& menu) {
    string out;
    string query = "SELECT food_id, food_name, category, price FROM menu ORDER BY food_id ASC;";
    if (!executeCommand(query, out)) {
        cout << "[Database] Failed to load menu from MySQL: " << out << endl;
        return false;
    }

    stringstream ss(out);
    string line;
    int count = 0;

    while (getline(ss, line)) {
        if (line.empty()) continue;
        stringstream lineStream(line);
        string idStr, name, category, priceStr;

        if (getline(lineStream, idStr, '\t') &&
            getline(lineStream, name, '\t') &&
            getline(lineStream, category, '\t') &&
            getline(lineStream, priceStr, '\t')) {
            
            int id = atoi(idStr.c_str());
            double price = atof(priceStr.c_str());
            menu.insert(id, name, category, price);
            count++;
        }
    }
    cout << "[Database] Loaded " << count << " menu items into MenuLinkedList from MySQL." << endl;
    return true;
}

bool Database::saveMenuItem(int id, const string& name, const string& category, double price, int prepTimeMins) {
    stringstream ss;
    string prepVal = (prepTimeMins > 0) ? to_string(prepTimeMins) : "NULL";
    ss << "INSERT INTO menu (food_id, food_name, category, price, prep_time_mins) VALUES ("
       << id << ", '" << name << "', '" << category << "', " << price << ", " << prepVal << ") "
       << "ON DUPLICATE KEY UPDATE food_name='" << name << "', category='" << category << "', price=" << price
       << ", prep_time_mins=" << prepVal << ";";
    
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::deleteMenuItem(int id) {
    stringstream ss;
    ss << "DELETE FROM menu WHERE food_id = " << id << ";\n"
       << "SET @new_id = 0;\n"
       << "UPDATE menu SET food_id = (@new_id := @new_id + 1) ORDER BY food_id ASC;\n";
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::updateMenuItem(int id, const string& name, const string& category, double price, int prepTimeMins) {
    stringstream ss;
    string prepVal = (prepTimeMins > 0) ? to_string(prepTimeMins) : "NULL";
    ss << "UPDATE menu SET food_name = '" << name << "', category = '" << category << "', price = " << price
       << ", prep_time_mins = " << prepVal << " WHERE food_id = " << id << ";";
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::loadOrders(OrderQueue& standardOrders, PriorityOrderQueue& priorityOrders) {
    string out;
    string query = "SELECT o.order_id, COALESCE(u.name, 'Customer') AS student_name, "
                   "COALESCE(o.order_type, 'Order') AS item_summary, 1 AS qty, o.total_price, o.priority "
                   "FROM orders o LEFT JOIN users u ON o.user_id = u.user_id "
                   "WHERE o.status = 'pending' ORDER BY o.order_id ASC;";

    if (!executeCommand(query, out)) {
        cout << "[Database] Failed to load orders from MySQL: " << out << endl;
        return false;
    }

    stringstream ss(out);
    string line;
    int stdCount = 0, prioCount = 0;

    while (getline(ss, line)) {
        if (line.empty()) continue;
        stringstream lineStream(line);
        string idStr, studentName, itemSummary, qtyStr, priceStr, prioStr;

        if (getline(lineStream, idStr, '\t') &&
            getline(lineStream, studentName, '\t') &&
            getline(lineStream, itemSummary, '\t') &&
            getline(lineStream, qtyStr, '\t') &&
            getline(lineStream, priceStr, '\t') &&
            getline(lineStream, prioStr, '\t')) {
            
            int orderId = atoi(idStr.c_str());
            int qty = atoi(qtyStr.c_str());
            double price = atof(priceStr.c_str());
            int priority = atoi(prioStr.c_str());

            if (priority > 0) {
                priorityOrders.enqueue(orderId, studentName, itemSummary, qty, price, priority);
                prioCount++;
            } else {
                standardOrders.enqueue(orderId, studentName, itemSummary, qty, price);
                stdCount++;
            }
        }
    }
    cout << "[Database] Hydrated " << stdCount << " Standard Orders and " << prioCount << " Priority Orders into Queues." << endl;
    return true;
}

bool Database::saveOrder(int orderId, int userId, const string& orderType, int priority, double totalPrice, 
                          const string& status, const string& paymentMethod, const string& paymentStatus) {
    stringstream ss;
    ss << "INSERT INTO orders (order_id, user_id, order_type, priority, total_price, status, payment_method, payment_status) VALUES ("
       << orderId << ", " << userId << ", '" << orderType << "', " << priority << ", " << totalPrice << ", '" << status << "', '"
       << paymentMethod << "', '" << paymentStatus << "') "
       << "ON DUPLICATE KEY UPDATE status='" << status << "', total_price=" << totalPrice 
       << ", payment_method='" << paymentMethod << "', payment_status='" << paymentStatus << "';";
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::updateOrderStatus(int orderId, const string& status) {
    stringstream ss;
    ss << "UPDATE orders SET status = '" << status << "' WHERE order_id = " << orderId << ";";
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::updatePaymentStatus(int orderId, const string& paymentStatus) {
    stringstream ss;
    ss << "UPDATE orders SET payment_status = '" << paymentStatus << "' WHERE order_id = " << orderId << ";";
    string out;
    return executeCommand(ss.str(), out);
}

bool Database::loadPopularity(FoodHashTable& foodTable) {
    string out;
    string query = "SELECT food_name, order_count FROM food_popularity;";
    if (!executeCommand(query, out)) {
        return false;
    }

    stringstream ss(out);
    string line;
    int count = 0;

    while (getline(ss, line)) {
        if (line.empty()) continue;
        stringstream lineStream(line);
        string name, countStr;

        if (getline(lineStream, name, '\t') && getline(lineStream, countStr, '\t')) {
            int orders = atoi(countStr.c_str());
            foodTable.addFood(name);
            for (int i = 0; i < orders; i++) {
                foodTable.incrementPopularity(name);
            }
            count++;
        }
    }
    cout << "[Database] Loaded " << count << " food popularity records into FoodHashTable." << endl;
    return true;
}

bool Database::syncPopularity(const string& foodName, int count) {
    stringstream ss;
    ss << "INSERT INTO food_popularity (food_name, order_count) VALUES ('" << foodName << "', " << count << ") "
       << "ON DUPLICATE KEY UPDATE order_count = " << count << ";";
    string out;
    return executeCommand(ss.str(), out);
}
