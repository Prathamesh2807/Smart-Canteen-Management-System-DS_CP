#include "MenuPriceHeap.h"
#include <cmath>

using namespace std;

MenuPriceHeap::MenuPriceHeap(int initialCapacity) {
    if (initialCapacity < 8) {
        initialCapacity = 8;
    }
    capacity = initialCapacity;
    size = 0;
    heap = new HeapMenuItem[capacity];
}

MenuPriceHeap::~MenuPriceHeap() {
    delete[] heap;
    heap = NULL;
    size = 0;
    capacity = 0;
}

void MenuPriceHeap::clear() {
    size = 0;
}

bool MenuPriceHeap::isEmpty() {
    return size == 0;
}

int MenuPriceHeap::getSize() {
    return size;
}

void MenuPriceHeap::resizeHeap() {
    int newCapacity = capacity * 2;
    HeapMenuItem* newHeap = new HeapMenuItem[newCapacity];
    for (int i = 0; i < size; i++) {
        newHeap[i] = heap[i];
    }
    delete[] heap;
    heap = newHeap;
    capacity = newCapacity;
}

string MenuPriceHeap::toLowerText(string text) {
    for (int i = 0; i < (int)text.length(); i++) {
        if (text[i] >= 'A' && text[i] <= 'Z') {
            text[i] = text[i] + ('a' - 'A');
        }
    }
    return text;
}

// Returns true if item 'a' should be above item 'b' in the Max Heap:
// 1. Higher price first
// 2. Equal price -> alphabetical foodName A-Z (case-insensitive)
// 3. Equal price & equal name -> lower foodId first
bool MenuPriceHeap::hasHigherPriority(const HeapMenuItem& a, const HeapMenuItem& b) {
    if (fabs(a.price - b.price) > 1e-9) {
        return a.price > b.price;
    }

    string nameA = toLowerText(a.foodName);
    string nameB = toLowerText(b.foodName);
    if (nameA != nameB) {
        return nameA < nameB;
    }

    return a.foodId < b.foodId;
}

void MenuPriceHeap::swapItems(int i, int j) {
    HeapMenuItem temp = heap[i];
    heap[i] = heap[j];
    heap[j] = temp;
}

void MenuPriceHeap::siftUp(int index) {
    while (index > 0) {
        int parentIndex = (index - 1) / 2;
        if (hasHigherPriority(heap[index], heap[parentIndex])) {
            swapItems(index, parentIndex);
            index = parentIndex;
        } else {
            break;
        }
    }
}

void MenuPriceHeap::addRawItem(const HeapMenuItem& item) {
    if (size >= capacity) {
        resizeHeap();
    }
    heap[size] = item;
    size++;
}

void MenuPriceHeap::insertItem(const HeapMenuItem& item) {
    if (size >= capacity) {
        resizeHeap();
    }
    heap[size] = item;
    siftUp(size);
    size++;
}

// Restores Max Heap property downward from index in O(log n)
void MenuPriceHeap::heapifyDown(int index) {
    while (true) {
        int left = 2 * index + 1;
        int right = 2 * index + 2;
        int best = index;

        if (left < size && hasHigherPriority(heap[left], heap[best])) {
            best = left;
        }
        if (right < size && hasHigherPriority(heap[right], heap[best])) {
            best = right;
        }

        if (best != index) {
            swapItems(index, best);
            index = best;
        } else {
            break;
        }
    }
}

// Bottom-up Floyd's Max Heap construction in O(n)
void MenuPriceHeap::buildMaxHeap() {
    for (int i = (size / 2) - 1; i >= 0; i--) {
        heapifyDown(i);
    }
}

// Extracts maximum-priced item in O(log n)
bool MenuPriceHeap::extractMax(HeapMenuItem& maxItem) {
    if (size == 0) {
        return false;
    }

    maxItem = heap[0];
    heap[0] = heap[size - 1];
    size--;

    if (size > 0) {
        heapifyDown(0);
    }
    return true;
}

// Extracts all n elements in descending price order in O(n log n)
int MenuPriceHeap::extractAllDescending(HeapMenuItem outItems[], int maxOut) {
    int count = 0;
    HeapMenuItem current;
    while (count < maxOut && extractMax(current)) {
        outItems[count] = current;
        count++;
    }
    return count;
}
