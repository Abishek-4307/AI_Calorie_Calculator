# NutriPulse AI Model Storage, Integrity Verification & Recovery Guide

## 1. Model Storage Structure

Production ML artifacts and offline workflows are organized under `ml/`:

```text
ml/
├── models/                       # Active production artifacts (read-only sealed)
│   ├── food_classifier.keras     # 26,554,508 bytes — MobileNetV2 23-class classifier
│   ├── class_labels.json         # 272 bytes — canonical ordered 23 class names
│   ├── class_names.json          # 272 bytes — compatible label list for predictor
│   ├── model_metadata.json       # 5,498 bytes — Colab T4 training details & metrics
│   ├── model_config.json         # 437 bytes — inference input/threshold configuration
│   ├── training_history.json     # 2,150 bytes — Stage 1 & Stage 2 epoch metrics
│   ├── model_manifest.json       # Sealed manifest with sizes, metrics & SHA-256 hashes
│   ├── SHA256SUMS.txt            # Standard SHA-256 checksum list for all 6 files
│   └── _stage1_best.keras        # Temporary Stage 1 checkpoint (excluded from production)
├── backups/
│   └── v1.0.0/                   # Verified cold backup of the 6 production artifacts
├── evaluation/                   # Phase 4 held-out test metrics, CSV, PNG, summary
├── reports/                      # Phase 2 dataset statistics & provenance manifests
└── training/                     # Standalone dataset prep, training & verify scripts
```

## 2. Model Version Information

- **Model Name:** `NutriPulse-MobileNetV2-FoodClassifier`
- **Model Version:** `1.0.0`
- **Architecture:** MobileNetV2 (ImageNet base + GlobalAveragePooling2D + BatchNormalization + Dropout + Dense(256, relu) + Dropout + Dense(23, softmax))
- **Classes:** `23` (`Apple`, `Banana`, `Biryani`, `Burger`, `Chapati`, `Chicken`, `Curd Rice`, `Dosa`, `Egg`, `Fish`, `Fried Rice`, `Idli`, `Orange`, `Parotta`, `Pizza`, `Pongal`, `Poori`, `Rice`, `Salad`, `Sambar`, `Sandwich`, `Upma`, `Vada`)
- **Input / Output Shape:** `(224, 224, 3)` scaled to `[-1.0, 1.0]` → `(23,)` softmax probabilities
- **Training Framework & Hardware:** TensorFlow `2.21.0` on NVIDIA `Tesla T4` (`15` Stage 1 epochs + `10` Stage 2 epochs)
- **Measured Metrics:**
  - Validation Accuracy (`2,197` val images): `83.02%` (`val_loss = 0.5899`)
  - Independent Test Accuracy (`2,197` test images): **`81.43%`** Top-1 / **`98.09%`** Top-5
  - Macro Precision / Recall / F1: `71.97%` / `78.41%` / `74.04%`
  - Weighted Precision / Recall / F1: `84.01%` / `81.43%` / `81.79%`

## 3. Purpose of All Six Production Artifacts

| File | Purpose |
|---|---|
| `food_classifier.keras` | Serialized Keras MobileNetV2 model weights and graph for inference. |
| `class_labels.json` | Canonical ordered list mapping output index `0..22` to food class names. |
| `class_names.json` | Compatible label list loaded by `backend/ai/prediction.py` (`FoodModelPredictor`). |
| `model_metadata.json` | Audit record of Colab T4 hardware, dataset split counts, weights, and metrics. |
| `model_config.json` | Runtime inference settings (`224x224`, `mobilenet_v2` normalization, `top_k=5`, `confidence_threshold=0.60`). |
| `training_history.json` | Stage 1 & Stage 2 per-epoch accuracy, loss, and learning-rate history. |

## 4. SHA-256 Integrity Verification

Run the standalone verification script (loads no training datasets, touches no database):

```powershell
backend\.venv\Scripts\python.exe ml\training\verify_artifacts.py
```

Or compute SHA-256 checksums directly in PowerShell and compare against `ml\models\SHA256SUMS.txt`:

```powershell
Get-Content ml\models\SHA256SUMS.txt
Get-ChildItem ml\models\food_classifier.keras, ml\models\*.json -Exclude model_manifest.json |
  ForEach-Object {
    $h = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
    [PSCustomObject]@{ File = $_.Name; Bytes = $_.Length; SHA256 = $h }
  } | Format-Table -AutoSize
```

## 5. Backup Location

All six production artifacts are backed up cleanly (excluding `_stage1_best.keras`) at:

`ml/backups/v1.0.0/` *(gitignored via `.gitignore` so binaries are never committed to GitHub).*

## 6. Backup Verification Procedure

Verify every backup file matches the production files byte-for-byte:

```powershell
$files = @('food_classifier.keras','class_labels.json','class_names.json','model_metadata.json','model_config.json','training_history.json')
$files | ForEach-Object {
  $orig = (Get-FileHash (Join-Path 'ml\models' $_) -Algorithm SHA256).Hash
  $bak  = (Get-FileHash (Join-Path 'ml\backups\v1.0.0' $_) -Algorithm SHA256).Hash
  [PSCustomObject]@{ File = $_; Original = $orig; Backup = $bak; Match = ($orig -eq $bak) }
} | Format-Table -AutoSize
```

## 7. Read-Only Protection

All six production files in `ml/models/` carry Windows read-only attributes (`IsReadOnly = True`) and are sealed by `ml/models/model_manifest.json` (`"sealed": true`):

- `ml/training/train.py` refuses to start if `food_classifier.keras` exists without `--force`.
- When `model_manifest.json` has `"sealed": true`, `train.py` additionally refuses unless `--authorize-overwrite` is passed **and** the files have been explicitly unlocked on disk.

Verify lock status in PowerShell:

```powershell
Get-ChildItem ml\models | Select-Object Name, IsReadOnly, Length
```

## 8. Authorized Unlock and Replacement Procedure

Only perform these steps when intentionally deploying a newly trained model version:

```powershell
# 1. Unlock the six sealed artifacts in ml/models/
$files = @('food_classifier.keras','class_labels.json','class_names.json','model_metadata.json','model_config.json','training_history.json')
foreach ($f in $files) {
  Set-ItemProperty -Path (Join-Path 'ml\models' $f) -Name IsReadOnly -Value $false
}

# 2. Run authorized replacement training (or copy verified Colab outputs)
backend\.venv\Scripts\python.exe ml\training\train.py --force --authorize-overwrite

# 3. Refresh manifest checksums, create new versioned backup, and re-lock IsReadOnly=$true
```

## 9. Model Restoration Procedure

If any file in `ml/models/` is missing, corrupted, or fails `verify_artifacts.py`:

```powershell
$files = @('food_classifier.keras','class_labels.json','class_names.json','model_metadata.json','model_config.json','training_history.json')

# 1. Temporarily clear read-only attribute on destination files (if present)
foreach ($f in $files) {
  $dst = Join-Path 'ml\models' $f
  if (Test-Path $dst) { Set-ItemProperty -Path $dst -Name IsReadOnly -Value $false }
  Copy-Item -Path (Join-Path 'ml\backups\v1.0.0' $f) -Destination $dst -Force
  Set-ItemProperty -Path $dst -Name IsReadOnly -Value $true
}

# 2. Re-run integrity verification & standalone load test
backend\.venv\Scripts\python.exe ml\training\verify_artifacts.py
```

## 10. Why the Model Is Stored as a File Rather Than in Supabase PostgreSQL

- **Size & Serialization:** `food_classifier.keras` is a `25.32 MB` (`26,554,508` bytes) binary Keras archive containing weights and architecture graphs; relational databases like PostgreSQL are optimized for structured rows (nutrition, users, food diaries), not binary ML model weights.
- **Inference Performance & Cost:** Loading a local `.keras` file once at process startup into RAM takes `~0.77 s` and avoids saturating Supabase Session Pooler connections, egress quotas, and disk BLOB I/O.
- **Separation of Concerns:** PostgreSQL stores domain records while versioned artifact storage (`ml/models/` + verified backups) manages ML binaries cleanly.

## 11. Why Production Backend Startup Must Only Load and Never Train

- **Zero Startup Latency / Crash Risk:** Training requires GPU acceleration, `10,250+` images (`~592 MB`), and took `~64.6 minutes` on a Tesla T4—running training on FastAPI startup, login, page refresh, or upload would time out Render web services and OOM production workers.
- **Predictability & Auditability:** Production inference must run strictly against an independently evaluated, SHA-256-verified artifact (`food_classifier.keras`), never mutating weights dynamically per request.
- Verified by `verify_artifacts.py`: `backend/app/` and `src/` contain zero calls to `train_model`, `run_training`, or `.fit()`.
