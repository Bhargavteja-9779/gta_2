# Code: shrinkage recalibration of transferred leaf spectra–trait models

This code reproduces every number, table and figure in the manuscript
(`../manuscript/Final_Manuscript.docx`). Nothing in the manuscript is typed in by hand: all values
come from `../results/statistics.json`, `../results/metrics.json` and `../tables/*.csv`, which
`run_all.py` writes.

## Quick start
```bash
pip install -r requirements.txt          # Python 3.13; CPU is enough. CUDA or Apple MPS is used for the CNN if present
bash scripts/download_data.sh            # ~300 MB of public raw data (GSTI database + 3 EcoSIS packages)
sha256sum -c data/raw_checksums.sha256   # optional: confirm the downloaded files match ours
python -m pytest tests -q                # 14 unit tests
python run_all.py --mode quick           # smoke test, ~3 min, writes to results/quick, tables/quick, figures/quick
python run_all.py --mode full            # full study; see results/experiment_logs/ for the measured run time
```
`--steps data,transfer,cnn,within,external,robustness,crosstrait,stats,figures` runs a subset of steps.
`--jobs N` sets the number of parallel worker processes.

## Layout
| Path | Content |
|---|---|
| `config/default.yaml` | every setting: seed, wavelength grid, eligibility rules, k grid, repeats, model grids |
| `src/data/` | loaders and harmonisation (10 nm grid, 400–2400 nm, unit conversion), leakage/duplicate audit |
| `src/preprocessing/` | SNV and Savitzky–Golay first derivative (robustness only) |
| `src/models/base.py` | PLSR (NIPALS, LOGO component selection), ridge, Nyström RBF kernel ridge |
| `src/models/cnn.py` | 1D-CNN with head-only fine-tuning |
| `src/models/recalibration.py` | REML variance components, EB offset, EB affine, mean-bias, slope–bias, expected-RMSE formula, sample-size rule, cross-trait EB |
| `src/evaluation/` | leave-one-dataset-out transfer and the few-shot protocol (label pool / held-out split, 30 repeats) |
| `src/statistics/analysis.py` | Wilcoxon signed-rank tests, Holm correction, bootstrap CIs, decomposition |
| `src/visualization/figures.py` | all figures (300 dpi PNG + TIFF) |
| `docs/preregistration.md` | the analysis plan written before the confirmatory run, with a deviation log |
| `tests/` | unit tests for the estimators, models and data rules |

## Reproducibility
- One global seed (`seed` in the config). Each (target, repeat) draw uses
  `numpy.random.default_rng([seed, crc32(target), repeat])`, so results do not depend on run order or on the number of workers.
- BLAS threads are pinned to 1 inside workers.
- The CNN is seeded (`torch.manual_seed`). Bit-for-bit equality across GPU and CPU is not guaranteed;
  the confirmatory analysis uses PLSR only.
- Each run writes a JSON log (configuration, step timings, package versions) to `../results/experiment_logs/`.

## Data and licences
The raw data are not redistributed. `scripts/download_data.sh` fetches them from their original sources:
the Global Spectra-Trait Initiative database (github.com/plantphys/gsti, pinned commit) and EcoSIS
(data.ecosis.org). Please cite the original data papers listed in the manuscript.
