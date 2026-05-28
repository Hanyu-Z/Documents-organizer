# Project: TaskFlow Management System
## Technical Specification
TaskFlow is a distributed task queue system designed for high throughput and low latency.

## Architecture
- Backend: Go (Golang) with Gin framework.
- Storage: Redis for active queues, PostgreSQL for persistence.
- Workers: Scalable Docker containers.

## API Endpoints
- POST /api/tasks: Submit a new task
- GET /api/tasks/:id: Check status
