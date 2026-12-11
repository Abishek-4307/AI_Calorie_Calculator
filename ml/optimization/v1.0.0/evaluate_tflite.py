"""
Phase 8.2 Step 4: Evaluate Experimental TFLite Candidates on the Untouched 2,197-Image Test Split.

Compares Float32, Float16, and Dynamic-Range TFLite models against the baseline metrics
in `ml/evaluation/evaluation_report.json` using identical 224x224 [-1, 1] preprocessing.
Saves:
  - reports/accuracy_comparison.csv
  - reports/per_class_evaluation.csv
  - reports/per_class_evaluation.json
  - reports/confusion_matrix_<key>.png
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
    top_k_accuracy_score,
)
import tensorflow as tf


OPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OPT_DIR.parents[2]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
DATASET_DIR = PROJECT_ROOT / "ml" / "datasets"
BASELINE_REPORT_PATH = PROJECT_ROOT / "ml" / "evaluation" / "evaluation_report.json"

OPT_MODELS_DIR = OPT_DIR / "models"
REPORTS_DIR = OPT_DIR / "reports"

WATCHED_WEAK_CLASSES = [
    "Curd Rice",
    "Fish",
    "Rice",
    "Upma",
    "Sambar",
    "Parotta",
    "Pongal",
]


def _plot_cm(cm: np.ndarray, labels: list[str], out_png: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(15, 12))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Greens",
        xticklabels=labels,
        yticklabels=labels,
        linewidths=0.4,
        linecolor="#e5e7eb",
        ax=ax,
    )
    ax.set_xlabel("Predicted Class", fontsize=11, fontweight="bold")
    ax.set_ylabel("True Class", fontsize=11, fontweight="bold")
    ax.set_title(title, fontsize=12, fontweight="bold", pad=12)
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    plt.savefig(out_png, dpi=160)
    plt.close(fig)


def evaluate_candidate(
    key: str,
    label: str,
    model_path: Path,
    class_labels: list[str],
    test_ds,
) -> dict:
    print(f"\n--- Evaluating {label} ({model_path.name}) ---")
    t_load0 = time.perf_counter()
    interpreter = tf.lite.Interpreter(model_path=str(model_path))
    interpreter.allocate_tensors()
    load_sec = round(time.perf_counter() - t_load0, 4)

    in_details = interpreter.get_input_details()[0]
    out_details = interpreter.get_output_details()[0]
    in_idx = in_details["index"]
    out_idx = out_details["index"]
    in_dtype = in_details["dtype"]

    y_true_all: list[int] = []
    y_prob_rows: list[np.ndarray] = []
    latencies_ms: list[float] = []

    for batch_x, batch_y in test_ds:
        x_np = batch_x.numpy().astype(in_dtype, copy=False)
        y_np = batch_y.numpy()
        for i in range(len(x_np)):
            sample = np.expand_dims(x_np[i], axis=0)
            t0 = time.perf_counter()
            interpreter.set_tensor(in_idx, sample)
            interpreter.invoke()
            out = interpreter.get_tensor(out_idx)[0]
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            y_prob_rows.append(np.asarray(out, dtype=np.float64))
            y_true_all.append(int(y_np[i]))

    y_true = np.asarray(y_true_all, dtype=np.int64)
    y_probs = np.vstack(y_prob_rows)
    y_pred = np.argmax(y_probs, axis=1)

    top1 = float(accuracy_score(y_true, y_pred))
    top5 = float(
        top_k_accuracy_score(
            y_true,
            y_probs,
            k=min(5, len(class_labels)),
            labels=list(range(len(class_labels))),
        )
    )
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    weighted_p, weighted_r, weighted_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )

    cls_dict = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_labels))),
        target_names=class_labels,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_labels))))
    cm_png = REPORTS_DIR / f"confusion_matrix_{key}.png"
    _plot_cm(
        cm,
        class_labels,
        cm_png,
        f"{label} Confusion Matrix (n={len(y_true)}, Top-1={top1*100:.2f}%)",
    )

    # Exclude first warmup sample from avg latency calculation
    warm_lats = latencies_ms[1:] if len(latencies_ms) > 1 else latencies_ms
    avg_lat_ms = round(float(np.mean(warm_lats)), 3)
    p95_lat_ms = round(float(np.percentile(warm_lats, 95)), 3)

    per_class = {
        cname: {
            "precision": round(float(cls_dict[cname]["precision"]), 4),
            "recall": round(float(cls_dict[cname]["recall"]), 4),
            "f1_score": round(float(cls_dict[cname]["f1-score"]), 4),
            "support": int(cls_dict[cname]["support"]),
        }
        for cname in class_labels
    }

    print(
        f"[{key}] Top-1={top1*100:.2f}% | Top-5={top5*100:.2f}% | "
        f"Macro F1={macro_f1:.4f} | Weighted F1={weighted_f1:.4f} | "
        f"Avg Latency={avg_lat_ms:.2f}ms"
    )

    return {
        "key": key,
        "label": label,
        "filename": model_path.name,
        "size_bytes": model_path.stat().st_size,
        "load_time_seconds": load_sec,
        "total_test_images": int(len(y_true)),
        "top_1_accuracy": round(top1, 4),
        "top_5_accuracy": round(top5, 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1_score": round(float(macro_f1), 4),
        "weighted_precision": round(float(weighted_p), 4),
        "weighted_recall": round(float(weighted_r), 4),
        "weighted_f1_score": round(float(weighted_f1), 4),
        "avg_single_image_latency_ms": avg_lat_ms,
        "p95_single_image_latency_ms": p95_lat_ms,
        "confusion_matrix_png": str(cm_png),
        "per_class_metrics": per_class,
        "confusion_matrix": cm.tolist(),
    }


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    baseline = json.loads(BASELINE_REPORT_PATH.read_text(encoding="utf-8"))
    class_labels = json.loads((MODELS_DIR / "class_labels.json").read_text(encoding="utf-8"))

    test_dir = DATASET_DIR / "test"
    test_dirs = sorted(d.name for d in test_dir.iterdir() if d.is_dir())
    if test_dirs != class_labels:
        raise ValueError("Test directories do not match canonical class_labels.json.")

    raw_ds = tf.keras.utils.image_dataset_from_directory(
        test_dir,
        class_names=class_labels,
        image_size=(224, 224),
        batch_size=32,
        label_mode="int",
        shuffle=False,
    )
    rescale = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1.0)
    test_ds = raw_ds.map(lambda x, y: (rescale(x), y), num_parallel_calls=tf.data.AUTOTUNE)

    candidates = [
        ("float32", "TFLite Float32", OPT_MODELS_DIR / "food_classifier_float32.tflite"),
        ("float16", "TFLite Float16 Quantization", OPT_MODELS_DIR / "food_classifier_float16.tflite"),
        (
            "dynamic_range",
            "TFLite Dynamic-Range Quantization",
            OPT_MODELS_DIR / "food_classifier_dynamic_range.tflite",
        ),
    ]

    evaluated = []
    for key, label, path in candidates:
        evaluated.append(evaluate_candidate(key, label, path, class_labels, test_ds))

    base_metrics = baseline["metrics"]
    base_per_class = baseline["per_class_metrics"]

    # 1. accuracy_comparison.csv
    acc_csv = REPORTS_DIR / "accuracy_comparison.csv"
    with acc_csv.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "model_variant",
            "size_bytes",
            "size_mb",
            "test_images",
            "top_1_accuracy",
            "top_1_delta_vs_keras",
            "top_5_accuracy",
            "top_5_delta_vs_keras",
            "macro_precision",
            "macro_recall",
            "macro_f1_score",
            "macro_f1_delta_vs_keras",
            "weighted_f1_score",
            "weighted_f1_delta_vs_keras",
            "avg_single_latency_ms",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(
            {
                "model_variant": "Keras Reference (food_classifier.keras)",
                "size_bytes": baseline["model_info"]["checkpoint_size_bytes"],
                "size_mb": baseline["model_info"]["checkpoint_size_mb"],
                "test_images": baseline["dataset_info"]["total_test_images"],
                "top_1_accuracy": base_metrics["top_1_accuracy"],
                "top_1_delta_vs_keras": 0.0,
                "top_5_accuracy": base_metrics["top_5_accuracy"],
                "top_5_delta_vs_keras": 0.0,
                "macro_precision": base_metrics["macro_precision"],
                "macro_recall": base_metrics["macro_recall"],
                "macro_f1_score": base_metrics["macro_f1_score"],
                "macro_f1_delta_vs_keras": 0.0,
                "weighted_f1_score": base_metrics["weighted_f1_score"],
                "weighted_f1_delta_vs_keras": 0.0,
                "avg_single_latency_ms": baseline["performance"]["avg_single_image_prediction_latency_ms"],
            }
        )
        for ev in evaluated:
            writer.writerow(
                {
                    "model_variant": ev["label"],
                    "size_bytes": ev["size_bytes"],
                    "size_mb": round(ev["size_bytes"] / (1024 ** 2), 2),
                    "test_images": ev["total_test_images"],
                    "top_1_accuracy": ev["top_1_accuracy"],
                    "top_1_delta_vs_keras": round(ev["top_1_accuracy"] - base_metrics["top_1_accuracy"], 4),
                    "top_5_accuracy": ev["top_5_accuracy"],
                    "top_5_delta_vs_keras": round(ev["top_5_accuracy"] - base_metrics["top_5_accuracy"], 4),
                    "macro_precision": ev["macro_precision"],
                    "macro_recall": ev["macro_recall"],
                    "macro_f1_score": ev["macro_f1_score"],
                    "macro_f1_delta_vs_keras": round(ev["macro_f1_score"] - base_metrics["macro_f1_score"], 4),
                    "weighted_f1_score": ev["weighted_f1_score"],
                    "weighted_f1_delta_vs_keras": round(ev["weighted_f1_score"] - base_metrics["weighted_f1_score"], 4),
                    "avg_single_latency_ms": ev["avg_single_image_latency_ms"],
                }
            )

    # 2. per_class_evaluation.csv & per_class_evaluation.json
    per_cls_csv = REPORTS_DIR / "per_class_evaluation.csv"
    per_class_summary = {}
    with per_cls_csv.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "class_name",
            "support",
            "weak_class_flag",
            "keras_precision",
            "keras_recall",
            "keras_f1",
            "float32_f1",
            "float32_f1_delta",
            "float16_f1",
            "float16_f1_delta",
            "dynamic_range_precision",
            "dynamic_range_recall",
            "dynamic_range_f1",
            "dynamic_range_f1_delta",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        by_key = {e["key"]: e for e in evaluated}
        for cname in class_labels:
            b = base_per_class[cname]
            f32 = by_key["float32"]["per_class_metrics"][cname]
            f16 = by_key["float16"]["per_class_metrics"][cname]
            dyn = by_key["dynamic_range"]["per_class_metrics"][cname]
            row = {
                "class_name": cname,
                "support": b["support"],
                "weak_class_flag": cname in WATCHED_WEAK_CLASSES,
                "keras_precision": b["precision"],
                "keras_recall": b["recall"],
                "keras_f1": b["f1_score"],
                "float32_f1": f32["f1_score"],
                "float32_f1_delta": round(f32["f1_score"] - b["f1_score"], 4),
                "float16_f1": f16["f1_score"],
                "float16_f1_delta": round(f16["f1_score"] - b["f1_score"], 4),
                "dynamic_range_precision": dyn["precision"],
                "dynamic_range_recall": dyn["recall"],
                "dynamic_range_f1": dyn["f1_score"],
                "dynamic_range_f1_delta": round(dyn["f1_score"] - b["f1_score"], 4),
            }
            writer.writerow(row)
            per_class_summary[cname] = {
                "support": b["support"],
                "watched_weak_class": cname in WATCHED_WEAK_CLASSES,
                "keras": b,
                "float32": {**f32, "f1_delta": row["float32_f1_delta"]},
                "float16": {**f16, "f1_delta": row["float16_f1_delta"]},
                "dynamic_range": {**dyn, "f1_delta": row["dynamic_range_f1_delta"]},
            }

    (REPORTS_DIR / "per_class_evaluation.json").write_text(
        json.dumps(
            {
                "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
                "watched_weak_classes": WATCHED_WEAK_CLASSES,
                "per_class": per_class_summary,
                "candidates": [
                    {k: v for k, v in ev.items() if k not in ("per_class_metrics", "confusion_matrix")}
                    for ev in evaluated
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print("\nSaved accuracy_comparison.csv, per_class_evaluation.csv, per_class_evaluation.json")


if __name__ == "__main__":
    main()
