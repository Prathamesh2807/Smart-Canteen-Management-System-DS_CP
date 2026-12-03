#include <iostream>
#include <string>
#include <vector>
#include <sstream>
#include <cstdlib>
#include "data_structures/MenuLinkedList.h"
#include "data_structures/OrderQueue.h"
#include "data_structures/PriorityOrderQueue.h"
#include "data_structures/FoodHashTable.h"
#include "data_structures/OrderUndoStack.h"
#include "database/Database.h"

using namespace std;

// JSON escaping utility
string escapeJson(const string& s) {
    ostringstream o;
    for (size_t i = 0; i < s.length(); i++) {
        char c = s[i];
        if (c == '"') o << "\\\"";
        else if (c == '\\') o << "\\\\";
        else if (c == '\b') o << "\\b";
        else if (c == '\f') o << "\\f";
        else if (c == '\n') o << "\\n";
        else if (c == '\r') o << "\\r";
        else if (c == '\t') o << "\\t";
        else if (c >= 0 && c <= 0x1f) {
            // control char
        } else {
            o << c;
        }
    }
    return o.str();
}

int main(int argc, char* argv[]) {
    if (argc < 2) {
        cout << "{\"success\":false,\"error\":\"No action provided\"}" << endl;
        return 0;
    }

    string action = argv[1];
    const char* dbPassword = std::getenv("CANTEEN_DB_PASSWORD");
    if (dbPassword == nullptr) {
        cout << "{\"success\":false,\"error\":\"CANTEEN_DB_PASSWORD is not set\"}" << endl;
        return 1;
    }
    Database db("localhost", "root", dbPassword, "smart_canteen");

    MenuLinkedList menu;
    OrderQueue normalQueue;
    PriorityOrderQueue priorityQueue;
    FoodHashTable popularityTable;
    OrderUndoStack undoStack;

    if (action == "test_db") {
        bool ok = db.testConnection();
        cout << "{\"success\":" << (ok ? "true" : "false") << "}" << endl;
        return 0;
    }

    if (action == "get_menu") {
        db.loadMenu(menu);
        // MenuLinkedList displays or we query directly via Database for JSON
        cout << "{\"success\":true,\"action\":\"get_menu\"}" << endl;
        return 0;
    }

    if (action == "get_popularity") {
        db.loadPopularity(popularityTable);
        cout << "{\"success\":true,\"action\":\"get_popularity\"}" << endl;
        return 0;
    }

    cout << "{\"success\":false,\"error\":\"Unknown action\"}" << endl;
    return 0;
}
