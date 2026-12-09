"""
Dataset preparation, leakage verification, and TensorFlow data augmentation loader
for Phase 8 MobileNetV2 Food Classifier training.
Expected directory layout:
  dataset/
    train/<class_name>/*.jpg
    validation/<class_name>/*.jpg
    test/<class_name>/*.jpg
"""

import hashlib
from pathlib import Path


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_no_data_leakage(dataset_dir: Path) -> dict[str, int]:
    """Ensure zero duplicate image contents exist across train, validation, and test splits."""
    splits = ["train", "validation", "test"]
    split_hashes: dict[str, set[str]] = {}
    counts: dict[str, int] = {}

    for split in splits:
        split_path = dataset_dir / split
        if not split_path.exists():
            raise FileNotFoundError(f"Missing dataset split directory: {split_path}")
        hashes: set[str] = set()
        file_count = 0
        for img_path in split_path.rglob("*"):
            if img_path.is_file() and img_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                hashes.add(_hash_file(img_path))
                file_count += 1
        split_hashes[split] = hashes
        counts[split] = file_count

    for i, s1 in enumerate(splits):
        for s2 in splits[i + 1 :]:
            overlap = split_hashes[s1].intersection(split_hashes[s2])
            if overlap:
                raise ValueError(
                    f"Data leakage detected: {len(overlap)} duplicate images found between '{s1}' and '{s2}'."
                )

    return counts


def build_data_augmentation_layer():
    """Return Keras Sequential data augmentation layer for training."""
    import tensorflow as tf

    return tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.15),
            tf.keras.layers.RandomZoom(0.15),
            tf.keras.layers.RandomTranslation(0.1, 0.1),
            tf.keras.layers.RandomBrightness(0.15),
        ],
        name="food_data_augmentation",
    )


def load_datasets(
    dataset_dir: Path,
    image_size: tuple[int, int] = (224, 224),
    batch_size: int = 32,
):
    """Load train, validation, and independent test datasets without leakage."""
    import tensorflow as tf

    counts = verify_no_data_leakage(dataset_dir)

    train_ds = tf.keras.utils.image_dataset_from_directory(
        dataset_dir / "train",
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=True,
        seed=42,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        dataset_dir / "validation",
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=False,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        dataset_dir / "test",
        image_size=image_size,
        batch_size=batch_size,
        label_mode="int",
        shuffle=False,
    )

    class_names = list(train_ds.class_names)
    if list(val_ds.class_names) != class_names or list(test_ds.class_names) != class_names:
        raise ValueError("Class folders do not match across train, validation, and test splits.")

    autotune = tf.data.AUTOTUNE
    augmentation = build_data_augmentation_layer()
    rescale = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1.0)

    train_ds = (
        train_ds.map(
            lambda x, y: (rescale(augmentation(x, training=True)), y),
            num_parallel_calls=autotune,
        )
        .prefetch(buffer_size=autotune)
    )
    val_ds = (
        val_ds.map(lambda x, y: (rescale(x), y), num_parallel_calls=autotune)
        .prefetch(buffer_size=autotune)
    )
    test_ds = (
        test_ds.map(lambda x, y: (rescale(x), y), num_parallel_calls=autotune)
        .prefetch(buffer_size=autotune)
    )

    return train_ds, val_ds, test_ds, class_names, counts
