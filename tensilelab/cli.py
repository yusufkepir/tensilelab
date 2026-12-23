"""Command-line interface for tensilelab (single specimen & batch folder analysis)."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

from .core import load_stress_strain_csv, analyze_specimen, compute_batch_statistics
from .plotting import plot_single_specimen, plot_batch_envelope


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tensilelab",
        description="tensilelab — Open-source ASTM D3039 / E8 / ISO 527 Stress–Strain Analyzer",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name, target_help in [
        ("analyze", "Path to a single .csv/.txt tensile data file"),
        ("batch", "Folder containing multiple .csv/.txt replicate files"),
    ]:
        p = sub.add_parser(cmd_name, help=target_help)
        p.add_argument("target", type=Path, help=target_help)
        p.add_argument("--out", type=Path, default=Path("tensilelab_output"), help="Output directory")
        p.add_argument("--area", type=float, default=None, help="Cross-sectional area in mm^2 (if input is Force/Extension)")
        p.add_argument("--gauge", type=float, default=None, help="Gauge length in mm (if input is Force/Extension)")
        p.add_argument("--strain-percent", action="store_true", help="Set if input strain column is in percent (%%) instead of mm/mm")
        p.add_argument("--no-plots", action="store_true", help="Skip PNG figure export")

    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    if args.command == "analyze":
        sp = load_stress_strain_csv(
            args.target,
            area_mm2=args.area,
            gauge_length_mm=args.gauge,
            strain_in_percent=args.strain_percent,
        )
        metrics, aux = analyze_specimen(sp)
        if not args.no_plots:
            plot_single_specimen(sp, metrics, aux, args.out / f"{sp.name}_stress_strain.png")
        (args.out / f"{sp.name}_metrics.json").write_text(json.dumps(metrics.to_dict(), indent=2), encoding="utf-8")
        print(json.dumps(metrics.to_dict(), indent=2))
        return 0

    files = sorted([f for f in args.target.iterdir() if f.is_file() and f.suffix.lower() in (".csv", ".txt")])
    if not files:
        raise FileNotFoundError(f"No .csv or .txt files found in {args.target}")

    specimens = []
    metrics_list = []
    for f in files:
        sp = load_stress_strain_csv(
            f,
            area_mm2=args.area,
            gauge_length_mm=args.gauge,
            strain_in_percent=args.strain_percent,
        )
        m, aux = analyze_specimen(sp)
        specimens.append(sp)
        metrics_list.append(m)
        if not args.no_plots:
            plot_single_specimen(sp, m, aux, args.out / f"{sp.name}_stress_strain.png")

    if not args.no_plots and len(specimens) >= 2:
        plot_batch_envelope(specimens, args.out / "batch_mean_sd_band.png")

    rows = [m.to_dict() for m in metrics_list]
    with open(args.out / "tensile_summary.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    stats = compute_batch_statistics(metrics_list)
    (args.out / "batch_statistics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"Analyzed {len(rows)} specimens. Summary saved to {args.out / 'tensile_summary.csv'}")
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
