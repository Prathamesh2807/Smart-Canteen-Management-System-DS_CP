#ifndef ORDER_UNDO_STACK_H
#define ORDER_UNDO_STACK_H

#include <iostream>
#include <string>

using namespace std;

enum ActionType {
    ACTION_ADD_ORDER,
    ACTION_CANCEL_ORDER
};

struct OrderAction {
    ActionType type;
    int orderId;
    string studentName;
    string itemName;
    int quantity;
    double totalPrice;
    int priority;
};

class OrderUndoStack {
private:
    struct StackNode {
        OrderAction action;
        StackNode* next;
        StackNode(const OrderAction& act) : action(act), next(NULL) {}
    };

    StackNode* topNode;

public:
    OrderUndoStack() : topNode(NULL) {}

    ~OrderUndoStack() {
        while (!isEmpty()) {
            pop();
        }
    }

    void push(const OrderAction& act) {
        StackNode* newNode = new StackNode(act);
        newNode->next = topNode;
        topNode = newNode;
    }

    bool pop(OrderAction& poppedAction) {
        if (isEmpty()) {
            return false;
        }
        StackNode* temp = topNode;
        poppedAction = temp->action;
        topNode = topNode->next;
        delete temp;
        return true;
    }

    void pop() {
        if (isEmpty()) return;
        StackNode* temp = topNode;
        topNode = topNode->next;
        delete temp;
    }

    bool peek(OrderAction& topAction) {
        if (isEmpty()) return false;
        topAction = topNode->action;
        return true;
    }

    bool isEmpty() const {
        return topNode == NULL;
    }
};

#endif // ORDER_UNDO_STACK_H
