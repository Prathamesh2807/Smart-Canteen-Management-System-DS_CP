#include <iostream>
#include "CampusGraph.h"

using namespace std;

CampusGraph::EdgeNode::EdgeNode(int to, int w) {
    this->toIndex = to;
    this->weight = w;
    this->walkTimeMins = 0; // Not configured by default
    this->next = NULL;
}

CampusGraph::CampusGraph() {
    nodeCount = 0;
    for (int i = 0; i < MAX_CAMPUS_NODES; i++) {
        adjList[i] = NULL;
    }
    initializeDefaultCampus();
}

CampusGraph::~CampusGraph() {
    clearGraph();
}

void CampusGraph::clearGraph() {
    for (int i = 0; i < MAX_CAMPUS_NODES; i++) {
        EdgeNode* temp = adjList[i];
        while (temp != NULL) {
            EdgeNode* del = temp;
            temp = temp->next;
            delete del;
        }
        adjList[i] = NULL;
    }
    nodeCount = 0;
}

string CampusGraph::toUpperText(string text) {
    for (int i = 0; i < (int)text.length(); i++) {
        if (text[i] >= 'a' && text[i] <= 'z') {
            text[i] = text[i] - ('a' - 'A');
        }
    }
    return text;
}

int CampusGraph::getNodeIndex(string nodeId) {
    string target = toUpperText(nodeId);
    for (int i = 0; i < nodeCount; i++) {
        if (nodeIds[i] == target) {
            return i;
        }
    }
    return -1;
}

void CampusGraph::addNode(string id, string fullName) {
    if (nodeCount >= MAX_CAMPUS_NODES) {
        return;
    }
    nodeIds[nodeCount] = toUpperText(id);
    nodeNames[nodeCount] = fullName;
    adjList[nodeCount] = NULL;
    nodeCount++;
}

void CampusGraph::addEdge(string fromId, string toId, int weight) {
    int u = getNodeIndex(fromId);
    int v = getNodeIndex(toId);

    if (u == -1 || v == -1) {
        return;
    }

    // Undirected graph: add edge in both directions
    EdgeNode* nodeU = new EdgeNode(v, weight);
    nodeU->next = adjList[u];
    adjList[u] = nodeU;

    EdgeNode* nodeV = new EdgeNode(u, weight);
    nodeV->next = adjList[v];
    adjList[v] = nodeV;
}

void CampusGraph::initializeDefaultCampus() {
    clearGraph();

    // Exact 8 campus nodes
    addNode("B1", "Building 1 - CS Department");
    addNode("SA", "Sharad Arena");
    addNode("B3", "Building 3");
    addNode("B4", "Building 4");
    addNode("BC", "Boat Club");
    addNode("KC", "Kiosk Coffee");
    addNode("B2", "Building 2 - AIML Department");
    addNode("CANTEEN", "Canteen");

    // Exact 10 bidirectional connections and relative weights (easy to edit here)
    addEdge("B1", "SA", 2);
    addEdge("SA", "B3", 3);
    addEdge("B1", "BC", 3);
    addEdge("BC", "B3", 4);
    addEdge("B3", "B4", 1);
    addEdge("B4", "CANTEEN", 3);
    addEdge("BC", "KC", 3);
    addEdge("KC", "CANTEEN", 6);
    addEdge("KC", "B2", 1);
    addEdge("B2", "CANTEEN", 5);
}

bool CampusGraph::setEdgeWalkTime(string fromId, string toId, int walkMins) {
    int u = getNodeIndex(fromId);
    int v = getNodeIndex(toId);
    if (u == -1 || v == -1 || walkMins < 0) {
        return false;
    }

    bool updated = false;
    EdgeNode* temp = adjList[u];
    while (temp != NULL) {
        if (temp->toIndex == v) {
            temp->walkTimeMins = walkMins;
            updated = true;
        }
        temp = temp->next;
    }

    temp = adjList[v];
    while (temp != NULL) {
        if (temp->toIndex == u) {
            temp->walkTimeMins = walkMins;
        }
        temp = temp->next;
    }

    return updated;
}

WalkSummary CampusGraph::calculatePathWalkTime(string path[], int pathLength) {
    WalkSummary summary;
    summary.allConfigured = true;
    summary.totalWalkMins = 0;
    summary.missingEdge = "";

    if (pathLength <= 1) {
        return summary;
    }

    for (int i = 0; i < pathLength - 1; i++) {
        int u = getNodeIndex(path[i]);
        int v = getNodeIndex(path[i + 1]);
        if (u == -1 || v == -1) {
            summary.allConfigured = false;
            summary.totalWalkMins = 0;
            summary.missingEdge = path[i] + "-" + path[i + 1];
            return summary;
        }

        EdgeNode* temp = adjList[u];
        int edgeWalk = 0;
        while (temp != NULL) {
            if (temp->toIndex == v) {
                edgeWalk = temp->walkTimeMins;
                break;
            }
            temp = temp->next;
        }

        if (edgeWalk <= 0) {
            summary.allConfigured = false;
            summary.totalWalkMins = 0;
            summary.missingEdge = path[i] + "-" + path[i + 1];
            return summary;
        }

        summary.totalWalkMins += edgeWalk;
    }

    return summary;
}

RouteResult CampusGraph::findShortestRouteToCanteen(string startId) {
    RouteResult result;
    result.found = false;
    result.alreadyAtDestination = false;
    result.startId = toUpperText(startId);
    result.destinationId = "CANTEEN";
    result.pathLength = 0;
    result.totalWeight = 0;
    result.message = "";

    int startIndex = getNodeIndex(result.startId);
    int destIndex = getNodeIndex("CANTEEN");

    // Handle invalid starting location
    if (startIndex == -1) {
        result.message = "Invalid starting node. Please choose a valid campus location.";
        return result;
    }

    if (destIndex == -1) {
        result.message = "Destination CANTEEN is not present in the campus graph.";
        return result;
    }

    // Handle student already being at CANTEEN
    if (startIndex == destIndex) {
        result.found = true;
        result.alreadyAtDestination = true;
        result.path[0] = nodeIds[destIndex];
        result.pathLength = 1;
        result.totalWeight = 0;
        result.message = "You are already at CANTEEN.";
        return result;
    }

    int dist[MAX_CAMPUS_NODES];
    bool visited[MAX_CAMPUS_NODES];
    int parent[MAX_CAMPUS_NODES];

    for (int i = 0; i < nodeCount; i++) {
        dist[i] = INF_DIST;
        visited[i] = false;
        parent[i] = -1;
    }

    dist[startIndex] = 0;

    // Dijkstra's Shortest Path Algorithm (uses graph weights only)
    for (int count = 0; count < nodeCount - 1; count++) {
        int u = -1;
        int minDistance = INF_DIST;

        // Pick the unvisited vertex with minimum distance
        for (int i = 0; i < nodeCount; i++) {
            if (!visited[i] && dist[i] < minDistance) {
                minDistance = dist[i];
                u = i;
            }
        }

        if (u == -1) {
            break;
        }

        visited[u] = true;

        // Relax all adjacent vertices of u
        EdgeNode* temp = adjList[u];
        while (temp != NULL) {
            int v = temp->toIndex;
            int w = temp->weight;

            if (!visited[v] && dist[u] != INF_DIST && dist[u] + w < dist[v]) {
                dist[v] = dist[u] + w;
                parent[v] = u;
            }
            temp = temp->next;
        }
    }

    // Handle unreachable destination
    if (dist[destIndex] == INF_DIST) {
        result.message = "Destination CANTEEN is unreachable from " + result.startId + ".";
        return result;
    }

    // Reconstruct path in reverse from destination back to start
    int reversePath[MAX_CAMPUS_NODES];
    int revLen = 0;
    int curr = destIndex;

    while (curr != -1 && revLen < MAX_CAMPUS_NODES) {
        reversePath[revLen] = curr;
        revLen++;
        curr = parent[curr];
    }

    for (int i = 0; i < revLen; i++) {
        result.path[i] = nodeIds[reversePath[revLen - 1 - i]];
    }

    result.found = true;
    result.pathLength = revLen;
    result.totalWeight = dist[destIndex];
    result.message = "Shortest route calculated using Dijkstra's algorithm.";
    return result;
}

void CampusGraph::displayLocations() {
    cout << "\n================ CAMPUS LOCATIONS ================\n";
    for (int i = 0; i < nodeCount; i++) {
        cout << "  " << nodeIds[i] << " -> " << nodeNames[i] << endl;
    }
    cout << "==================================================\n";
}

void CampusGraph::displayRoute(RouteResult result) {
    if (!result.found) {
        cout << "\n[Navigation Error] " << result.message << endl;
        return;
    }

    if (result.alreadyAtDestination) {
        cout << "\n>> " << result.message << endl;
        cout << ">> Approximate Route Weight: 0" << endl;
        return;
    }

    cout << "\n================ SHORTEST ROUTE TO CANTEEN ================\n";
    cout << "Start       : " << result.startId << endl;
    cout << "Destination : " << result.destinationId << endl;
    cout << "Path        : ";
    for (int i = 0; i < result.pathLength; i++) {
        cout << result.path[i];
        if (i < result.pathLength - 1) {
            cout << " -> ";
        }
    }
    cout << endl;
    cout << "Approximate Route Weight: " << result.totalWeight << endl;
    cout << "===========================================================\n";
}

int CampusGraph::getNodeCount() {
    return nodeCount;
}

string CampusGraph::getNodeId(int index) {
    if (index < 0 || index >= nodeCount) {
        return "";
    }
    return nodeIds[index];
}

string CampusGraph::getNodeName(int index) {
    if (index < 0 || index >= nodeCount) {
        return "";
    }
    return nodeNames[index];
}
