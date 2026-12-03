@echo off
echo =======================================================
echo Compiling Smart Canteen Management System with MySQL...
echo =======================================================

g++ -std=c++11 main.cpp data_structures/MenuLinkedList.cpp data_structures/OrderQueue.cpp data_structures/PriorityOrder.cpp data_structures/FoodHashTable.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp database/Database.cpp -o main.exe
if %ERRORLEVEL% neq 0 (
    echo [Build Failed] main.exe compilation error.
    exit /b %ERRORLEVEL%
)
g++ -std=c++11 nav_cli.cpp data_structures/CampusGraph.cpp data_structures/OrderPrepCalculator.cpp -o nav_cli.exe
if %ERRORLEVEL% neq 0 (
    echo [Build Failed] nav_cli.exe compilation error.
    exit /b %ERRORLEVEL%
)
g++ -std=c++11 menu_heap_cli.cpp data_structures/MenuPriceHeap.cpp -o menu_heap_cli.exe

if %ERRORLEVEL% equ 0 (
    echo [Build Successful] Running main.exe...
    echo.
    main.exe
) else (
    echo [Build Failed] Please check compilation errors.
)
