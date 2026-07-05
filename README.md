# Enterprise Payments System

This is a basic payment system built to study how financial transactions work. I created this project to learn about backend system design, database transactions, ACID compliance, double-entry bookkeeping, and Redis caching.

The project consists of a React frontend dashboard and a FastAPI backend API.

## Core Features

1. Double-Entry Bookkeeping Ledger
Every transfer between users writes a matching debit and credit entry in a single database transaction. This ensures that the total balance of the system remains consistent and no money is lost if a database error occurs.

2. Database Reconciliation (Ledger Audit)
An administrative script that calculates the sum of all past debits and credits for an account and checks if it matches the stored balance, verifying database health and flagging any balance drift.

3. Transaction Security and Throttling
- Duplicate Protection: Rejects transfers with the same sender, receiver, and amount within a 2-minute window to prevent double-charging.
- Velocity Limiting: Blocks transfers if a user exceeds 5 payments in 1 minute to prevent spam.
- Brute-Force Protection: Locks accounts temporarily after 3 consecutive failed login attempts.

4. Caching and Invalidation
Dashboard statistics are cached in Redis to practice cache-aside patterns. The backend invalidates the cache for the sender and receiver instantly when a transaction completes to ensure the dashboard loads the updated balance.

## Tech Stack

- Frontend: React (SPA), Vite, Tailwind CSS
- Backend: FastAPI, Pydantic, Uvicorn
- Database: PostgreSQL (for Docker) and SQLite (for local running)
- Caching: Redis
- DevOps: Docker Compose

## System Architecture

- The React frontend communicates with the FastAPI backend via HTTP requests.
- The backend reads/writes data to the database (using SQLite locally for quick testing, and PostgreSQL in Docker).
- The backend caches dashboard metrics in Redis to reduce database load.
- Background tasks in FastAPI are used to handle non-blocking processes like audit logging and mail simulation.

## How to Run the Project

### Local Development Setup

To run this project on your local machine using SQLite (no Docker configuration required):

#### 1. Backend Setup
1. Navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   # On Windows: .\venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the server:
   ```bash
   python run.py
   ```
The backend API documentation will be available at http://localhost:8080/docs.

#### 2. Frontend Setup
1. Navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```
The dashboard interface will be available at http://localhost:5173.

### Docker Setup

If you have Docker installed and want to run the full stack with PostgreSQL and Redis:
1. Run this command in the root folder:
   ```bash
   docker compose up --build
   ```
2. Once running:
   - Frontend: http://localhost
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
