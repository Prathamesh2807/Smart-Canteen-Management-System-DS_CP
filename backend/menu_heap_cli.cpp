#include <iostream>
#include <string>
#include <sstream>
#include <cstdlib>
#include "data_structures/MenuPriceHeap.h"

using namespace std;

string escapeJson(string s) {
    string out = "";
    for (int i = 0; i < (int)s.length(); i++) {
        char c = s[i];
        if (c == '"') out += "\\\"";
        else if (c == '\\') out += "\\\\";
        else if (c == '\b') out += "\\b";
        else if (c == '\f') out += "\\f";
        else if (c == '\n') out += "\\n";
        else if (c == '\r') out += "\\r";
        else if (c == '\t') out += "\\t";
        else out += c;
    }
    return out;
}

void splitTabFields(const string& line, string fields[], int maxFields, int& fieldCount) {
    fieldCount = 0;
    int start = 0;
    int len = (int)line.length();
    for (int i = 0; i <= len && fieldCount < maxFields; i++) {
        if (i == len || line[i] == '\t') {
            fields[fieldCount] = line.substr(start, i - start);
            fieldCount++;
            start = i + 1;
        }
    }
}

void printSortedJson(HeapMenuItem items[], int count) {
    cout << "{\"success\":true,\"engine\":\"cpp_max_heap\",\"count\":" << count << ",\"menu\":[";
    for (int i = 0; i < count; i++) {
        cout << "{";
        cout << "\"food_id\":" << items[i].foodId << ",";
        cout << "\"food_name\":\"" << escapeJson(items[i].foodName) << "\",";
        cout << "\"category\":\"" << escapeJson(items[i].category) << "\",";
        cout << "\"price\":" << items[i].price << ",";
        cout << "\"available\":" << (items[i].available == 1 ? "true" : "false") << ",";
        cout << "\"is_veg\":" << (items[i].isVeg == 1 ? "true" : "false") << ",";
        if (items[i].imageUrl.empty()) {
            cout << "\"image_url\":null,";
        } else {
            cout << "\"image_url\":\"" << escapeJson(items[i].imageUrl) << "\",";
        }
        if (items[i].prepTimeMins <= 0) {
            cout << "\"prep_time_mins\":null,";
        } else {
            cout << "\"prep_time_mins\":" << items[i].prepTimeMins << ",";
        }
        if (items[i].createdAt.empty()) {
            cout << "\"created_at\":null";
        } else {
            cout << "\"created_at\":\"" << escapeJson(items[i].createdAt) << "\"";
        }
        cout << "}";
        if (i < count - 1) {
            cout << ",";
        }
    }
    cout << "]}" << endl;
}

int runUnitTests() {
    // 1. Empty heap test
    MenuPriceHeap emptyHeap;
    HeapMenuItem dummy;
    if (!emptyHeap.isEmpty() || emptyHeap.extractMax(dummy)) {
        cerr << "FAIL: Empty heap should not extract" << endl;
        return 1;
    }

    // 2. Single item test
    MenuPriceHeap singleHeap;
    singleHeap.insertItem({1, "Vada Pav", "Snacks", 20.0, 1, 1, "", 3, ""});
    if (singleHeap.getSize() != 1 || !singleHeap.extractMax(dummy) || dummy.foodId != 1) {
        cerr << "FAIL: Single item heap failed" << endl;
        return 1;
    }

    // 3. Equal prices + alphabetical tie-breaking + lower ID tie-breaking
    MenuPriceHeap tieHeap;
    tieHeap.addRawItem({10, "Samosa", "Snacks", 30.0, 1, 1, "", 0, ""});
    tieHeap.addRawItem({5, "dabeli", "Snacks", 30.0, 1, 1, "", 0, ""});
    tieHeap.addRawItem({8, "Kanda Poha", "Breakfast", 30.0, 1, 1, "", 0, ""});
    tieHeap.addRawItem({2, "Punjabi Thali", "Meals", 140.0, 1, 1, "", 0, ""});
    tieHeap.addRawItem({9, "Samosa", "Snacks", 30.0, 1, 1, "", 0, ""}); // same price & name, lower id 9 < 10
    tieHeap.buildMaxHeap();

    HeapMenuItem sorted[5];
    int n = tieHeap.extractAllDescending(sorted, 5);
    if (n != 5 || sorted[0].foodId != 2 || sorted[1].foodId != 5 ||
        sorted[2].foodId != 8 || sorted[3].foodId != 9 || sorted[4].foodId != 10) {
        cerr << "FAIL: Tie-breaker order incorrect" << endl;
        return 1;
    }

    cout << "{\"success\":true,\"testsPassed\":true,\"cases\":[\"empty\",\"single\",\"descending\",\"alphabetical_tie_break\",\"id_tie_break\"]}" << endl;
    return 0;
}

int main(int argc, char* argv[]) {
    if (argc >= 2 && string(argv[1]) == "--test") {
        return runUnitTests();
    }

    MenuPriceHeap heap(64);
    string line;
    int lineCount = 0;

    while (getline(cin, line)) {
        if (!line.empty() && line[line.length() - 1] == '\r') {
            line.erase(line.length() - 1);
        }
        if (line.empty()) {
            continue;
        }

        string fields[9];
        int fieldCount = 0;
        splitTabFields(line, fields, 9, fieldCount);
        if (fieldCount < 4) {
            cout << "{\"success\":false,\"error\":\"Invalid menu record format passed to C++ Max Heap.\"}" << endl;
            return 1;
        }

        char* endPtr = NULL;
        int fid = (int)strtol(fields[0].c_str(), &endPtr, 10);
        if (*fields[0].c_str() == '\0' || *endPtr != '\0') {
            cout << "{\"success\":false,\"error\":\"Invalid food_id in menu record.\"}" << endl;
            return 1;
        }

        char* priceEnd = NULL;
        double price = strtod(fields[3].c_str(), &priceEnd);
        if (*fields[3].c_str() == '\0' || *priceEnd != '\0' || price < 0) {
            cout << "{\"success\":false,\"error\":\"Invalid price in menu record.\"}" << endl;
            return 1;
        }

        HeapMenuItem item;
        item.foodId = fid;
        item.foodName = fields[1];
        item.category = fields[2];
        item.price = price;
        item.available = (fieldCount >= 5 && atoi(fields[4].c_str()) == 0) ? 0 : 1;
        item.isVeg = (fieldCount >= 6 && atoi(fields[5].c_str()) == 0) ? 0 : 1;
        item.imageUrl = (fieldCount >= 7) ? fields[6] : "";
        item.prepTimeMins = (fieldCount >= 8) ? atoi(fields[7].c_str()) : 0;
        item.createdAt = (fieldCount >= 9) ? fields[8] : "";

        heap.addRawItem(item);
        lineCount++;
    }

    // Build Max Heap in O(n) and extract all elements in O(n log n)
    heap.buildMaxHeap();

    if (lineCount == 0) {
        HeapMenuItem emptyArr[1];
        printSortedJson(emptyArr, 0);
        return 0;
    }

    HeapMenuItem* sortedItems = new HeapMenuItem[lineCount];
    int sortedCount = heap.extractAllDescending(sortedItems, lineCount);
    printSortedJson(sortedItems, sortedCount);
    delete[] sortedItems;

    return 0;
}
