#ifndef CAMPUS_GRAPH_H
#define CAMPUS_GRAPH_H

#include <iostream>
#include <string>

using namespace std;

const int MAX_CAMPUS_NODES = 8;
const int INF_DIST = 999999;

// Result returned by Dijkstra's shortest path calculation
struct RouteResult {
    bool found;
    bool alreadyAtDestination;
    string startId;
    string destinationId;
    string path[MAX_CAMPUS_NODES];
    int pathLength;
    int totalWeight;
    string message;
};

// Walking time summary along a reconstructed route (kept separate from graph weights)
struct WalkSummary {
    bool allConfigured;
    int totalWalkMins;
    string missingEdge;
};

class CampusGraph {
private:
    struct EdgeNode {
        int toIndex;
        int weight;
        int walkTimeMins; // 0 means not configured
        EdgeNode* next;
        EdgeNode(int to, int w);
    };

    string nodeIds[MAX_CAMPUS_NODES];
    string nodeNames[MAX_CAMPUS_NODES];
    EdgeNode* adjList[MAX_CAMPUS_NODES];
    int nodeCount;

    string toUpperText(string text);
    int getNodeIndex(string nodeId);
    void addNode(string id, string fullName);
    void addEdge(string fromId, string toId, int weight);
    void clearGraph();

public:
    CampusGraph();
    ~CampusGraph();

    void initializeDefaultCampus();
    RouteResult findShortestRouteToCanteen(string startId);

    // Separate walking-time configuration (does not affect Dijkstra weights)
    bool setEdgeWalkTime(string fromId, string toId, int walkMins);
    WalkSummary calculatePathWalkTime(string path[], int pathLength);

    void displayLocations();
    void displayRoute(RouteResult result);

    int getNodeCount();
    string getNodeId(int index);
    string getNodeName(int index);
};

#endif
