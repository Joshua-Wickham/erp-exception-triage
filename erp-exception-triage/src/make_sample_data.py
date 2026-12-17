"""Create a synthetic week of ERP transaction errors (~100, a realistic weekly load).

The messages are written to look like typical ERP inventory and shipping
errors. No real company data is used.

Usage:
    python src/make_sample_data.py --out data/sample_errors.csv
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TEMPLATES = [
    (22, "PO Receipt", "Lot number {lot} not found for item {item}"),
    (18, "Sales Order Pick", "Insufficient on-hand quantity for item {item} in subinventory STORES"),
    (12, "Ship Confirm", "Ship confirm failed: delivery {dlv} not staged for all lines"),
    (10, "Subinventory Transfer", "Locator {loc} is disabled for transactions"),
    (9, "PO Receipt", "Material status QC-HOLD does not allow this transaction for lot {lot}"),
    (8, "Miscellaneous Issue", "Pending transaction stuck in interface with error: invalid account"),
    (7, "PO Receipt", "Unit of measure conversion not defined between LB and KG for item {item}"),
    (5, "Cycle Count Adjustment", "Inventory period OCT-26 is closed"),
    (4, "PO Receipt", "Serial number SN{serial} already exists"),
    (3, "Label Print", "Barcode scan returned invalid format"),
    (2, "WIP Completion", "Completion quantity exceeds remaining job quantity"),
]


def make(path: Path, seed: int = 7) -> None:
    rng = random.Random(seed)
    start = datetime(2026, 12, 7, 6, 0)  # Monday 6am
    rows, n = [], 0
    weights = [t[0] for t in TEMPLATES]
    for _ in range(sum(weights)):
        n += 1
        _, ttype, msg = rng.choices(TEMPLATES, weights=weights)[0]
        created = start + timedelta(days=rng.randint(0, 4), hours=rng.randint(0, 11), minutes=rng.randint(0, 59))
        resolved = created + timedelta(hours=rng.choice([0.25, 0.5, 1, 1, 2, 3, 6, 20, 26]))
        if rng.random() < 0.08:
            resolved = None
        rows.append({
            "error_id": f"E{n:04d}",
            "created_at": created.isoformat(sep=" ", timespec="minutes"),
            "resolved_at": resolved.isoformat(sep=" ", timespec="minutes") if resolved else "",
            "transaction_type": ttype,
            "item_number": f"MAT-{rng.randint(10001, 10120)}",
            "error_message": msg.format(lot=f"L{rng.randint(240000, 249999)}", item=f"MAT-{rng.randint(10001, 10120)}",
                                        dlv=rng.randint(880000, 889999), loc=f"{rng.choice('ABCDEF')}-{rng.randint(1, 30):02d}-1",
                                        serial=rng.randint(100000, 999999)),
        })
    rows.sort(key=lambda r: r["created_at"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} errors to {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "sample_errors.csv")
    make(ap.parse_args().out)
