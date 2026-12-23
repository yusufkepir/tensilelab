# tensilelab — Automated Tensile Stress–Strain Curve Analyzer

[![PyPI](https://img.shields.io/pypi/v/tensilelab.svg)](https://pypi.org/project/tensilelab/)
[![CI](https://github.com/yusufkepir/tensilelab/actions/workflows/ci.yml/badge.svg)](https://github.com/yusufkepir/tensilelab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

**tensilelab** is a free, open-source Python library and command-line tool for analyzing uniaxial tensile test data (**ASTM D3039**, **ASTM E8**, **ISO 527**) from universal testing machines (Instron, Zwick, Shimadzu, MTS, etc.).

### What does it do in plain English?
When you pull a metal, plastic, or composite bar in a lab machine until it breaks, the machine gives you a raw CSV table of numbers. Instead of spending hours in Excel drawing trendlines by hand, **tensilelab** automatically computes:
- **Young's Modulus ($E$, GPa)** with $R^2$ linearity verification
- **0.2% Offset Yield Strength ($\sigma_{0.2}$, MPa)** via exact line–curve intersection
- **Ultimate Tensile Strength (UTS, MPa)** and **True UTS**
- **Strain at Break (%)**, **Modulus of Resilience**, and **Modulus of Toughness ($\int \sigma\,d\varepsilon$)**
- **Batch Mean ± SD statistics** and **publication-ready PNG figures** (individual annotated curves + Mean ± 1 SD shaded envelope!)

![Single Specimen Stress-Strain Plot](docs/sample_stress_strain.png)
![Batch Mean ± SD Envelope Plot](docs/sample_batch_envelope.png)

---

## Easy Setup Guide (Step-by-Step)

### Option A: Traditional Setup (1 Command via PyPI, or Clone from GitHub)

**Fastest way (PyPI):**
```bash
pip install tensilelab
tensilelab analyze my_specimen.csv --out my_results
```

**Or clone with the 3 included Aluminum 6061-T6 test specimens (`examples/`):**

1. **Install Python 3.10+** from [python.org](https://www.python.org/downloads/) *(on Windows, check **"Add Python to PATH"**)*.
2. **Open your terminal** and run:
   ```bash
   git clone https://github.com/yusufkepir/tensilelab.git
   cd tensilelab
   pip install -r requirements.txt
   ```
3. **Run it right now** on the included 3 Aluminum 6061-T6 test specimens (`examples/`):
   - **Analyze 1 specimen:**
     ```bash
     python -m tensilelab analyze examples/al6061_t6_rep1.csv --out my_results
     ```
   - **Batch-analyze an entire folder (with Mean ± SD summary & envelope plot):**
     ```bash
     python -m tensilelab batch examples/ --out my_batch_results
     ```
   - **Using raw Force (N) & Extension (mm) files?** Pass your specimen's cross-sectional area and gauge length:
     ```bash
     python -m tensilelab analyze my_force_ext.csv --area 25.0 --gauge 50.0 --out my_results
     ```

---

### Option B: One-Sentence Setup with AI Coding Agents

If you use **Antigravity**, **OpenAI Codex**, or **Claude Code**, just copy and paste one sentence:

#### With Google Antigravity
> *"Clone https://github.com/yusufkepir/tensilelab, install requirements.txt, run `python tests/test_tensilelab.py`, and run `python -m tensilelab batch examples/ --out demo_results` so I can inspect the summary table and Mean ± SD plot."*

#### With OpenAI Codex (`codex`)
> *"Clone https://github.com/yusufkepir/tensilelab, install dependencies from requirements.txt, verify all tests pass, and analyze the `examples/` tensile CSVs with `python -m tensilelab batch examples/ --out demo_results`."*

#### With Claude Code (`claude`)
> *"Clone https://github.com/yusufkepir/tensilelab, install requirements.txt, run `python tests/test_tensilelab.py`, and run `python -m tensilelab batch examples/ --out results`."*

---

## Python Library Usage

```python
from tensilelab import load_stress_strain_csv, analyze_specimen

specimen = load_stress_strain_csv("examples/al6061_t6_rep1.csv")
metrics, _ = analyze_specimen(specimen)
print(f"Young's Modulus: {metrics.youngs_modulus_gpa:.2f} GPa (R² = {metrics.linear_r2:.4f})")
print(f"0.2% Yield:      {metrics.yield_strength_02_mpa:.1f} MPa")
print(f"UTS:             {metrics.uts_mpa:.1f} MPa")
print(f"Toughness:       {metrics.toughness_mj_m3:.2f} MJ/m³")
```

---

## Running Tests
```bash
python tests/test_tensilelab.py
```

---

## Citation & License
Released under the [MIT License](LICENSE). If you use **tensilelab** in academic work, please cite it using [`CITATION.cff`](CITATION.cff).
