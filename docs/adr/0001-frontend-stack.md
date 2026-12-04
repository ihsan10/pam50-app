# ADR 0001: React, Vite and TypeScript

Status: accepted · Date: 2026-12-05

## Context
The app needs many interactive charts, shared state between sections, and a clean path to a static host. The team is one developer and a reviewer learning the stack.

## Decision
React with Vite and TypeScript. React Router for pages, TanStack Query for server data, Apache ECharts for charts, papaparse for CSV.

## Consequences
Good ecosystem and tooling; TypeScript catches data-shape mistakes against the API types. More concepts to learn than plain JavaScript. No server-side rendering, which this app does not need.

## Alternatives considered
Vanilla JavaScript (more manual state and DOM code), Next.js (server features we do not use), D3 (more control than we need, slower to build).
