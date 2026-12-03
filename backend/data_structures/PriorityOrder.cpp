#include <iostream>
#include <iomanip>
#include "PriorityOrderQueue.h"

using namespace std ;

PriorityOrderQueue::Node::Node(int id, string student,
                               string item, int qty,
                               double price, int p)
{
    orderId = id;
    studentName = student;
    itemName = item;
    quantity = qty;
    totalPrice = price;
    priority = p;
    next = NULL;
}


// Queue constructor
PriorityOrderQueue::PriorityOrderQueue()
{
    front = NULL;
}

void PriorityOrderQueue::enqueue(int orderId, string studentName,
                                 string itemName, int quantity,
                                 double totalPrice, int priority)
{
    Node* newNode = new Node(orderId, studentName, itemName,
                             quantity, totalPrice, priority);

    // Queue is empty
    if (front == NULL)
    {
        front = newNode;
        return;
    }

    // Higher priority goes before lower priority
    if (priority > front->priority)
    {
        newNode->next = front;
        front = newNode;
        return;
    }

    Node* temp = front;

    // Move until correct position.
    // Using > keeps same-priority orders FIFO.
    while (temp->next != NULL &&
           temp->next->priority >= priority)
    {
        temp = temp->next;
    }

    newNode->next = temp->next;
    temp->next = newNode;
}

void PriorityOrderQueue::dequeue()
{
    if (front == NULL)
    {
        cout << "Priority order queue is empty." << endl;
        return;
    }

    Node* temp = front;

    cout << "\nProcessing Priority Order ID: "
         << temp->orderId << endl;

    cout << "Student: " << temp->studentName << endl;
    cout << "Priority: " << temp->priority << endl;

    front = front->next;

    delete temp;
}


void PriorityOrderQueue::peek()
{
    if (front == NULL)
    {
        cout << "Priority order queue is empty." << endl;
        return;
    }

    cout << "\n======= NEXT PRIORITY ORDER =======\n";
    cout << "Order ID     : " << front->orderId << endl;
    cout << "Student      : " << front->studentName << endl;
    cout << "Item         : " << front->itemName << endl;
    cout << "Quantity     : " << front->quantity << endl;
    cout << "Total Price  : Rs." << front->totalPrice << endl;
    cout << "Priority     : " << front->priority << endl;
    cout << "===================================\n";
}

void PriorityOrderQueue::displayOrders()
{
    if (front == NULL)
    {
        cout << "Priority order queue is empty." << endl;
        return;
    }

    Node* temp = front;

    cout << "\n==================== PRIORITY ORDER QUEUE ====================\n";

    cout << left
         << setw(10) << "Order ID"
         << setw(20) << "Student"
         << setw(22) << "Item"
         << setw(10) << "Qty"
         << setw(10) << "Priority"
         << "Total" << endl;

    cout << "--------------------------------------------------------------\n";

    while (temp != NULL)
    {
        cout << left
             << setw(10) << temp->orderId
             << setw(20) << temp->studentName
             << setw(22) << temp->itemName
             << setw(10) << temp->quantity
             << setw(10) << temp->priority
             << "Rs." << temp->totalPrice << endl;

        temp = temp->next;
    }

    cout << "==============================================================\n";
}



bool PriorityOrderQueue::isEmpty()
{
    return front == NULL;
}

bool PriorityOrderQueue::cancelOrder(int orderId)
{
    if (front == NULL)
    {
        cout << "Priority queue is empty. Cannot cancel order." << endl;
        return false;
    }

    if (front->orderId == orderId)
    {
        Node* temp = front;
        front = front->next;
        delete temp;
        cout << "Priority Order " << orderId << " cancelled successfully." << endl;
        return true;
    }

    Node* temp = front;
    while (temp->next != NULL && temp->next->orderId != orderId)
    {
        temp = temp->next;
    }

    if (temp->next == NULL)
    {
        cout << "Order ID " << orderId << " not found in priority queue." << endl;
        return false;
    }

    Node* delNode = temp->next;
    temp->next = delNode->next;
    delete delNode;
    cout << "Priority Order " << orderId << " cancelled successfully." << endl;
    return true;
}