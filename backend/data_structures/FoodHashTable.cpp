#include <iostream>
#include<iomanip>
#include "FoodHashTable.h"

using namespace std ;

FoodHashTable::Node::Node(string name , int count){
    this->foodName = name ;
    this->orderCount = count ;
    next = nullptr ;

}

// hash fucntion banvu aata 

int FoodHashTable::hashFunction(string foodName){
    int hash = 0 ;

    for(int i = 0 ; i<foodName.length() ; i++){
        hash = hash + foodName[i];
    }
    return hash % TABLE_SIZE ;
}

//has table cha constructor banvu aat a

FoodHashTable::FoodHashTable(){
    for(int i = 0 ; i < TABLE_SIZE ; i++){
        table[i] = NULL;
    }
}
// Add a new food item
void FoodHashTable::addFood(string foodName)
{
    int index = hashFunction(foodName);

    Node* temp = table[index];

    // Check if food already exists
    while (temp != NULL)
    {
        if (temp->foodName == foodName)
        {
            return;
        }

        temp = temp->next;
    }

    // Create new node
    Node* newNode = new Node(foodName, 0);

    // Insert at beginning of chain
    newNode->next = table[index];
    table[index] = newNode;
}


void FoodHashTable::incrementPopularity(string foodName)
{
    int index = hashFunction(foodName);

    Node* temp = table[index];

    while (temp != NULL)
    {
        if (temp->foodName == foodName)
        {
            temp->orderCount++;
            return;
        }

        temp = temp->next;
    }

    // Food does not exist
    addFood(foodName);

    // Find the newly added food
    temp = table[index];

    while (temp != NULL)
    {
        if (temp->foodName == foodName)
        {
            temp->orderCount++;
            return;
        }

        temp = temp->next;
    }
}

int FoodHashTable::getPopularity(string foodName)
{
    int index = hashFunction(foodName);

    Node* temp = table[index];

    while (temp != NULL)
    {
        if (temp->foodName == foodName)
        {
            return temp->orderCount;
        }

        temp = temp->next;
    }

    return 0;
}


void FoodHashTable::searchFood(string foodName)
{
    int index = hashFunction(foodName);

    Node* temp = table[index];

    while (temp != NULL)
    {
        if (temp->foodName == foodName)
        {
            cout << "\nFood Found" << endl;
            cout << "Food Name    : " << temp->foodName << endl;
            cout << "Order Count  : " << temp->orderCount << endl;
            cout << "Hash Index   : " << index << endl;
            return;
        }

        temp = temp->next;
    }

    cout << "\nFood item not found." << endl;
}

void FoodHashTable::displayPopularity()
{
    cout << "\n================ FOOD POPULARITY ================\n";

    cout << left
         << setw(25) << "Food Item"
         << setw(15) << "Order Count"
         << "Hash Index" << endl;

    cout << "--------------------------------------------------\n";

    for (int i = 0; i < TABLE_SIZE; i++)
    {
        Node* temp = table[i];

        while (temp != NULL)
        {
            cout << left
                 << setw(25) << temp->foodName
                 << setw(15) << temp->orderCount
                 << i << endl;

            temp = temp->next;
        }
    }

    cout << "==================================================\n";
}


