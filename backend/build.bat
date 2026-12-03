@echo off
echo =======================================================
echo Compiling Smart Canteen Management System with MySQL...
echo =======================================================

g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp database/Database.cpp -o main.exe
g++ -std=c++11 nav_cli.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp -o nav_cli.exe

if %ERRORLEVEL% equ 0 (
    echo [Build Successful] Running main.exe...
    echo.
    main.exe
) else (
    echo [Build Failed] Please check compilation errors.
)
