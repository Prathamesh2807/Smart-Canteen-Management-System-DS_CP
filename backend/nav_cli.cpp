#include <iostream>
#include <sstream>
#include <string>
#include <cstdlib>
#include "data_structures/CampusGraph.h"
#include "data_structures/OrderPrepCalculator.h"

using namespace std;

string escapeJsonStr(string s) {
    string out = "";
    for (int i = 0; i < (int)s.length(); i++) {
        char c = s[i];
        if (c == '"') out += "\\\"";
        else if (c == '\\') out += "\\\\";
        else if (c == '\n') out += "\\n";
        else if (c == '\r') out += "\\r";
        else out += c;
    }
    return out;
}

void printRouteWithWalkJson(RouteResult res, WalkSummary walk) {
    string timeLabel = "Walking time not configured yet";
    if (res.alreadyAtDestination) {
        timeLabel = "Estimated Time to Reach Canteen: 0 mins (Already at Canteen)";
    } else if (walk.allConfigured) {
        ostringstream tss;
        tss << "Estimated Time to Reach Canteen: ~" << walk.totalWalkMins
            << (walk.totalWalkMins == 1 ? " min walk" : " mins walk");
        timeLabel = tss.str();
    }

    cout << "{";
    cout << "\"success\":" << (res.found ? "true" : "false") << ",";
    cout << "\"alreadyAtDestination\":" << (res.alreadyAtDestination ? "true" : "false") << ",";
    cout << "\"start\":\"" << escapeJsonStr(res.startId) << "\",";
    cout << "\"destination\":\"" << escapeJsonStr(res.destinationId) << "\",";
    cout << "\"totalWeight\":" << res.totalWeight << ",";
    cout << "\"weightLabel\":\"" << escapeJsonStr(timeLabel) << "\",";
    cout << "\"timeLabel\":\"" << escapeJsonStr(timeLabel) << "\",";
    cout << "\"message\":\"" << escapeJsonStr(res.message) << "\",";
    cout << "\"path\":[";
    for (int i = 0; i < res.pathLength; i++) {
        cout << "\"" << escapeJsonStr(res.path[i]) << "\"";
        if (i < res.pathLength - 1) cout << ",";
    }
    cout << "],";
    cout << "\"walk\":{";
    cout << "\"allConfigured\":" << (walk.allConfigured ? "true" : "false") << ",";
    cout << "\"totalWalkMins\":" << walk.totalWalkMins << ",";
    cout << "\"missingEdge\":\"" << escapeJsonStr(walk.missingEdge) << "\"";
    cout << "}";
    cout << "}";
}

void printRouteJson(RouteResult res) {
    WalkSummary emptyWalk;
    emptyWalk.allConfigured = false;
    emptyWalk.totalWalkMins = 0;
    emptyWalk.missingEdge = "";
    printRouteWithWalkJson(res, emptyWalk);
}

void applyWalkConfig(CampusGraph& campus, string walkSpec) {
    if (walkSpec.empty()) return;
    int pos = 0;
    while (pos < (int)walkSpec.length()) {
        int comma = walkSpec.find(',', pos);
        string token = (comma == (int)string::npos) ? walkSpec.substr(pos) : walkSpec.substr(pos, comma - pos);
        int eq = token.find('=');
        int dash = token.find('-');
        if (eq != (int)string::npos && dash != (int)string::npos && dash < eq) {
            string u = token.substr(0, dash);
            string v = token.substr(dash + 1, eq - dash - 1);
            int mins = atoi(token.substr(eq + 1).c_str());
            campus.setEdgeWalkTime(u, v, mins);
        }
        if (comma == (int)string::npos) break;
        pos = comma + 1;
    }
}

int parseItemsSpec(string itemsSpec, PrepItemInput items[]) {
    if (itemsSpec.empty()) return 0;
    int count = 0;
    int pos = 0;
    while (pos < (int)itemsSpec.length() && count < MAX_ORDER_ITEMS) {
        int sep = itemsSpec.find(";;", pos);
        string token = (sep == (int)string::npos) ? itemsSpec.substr(pos) : itemsSpec.substr(pos, sep - pos);
        int p1 = token.find('|');
        int p2 = (p1 != (int)string::npos) ? token.find('|', p1 + 1) : (int)string::npos;
        if (p1 != (int)string::npos && p2 != (int)string::npos) {
            items[count].itemName = token.substr(0, p1);
            items[count].quantity = atoi(token.substr(p1 + 1, p2 - p1 - 1).c_str());
            items[count].prepTimeMins = atoi(token.substr(p2 + 1).c_str());
            count++;
        }
        if (sep == (int)string::npos) break;
        pos = sep + 2;
    }
    return count;
}

void printEstimateJson(RouteResult route, WalkSummary walk, PrepEstimateResult prep, DepartureResult dep) {
    cout << "{";
    cout << "\"route\":";
    printRouteWithWalkJson(route, walk);
    cout << ",";
    cout << "\"walk\":{";
    cout << "\"allConfigured\":" << (walk.allConfigured ? "true" : "false") << ",";
    cout << "\"totalWalkMins\":" << walk.totalWalkMins << ",";
    cout << "\"missingEdge\":\"" << escapeJsonStr(walk.missingEdge) << "\"";
    cout << "},";
    cout << "\"prep\":{";
    cout << "\"allConfigured\":" << (prep.allConfigured ? "true" : "false") << ",";
    cout << "\"hasUnconfiguredItems\":" << (prep.hasUnconfiguredItems ? "true" : "false") << ",";
    cout << "\"configuredCount\":" << prep.configuredCount << ",";
    cout << "\"unconfiguredCount\":" << prep.unconfiguredCount << ",";
    cout << "\"estimatedPrepMins\":" << prep.estimatedPrepMins << ",";
    cout << "\"remainingPrepMins\":" << prep.remainingPrepMins << ",";
    cout << "\"explanation\":\"" << escapeJsonStr(prep.explanation) << "\"";
    cout << "},";
    cout << "\"departure\":{";
    cout << "\"available\":" << (dep.available ? "true" : "false") << ",";
    cout << "\"totalWalkMins\":" << dep.totalWalkMins << ",";
    cout << "\"safetyBufferMins\":" << dep.safetyBufferMins << ",";
    cout << "\"leaveInMins\":" << dep.leaveInMins << ",";
    cout << "\"statusCode\":\"" << escapeJsonStr(dep.statusCode) << "\",";
    cout << "\"recommendation\":\"" << escapeJsonStr(dep.recommendation) << "\"";
    cout << "}";
    cout << "}" << endl;
}

int main(int argc, char* argv[]) {
    CampusGraph campus;

    if (argc >= 2 && string(argv[1]) == "--test") {
        string tests[9] = {"B1", "SA", "B3", "B4", "BC", "KC", "B2", "CANTEEN", "INVALID"};
        for (int i = 0; i < 9; i++) {
            RouteResult res = campus.findShortestRouteToCanteen(tests[i]);
            cout << tests[i] << ": ";
            printRouteJson(res);
            cout << endl;
        }
        return 0;
    }

    if (argc >= 2 && string(argv[1]) == "--estimate") {
        string startId = "B1";
        string orderStatus = "pending";
        int elapsedMins = 0;
        int safetyBuffer = 2;
        string walkSpec = "";
        string itemsSpec = "";

        for (int i = 2; i < argc - 1; i++) {
            string flag = argv[i];
            if (flag == "--start") startId = argv[++i];
            else if (flag == "--status") orderStatus = argv[++i];
            else if (flag == "--elapsed") elapsedMins = atoi(argv[++i]);
            else if (flag == "--buffer") safetyBuffer = atoi(argv[++i]);
            else if (flag == "--walk") walkSpec = argv[++i];
            else if (flag == "--items") itemsSpec = argv[++i];
        }

        applyWalkConfig(campus, walkSpec);
        RouteResult route = campus.findShortestRouteToCanteen(startId);
        WalkSummary walk = campus.calculatePathWalkTime(route.path, route.pathLength);

        PrepItemInput items[MAX_ORDER_ITEMS];
        int itemCount = parseItemsSpec(itemsSpec, items);
        PrepEstimateResult prep = calculateOrderPrepTime(items, itemCount, orderStatus, elapsedMins);
        DepartureResult dep = calculateSmartDeparture(route, walk, prep, orderStatus, safetyBuffer);

        printEstimateJson(route, walk, prep, dep);
        return 0;
    }

    if (argc >= 2) {
        string startId = argv[1];
        string walkSpec = "";
        for (int i = 2; i < argc - 1; i++) {
            if (string(argv[i]) == "--walk") {
                walkSpec = argv[++i];
            }
        }
        applyWalkConfig(campus, walkSpec);
        RouteResult res = campus.findShortestRouteToCanteen(startId);
        WalkSummary walk = campus.calculatePathWalkTime(res.path, res.pathLength);
        printRouteWithWalkJson(res, walk);
        cout << endl;
        return res.found ? 0 : 1;
    }

    cout << "{\"success\":false,\"message\":\"No starting node provided\"}" << endl;
    return 1;
}
