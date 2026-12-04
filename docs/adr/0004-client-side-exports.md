# ADR 0004: Exports are generated in the browser

Status: accepted · Date: 2026-12-05

## Context
Users need CSV, JSON, chart images and a PDF report. A server-side PDF engine needs heavy system libraries that do not fit the free tier. Results already exist in the browser.

## Decision
CSV, JSON and PNG are built in the browser from the results already shown. The PDF is a print-optimised report view saved through the browser's Print to PDF.

## Consequences
No extra server cost, and uploads never need to be sent twice. PDF layout depends on the browser, so it is tested in Chrome and Edge. A custom PDF library can replace it later if needed.

## Alternatives considered
Server-side PDF (WeasyPrint or similar), a PDF library in the browser (more code for a similar result).
