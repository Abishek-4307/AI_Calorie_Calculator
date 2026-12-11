"""Shared helpers for unit-based manual food quantities, conversions, and snapshots."""


def _fmt_qty(value: float) -> str:
    rounded = round(float(value), 2)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:g}"


def compute_grams_per_unit(
    default_serving_size: float | None,
    reference_quantity: float | None,
    unit_type: str | None = None,
) -> float:
    """Return grams represented by 1 unit of the food's serving_unit."""
    serving_g = float(default_serving_size) if default_serving_size and default_serving_size > 0 else 100.0
    ref_qty = float(reference_quantity) if reference_quantity and reference_quantity > 0 else 100.0
    if unit_type == "weight":
        return 1.0
    return round(serving_g / ref_qty, 4)


def infer_unit_defaults(
    serving_label: str | None,
    default_serving_size: float | None,
) -> tuple[str, str, float]:
    """Infer (serving_unit, unit_type, reference_quantity) for custom or legacy foods."""
    label = (serving_label or "").lower()
    serving_g = float(default_serving_size) if default_serving_size and default_serving_size > 0 else 100.0
    if "ml" in label:
        return ("ml", "volume", serving_g)
    if "slice" in label:
        return ("slices", "count", 1.0)
    if any(token in label for token in ("piece", "egg", "fillet", "scoop", "sandwich")):
        return ("pieces", "count", 1.0)
    return ("grams", "weight", serving_g)


def format_serving_snapshot(
    unit_quantity: float | None,
    unit_name: str | None,
    grams: float,
) -> str:
    """Format a concise human-readable serving string stored in food_diary."""
    unit = (unit_name or "grams").strip().lower()
    grams_text = _fmt_qty(grams)

    if unit in ("grams", "gram", "g"):
        return f"{grams_text} g"

    qty = float(unit_quantity) if unit_quantity is not None else float(grams)
    qty_text = _fmt_qty(qty)

    if unit == "ml":
        return f"{qty_text} ml"

    if unit == "pieces":
        word = "piece" if abs(qty - 1.0) < 1e-6 else "pieces"
        return f"{qty_text} {word} ({grams_text} g)"

    if unit == "slices":
        word = "slice" if abs(qty - 1.0) < 1e-6 else "slices"
        return f"{qty_text} {word} ({grams_text} g)"

    return f"{qty_text} {unit} ({grams_text} g)"
