# ADR 0002: One stateless FastAPI service, no database

Status: accepted · Date: 2026-12-05

## Context
The workload is small: load one model, validate and predict. There is nothing to persist. Hosting is free tier with 512 MB RAM.

## Decision
A single FastAPI service in Python, the same language as the model. No database, no accounts, no queues.

## Consequences
Simple to run, test and deploy. History lasts only for the browser session. The free tier sleeps when idle, so the UI must handle a slow first request.

## Alternatives considered
Flask (less built-in validation), Node backend (would duplicate model code), microservices (no benefit at this size), a database (nothing to store).
