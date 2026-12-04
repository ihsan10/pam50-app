# ADR 0005: Required scale declaration and blocking validation

Status: accepted · Date: 2026-12-05

## Context
The model was trained on log2(FPKM+0.1). Raw counts, TPM or microarray values would produce confident but wrong answers, and the scale cannot be reliably detected from numbers alone.

## Decision
Users must declare the scale. Only the trained scale is accepted. Missing genes, non-numeric values and values outside a plausible range block that sample, with a specific reason. Blocked samples never reach the model.

## Consequences
Wrong-scale input cannot silently produce a result. Some legitimate files will be rejected until converted. The rejection message tells the user what the model expects.

## Alternatives considered
Auto-detect scale (unreliable), accept anything and warn (users ignore warnings), impute missing genes (hides data problems).
