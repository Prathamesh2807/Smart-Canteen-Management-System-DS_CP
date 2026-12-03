#include "OrderPrepCalculator.h"
#include <sstream>

using namespace std;

PrepEstimateResult calculateOrderPrepTime(
    PrepItemInput items[],
    int itemCount,
    string orderStatus,
    int elapsedMins
) {
    PrepEstimateResult res;
    res.allConfigured = true;
    res.hasUnconfiguredItems = false;
    res.configuredCount = 0;
    res.unconfiguredCount = 0;
    res.estimatedPrepMins = 0;
    res.remainingPrepMins = 0;
    res.explanation = "";

    if (itemCount <= 0) {
        res.allConfigured = false;
        res.explanation = "No items in order.";
        return res;
    }

    int maxLinePrep = 0;

    // Simultaneous preparation assumption:
    // Different dishes can cook in parallel across counters, so the longest item
    // sets the base time, plus 1 min per extra distinct dish for plating/coordination
    // and +1 min per 2 extra plates of the same dish.
    for (int i = 0; i < itemCount; i++) {
        int qty = items[i].quantity > 0 ? items[i].quantity : 1;
        int basePrep = items[i].prepTimeMins;

        if (basePrep <= 0) {
            res.allConfigured = false;
            res.hasUnconfiguredItems = true;
            res.unconfiguredCount++;
        } else {
            res.configuredCount++;
            int extraBatchMins = (qty - 1) / 2;
            int linePrep = basePrep + extraBatchMins;
            if (linePrep > maxLinePrep) {
                maxLinePrep = linePrep;
            }
        }
    }

    if (res.configuredCount == 0) {
        res.estimatedPrepMins = 0;
        res.remainingPrepMins = 0;
        res.explanation = "Preparation time is Not Configured for all items in this order.";
        return res;
    }

    int coordinationMins = (res.configuredCount > 1) ? (res.configuredCount - 1) : 0;
    res.estimatedPrepMins = maxLinePrep + coordinationMins;

    if (orderStatus == "ready" || orderStatus == "completed" || orderStatus == "cancelled" || orderStatus == "undone") {
        res.remainingPrepMins = 0;
    } else if (orderStatus == "preparing") {
        int rem = res.estimatedPrepMins - (elapsedMins > 0 ? elapsedMins : 0);
        if (rem < 1) {
            rem = 1;
        }
        res.remainingPrepMins = rem;
    } else {
        res.remainingPrepMins = res.estimatedPrepMins;
    }

    ostringstream oss;
    oss << "Parallel prep estimate: " << maxLinePrep << "m longest dish + "
        << coordinationMins << "m multi-item coordination";
    if (res.hasUnconfiguredItems) {
        oss << " (" << res.unconfiguredCount << " item(s) Not Configured)";
    }
    res.explanation = oss.str();
    return res;
}

DepartureResult calculateSmartDeparture(
    RouteResult route,
    WalkSummary walk,
    PrepEstimateResult prep,
    string orderStatus,
    int safetyBufferMins
) {
    DepartureResult dep;
    dep.available = false;
    dep.totalWalkMins = walk.totalWalkMins;
    dep.safetyBufferMins = safetyBufferMins >= 0 ? safetyBufferMins : 0;
    dep.leaveInMins = 0;
    dep.statusCode = "INACTIVE";
    dep.recommendation = "";

    if (orderStatus == "completed" || orderStatus == "cancelled" || orderStatus == "undone") {
        dep.statusCode = "INACTIVE";
        dep.recommendation = "Order is already " + orderStatus + ".";
        return dep;
    }

    if (!route.found) {
        dep.statusCode = "ROUTE_UNAVAILABLE";
        dep.recommendation = route.message;
        return dep;
    }

    if (route.alreadyAtDestination) {
        dep.available = true;
        dep.totalWalkMins = 0;
        dep.leaveInMins = 0;
        dep.statusCode = "AT_CANTEEN";
        dep.recommendation = "You are already at CANTEEN.";
        return dep;
    }

    if (!walk.allConfigured) {
        dep.available = false;
        dep.statusCode = "WALK_NOT_CONFIGURED";
        dep.recommendation = "Walking time not configured for edge " + walk.missingEdge +
            ". Departure recommendation is disabled until Admin configures walking times.";
        return dep;
    }

    if (orderStatus == "ready") {
        dep.available = true;
        dep.leaveInMins = 0;
        dep.statusCode = "READY_NOW";
        dep.recommendation = "Your order is READY! Head to CANTEEN now.";
        return dep;
    }

    if (prep.configuredCount == 0 || !prep.allConfigured) {
        dep.available = false;
        dep.statusCode = "PREP_NOT_CONFIGURED";
        dep.recommendation = "Some items do not have a configured preparation time yet.";
        return dep;
    }

    int leave = prep.remainingPrepMins - walk.totalWalkMins - dep.safetyBufferMins;
    if (leave < 0) {
        leave = 0;
    }

    dep.available = true;
    dep.leaveInMins = leave;

    ostringstream oss;
    if (leave == 0) {
        dep.statusCode = "LEAVE_NOW";
        oss << "Leave now! (Remaining prep: " << prep.remainingPrepMins
            << "m, Walk: " << walk.totalWalkMins
            << "m, Buffer: " << dep.safetyBufferMins << "m)";
    } else {
        dep.statusCode = "WAIT";
        oss << "Leave in " << leave << " min (Remaining prep: " << prep.remainingPrepMins
            << "m, Walk: " << walk.totalWalkMins
            << "m, Buffer: " << dep.safetyBufferMins << "m)";
    }
    dep.recommendation = oss.str();
    return dep;
}
