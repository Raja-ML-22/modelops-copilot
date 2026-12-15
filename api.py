from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from copilot import run_investigation
from incident_data import load_bundle
from bench_gen import make_cases

app = FastAPI(title="ModelOps Copilot")

BUNDLES = {iid: load_bundle(iid) for iid in ("INC-001", "INC-002")}
for bundle, _truth in make_cases():   # the hidden truth is dropped here
    BUNDLES[bundle["incident_id"]] = bundle


class InvestigateRequest(BaseModel):
    incident_id: str


class EvidenceItem(BaseModel):
    tool: str
    flagged: bool
    finding: str
    limitation: str


class InvestigateResponse(BaseModel):
    incident_id: str
    predicted_faults: list[str]
    evidence: list[EvidenceItem]
    not_run: dict[str, list[str]]
    report: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/incidents")
def list_incidents():
    return {"incidents": sorted(BUNDLES)}


@app.post("/investigate", response_model=InvestigateResponse)
def investigate(req: InvestigateRequest):
    bundle = BUNDLES.get(req.incident_id)
    if bundle is None:
        raise HTTPException(
            status_code=404,
            detail=f"unknown incident: {req.incident_id}",
        )

    out = run_investigation(bundle)

    evidence = [
        {
            "tool": tool,
            "flagged": item["flagged"],
            "finding": item["finding"],
            "limitation": item["limitation"],
        }
        for tool, item in out["evidence"].items()
    ]

    return {
        "incident_id": out["incident_id"],
        "predicted_faults": out["predicted_faults"],
        "evidence": evidence,
        "not_run": out["not_run"],
        "report": out["report"],
    }