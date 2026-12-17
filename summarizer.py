from prompt import build_prompt
from verify import verify_summary


def summarize(report, ask, max_attempts=2):
    system, user = build_prompt(report)
    base_prompt = system + "\n\n" + user
    prompt = base_prompt
    problems = []
    for attempt in range(1, max_attempts + 1):
        try:
            text = ask(prompt)
        except Exception as exc:
            return {
                "summary": None,
                "source": "fallback",
                "attempts": attempt,
                "problems": [f"model call failed: {exc}"],
            }

        problems = verify_summary(text, report)

        if not problems:
            return {
                "summary": text,
                "source": "model",
                "attempts": attempt,
                "problems": [],
            }

        # retry prompt: the original prompt plus the list of problems
        prompt = (
            base_prompt
            + "\n\nYour previous answer failed these checks:\n"
            + "\n".join(problems)
            + "\nRewrite the summary and fix every problem."
        )
    return {
        "summary": None,
        "source": "fallback",
        "attempts": max_attempts,
        "problems": problems,
    }
def extract_section(report, header_start):
    lines = report.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(header_start):
            section = []
            for next_line in lines[i + 1 :]:
                if not next_line.strip():
                    break
                section.append(next_line)
            return section
    return []


def with_caveats(summary, report):
    block = extract_section(report, "4. WHAT THIS EVIDENCE CANNOT SHOW")
    if not block:
        return summary
    return (
        summary.rstrip()
        + "\n\nWHAT THIS EVIDENCE CANNOT SHOW (copied from the report)\n"
        + "\n".join(block)
    )

def final_text(result, report):
    # the verified summary if there is one, otherwise your plain report
    return result["summary"] if result["summary"] else report


if __name__ == "__main__":
    from verify import REPORT, GOOD, BAD_NUMBER

    def fake_good(prompt):
        return GOOD

    answers = iter([BAD_NUMBER, GOOD])
    seen_prompts = []

    def fake_bad_then_good(prompt):
        seen_prompts.append(prompt)
        return next(answers)

    def fake_always_bad(prompt):
        return BAD_NUMBER

    def fake_raises(prompt):
        raise RuntimeError("quota exceeded")

    r = summarize(REPORT, fake_good)
    print("good:", r["source"], r["attempts"], r["problems"])
    r = summarize(REPORT, fake_bad_then_good)
    print("bad then good:", r["source"], r["attempts"], r["problems"])
    print("retry prompt mentions the problem:", "number 60" in seen_prompts[1])
    r = summarize(REPORT, fake_always_bad)
    print("always bad:", r["source"], r["attempts"], r["problems"])
    print("final text is the plain report:", final_text(r, REPORT) == REPORT)
    r = summarize(REPORT, fake_raises)
    print("raises:", r["source"], r["attempts"], r["problems"])
    print(extract_section(REPORT, "4. WHAT THIS EVIDENCE CANNOT SHOW"))
    print(with_caveats(GOOD, REPORT))