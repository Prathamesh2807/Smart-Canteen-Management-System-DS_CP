#ifndef DATABASE_H
#define DATABASE_H

#include <string>
#include <vector>
#include "../data_structures/MenuLinkedList.h"
#include "../data_structures/OrderQueue.h"
#include "../data_structures/PriorityOrderQueue.h"
#include "../data_structures/FoodHashTable.h"

class Database {
private:
    std::string host;
    std::string user;
    std::string password;
    std::string dbName;
    std::string mysqlBinPath;

    // Helper method to execute queries via MySQL CLI engine
    bool executeCommand(const std::string& query, std::string& output);

public:
    Database(const std::string& host = "localhost",
             const std::string& user = "root",
             const std::string& password = "",
             const std::string& dbName = "smart_canteen");

    // Test connection to MySQL database
    bool testConnection();

    // Menu Table Synchronization
    bool loadMenu(MenuLinkedList& menu);
    bool saveMenuItem(int id, const std::string& name, const std::string& category, double price, int prepTimeMins = 0);
    bool deleteMenuItem(int id);
    bool updateMenuItem(int id, const std::string& name, const std::string& category, double price, int prepTimeMins = 0);

    // Orders Synchronization
    bool loadOrders(OrderQueue& standardOrders, PriorityOrderQueue& priorityOrders);
    bool saveOrder(int orderId, int userId, const std::string& orderType, int priority, double totalPrice, 
                   const std::string& status = "pending", const std::string& paymentMethod = "Cash", const std::string& paymentStatus = "Pending");
    bool updateOrderStatus(int orderId, const std::string& status);
    bool updatePaymentStatus(int orderId, const std::string& paymentStatus);

    // Food Popularity Synchronization
    bool loadPopularity(FoodHashTable& foodTable);
    bool syncPopularity(const std::string& foodName, int count);
};

#endif // DATABASE_H
