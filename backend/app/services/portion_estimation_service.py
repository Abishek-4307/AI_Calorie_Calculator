"""
Phase 9 Modular Portion Size Estimation Service.

Combines:
1. OpenCV foreground contour/edge segmentation (`detect_food_region`, `estimate_food_area`)
2. Optional reference object scale calibration (plate, spoon, credit/ID reference card)
3. Optional depth input (`estimated_depth_cm`) for 3D volume calculation
4. Food-specific geometry and approximate density lookup (`estimate_food_volume`, `estimate_food_mass`)
5. Transparent uncertainty reporting (`calculate_portion_confidence`, `manual_confirmation_required`)

Important: Single-view 2D RGB photos do not directly measure mass or hidden thickness.
Outputs are explicitly marked as estimates with range bounds and never disguised as exact measurements.
"""

import base64
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Literal

import cv2
import numpy as np
from PIL import Image

from app.services.image_service import decode_and_validate_image


ReferenceObjectType = Literal["none", "standard_plate", "standard_spoon", "reference_card"]


@dataclass(frozen=True)
class FoodDensityProfile:
    canonical_group: str
    geometry_type: str
    density_g_per_cm3: float
    default_thickness_cm: float
    shape_fill_factor: float
    min_plausible_grams: float
    max_plausible_grams: float
    typical_unit_grams: float | None = None
    notes: str = ""


# Initial 14 supported food types specified for Phase 9 portion estimation.
SUPPORTED_FOOD_PROFILES: dict[str, FoodDensityProfile] = {
    "idli": FoodDensityProfile(
        canonical_group="Idli",
        geometry_type="discrete_unit",
        density_g_per_cm3=0.72,
        default_thickness_cm=2.4,
        shape_fill_factor=0.68,
        min_plausible_grams=35.0,
        max_plausible_grams=480.0,
        typical_unit_grams=60.0,
        notes="Steamed rice-lentil batter density varies with fermentation.",
    ),
    "dosa": FoodDensityProfile(
        canonical_group="Dosa",
        geometry_type="flat_crepe",
        density_g_per_cm3=0.68,
        default_thickness_cm=0.45,
        shape_fill_factor=0.75,
        min_plausible_grams=50.0,
        max_plausible_grams=360.0,
        typical_unit_grams=100.0,
        notes="Rolled/folded crepe thickness and potato masala filling alter mass significantly.",
    ),
    "rice": FoodDensityProfile(
        canonical_group="Rice",
        geometry_type="mound_grain",
        density_g_per_cm3=0.85,
        default_thickness_cm=2.2,
        shape_fill_factor=0.62,
        min_plausible_grams=60.0,
        max_plausible_grams=650.0,
        notes="Cooked rice mound height and grain compaction cannot be seen from top-down 2D alone.",
    ),
    "chapati": FoodDensityProfile(
        canonical_group="Chapati",
        geometry_type="flat_crepe",
        density_g_per_cm3=0.78,
        default_thickness_cm=0.32,
        shape_fill_factor=0.88,
        min_plausible_grams=25.0,
        max_plausible_grams=300.0,
        typical_unit_grams=40.0,
        notes="Stacked chapatis overlap in 2D views and require manual count confirmation.",
    ),
    "poori": FoodDensityProfile(
        canonical_group="Poori",
        geometry_type="discrete_unit",
        density_g_per_cm3=0.52,
        default_thickness_cm=1.4,
        shape_fill_factor=0.55,
        min_plausible_grams=25.0,
        max_plausible_grams=280.0,
        typical_unit_grams=35.0,
        notes="Puffed hollow air pocket makes volume-to-mass ratios highly variable.",
    ),
    "pongal": FoodDensityProfile(
        canonical_group="Pongal",
        geometry_type="mound_grain",
        density_g_per_cm3=0.95,
        default_thickness_cm=2.4,
        shape_fill_factor=0.72,
        min_plausible_grams=75.0,
        max_plausible_grams=550.0,
        notes="Ghee, moisture content, and bowl depth strongly influence mass.",
    ),
    "upma": FoodDensityProfile(
        canonical_group="Upma",
        geometry_type="mound_grain",
        density_g_per_cm3=0.90,
        default_thickness_cm=2.2,
        shape_fill_factor=0.70,
        min_plausible_grams=70.0,
        max_plausible_grams=500.0,
        notes="Semolina hydration and loose mound height vary across servings.",
    ),
    "biryani": FoodDensityProfile(
        canonical_group="Biryani",
        geometry_type="mound_grain",
        density_g_per_cm3=0.88,
        default_thickness_cm=2.6,
        shape_fill_factor=0.65,
        min_plausible_grams=100.0,
        max_plausible_grams=750.0,
        notes="Layered meat/vegetables, oil, and plate depth create substantial mass variance.",
    ),
    "sambar": FoodDensityProfile(
        canonical_group="Sambar",
        geometry_type="liquid_stew",
        density_g_per_cm3=1.03,
        default_thickness_cm=2.5,
        shape_fill_factor=0.82,
        min_plausible_grams=60.0,
        max_plausible_grams=500.0,
        notes="Liquid depth inside bowls or katoris is hidden in top-down images.",
    ),
    "chicken": FoodDensityProfile(
        canonical_group="Chicken",
        geometry_type="piece_protein",
        density_g_per_cm3=1.05,
        default_thickness_cm=2.2,
        shape_fill_factor=0.70,
        min_plausible_grams=45.0,
        max_plausible_grams=550.0,
        notes="Bone-in vs boneless cuts and marinade/gravy substantially affect weight.",
    ),
    "boiled egg": FoodDensityProfile(
        canonical_group="Boiled Egg",
        geometry_type="discrete_unit",
        density_g_per_cm3=1.03,
        default_thickness_cm=2.6,
        shape_fill_factor=0.66,
        min_plausible_grams=35.0,
        max_plausible_grams=300.0,
        typical_unit_grams=50.0,
        notes="Whole boiled egg weights typically range from 44 g (small) to 60 g (large).",
    ),
    "salad": FoodDensityProfile(
        canonical_group="Salad",
        geometry_type="produce",
        density_g_per_cm3=0.35,
        default_thickness_cm=3.0,
        shape_fill_factor=0.58,
        min_plausible_grams=40.0,
        max_plausible_grams=450.0,
        notes="Leafy greens have low bulk density whereas dressings and toppings add dense weight.",
    ),
    "fruits": FoodDensityProfile(
        canonical_group="Fruits",
        geometry_type="produce",
        density_g_per_cm3=0.92,
        default_thickness_cm=3.2,
        shape_fill_factor=0.62,
        min_plausible_grams=50.0,
        max_plausible_grams=500.0,
        notes="Whole fruit moisture, peel, and core/seeds change edible weight.",
    ),
    "vegetables": FoodDensityProfile(
        canonical_group="Vegetables",
        geometry_type="produce",
        density_g_per_cm3=0.78,
        default_thickness_cm=2.2,
        shape_fill_factor=0.64,
        min_plausible_grams=40.0,
        max_plausible_grams=500.0,
        notes="Raw vs cooked vegetables differ substantially in water content and density.",
    ),
}

# Maps recognized food labels / database names to the 14 supported canonical groups
FOOD_GROUP_ALIASES: dict[str, str] = {
    "idli": "idli",
    "dosa": "dosa",
    "masala dosa": "dosa",
    "plain dosa": "dosa",
    "rava dosa": "dosa",
    "set dosa": "dosa",
    "rice": "rice",
    "white rice": "rice",
    "brown rice": "rice",
    "fried rice": "rice",
    "curd rice": "rice",
    "lemon rice": "rice",
    "tomato rice": "rice",
    "jeera rice": "rice",
    "tamarind rice": "rice",
    "chapati": "chapati",
    "roti": "chapati",
    "tandoori roti": "chapati",
    "poori": "poori",
    "pongal": "pongal",
    "upma": "upma",
    "biryani": "biryani",
    "chicken biryani": "biryani",
    "vegetable biryani": "biryani",
    "mutton biryani": "biryani",
    "sambar": "sambar",
    "chicken": "chicken",
    "chicken breast": "chicken",
    "grilled chicken": "chicken",
    "tandoori chicken": "chicken",
    "boiled egg": "boiled egg",
    "egg": "boiled egg",
    "salad": "salad",
    "fruits": "fruits",
    "apple": "fruits",
    "banana": "fruits",
    "orange": "fruits",
    "mango": "fruits",
    "papaya": "fruits",
    "watermelon": "fruits",
    "grapes": "fruits",
    "guava": "fruits",
    "pomegranate": "fruits",
    "vegetables": "vegetables",
    "carrot": "vegetables",
    "beans": "vegetables",
    "broccoli": "vegetables",
    "spinach": "vegetables",
    "tomato": "vegetables",
    "cucumber": "vegetables",
    "potato": "vegetables",
    "beetroot": "vegetables",
    "cabbage": "vegetables",
    "cauliflower": "vegetables",
}

DEFAULT_REFERENCE_CONFIGS: dict[str, dict] = {
    "standard_plate": {
        "label": "Standard Plate (~25 cm diameter default)",
        "default_dimension_cm": 25.0,
        "dimension_type": "diameter_cm",
    },
    "standard_spoon": {
        "label": "Standard Tablespoon (~4.5 cm bowl width / ~12 cm^2)",
        "default_dimension_cm": 4.5,
        "dimension_type": "width_cm",
    },
    "reference_card": {
        "label": "Standard ISO ID-1 Card (8.56 cm wide)",
        "default_dimension_cm": 8.56,
        "dimension_type": "width_cm",
    },
}

DEFAULT_UNSPECIFIED_FRAME_AREA_CM2 = 625.0  # Rough 25x25 cm overhead dish frame heuristic


def get_portion_profile(food_name: str, category: str | None = None) -> FoodDensityProfile | None:
    """Resolve a food label or category to one of the 14 supported Phase 9 food groups."""
    clean = (food_name or "").strip().lower()
    if clean in FOOD_GROUP_ALIASES:
        return SUPPORTED_FOOD_PROFILES[FOOD_GROUP_ALIASES[clean]]

    if category:
        cat_clean = category.strip().lower()
        if cat_clean in SUPPORTED_FOOD_PROFILES:
            return SUPPORTED_FOOD_PROFILES[cat_clean]
    return None


def _load_rgb_array(image_source: bytes | Path | Image.Image) -> np.ndarray:
    if isinstance(image_source, Path):
        pil_img = decode_and_validate_image(image_source.read_bytes())
    elif isinstance(image_source, (bytes, bytearray)):
        pil_img = decode_and_validate_image(bytes(image_source))
    elif isinstance(image_source, Image.Image):
        pil_img = image_source.convert("RGB")
    else:
        raise ValueError("Unsupported image source for portion estimation.")
    return np.asarray(pil_img, dtype=np.uint8)


def _calibrate_reference_scale(
    rgb: np.ndarray,
    food_mask: np.ndarray,
    reference_object: ReferenceObjectType = "none",
    reference_known_cm: float | None = None,
) -> dict:
    """
    Attempt scale estimation using an optional reference object in the image.
    Returns `calibrated: True` with `cm2_per_pixel` only when visual geometry supports it;
    otherwise returns `calibrated: False` honestly without fabricating a precise scale.
    """
    h, w = rgb.shape[:2]
    total_pixels = h * w
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    if reference_object == "none":
        return {
            "reference_object": "none",
            "reference_detected": False,
            "calibrated": False,
            "cm2_per_pixel": DEFAULT_UNSPECIFIED_FRAME_AREA_CM2 / float(total_pixels),
            "note": "No reference object provided; rough scale assumes a typical 25x25 cm overhead plate frame.",
        }

    ref_cfg = DEFAULT_REFERENCE_CONFIGS.get(reference_object)
    if ref_cfg is None:
        return {
            "reference_object": reference_object,
            "reference_detected": False,
            "calibrated": False,
            "cm2_per_pixel": DEFAULT_UNSPECIFIED_FRAME_AREA_CM2 / float(total_pixels),
            "note": f"Unsupported reference object '{reference_object}'.",
        }

    known_cm = float(reference_known_cm) if reference_known_cm and reference_known_cm > 0 else ref_cfg["default_dimension_cm"]

    if reference_object == "standard_plate":
        blurred = cv2.GaussianBlur(gray, (9, 9), 2)
        min_r = max(20, int(min(h, w) * 0.22))
        max_r = int(min(h, w) * 0.49)
        circles = cv2.HoughCircles(
            blurred,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=min(h, w) * 0.4,
            param1=80,
            param2=32,
            minRadius=min_r,
            maxRadius=max_r,
        )
        if circles is not None and len(circles[0]) > 0:
            # Largest detected circular rim is taken as the plate perimeter
            best = max(circles[0], key=lambda c: c[2])
            plate_diameter_px = float(best[2] * 2.0)
            cm_per_px = known_cm / max(plate_diameter_px, 1.0)
            return {
                "reference_object": "standard_plate",
                "reference_detected": True,
                "calibrated": True,
                "cm2_per_pixel": cm_per_px ** 2,
                "reference_dimension_cm": round(known_cm, 2),
                "note": (
                    f"Plate circular rim detected (~{round(plate_diameter_px)} px mapped to {round(known_cm, 1)} cm diameter; "
                    "actual plate dimensions may differ)."
                ),
            }

        # Secondary check: union bounding box of non-uniform foreground if distinct from full canvas
        if food_mask is not None and np.count_nonzero(food_mask) < total_pixels * 0.85:
            fg_contours, _ = cv2.findContours(food_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        else:
            fg_contours = []
        if fg_contours:
            x, y, bw, bh = cv2.boundingRect(np.vstack(fg_contours))
            span_px = float(max(bw, bh))
            if span_px >= min(h, w) * 0.25:
                # Food spans an unknown fraction of plate; keep uncalibrated warning or approximate
                cm_per_px = known_cm / max(span_px / 0.72, 1.0)
                return {
                    "reference_object": "standard_plate",
                    "reference_detected": False,
                    "calibrated": False,
                    "cm2_per_pixel": cm_per_px ** 2,
                    "reference_dimension_cm": round(known_cm, 2),
                    "note": "Full plate rim could not be isolated cleanly; applied rough heuristic plate framing.",
                }

    elif reference_object == "reference_card":
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:10]:
            area = cv2.contourArea(cnt)
            if area < total_pixels * 0.01 or area > total_pixels * 0.45:
                continue
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.03 * peri, True)
            if len(approx) == 4:
                _rx, _ry, rw, rh = cv2.boundingRect(approx)
                long_px = float(max(rw, rh))
                short_px = float(max(1, min(rw, rh)))
                aspect = long_px / short_px
                # Standard ID/credit card aspect ratio is ~1.586
                if 1.3 <= aspect <= 1.9:
                    cm_per_px = known_cm / long_px
                    return {
                        "reference_object": "reference_card",
                        "reference_detected": True,
                        "calibrated": True,
                        "cm2_per_pixel": cm_per_px ** 2,
                        "reference_dimension_cm": round(known_cm, 2),
                        "note": f"Rectangular reference card detected ({round(long_px)} px -> {round(known_cm, 2)} cm).",
                    }

    elif reference_object == "standard_spoon":
        edges = cv2.Canny(gray, 60, 160)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:12]:
            area = cv2.contourArea(cnt)
            if area < total_pixels * 0.005 or area > total_pixels * 0.25:
                continue
            _rx, _ry, rw, rh = cv2.boundingRect(cnt)
            long_px = float(max(rw, rh))
            short_px = float(max(1, min(rw, rh)))
            if long_px / short_px >= 2.2:
                # Spoon bowl width roughly proportional to handle/overall span (~14 cm full spoon -> bowl ~4.5 cm)
                cm_per_px = (known_cm * 2.8) / long_px
                return {
                    "reference_object": "standard_spoon",
                    "reference_detected": True,
                    "calibrated": True,
                    "cm2_per_pixel": cm_per_px ** 2,
                    "reference_dimension_cm": round(known_cm, 2),
                    "note": (
                        f"Elongated spoon contour detected; approximate scale calibrated using {round(known_cm, 1)} cm spoon assumption."
                    ),
                }

    return {
        "reference_object": reference_object,
        "reference_detected": False,
        "calibrated": False,
        "cm2_per_pixel": DEFAULT_UNSPECIFIED_FRAME_AREA_CM2 / float(total_pixels),
        "note": (
            f"Selected reference '{reference_object}' could not be reliably detected in the image; "
            "falling back to uncalibrated 2D frame scale."
        ),
    }


def _render_segmentation_overlay(rgb: np.ndarray, mask: np.ndarray, contours: list) -> str | None:
    """Create a genuine PNG base64 visual overlay from the OpenCV foreground mask and contours."""
    if mask is None or not contours:
        return None

    # Downscale display preview to max 480px width so API payloads stay responsive
    h, w = rgb.shape[:2]
    max_dim = 480
    scale = min(1.0, max_dim / float(max(h, w)))
    disp_w, disp_h = max(1, int(w * scale)), max(1, int(h * scale))

    disp_rgb = cv2.resize(rgb, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
    disp_mask = cv2.resize(mask, (disp_w, disp_h), interpolation=cv2.INTER_NEAREST)

    overlay = disp_rgb.copy()
    fg = disp_mask > 0
    if not np.any(fg):
        return None

    # Emerald tint (R=16, G=185, B=129) over detected food pixels
    tint = np.array([16, 185, 129], dtype=np.float32)
    overlay[fg] = np.clip(0.65 * overlay[fg].astype(np.float32) + 0.35 * tint, 0, 255).astype(np.uint8)

    scaled_contours, _ = cv2.findContours(disp_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, scaled_contours, -1, (5, 150, 105), 2)
    for cnt in scaled_contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        cv2.rectangle(overlay, (x, y), (x + bw, y + bh), (4, 120, 87), 2)

    buf = BytesIO()
    Image.fromarray(overlay).save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def detect_food_region(rgb: np.ndarray) -> dict:
    """
    Segment visible foreground food region(s) using OpenCV multi-cue border background modeling,
    edge density, and Otsu thresholding. Returns `segmentation_detected: False` on uniform images
    rather than producing a fake mask.
    """
    h, w = rgb.shape[:2]
    total_pixels = h * w

    # Uniform/blank image check -> cannot segment a food region honestly
    std_per_channel = np.std(rgb.astype(np.float32), axis=(0, 1))
    if float(np.max(std_per_channel)) < 4.0:
        return {
            "segmentation_detected": False,
            "mask": None,
            "contours": [],
            "region_count": 0,
            "foreground_pixels": 0,
            "total_pixels": total_pixels,
            "area_ratio": 0.0,
            "overlay_image_base64": None,
            "reason": "Uniform image lacks distinct visual food boundaries for OpenCV segmentation.",
        }

    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    border_thickness = max(4, int(min(h, w) * 0.08))
    border_pixels = np.concatenate(
        [
            lab[:border_thickness, :, :].reshape(-1, 3),
            lab[-border_thickness:, :, :].reshape(-1, 3),
            lab[:, :border_thickness, :].reshape(-1, 3),
            lab[:, -border_thickness:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_median = np.median(border_pixels, axis=0)
    border_mad = np.median(np.abs(border_pixels - bg_median), axis=0) + 1.0

    # Normalized perceptual LAB distance from image border background
    dist_map = np.sqrt(np.sum(((lab - bg_median) / (border_mad * 2.2 + 8.0)) ** 2, axis=2))
    dist_norm = cv2.normalize(dist_map, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(dist_norm, (5, 5), 0)
    _otsu_t, otsu_mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Combine with local gradient cue so textured center dishes aren't missed
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)
    edge_dilated = cv2.dilate(edges, np.ones((7, 7), np.uint8), iterations=1)
    combined = cv2.bitwise_or(otsu_mask, edge_dilated)

    # Clear outermost 2px frame edge noise and apply morphological cleanup
    kernel_size = max(5, int(min(h, w) * 0.03) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel, iterations=2)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, hierarchy = cv2.findContours(cleaned, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    min_contour_area = total_pixels * 0.01
    valid_contours = []

    if contours and hierarchy is not None:
        for idx, c in enumerate(contours):
            contour_area = cv2.contourArea(c)
            if contour_area < min_contour_area:
                continue
            # Measure how solidly filled this contour is in `cleaned` to avoid treating a thin hollow plate rim as food
            c_mask = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(c_mask, [c], -1, 255, thickness=cv2.FILLED)
            actual_fg_in_contour = int(np.count_nonzero(cv2.bitwise_and(cleaned, c_mask)))
            fill_solidity = actual_fg_in_contour / max(contour_area, 1.0)

            # Exclude hollow outer plate/bowl rims wrapping inner food + empty space:
            # A solid food contour fills ~80-100% of its interior; an outer rim enclosing
            # an empty plate gap plus inner food has lower interior fill (< 0.72).
            has_child = hierarchy[0][idx][2] != -1
            if has_child and fill_solidity < 0.72:
                continue

            # Exclude tiny inner edge ripples inside a solid food region (when parent is already kept)
            parent_idx = hierarchy[0][idx][3]
            if parent_idx != -1:
                p_has_child = True  # since it is our parent
                parent_area = cv2.contourArea(contours[parent_idx])
                p_mask = np.zeros((h, w), dtype=np.uint8)
                cv2.drawContours(p_mask, [contours[parent_idx]], -1, 255, thickness=cv2.FILLED)
                parent_fill = int(np.count_nonzero(cv2.bitwise_and(cleaned, p_mask))) / max(parent_area, 1.0)
                if p_has_child and parent_fill >= 0.72:
                    continue

            if fill_solidity >= 0.45:
                valid_contours.append(c)

    if not valid_contours:
        return {
            "segmentation_detected": False,
            "mask": None,
            "contours": [],
            "region_count": 0,
            "foreground_pixels": 0,
            "total_pixels": total_pixels,
            "area_ratio": 0.0,
            "overlay_image_base64": None,
            "reason": "No distinct foreground food region above minimum area threshold could be isolated.",
        }

    final_mask = np.zeros((h, w), dtype=np.uint8)
    for c in valid_contours:
        cv2.drawContours(final_mask, [c], -1, 255, thickness=cv2.FILLED)
    # Intersect with actual cleaned foreground (keeping minor morphological smoothing) so
    # large empty background cavities inside contours are never treated as food pixels.
    final_mask = cv2.bitwise_and(final_mask, cleaned)
    valid_contours, _ = cv2.findContours(final_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_contours = [c for c in valid_contours if cv2.contourArea(c) >= min_contour_area]
    fg_pixels = int(np.count_nonzero(final_mask))
    area_ratio = round(fg_pixels / float(total_pixels), 4)

    # Guard against degenerate >92% full-canvas border failure
    if area_ratio > 0.92:
        return {
            "segmentation_detected": False,
            "mask": None,
            "contours": [],
            "region_count": 0,
            "foreground_pixels": fg_pixels,
            "total_pixels": total_pixels,
            "area_ratio": area_ratio,
            "overlay_image_base64": None,
            "reason": "Foreground segmentation covered nearly the entire frame, indicating background separation could not isolate the food cleanly.",
        }

    overlay_b64 = _render_segmentation_overlay(rgb, final_mask, valid_contours)
    return {
        "segmentation_detected": True,
        "mask": final_mask,
        "contours": valid_contours,
        "region_count": len(valid_contours),
        "foreground_pixels": fg_pixels,
        "total_pixels": total_pixels,
        "area_ratio": area_ratio,
        "overlay_image_base64": overlay_b64,
        "reason": f"Segmented {len(valid_contours)} foreground food region(s) covering {round(area_ratio * 100, 1)}% of image area.",
    }


def estimate_food_area(
    segmentation: dict,
    calibration: dict,
) -> dict:
    """Convert segmented pixel area into approximate physical cm^2 using calibration metadata."""
    if not segmentation.get("segmentation_detected"):
        return {
            "area_cm2": None,
            "area_ratio": segmentation.get("area_ratio", 0.0),
            "calibrated": False,
        }

    fg_pixels = float(segmentation["foreground_pixels"])
    cm2_per_pixel = float(calibration["cm2_per_pixel"])
    area_cm2 = round(fg_pixels * cm2_per_pixel, 2)
    return {
        "area_cm2": area_cm2,
        "area_ratio": segmentation["area_ratio"],
        "calibrated": bool(calibration.get("calibrated")),
    }


def estimate_food_volume(
    area_result: dict,
    profile: FoodDensityProfile,
    estimated_depth_cm: float | None = None,
    region_count: int = 1,
) -> dict:
    """
    Estimate approximate 3D volume (cm^3) from visible area, shape fill factor,
    and either caller-supplied depth or food-type default height.
    """
    area_cm2 = area_result.get("area_cm2")
    if area_cm2 is None or area_cm2 <= 0:
        return {
            "volume_cm3": None,
            "depth_cm_used": None,
            "depth_source": "unavailable",
        }

    if estimated_depth_cm is not None and estimated_depth_cm > 0:
        depth_cm = float(estimated_depth_cm)
        depth_source = "user_or_sensor_depth"
    else:
        depth_cm = profile.default_thickness_cm
        depth_source = "food_geometry_heuristic"

    # Multiple discrete pieces (e.g. multiple Idlis/Eggs) preserve per-region fill geometry
    volume_cm3 = round(float(area_cm2) * depth_cm * profile.shape_fill_factor, 2)
    return {
        "volume_cm3": volume_cm3,
        "depth_cm_used": round(depth_cm, 2),
        "depth_source": depth_source,
        "region_count": max(1, int(region_count)),
    }


def estimate_food_mass(
    volume_result: dict,
    profile: FoodDensityProfile,
    calibrated: bool,
    depth_source: str,
) -> dict:
    """Convert estimated volume to mass using Mass = Volume x Density and attach uncertainty range."""
    volume_cm3 = volume_result.get("volume_cm3")
    if volume_cm3 is None or volume_cm3 <= 0:
        return {
            "estimated_grams": None,
            "min_grams": None,
            "max_grams": None,
            "density_g_per_cm3": profile.density_g_per_cm3,
        }

    raw_grams = float(volume_cm3) * profile.density_g_per_cm3
    bounded_grams = max(profile.min_plausible_grams, min(profile.max_plausible_grams, raw_grams))
    estimated_grams = round(bounded_grams, 1)

    if calibrated and depth_source == "user_or_sensor_depth":
        spread = 0.15
    elif calibrated:
        spread = 0.25
    else:
        spread = 0.35

    min_grams = round(max(10.0, estimated_grams * (1.0 - spread)), 1)
    max_grams = round(estimated_grams * (1.0 + spread), 1)
    return {
        "estimated_grams": estimated_grams,
        "min_grams": min_grams,
        "max_grams": max_grams,
        "uncertainty_percent": int(round(spread * 100)),
        "density_g_per_cm3": profile.density_g_per_cm3,
    }


def calculate_portion_confidence(
    segmentation_detected: bool,
    calibrated: bool,
    depth_source: str,
    portion_supported: bool,
    classification_confidence: float | None = None,
) -> dict:
    """
    Compute honest uncertainty classification.
    Does NOT invent a pseudo-accuracy score from an uncalibrated 2D RGB heuristic;
    `portion_confidence` is returned ONLY when visual calibration + segmentation exist
    (and even then is explicitly scoped as calibration/geometry quality, not exact weight accuracy).
    """
    if not portion_supported:
        return {
            "portion_confidence": None,
            "uncertainty_level": "unsupported",
            "manual_confirmation_required": True,
            "explanation": "Automatic portion estimation is not enabled for this food type; enter quantity manually.",
        }

    if not segmentation_detected:
        return {
            "portion_confidence": None,
            "uncertainty_level": "high",
            "manual_confirmation_required": True,
            "explanation": "Could not isolate a distinct food region from the image; manual portion entry is required.",
        }

    low_cls = classification_confidence is not None and classification_confidence < 0.60
    if calibrated and depth_source == "user_or_sensor_depth" and not low_cls:
        return {
            "portion_confidence": 0.78,
            "uncertainty_level": "moderate",
            "manual_confirmation_required": False,
            "explanation": "Reference calibration and depth input supplied; volume-to-mass conversion remains an approximation.",
        }

    if calibrated and not low_cls:
        return {
            "portion_confidence": 0.58,
            "uncertainty_level": "moderate_to_high",
            "manual_confirmation_required": True,
            "explanation": "Reference scale calibrated in 2D, but food thickness/density cannot be directly measured without depth.",
        }

    return {
        "portion_confidence": None,
        "uncertainty_level": "high",
        "manual_confirmation_required": True,
        "explanation": (
            "Single-view 2D RGB estimate without depth or physical reference calibration. "
            "Confirm or adjust the estimated grams before logging."
        ),
    }


def estimate_portion_size(
    image_source: bytes | Path | Image.Image,
    food_name: str,
    food_category: str | None = None,
    reference_object: ReferenceObjectType = "none",
    reference_known_cm: float | None = None,
    estimated_depth_cm: float | None = None,
    classification_confidence: float | None = None,
) -> dict:
    """
    End-to-end modular portion estimation pipeline:
    Segmentation -> Reference calibration -> Area -> Volume -> Mass = Volume * Density -> Uncertainty.
    """
    profile = get_portion_profile(food_name, category=food_category)
    rgb = _load_rgb_array(image_source)

    segmentation = detect_food_region(rgb)
    calibration = _calibrate_reference_scale(
        rgb=rgb,
        food_mask=segmentation["mask"],
        reference_object=reference_object,
        reference_known_cm=reference_known_cm,
    )

    if profile is None:
        uncertainty = calculate_portion_confidence(
            segmentation_detected=segmentation["segmentation_detected"],
            calibrated=calibration["calibrated"],
            depth_source="unavailable",
            portion_supported=False,
            classification_confidence=classification_confidence,
        )
        return {
            "food_name": food_name,
            "supported_food_type": False,
            "canonical_group": None,
            "estimated_grams": None,
            "min_grams": None,
            "max_grams": None,
            "uncertainty_percent": None,
            "estimation_method": "unsupported_food_type",
            "segmentation_detected": segmentation["segmentation_detected"],
            "region_count": segmentation["region_count"],
            "detected_area_ratio": segmentation["area_ratio"],
            "detected_area_cm2": None,
            "estimated_volume_cm3": None,
            "density_g_per_cm3": None,
            "reference_object": calibration["reference_object"],
            "reference_calibrated": calibration["calibrated"],
            "depth_provided": bool(estimated_depth_cm and estimated_depth_cm > 0),
            "portion_confidence": uncertainty["portion_confidence"],
            "uncertainty_level": uncertainty["uncertainty_level"],
            "manual_confirmation_required": True,
            "is_ai_estimate": True,
            "quantity_source": "manual_required",
            "overlay_image_base64": segmentation["overlay_image_base64"],
            "notes": [
                uncertainty["explanation"],
                segmentation["reason"],
            ],
        }

    area_res = estimate_food_area(segmentation, calibration)
    vol_res = estimate_food_volume(
        area_result=area_res,
        profile=profile,
        estimated_depth_cm=estimated_depth_cm,
        region_count=segmentation["region_count"],
    )
    mass_res = estimate_food_mass(
        volume_result=vol_res,
        profile=profile,
        calibrated=calibration["calibrated"],
        depth_source=vol_res["depth_source"],
    )
    uncertainty = calculate_portion_confidence(
        segmentation_detected=segmentation["segmentation_detected"],
        calibrated=calibration["calibrated"],
        depth_source=vol_res["depth_source"],
        portion_supported=True,
        classification_confidence=classification_confidence,
    )

    if not segmentation["segmentation_detected"]:
        method = "segmentation_unavailable_manual_required"
    elif calibration["calibrated"] and vol_res["depth_source"] == "user_or_sensor_depth":
        method = "opencv_segmentation_reference_depth_density"
    elif calibration["calibrated"]:
        method = "opencv_segmentation_reference_density"
    elif vol_res["depth_source"] == "user_or_sensor_depth":
        method = "opencv_segmentation_depth_density"
    else:
        method = "opencv_segmentation_2d_area_density_heuristic"

    notes = [
        uncertainty["explanation"],
        segmentation["reason"],
        calibration["note"],
    ]
    if profile.notes:
        notes.append(profile.notes)

    return {
        "food_name": food_name,
        "supported_food_type": True,
        "canonical_group": profile.canonical_group,
        "estimated_grams": mass_res["estimated_grams"],
        "min_grams": mass_res.get("min_grams"),
        "max_grams": mass_res.get("max_grams"),
        "uncertainty_percent": mass_res.get("uncertainty_percent"),
        "estimation_method": method,
        "segmentation_detected": segmentation["segmentation_detected"],
        "region_count": segmentation["region_count"],
        "detected_area_ratio": segmentation["area_ratio"],
        "detected_area_cm2": area_res["area_cm2"],
        "estimated_volume_cm3": vol_res["volume_cm3"],
        "density_g_per_cm3": profile.density_g_per_cm3,
        "reference_object": calibration["reference_object"],
        "reference_calibrated": calibration["calibrated"],
        "depth_provided": bool(estimated_depth_cm and estimated_depth_cm > 0),
        "portion_confidence": uncertainty["portion_confidence"],
        "uncertainty_level": uncertainty["uncertainty_level"],
        "manual_confirmation_required": uncertainty["manual_confirmation_required"],
        "is_ai_estimate": True,
        "quantity_source": "ai_estimated" if mass_res["estimated_grams"] is not None else "manual_required",
        "overlay_image_base64": segmentation["overlay_image_base64"],
        "notes": notes,
    }


def list_supported_portion_groups() -> list[str]:
    return [profile.canonical_group for profile in SUPPORTED_FOOD_PROFILES.values()]
