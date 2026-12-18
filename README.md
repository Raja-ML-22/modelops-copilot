# ModelOps Copilot

ModelOps Copilot is an incident-investigation service for ML engineers and on-call responders that pairs deterministic diagnostic checks with grounded runbook retrieval and an optional, verified LLM summary. Unlike asking a generic chatbot why a metric dropped—which can invent causes or blend unverified guesses with facts—every claim in a report is tied to a tool check or runbook source.

## What it does

When a deployed model's metric drops, the Copilot runs diagnostic tools on the data it is given,
finds the matching runbook with semantic search, and writes a report in which **every line carries a
source tag**. It reports what the evidence is *consistent with* and what it *cannot show*. It never
states a cause, and it says so when it did not check something or found nothing.

## How it works

```mermaid
flowchart LR
    A[Incident data] --> B[Evidence tools: threshold, missingness, drift]
    B --> C[Flagged findings]
    C --> D[Semantic search over runbook chunks]
    D --> E[Report with source tags]
    E --> F{Model summary requested?}
    F -- no --> G[Plain report]
    F -- yes --> H[Verifier]
    H -- passes --> I[Verified summary plus caveats copied by code]
    H -- fails --> G
