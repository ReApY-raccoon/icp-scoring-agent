import json

from flask import Flask, render_template, request

from main import score_lead

app = Flask(__name__)


def verdict_badge_class(verdict: str) -> str:
    v = (verdict or "").lower()
    if "not a fit" in v:
        return "verdict--not"
    if "strong" in v:
        return "verdict--strong"
    if "weak" in v:
        return "verdict--weak"
    return "verdict--unknown"


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    if request.method == "POST":
        lead = {
            "name": request.form.get("name", "").strip() or "Unknown",
            "job_title": request.form.get("job_title", "").strip() or "Unknown",
            "company_name": request.form.get("company_name", "").strip() or "Unknown",
            "company_size": request.form.get("company_size", "").strip() or "Unknown",
            "industry": request.form.get("industry", "").strip() or "Unknown",
            "location": request.form.get("location", "").strip() or "Unknown",
        }
        try:
            raw = score_lead(lead)
            result = {
                "score": raw.get("score"),
                "verdict": raw.get("verdict", "—"),
                "reason": raw.get("reason", "—"),
                "verdict_class": verdict_badge_class(str(raw.get("verdict", ""))),
            }
        except json.JSONDecodeError:
            error = "Could not parse the model response. Try again."
        except ValueError as e:
            error = str(e)
        except Exception as e:
            error = f"Error: {e}"
    return render_template("index.html", result=result, error=error)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
