"""CLI: python -m barekat.evaluate_public [--work-dir DIR] [--figures]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from barekat.evaluate_public.figures import generate_figures
from barekat.evaluate_public.runner import run_public_evaluation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BAREKAT public integration evaluation (MIMIC-III Demo)")
    parser.add_argument("--work-dir", type=Path, default=Path("evaluation/public_run"))
    parser.add_argument("--output", type=Path, default=None, help="results.json path (default: work-dir/results.json)")
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--figures", action="store_true", help="Write PNG figures next to results.json")
    args = parser.parse_args(argv)

    results = run_public_evaluation(
        args.work_dir,
        output_json=args.output,
        skip_download=args.skip_download,
    )
    print(f"Wrote {results.get('results_path', args.work_dir / 'results.json')}")
    print(
        "cross_modal_link_rate integrated:",
        results["primary_metrics"]["cross_modal_link_rate_integrated"],
    )

    out_json = Path(results["results_path"])
    if args.figures:
        fig_dir = out_json.parent / "figures"
        paths = generate_figures(out_json, fig_dir)
        for p in paths:
            print(f"Figure: {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())