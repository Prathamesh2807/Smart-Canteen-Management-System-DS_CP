#ifndef MENU_PRICE_HEAP_H
#define MENU_PRICE_HEAP_H

#include <iostream>
#include <string>

using namespace std;

// Represents one menu record stored inside the Max Heap
struct HeapMenuItem {
    int foodId;
    string foodName;
    string category;
    double price;
    int available;
    int isVeg;
    string imageUrl;
    int prepTimeMins; // 0 means Not Configured (NULL)
    string createdAt;
};

class MenuPriceHeap {
private:
    HeapMenuItem* heap;
    int capacity;
    int size;

    void resizeHeap();
    string toLowerText(string text);
    bool hasHigherPriority(const HeapMenuItem& a, const HeapMenuItem& b);
    void swapItems(int i, int j);
    void siftUp(int index);

public:
    MenuPriceHeap(int initialCapacity = 64);
    ~MenuPriceHeap();

    void clear();
    bool isEmpty();
    int getSize();

    // Load an item directly at the end before calling buildMaxHeap() in O(n)
    void addRawItem(const HeapMenuItem& item);

    // Core Max Heap operations
    void insertItem(const HeapMenuItem& item);
    void heapifyDown(int index);
    void buildMaxHeap();
    bool extractMax(HeapMenuItem& maxItem);

    // Extracts all items in descending price order (O(n log n))
    int extractAllDescending(HeapMenuItem outItems[], int maxOut);
};

#endif
