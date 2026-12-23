"""Core mechanical property extraction for uniaxial tensile stress-strain curves.

Supports ASTM D3039 (polymer matrix composites), ASTM E8 (metals), and ISO 527 (plastics).
Computes:
  - Young's Modulus (E, GPa) via automatic linear-elastic OLS regression (with R^2 check)
  - 0.2% Offset Yield Strength (sigma_0.2, MPa) via exact line-curve intersection
  - Ultimate Tensile Strength (UTS, MPa) and Strain at UTS (%)
  - Strain at Break (%)
  - Modulus of Resilience (MJ/m^3) and Modulus of Toughness (MJ/m^3)
  - True Stress and True Strain up to UTS (before necking)
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import re
import numpy as np


@dataclass
class TensileSpecimen:
    name: str
    strain: np.ndarray       # dimensionless (mm/mm), e.g., 0.01 = 1%
    stress_mpa: np.ndarray   # MPa (N/mm^2)
    source: str = ""


@dataclass
class TensileMetrics:
    specimen: str
    youngs_modulus_gpa: float
    linear_r2: float
    linear_strain_start_pct: float
    linear_strain_end_pct: float
    yield_strength_02_mpa: float | None
    yield_strain_02_pct: float | None
    uts_mpa: float
    strain_at_uts_pct: float
    strain_at_break_pct: float
    resilience_mj_m3: float | None
    toughness_mj_m3: float
    true_uts_mpa: float

    def to_dict(self) -> dict:
        return asdict(self)


def _parse_float(token: str) -> float:
    return float(token.strip().replace(",", "."))


def load_stress_strain_csv(
    path: Path | str,
    area_mm2: float | None = None,
    gauge_length_mm: float | None = None,
    strain_in_percent: bool = False,
) -> TensileSpecimen:
    """Load a two-column CSV/TXT file.

    By default, expects column 1 = Engineering Strain (mm/mm, or % if ``strain_in_percent=True``)
    and column 2 = Engineering Stress (MPa).
    If ``area_mm2`` and ``gauge_length_mm`` are provided, treats column 1 as Extension (mm)
    and column 2 as Force (N) and converts them automatically to strain and MPa.
    """
    p = Path(path)
    pairs: list[tuple[float, float]] = []
    with open(p, "r", encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = re.split(r"[\t;]+", s)
            if len(parts) < 2:
                parts = s.split(",")
            if len(parts) < 2:
                parts = s.split()
            if len(parts) < 2:
                continue
            try:
                x = _parse_float(parts[0])
                y = _parse_float(parts[1])
                if np.isfinite(x) and np.isfinite(y):
                    pairs.append((x, y))
            except ValueError:
                continue

    if len(pairs) < 10:
        raise ValueError(f"{p.name}: expected at least 10 numeric data rows, got {len(pairs)}.")

    arr = np.asarray(pairs, dtype=float)
    x_raw, y_raw = arr[:, 0], arr[:, 1]

    if area_mm2 is not None and gauge_length_mm is not None:
        if area_mm2 <= 0 or gauge_length_mm <= 0:
            raise ValueError("area_mm2 and gauge_length_mm must be positive.")
        strain = x_raw / float(gauge_length_mm)
        stress_mpa = y_raw / float(area_mm2)
    else:
        strain = x_raw / 100.0 if strain_in_percent else x_raw
        stress_mpa = y_raw

    # Shift small initial toe/zero offset if strain starts slightly negative
    if strain[0] < 0:
        strain = strain - strain[0]

    return TensileSpecimen(name=p.stem, strain=strain, stress_mpa=stress_mpa, source=str(p))


def _fit_elastic_modulus(
    strain: np.ndarray,
    stress_mpa: np.ndarray,
    min_strain: float = 0.0005,
    max_strain: float = 0.0025,
) -> tuple[float, float, float, float, float]:
    """Fit Young's modulus (MPa) via OLS in the elastic linear window.

    Returns (slope_mpa, intercept_mpa, r2, eps_start, eps_end).
    """
    mask = (strain >= min_strain) & (strain <= max_strain)
    if int(np.sum(mask)) < 5:
        # Fallback: first 15% of curve up to UTS
        uts_idx = int(np.argmax(stress_mpa))
        end_i = max(6, int(uts_idx * 0.25))
        x = strain[:end_i]
        y = stress_mpa[:end_i]
    else:
        x = strain[mask]
        y = stress_mpa[mask]

    slope, intercept = np.polyfit(x, y, 1)
    y_pred = slope * x + intercept
    ss_res = float(np.sum((y - y_pred) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2)) + 1e-18
    r2 = max(0.0, 1.0 - ss_res / ss_tot)
    return float(slope), float(intercept), r2, float(x[0]), float(x[-1])


def _find_offset_yield(
    strain: np.ndarray,
    stress_mpa: np.ndarray,
    modulus_mpa: float,
    intercept_mpa: float,
    offset: float = 0.002,
) -> tuple[float | None, float | None]:
    """Find intersection between stress-strain curve and the 0.2% offset elastic line."""
    # Offset line: sigma_line(eps) = modulus_mpa * (eps - offset) + intercept_mpa
    offset_line = modulus_mpa * (strain - offset) + intercept_mpa
    diff = stress_mpa - offset_line

    # Look for crossing after strain > offset where curve drops below offset line
    start_idx = int(np.searchsorted(strain, offset))
    for i in range(max(1, start_idx), len(strain)):
        if diff[i - 1] >= 0 and diff[i] < 0:
            denom = diff[i - 1] - diff[i]
            t = diff[i - 1] / denom if denom != 0 else 0.0
            y_strain = float(strain[i - 1] + t * (strain[i] - strain[i - 1]))
            y_stress = float(stress_mpa[i - 1] + t * (stress_mpa[i] - stress_mpa[i - 1]))
            return y_stress, y_strain
    return None, None


def analyze_specimen(
    specimen: TensileSpecimen,
    elastic_min_strain: float = 0.0005,
    elastic_max_strain: float = 0.0025,
    yield_offset: float = 0.002,
) -> tuple[TensileMetrics, dict]:
    """Compute ASTM/ISO tensile metrics and auxiliary plot curves for one specimen."""
    eps = specimen.strain
    sig = specimen.stress_mpa

    slope_mpa, intercept_mpa, r2, e_start, e_end = _fit_elastic_modulus(
        eps, sig, min_strain=elastic_min_strain, max_strain=elastic_max_strain
    )
    e_gpa = slope_mpa / 1000.0

    y_stress, y_strain = _find_offset_yield(eps, sig, slope_mpa, intercept_mpa, offset=yield_offset)

    uts_idx = int(np.argmax(sig))
    uts_mpa = float(sig[uts_idx])
    eps_uts = float(eps[uts_idx])
    eps_break = float(eps[-1])

    # True stress at UTS: sigma_true = sigma * (1 + eps)
    true_uts_mpa = uts_mpa * (1.0 + eps_uts)

    # Modulus of Toughness = integral(sigma d_eps) in MPa (= MJ/m^3)
    toughness = float(np.trapezoid(np.maximum(sig, 0.0), eps))

    # Modulus of Resilience = elastic energy up to yield point (MJ/m^3)
    resilience = None
    if y_stress is not None and y_strain is not None:
        ymask = eps <= y_strain
        if int(np.sum(ymask)) >= 2:
            resilience = float(np.trapezoid(np.maximum(sig[ymask], 0.0), eps[ymask]))

    metrics = TensileMetrics(
        specimen=specimen.name,
        youngs_modulus_gpa=round(e_gpa, 3),
        linear_r2=round(r2, 5),
        linear_strain_start_pct=round(e_start * 100.0, 4),
        linear_strain_end_pct=round(e_end * 100.0, 4),
        yield_strength_02_mpa=round(y_stress, 2) if y_stress is not None else None,
        yield_strain_02_pct=round(y_strain * 100.0, 4) if y_strain is not None else None,
        uts_mpa=round(uts_mpa, 2),
        strain_at_uts_pct=round(eps_uts * 100.0, 3),
        strain_at_break_pct=round(eps_break * 100.0, 3),
        resilience_mj_m3=round(resilience, 4) if resilience is not None else None,
        toughness_mj_m3=round(toughness, 3),
        true_uts_mpa=round(true_uts_mpa, 2),
    )

    aux = {
        "slope_mpa": slope_mpa,
        "intercept_mpa": intercept_mpa,
        "yield_offset": yield_offset,
        "uts_idx": uts_idx,
    }
    return metrics, aux


def compute_batch_statistics(metrics_list: list[TensileMetrics]) -> dict[str, dict[str, float]]:
    """Compute Mean, SD, Min, and Max across a batch of replicate specimens."""
    fields = [
        "youngs_modulus_gpa",
        "yield_strength_02_mpa",
        "uts_mpa",
        "strain_at_break_pct",
        "toughness_mj_m3",
    ]
    stats: dict[str, dict[str, float]] = {}
    for f in fields:
        vals = [getattr(m, f) for m in metrics_list if getattr(m, f) is not None]
        if not vals:
            continue
        arr = np.asarray(vals, dtype=float)
        ddof = 1 if len(arr) > 1 else 0
        stats[f] = {
            "mean": round(float(np.mean(arr)), 3),
            "sd": round(float(np.std(arr, ddof=ddof)), 3),
            "min": round(float(np.min(arr)), 3),
            "max": round(float(np.max(arr)), 3),
            "n": int(len(arr)),
        }
    return stats
