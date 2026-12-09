"""
Independent Test-Set Evaluation Script for MobileNetV2 Food Classifier.
Computes Test Accuracy, Precision, Recall, F1-score, Confusion Matrix,
and average prediction latency on the held-out test split.
"""

import argparse
import json
from pathlib import Path
import time
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)


def evaluate_model(
    model_path: Path,
    test_dataset_dir: Path,
    class_names_path: Path,
    output_report_path: Path,
    image_size: tuple[int, int] = (224, 224),
    batch_size: int = 32,
) -> dict:
    import tensorflow as tf

    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at {model_path}")

    class_names = json.loads(class_names_path.read_text(encoding="utf-8"))
    model = tf.keras.models.load_model(model_path)

    test_ds = tf.keras.utils.image_dataset_from_directory(
        test_dataset_dir,
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=False,
    )

    y_true: list[int] = []
    y_pred: list[int] = []
    latencies_ms: list[float] = []

    for batch_images, batch_labels in test_ds:
        normalized_images = tf.keras.applications.mobilenet_v2.preprocess_input(
            tf.cast(batch_images, tf.float32)
        )
        start = time.perf_counter()
        probs = model.predict(normalized_images, verbose=0)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        per_image_ms = elapsed_ms / max(1, len(batch_labels))
        latencies_ms.append(per_image_ms)

        y_true.extend(batch_labels.numpy().tolist())
        y_pred.extend(np.argmax(probs, axis=1).tolist())

    accuracy = float(accuracy_score(y_true, y_pred))
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred).tolist()
    per_class = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )

    report = {
        "test_samples": len(y_true),
        "test_accuracy": round(accuracy, 4),
        "weighted_precision": round(float(precision), 4),
        "weighted_recall": round(float(recall), 4),
        "weighted_f1_score": round(float(f1), 4),
        "avg_prediction_latency_ms": round(float(np.mean(latencies_ms)) if latencies_ms else 0.0, 2),
        "class_names": class_names,
        "confusion_matrix": cm,
        "per_class_metrics": per_class,
    }

    output_report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description="Evaluate MobileNetV2 food classifier on test set.")
    parser.add_argument("--dataset", type=Path, required=True, help="Root dataset folder containing test/")
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "models",
        help="Directory containing food_classifier.keras and class_names.json",
    )
    args = parser.parse_args()

    report = evaluate_model(
        model_path=args.models_dir / "food_classifier.keras",
        test_dataset_dir=args.dataset / "test",
        class_names_path=args.models_dir / "class_names.json",
        output_report_path=args.models_dir / "evaluation_report.json",
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
