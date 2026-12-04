# ADR 0003: Server-side inference with a versioned model bundle

Status: accepted · Date: 2026-12-05

## Context
Preprocessing and explanations (XGBoost contributions) are already Python. Pickle files can run arbitrary code when loaded.

## Decision
The model is saved as XGBoost JSON plus JSON metadata, loaded once at start-up. No pickle in production. The version is returned by the API and written into every export.

## Consequences
Safe to load and easy to diff. Swapping in the fixed model is one export script run (PAM-5). Predictions require the server.

## Alternatives considered
Running the model in the browser (harder explanations, larger download), pickle (security risk).
