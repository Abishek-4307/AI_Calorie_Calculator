# NutriPulse Phase 8.2 — Experimental TFLite Optimization (`v1.0.0`)

Experimental memory and latency optimization artifacts derived read-only from the sealed Keras model
`ml/models/food_classifier.keras` (`v1.0.0`, 23 classes). All original sealed files under `ml/models/`,
datasets under `ml/datasets/`, baseline evaluation reports under `ml/evaluation/`, and production backend
files remain completely untouched.

## Directory Contents

- `convert_tflite.py` — Verifies sealed SHA-256 checksums and exports `float32`, `float16`, and `dynamic_range` `.tflite` candidates.
- `evaluate_tflite.py` — Evaluates all three candidates against the untouched `ml/datasets/test/` split (`2,197` images, `224x224`, `[-1, 1]`).
- `benchmark_memory.py` — Benchmarks each model in fresh isolated OS processes across TensorFlow (`keras` / `tf.lite`) and standalone `ai-edge-litert` (with FastAPI, Uvicorn, SQLAlchemy, Pydantic, NumPy, OpenCV, Pillow imported).
- `generate_optimization_report.py` — Produces `reports/optimization_report.json` and re-verifies sealed checksums.
- `models/` — Experimental `.tflite` candidate binaries (`float32`, `float16`, `dynamic_range`).
- `reports/` — Accuracy, per-class CSV/JSON, memory RSS JSON, inference latency JSON, confusion matrices, and consolidated `optimization_report.json`.

## Reproducing the Benchmarks

From `D:\AI_Calorie_calculator`:

```powershell
# 1. Convert read-only sealed Keras model to experimental TFLite candidates
backend\.venv\Scripts\python.exe ml\optimization\v1.0.0\convert_tflite.py

# 2. Evaluate all 3 candidates on the 2,197-image held-out test set
backend\.venv\Scripts\python.exe ml\optimization\v1.0.0\evaluate_tflite.py

# 3. Benchmark isolated-process RSS and single-image latency
# Optional: pass a TensorFlow-free LiteRT Python venv via --litert-python
backend\.venv\Scripts\python.exe ml\optimization\v1.0.0\benchmark_memory.py `
  --tf-python backend\.venv\Scripts\python.exe `
  --litert-python <PATH_TO_LITERT_ONLY_VENV>\Scripts\python.exe `
  --runs 20

# 4. Generate consolidated optimization_report.json
backend\.venv\Scripts\python.exe ml\optimization\v1.0.0\generate_optimization_report.py
```
