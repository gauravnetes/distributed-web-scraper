# Distributed Web Scraper

![Status](https://img.shields.io/badge/status-production-ready-green)
![Python](https://img.shields.io/badge/python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/framework-FastAPI-lightgrey)
![Async](https://img.shields.io/badge/concurrency-asyncio-brightgreen)

## High-Level Overview

Enterprise backend pipeline for distributed web scraping, designed to decouple ingestion, task dispatch, execution, and storage. The system ingests batch scrape requests via FastAPI, persists job state in PostgreSQL, enqueues work in Redis, and runs concurrent ARQ workers with HTTPX/Playwright extraction engines. MongoDB captures raw HTML and extracted payload data for downstream analytics and data lake ingestion.

## Key Features

- **Concurrent, non-blocking execution** via `asyncio`, ARQ task queueing, and async HTTP/MongoDB drivers
- **Horizontal scalability** using Redis as a distributed broker and multiple ARQ worker processes or hosts
- **Fault isolation** through separate control plane, worker fleet, and persistence layers
- **Bot evasion strategies** with HTTPX fallback to Playwright stealth browsing and proxy-ready configuration
- **Stateful tracking** of batch jobs and tasks with PostgreSQL using `PENDING`, `PROCESSING`, `SUCCESS`, `FAILED`, and `COMPLETED` lifecycle states
- **Unstructured data lake** storage for raw HTML and JSON extraction payloads in MongoDB

## System Architecture

```mermaid
flowchart LR
    Client[(Client)] -->|POST /api/v1/scrape/dispatch| FastAPI[FastAPI API Gateway]
    FastAPI -->|enqueue tasks| Redis[Redis Broker]
    Redis -->|jobs pulled by| ARQ[ARQ Worker Fleet]
    ARQ -->|HTTPX / Playwright| Target[Target Sites / Firecrawl API]
    ARQ -->|write state| Postgres[(PostgreSQL)]
    ARQ -->|write data| MongoDB[(MongoDB)]

    subgraph Control Plane
        FastAPI
    end

    subgraph Execution Plane
        Redis
        ARQ
    end

    subgraph Storage Plane
        Postgres
        MongoDB
    end
```

## Prerequisites

- Python 3.11+ installed
- Redis server running and accessible
- PostgreSQL database instance available
- MongoDB instance available
- Optional: Chrome/Chromium installed for Playwright browser execution

## Installation

1. Clone the repository:

```bash
git clone https://github.com/your-org/distributed-web-scraper.git
cd distributed-web-scraper
```

2. Create a Python virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

3. Create a `.env` file at the repository root.

## Environment Variables

Create a `.env` file with the following values:

```env
PROJECT_NAME=Distributed Web Scraper
ENVIRONMENT=production
DEBUG=False

REDIS_URL=redis://localhost:6379/0

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres_password
POSTGRES_DB=distributed_scraper
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

MONGO_USER=mongo_user
MONGO_PASSWORD=mongo_password
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=ecommerce_data

PROXY_URL=
```

Notes:
- `REDIS_URL` is used by both FastAPI and ARQ worker configuration.
- `POSTGRES_*` values are used to build the SQLAlchemy async database URL.
- `MONGO_*` values are used to build the MongoDB connection URI.
- `PROXY_URL` is optional and activates a Playwright proxy context when present.

## Running the System

### Start the API Gateway

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start an ARQ Worker

```bash
arq workers.tasks.WorkerSettings --module workers.tasks
```

Recommended production pattern:
- Run the FastAPI API separately from the worker fleet
- Scale ARQ workers across multiple hosts or containers
- Maintain Redis, PostgreSQL, and MongoDB as independent infrastructure services

## API Usage Example

### Dispatch a Scrape Job

```bash
curl -X POST http://localhost:8000/api/v1/scrape/dispatch \
  -H "Content-Type: application/json" \
  -d '{
    "target_domain": "example.com",
    "urls": [
      "https://example.com/product/1",
      "https://example.com/product/2"
    ]
  }'
```

### Expected Response

```json
{
  "job_id": "00000000-0000-0000-0000-000000000000",
  "message": "Scrape Job Successfully dispatched to the execution queue",
  "total_urls": 2
}
```

### Check Job Status

```bash
curl http://localhost:8000/api/v1/scrape/status/<job_id>
```

### Result Model

The status endpoint returns:

- `job_id`: UUID for the scrape job
- `target_domain`: domain under test
- `status`: job lifecycle status
- `total_urls`: total task count
- `completed_urls`: tasks completed successfully
- `failed_urls`: tasks that failed

## Notes

- Database tables are auto-created on FastAPI startup.
- MongoDB stores scraped payloads under `scraped_products`.
- The worker uses `execute_scrape_task` to manage HTTPX and Playwright extraction flows, updating PostgreSQL task state and persisting results to MongoDB.
