#ifndef PRIORITY_ORDER_QUEUE_H
#define PRIORITY_ORDER_QUEUE_H

#include <iostream>
#include <string>
using namespace std ;

class PriorityOrderQueue{
    private :

    struct Node{
         int orderId;
        string studentName;
        string itemName;
        int quantity;
        double totalPrice;
        int priority;
        Node* next;

        Node(int id, string student, string item,
             int qty, double price, int p);
    };

    Node* front ;

    public :


        PriorityOrderQueue();

        void enqueue(int orderId, string studentName,
                    string itemName, int quantity,
                    double totalPrice, int priority);

        void dequeue();

        void peek();

        void displayOrders();

        bool isEmpty();

        bool cancelOrder(int orderId);

};

#endif


