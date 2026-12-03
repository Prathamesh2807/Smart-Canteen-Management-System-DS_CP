#ifndef Food_Hash_Table_H
#define Food_Hash_Table_H

#include <iostream>
#include <string>

using namespace std;

class FoodHashTable{
    private :

    static const int TABLE_SIZE= 10 ;

    struct Node{
        string foodName ;
        int orderCount ;
        Node* next ;
        
        Node(string name , int count);
    };

    Node* table[TABLE_SIZE];
    
    int hashFunction(string foodName) ;

    public :

    FoodHashTable();

    void addFood(string foodName);

    void incrementPopularity(string footName);

    int getPopularity(string foodName);

    void searchFood(string foodName);

    void displayPopularity();

};



#endif