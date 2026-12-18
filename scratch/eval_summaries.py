import time
from collections import Counter
from bench_gen import make_cases
from copilot import run_investigation
from llm import ask_model
from summarizer import summarize

counts = Counter()
for bundle, truth in make_cases():
    report = run_investigation(bundle)["report"]
    result = summarize(report, ask_model)
    counts[(result["source"], result["attempts"])] += 1
    print(
        bundle["incident_id"],
        result["source"],
        result["attempts"],
        result["problems"],
    )
    time.sleep(3)  # gentle on free-tier rate limits
print(counts)