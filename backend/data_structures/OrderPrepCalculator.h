#ifndef ORDER_PREP_CALCULATOR_H
#define ORDER_PREP_CALCULATOR_H

#include <string>
#include "CampusGraph.h"

using namespace std;

const int MAX_ORDER_ITEMS = 32;

struct PrepItemInput {
    string itemName;
    int quantity;
    int prepTimeMins; // <= 0 means Not Configured
};

struct PrepEstimateResult {
    bool allConfigured;
    bool hasUnconfiguredItems;
    int configuredCount;
    int unconfiguredCount;
    int estimatedPrepMins;
    int remainingPrepMins;
    string explanation;
};

struct DepartureResult {
    bool available;
    int totalWalkMins;
    int safetyBufferMins;
    int leaveInMins;
    string statusCode;
    string recommendation;
};

// Calculates single-item and multi-item order preparation time in C++
PrepEstimateResult calculateOrderPrepTime(
    PrepItemInput items[],
    int itemCount,
    string orderStatus,
    int elapsedMins
);

// Calculates Smart Departure recommendation in C++ using separate walking times
DepartureResult calculateSmartDeparture(
    RouteResult route,
    WalkSummary walk,
    PrepEstimateResult prep,
    string orderStatus,
    int safetyBufferMins
);

#endif
