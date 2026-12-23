"""Publication-grade Matplotlib figures for single and multi-specimen tensile tests."""
from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .core import TensileSpecimen, TensileMetrics


def plot_single_specimen(
    specimen: TensileSpecimen,
    metrics: TensileMetrics,
    aux: dict,
    out_path: Path | str,
    dpi: int = 180,
) -> Path:
    """Save an annotated engineering stress-strain plot with modulus, 0.2% offset yield, and UTS."""
    eps_pct = specimen.strain * 100.0
    sig = specimen.stress_mpa

    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=dpi)
    fig.patch.set_facecolor("#ffffff")

    # Shaded toughness area
    ax.fill_between(eps_pct, 0, np.maximum(sig, 0), color="#0ea5e9", alpha=0.10, label=f"Toughness = {metrics.toughness_mj_m3:.2f} MJ/m³")
    ax.plot(eps_pct, sig, color="#0072B2", lw=2.0, label="Engineering Stress–Strain")

    # 0.2% offset yield line + intersection marker
    slope_mpa = aux["slope_mpa"]
    intercept_mpa = aux["intercept_mpa"]
    offset = aux["yield_offset"]
    if metrics.yield_strength_02_mpa is not None and metrics.yield_strain_02_pct is not None:
        max_line_eps = min(float(specimen.strain[-1]), offset + (metrics.uts_mpa * 1.05 - intercept_mpa) / max(slope_mpa, 1.0))
        line_eps = np.linspace(offset, max(offset + 0.0005, max_line_eps), 40)
        line_sig = slope_mpa * (line_eps - offset) + intercept_mpa
        ax.plot(
            line_eps * 100.0,
            line_sig,
            color="#D55E00",
            ls="--",
            lw=1.35,
            label=f"0.2% Offset (E = {metrics.youngs_modulus_gpa:.2f} GPa)",
        )
        ax.scatter(
            [metrics.yield_strain_02_pct],
            [metrics.yield_strength_02_mpa],
            color="#D55E00",
            s=52,
            zorder=5,
            label=f"Yield σ₀.₂ = {metrics.yield_strength_02_mpa:.1f} MPa",
        )

    # UTS marker
    ax.scatter(
        [metrics.strain_at_uts_pct],
        [metrics.uts_mpa],
        color="#009E73",
        s=58,
        marker="^",
        zorder=5,
        label=f"UTS = {metrics.uts_mpa:.1f} MPa",
    )

    ax.set_title(f"Tensile Stress–Strain Analysis — {specimen.name}", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Engineering Strain (%)")
    ax.set_ylabel("Engineering Stress (MPa)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0, top=metrics.uts_mpa * 1.15)
    ax.grid(True, alpha=0.28)
    ax.legend(frameon=True, fontsize=8.5, loc="lower right")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=dpi)
    plt.close(fig)
    return out


def plot_batch_envelope(
    specimens: list[TensileSpecimen],
    out_path: Path | str,
    dpi: int = 180,
) -> Path:
    """Plot replicate tensile curves with a Mean ± 1 SD shaded confidence envelope."""
    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=dpi)
    fig.patch.set_facecolor("#ffffff")

    for sp in specimens:
        ax.plot(sp.strain * 100.0, sp.stress_mpa, lw=1.0, alpha=0.55, label=sp.name)

    # Compute common strain grid up to minimum break strain across replicates
    min_end = min(float(sp.strain[-1]) for sp in specimens)
    grid = np.linspace(0.0, min_end, 300)
    interp_curves = np.vstack([np.interp(grid, sp.strain, sp.stress_mpa) for sp in specimens])
    mean_sig = np.mean(interp_curves, axis=0)
    sd_sig = np.std(interp_curves, axis=0, ddof=1 if len(specimens) > 1 else 0)

    ax.fill_between(grid * 100.0, mean_sig - sd_sig, mean_sig + sd_sig, color="#0072B2", alpha=0.22, label="Mean ± 1 SD")
    ax.plot(grid * 100.0, mean_sig, color="#003f6b", lw=2.2, label="Batch Mean")

    ax.set_title(f"Replicate Tensile Curves & Mean ± 1 SD Band (n = {len(specimens)})", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Engineering Strain (%)")
    ax.set_ylabel("Engineering Stress (MPa)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.28)
    ax.legend(frameon=True, fontsize=8.5, loc="lower right")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=dpi)
    plt.close(fig)
    return out
