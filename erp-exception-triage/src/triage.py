"""Triage a week of ERP transaction errors.

Reads an export of failed ERP transactions (CSV), classifies each error with
regex rules, assigns a priority and a standard fix, measures how long each
one stayed open, and writes:

  * a classified CSV (one row per error, ready to work from)
  * a Pareto chart showing which root causes create most of the volume
  * a one-page Markdown summary for the weekly operations meeting

Anything no rule recognizes is flagged "Unclassified" so new error types get a
rule instead of being worked by hand every time.

Usage:
    python src/triage.py data/sample_errors.csv --out reports/
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2, "Review": 3}


@dataclass(frozen=True)
class Rule:
    id: str
    pattern: re.Pattern
    category: str
    area: str
    priority: str
    fix: str


def load_rules(path: Path = ROOT / "src" / "rules.json") -> list[Rule]:
    raw = json.loads(path.read_text())
    return [Rule(r["id"], re.compile(r["pattern"], re.IGNORECASE), r["category"],
                 r["area"], r["priority"], r["fix"]) for r in raw]


def classify(message: str, rules: list[Rule]) -> dict:
    for r in rules:
        if r.pattern.search(message or ""):
            return {"rule_id": r.id, "category": r.category, "area": r.area,
                    "priority": r.priority, "standard_fix": r.fix}
    return {"rule_id": "UNCLASSIFIED", "category": "Unclassified", "area": "Unknown",
            "priority": "Review", "standard_fix": "Investigate, then add a rule to rules.json"}


def triage(df: pd.DataFrame, rules: list[Rule]) -> pd.DataFrame:
    out = pd.concat([df.reset_index(drop=True),
                     pd.DataFrame([classify(m, rules) for m in df["error_message"]])], axis=1)
    out["created_at"] = pd.to_datetime(out["created_at"])
    out["resolved_at"] = pd.to_datetime(out["resolved_at"])
    out["hours_open"] = ((out["resolved_at"] - out["created_at"]).dt.total_seconds() / 3600).round(1)
    out["_p"] = out["priority"].map(PRIORITY_ORDER)
    return out.sort_values(["_p", "created_at"]).drop(columns="_p").reset_index(drop=True)


def pareto(df: pd.DataFrame) -> pd.DataFrame:
    p = df.groupby("category").size().sort_values(ascending=False).rename("errors").to_frame()
    p["share_pct"] = (100 * p["errors"] / p["errors"].sum()).round(1)
    p["cumulative_pct"] = p["share_pct"].cumsum().round(1)
    return p.reset_index()


def pareto_chart(p: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 3.6))
    y = range(len(p))[::-1]
    ax.barh(list(y), p["errors"], color="#257de0", height=0.6)
    ax.set_yticks(list(y))
    ax.set_yticklabels(p["category"], fontsize=9, color="#191919")
    for yi, (n, cum) in zip(y, zip(p["errors"], p["cumulative_pct"])):
        ax.text(n, yi, f"  {n}  ({cum:.0f}% cumulative)", va="center", fontsize=8, color="#666666")
    ax.set_title("ERP errors by root cause", loc="left", fontsize=12, fontweight="bold", color="#191919")
    ax.set_xlabel("errors this week", fontsize=9, color="#666666")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#e6e6e6")
    ax.tick_params(axis="x", colors="#666666", labelsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, p["errors"].max() * 1.45)
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def summary_md(df: pd.DataFrame, p: pd.DataFrame) -> str:
    total = len(df)
    open_ = df["resolved_at"].isna().sum()
    top = p.iloc[0]
    top3 = p.head(3)
    by_area = df.groupby("area").size().sort_values(ascending=False)
    hrs = df.groupby("category")["hours_open"].median().dropna().sort_values(ascending=False)
    lines = [
        "# Weekly ERP exception summary",
        "",
        f"* **{total} errors** logged; **{total - open_} resolved**, **{open_} still open**.",
        f"* Median time to resolve: **{df['hours_open'].median():.1f} hours**.",
        f"* Top root cause: **{top['category']}** ({top['errors']} errors, {top['share_pct']:.0f}% of volume).",
        f"* The top 3 causes make up **{top3['share_pct'].sum():.0f}%** of all errors: "
        + ", ".join(top3["category"]) + ".",
        f"* Unclassified errors needing a new rule: **{(df['rule_id'] == 'UNCLASSIFIED').sum()}**.",
        "",
        "## Errors by area",
        "",
        "| Area | Errors |",
        "|---|---:|",
        *[f"| {a} | {n} |" for a, n in by_area.items()],
        "",
        "## Slowest to resolve (median hours open)",
        "",
        "| Root cause | Median hours |",
        "|---|---:|",
        *[f"| {c} | {h:.1f} |" for c, h in hrs.head(5).items()],
        "",
        "## Open high-priority items",
        "",
        "| Created | Transaction | Item | Root cause | Standard fix |",
        "|---|---|---|---|---|",
    ]
    hi = df[(df["priority"] == "High") & df["resolved_at"].isna()]
    lines += [f"| {r.created_at:%a %H:%M} | {r.transaction_type} | {r.item_number} | {r.category} | {r.standard_fix} |"
              for r in hi.itertuples()] or ["| - | - | - | none | - |"]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "reports")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    df = triage(pd.read_csv(a.csv), load_rules())
    p = pareto(df)
    df.to_csv(a.out / "classified_errors.csv", index=False)
    pareto_chart(p, a.out / "pareto.png")
    (a.out / "weekly_summary.md").write_text(summary_md(df, p))
    print(p.to_string(index=False))
    print(f"\nWrote {a.out}/classified_errors.csv, pareto.png, weekly_summary.md")


if __name__ == "__main__":
    main()
