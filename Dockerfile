FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends g++ \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN g++ -std=c++11 backend/nav_cli.cpp backend/data_structures/CampusGraph.cpp backend/data_structures/OrderPrepCalculator.cpp -o backend/nav_cli

EXPOSE 8000

CMD ["python", "backend/server.py"]
