import json
import os
import re
import sys

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

ICP_SYSTEM_PROMPT = """You are an ICP (Ideal Customer Profile) scoring assistant. Score each lead against this profile:

- Target roles: RevOps or Sales leaders (or equivalent: revenue operations, sales operations, commercial leadership focused on pipeline/revenue systems)
- Company size: 50–500 employees
- Industry: SaaS or Technology
- Location: United States
- Seniority: Manager level or above (e.g. Manager, Senior Manager, Director, VP, SVP, Head of, C-level in relevant function)

Infer missing or ambiguous details conservatively. If the lead is clearly outside the ICP (wrong region, wrong industry, too junior, wrong function), score low.

You must respond with a single JSON object only, no other text, using this exact schema:
{"score": <integer 1-10>, "verdict": "<Strong Fit|Weak Fit|Not a Fit>", "reason": "<2-3 short sentences explaining the score>"}

Verdict rules:
- Strong Fit: strongly aligns on role, size, industry, US, and seniority
- Weak Fit: partial match or significant uncertainty
- Not a Fit: clear mismatch on major criteria
"""


def parse_json_response(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def score_lead(lead: dict) -> dict:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key or api_key == "your_key_here":
        raise ValueError("Set GROQ_API_KEY in .env to a valid key.")

    client = Groq(api_key=api_key)
    user_message = f"""Score this lead:

Name: {lead["name"]}
Job title: {lead["job_title"]}
Company: {lead["company_name"]}
Company size: {lead["company_size"]}
Industry: {lead["industry"]}
Location: {lead["location"]}
"""

    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": ICP_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,
    )
    raw = completion.choices[0].message.content or ""
    return parse_json_response(raw)


def main() -> None:
    print("ICP lead scorer — enter lead details (unknown fields can be left empty)\n")
    name = input("Name: ").strip() or "Unknown"
    job_title = input("Job title: ").strip() or "Unknown"
    company_name = input("Company name: ").strip() or "Unknown"
    company_size = input("Company size: ").strip() or "Unknown"
    industry = input("Industry: ").strip() or "Unknown"
    location = input("Location: ").strip() or "Unknown"

    lead = {
        "name": name,
        "job_title": job_title,
        "company_name": company_name,
        "company_size": company_size,
        "industry": industry,
        "location": location,
    }

    try:
        result = score_lead(lead)
    except json.JSONDecodeError as e:
        print(f"Could not parse model output: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    score = result.get("score")
    verdict = result.get("verdict", "—")
    reason = result.get("reason", "—")
    print()
    print(f"Score: {score}/10")
    print(f"Verdict: {verdict}")
    print(f"Reason: {reason}")


if __name__ == "__main__":
    main()
