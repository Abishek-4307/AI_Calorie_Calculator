"""
Transfer Learning Training Script for Indian & International Food Classifier (MobileNetV2).
Run separately from FastAPI (locally on GPU or in Google Colab):
  python -m ai.training.train --dataset /path/to/dataset --epochs 10 --fine-tune-epochs 8
"""

import argparse
import json
from pathlib import Path

from ai.training.dataset_loader import load_datasets
from ai.training.evaluate import evaluate_model


def build_mobilenetv2_classifier(num_classes: int, input_shape: tuple[int, int, int] = (224, 224, 3)):
    import tensorflow as tf

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=input_shape,
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=input_shape)
    x = base_model(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.3)(x)
    x = tf.keras.layers.Dense(256, activation="relu")(x)
    x = tf.keras.layers.Dropout(0.2)(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs, name="NutriPulse_MobileNetV2")
    return model, base_model


def train_model(
    dataset_dir: Path,
    output_models_dir: Path,
    epochs: int = 10,
    fine_tune_epochs: int = 8,
    batch_size: int = 32,
):
    import tensorflow as tf

    output_models_dir.mkdir(parents=True, exist_ok=True)
    train_ds, val_ds, _test_ds, class_names, split_counts = load_datasets(
        dataset_dir=dataset_dir,
        image_size=(224, 224),
        batch_size=batch_size,
    )

    model, base_model = build_mobilenetv2_classifier(num_classes=len(class_names))
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True,
        )
    ]

    print(f"Stage 1: Training classification head on {split_counts['train']} images...")
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        callbacks=callbacks,
    )

    if fine_tune_epochs > 0:
        print("Stage 2: Fine-tuning top MobileNetV2 layers...")
        base_model.trainable = True
        for layer in base_model.layers[:-30]:
            layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=fine_tune_epochs,
            callbacks=callbacks,
        )

    model_path = output_models_dir / "food_classifier.keras"
    class_names_path = output_models_dir / "class_names.json"
    config_path = output_models_dir / "model_config.json"

    model.save(model_path)
    class_names_path.write_text(json.dumps(class_names, indent=2), encoding="utf-8")

    config = {
        "model_name": "NutriPulse-MobileNetV2-FoodClassifier",
        "architecture": "MobileNetV2",
        "weights": "imagenet_transfer_learning",
        "input_width": 224,
        "input_height": 224,
        "channels": 3,
        "normalization": "mobilenet_v2",
        "confidence_threshold": 0.60,
        "top_k": 5,
        "num_classes": len(class_names),
        "model_filename": "food_classifier.keras",
        "dataset_split_counts": split_counts,
    }
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    print("Evaluating on independent test set...")
    eval_report = evaluate_model(
        model_path=model_path,
        test_dataset_dir=dataset_dir / "test",
        class_names_path=class_names_path,
        output_report_path=output_models_dir / "evaluation_report.json",
        batch_size=batch_size,
    )
    print(
        f"Test Accuracy: {eval_report['test_accuracy']} | "
        f"F1: {eval_report['weighted_f1_score']} | "
        f"Latency: {eval_report['avg_prediction_latency_ms']} ms/img"
    )


def main():
    parser = argparse.ArgumentParser(description="Train MobileNetV2 Food Classifier.")
    parser.add_argument("--dataset", type=Path, required=True, help="Dataset folder (train/validation/test)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "models",
    )
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--fine-tune-epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    train_model(
        dataset_dir=args.dataset,
        output_models_dir=args.output_dir,
        epochs=args.epochs,
        fine_tune_epochs=args.fine_tune_epochs,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
