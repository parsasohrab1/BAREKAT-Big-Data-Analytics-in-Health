"""Generate manuscript figures from results.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_figures(results_path: Path, out_dir: Path) -> list[Path]:
    data = json.loads(results_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    pm = data["primary_metrics"]
    labels = ["CSV-only ETL", "Integrated platform"]
    link_rates = [
        pm["cross_modal_link_rate_csv_only"],
        pm["cross_modal_link_rate_integrated"],
    ]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.bar(labels, link_rates, color=["#94a3b8", "#0f766e"])
    ax.set_ylabel("Cross-modal patient link rate")
    ax.set_ylim(0, 1.05)
    for i, v in enumerate(link_rates):
        ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontsize=10)
    ax.set_title("MIMIC-III Demo: warehouse linkage (CSV + DICOM)")
    fig.tight_layout()
    p1 = out_dir / "fig1_cross_modal_link_rate.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    paths.append(p1)

    wh = data["integrated"]["warehouse_rows"]
    cats = ["patients", "admissions", "diagnoses", "lab_results", "dicom_studies"]
    vals = [wh.get(c, 0) for c in cats]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.barh(cats, vals, color="#2563eb")
    ax.set_xlabel("Row count in PostgreSQL raw schema")
    ax.set_title("Integrated run warehouse coverage")
    fig.tight_layout()
    p2 = out_dir / "fig2_warehouse_rows.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    paths.append(p2)

    wh = data["integrated"].get("warehouse_query_latency") or data["integrated"].get("api", {})
    p50 = wh.get("warehouse_join_p50_ms") or wh.get("api_patients_p50_ms", 0)
    p95 = wh.get("warehouse_join_p95_ms") or wh.get("api_patients_p95_ms", 0)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.bar(["p50", "p95"], [max(p50, 0), max(p95, 0)], color="#7c3aed")
    ax.set_ylabel("ms")
    ax.set_title("Integrated warehouse join query latency")
    fig.tight_layout()
    p3 = out_dir / "fig3_api_latency.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    paths.append(p3)

    return paths