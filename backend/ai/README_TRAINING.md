# Phase 8 AI Food Image Recognition — Training Guide (Local GPU / Google Colab)

## 1. Dataset Structure

Organize your food images into non-overlapping `train/`, `validation/`, and `test/` folders (e.g. from Food-101, UECFOOD-256, or an Indian food image dataset):

```text
dataset/
  train/
    Idli/
    Dosa/
    ...
  validation/
    Idli/
    Dosa/
    ...
  test/
    Idli/
    Dosa/
    ...
```

`dataset_loader.py` verifies SHA-256 hashes across splits to prevent data leakage.

## 2. Train in Google Colab (Recommended GPU)

1. Open Google Colab and enable **Runtime → Change runtime type → T4 GPU**.
2. Upload or mount your `dataset/` folder and clone/upload `backend/ai/`.
3. Install dependencies and run training:
   ```bash
   pip install tensorflow pillow numpy scikit-learn
   python -m ai.training.train --dataset /content/dataset --epochs 10 --fine-tune-epochs 8
   ```
4. Download the generated artifacts from `backend/ai/models/`:
   - `food_classifier.keras`
   - `class_names.json`
   - `model_config.json`
   - `evaluation_report.json`

## 3. Integrate Into FastAPI

Place the downloaded files into `d:/AI_Calorie_calculator/backend/ai/models/` and restart FastAPI. `GET /api/scanner/status` will automatically report `model_loaded: true`.

