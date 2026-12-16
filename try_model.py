from copilot import run_investigation
from incident_data import load_bundle
from llm import ask_model
from summarizer import summarize, final_text

for iid in ("INC-001", "INC-002"):
    report = run_investigation(load_bundle(iid))["report"]
    result = summarize(report, ask_model)
    print("=" * 60)
    print(iid, "| source:", result["source"], "| attempts:", result["attempts"])
    print("problems:", result["problems"])
    print(final_text(result, report))