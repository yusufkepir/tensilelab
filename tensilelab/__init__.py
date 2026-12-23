"""tensilelab — Reproducible ASTM D3039 / ASTM E8 / ISO 527 tensile analysis toolkit."""
from .core import (
    TensileSpecimen,
    TensileMetrics,
    load_stress_strain_csv,
    analyze_specimen,
    compute_batch_statistics,
)

__version__ = "0.1.0"
__all__ = [
    "TensileSpecimen",
    "TensileMetrics",
    "load_stress_strain_csv",
    "analyze_specimen",
    "compute_batch_statistics",
]
