"""Automated verification suite for tensilelab."""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tensilelab import load_stress_strain_csv, analyze_specimen, compute_batch_statistics
from tensilelab.cli import main as cli_main


def test_single_al6061_specimen():
    sp = load_stress_strain_csv(ROOT / "examples" / "al6061_t6_rep1.csv")
    metrics, aux = analyze_specimen(sp)
    # Aluminum 6061-T6 benchmark: E ~ 69 GPa, Yield ~ 275 MPa, UTS ~ 310 MPa
    assert 64.0 < metrics.youngs_modulus_gpa < 74.0
    assert metrics.linear_r2 > 0.99
    assert metrics.yield_strength_02_mpa is not None
    assert 255.0 < metrics.yield_strength_02_mpa < 295.0
    assert 295.0 < metrics.uts_mpa < 330.0
    assert metrics.toughness_mj_m3 > 10.0
    assert metrics.true_uts_mpa > metrics.uts_mpa


def test_cli_analyze_and_batch():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        assert cli_main(["analyze", str(ROOT / "examples" / "al6061_t6_rep1.csv"), "--out", str(out / "one")]) == 0
        assert (out / "one" / "al6061_t6_rep1_stress_strain.png").exists()
        assert (out / "one" / "al6061_t6_rep1_metrics.json").exists()

        assert cli_main(["batch", str(ROOT / "examples"), "--out", str(out / "batch")]) == 0
        assert (out / "batch" / "tensile_summary.csv").exists()
        assert (out / "batch" / "batch_statistics.json").exists()
        assert (out / "batch" / "batch_mean_sd_band.png").exists()


def test_batch_statistics():
    files = sorted((ROOT / "examples").glob("*.csv"))
    assert len(files) >= 3
    metrics_list = [analyze_specimen(load_stress_strain_csv(f))[0] for f in files]
    stats = compute_batch_statistics(metrics_list)
    assert stats["youngs_modulus_gpa"]["n"] == len(files)
    assert stats["uts_mpa"]["mean"] > 290.0
    assert stats["uts_mpa"]["sd"] >= 0.0


if __name__ == "__main__":
    test_single_al6061_specimen()
    test_cli_analyze_and_batch()
    test_batch_statistics()
    print("ALL TENSILELAB TESTS PASSED")
