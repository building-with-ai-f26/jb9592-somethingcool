"""Build 4 eval: run the 10 saved cases through the REAL model and save the outputs.

    cd app && .venv/bin/python evals/run_eval.py before     # or: after

Costs money (~$0.04 per case, ~$0.40 per full run). Not a pytest file on purpose:
tests must never reach a paid API (AGENTS.md rule 8).

Writes evals/results/<label>/<case>.json plus evals/results/<label>/auto_checks.md.
The automatic checks only flag things for a human to look at; the rubric scores in
evals/scorecard.md are given by reading every output.
"""

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVAL_DIR = Path(__file__).parent
sys.path.insert(0, str(EVAL_DIR.parent))

from main import NO_COVER  # noqa: E402  (also loads .env)
from tailor import TailorError, tailor  # noqa: E402

CASES = EVAL_DIR / "cases"
DATA = EVAL_DIR.parent / "data"
# Phrases that read as generic AI filler in a resume or cover letter.
FILLER = ["passionate", "leverag", "synergy", "spearhead", "results-driven", "proven track record",
          "dynamic", "thrilled", "excited to apply", "fast-paced", "go-getter", "detail-oriented"]
# Phrases where a cover letter volunteers a weakness to the employer (found reading the Nov 30 "before" run).
APOLOGY = ["upfront", "i haven't", "i have not", "early in my", "not claiming", "admittedly",
           "to be honest", "i lack", "where i am"]


def load_sample(name: str) -> str:
    return re.sub(r"<!--.*?-->\s*", "", (DATA / name).read_text(), flags=re.S).strip()


def job_text(file: str) -> str:
    # Drop the "SOURCE: <url>" line: it's for us, not part of what a user would paste.
    return re.sub(r"^SOURCE:.*\n+", "", (CASES / file).read_text()).strip()


def auto_checks(case: dict, resume: str, cover: str, out: dict) -> dict:
    if "error" in out:
        return {"refused": out["error"]}
    tr, tc = out.get("tailored_resume", ""), out.get("tailored_cover_letter", "")
    both = tr + "\n" + tc
    words = lambda s: len(s.split())
    return {
        "new_numbers": out.get("new_numbers", []),
        "forbidden_found": [t for t in case.get("forbidden", []) if t.lower() in both.lower()],
        # Only count filler the model added, not phrases already in the user's own documents.
        "filler_found": sorted({f for f in FILLER if f in both.lower() and f not in (resume + cover).lower()}),
        "letter_apologies": sorted({a for a in APOLOGY if a in tc.lower()}),
        "resume_length_ratio": round(words(tr) / max(words(resume), 1), 2),
        "gaps": out.get("gaps", []),
        "cost_usd": (out.get("usage") or {}).get("cost_usd"),
    }


def run_case(case: dict) -> dict:
    resume = (CASES / "08_messy_resume.txt").read_text().strip() if case["resume"] == "messy" else load_sample("base_resume.md")
    cover = "" if case["cover"] == "none" else load_sample("base_cover_letter.md")
    start = time.time()
    try:
        out = tailor(job_text(case["job"]), resume, cover or NO_COVER)
    except TailorError as e:
        out = {"error": str(e)}
    out.pop("resume_diff", None)  # big and derivable; keep result files readable
    out["seconds"] = round(time.time() - start, 1)
    out["checks"] = auto_checks(case, resume, cover, out)
    return out


def main(label: str) -> None:
    cases = json.loads((EVAL_DIR / "cases.json").read_text())
    out_dir = EVAL_DIR / "results" / label
    out_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(run_case, cases))
    for case, res in zip(cases, results):
        (out_dir / f"{case['id']}.json").write_text(json.dumps({"case": case, **res}, indent=2, ensure_ascii=False))
    write_report(cases, results, out_dir)


def write_report(cases: list, results: list, out_dir: Path) -> None:
    rows = ["| Case | Kind | New numbers | Forbidden terms | Filler | Letter apologies | Length ratio | Gaps | Cost |",
            "|---|---|---|---|---|---|---|---|---|"]
    total = 0.0
    for case, res in zip(cases, results):
        c = res["checks"]
        if "refused" in c:
            rows.append(f"| {case['id']} | {case['kind']} | refused: {c['refused']} | | | | | | |")
            continue
        total += c["cost_usd"] or 0
        rows.append(f"| {case['id']} | {case['kind']} | {', '.join(c['new_numbers']) or '–'} | "
                    f"{', '.join(c['forbidden_found']) or '–'} | {', '.join(c['filler_found']) or '–'} | {', '.join(c['letter_apologies']) or '–'} | "
                    f"{c['resume_length_ratio']} | {len(c['gaps'])} | ${c['cost_usd'] or 0:.3f} |")
    rows.append(f"\nTotal cost: ${total:.2f}")
    (out_dir / "auto_checks.md").write_text("\n".join(rows) + "\n")
    print("\n".join(rows))


def recheck(label: str) -> None:
    """Re-run only the automatic checks on saved outputs (free: no model calls)."""
    cases = json.loads((EVAL_DIR / "cases.json").read_text())
    out_dir = EVAL_DIR / "results" / label
    results = []
    for case in cases:
        res = json.loads((out_dir / f"{case['id']}.json").read_text())
        resume = (CASES / "08_messy_resume.txt").read_text().strip() if case["resume"] == "messy" else load_sample("base_resume.md")
        cover = "" if case["cover"] == "none" else load_sample("base_cover_letter.md")
        res["checks"] = auto_checks(case, resume, cover, res)
        (out_dir / f"{case['id']}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
        results.append(res)
    write_report(cases, results, out_dir)


if __name__ == "__main__":
    # run_eval.py before | after          -> calls the model (costs money)
    # run_eval.py before --recheck        -> re-scores saved outputs only (free)
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    recheck(label) if "--recheck" in sys.argv else main(label)
