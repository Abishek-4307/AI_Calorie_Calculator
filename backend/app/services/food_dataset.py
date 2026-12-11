"""
Comprehensive Indian & International Food Dataset (120+ entries) for Phase 7.
All nutritional values are approximate estimates per 100 g sourced from standard
IFCT (Indian Food Composition Tables) and USDA reference ranges, accounting for
typical cooking oil, spices, sugar, and preparation methods.
"""

import json


def _item(
    name: str,
    category: str,
    cal100: float,
    pro100: float,
    carb100: float,
    fat100: float,
    fib100: float,
    serving_g: float,
    serving_label: str,
    prep: str,
    veg: bool = True,
    piece_label: str | None = None,
    cup_g: float | None = None,
    bowl_g: float | None = None,
    plate_g: float | None = None,
    serving_unit: str = "grams",
    unit_type: str = "weight",
    reference_quantity: float | None = None,
) -> dict:
    options = []
    if piece_label:
        options.append({"label": piece_label, "grams": serving_g})
    elif serving_label not in ("100 g", "150 g", "200 g"):
        options.append({"label": serving_label, "grams": serving_g})

    unit_suffix = "ml" if unit_type == "volume" else "g"
    if cup_g and not any(o["grams"] == cup_g and "cup" in o["label"] for o in options):
        options.append({"label": f"1 cup ({int(cup_g)} {unit_suffix})", "grams": cup_g})
    if bowl_g and not any(o["grams"] == bowl_g and "bowl" in o["label"] for o in options):
        options.append({"label": f"1 bowl ({int(bowl_g)} {unit_suffix})", "grams": bowl_g})
    if plate_g and not any(o["grams"] == plate_g and "plate" in o["label"] for o in options):
        options.append({"label": f"1 plate ({int(plate_g)} {unit_suffix})", "grams": plate_g})

    std_amounts = (100.0, 150.0, 250.0) if unit_type == "volume" else (100.0, 150.0, 200.0)
    for std_g in std_amounts:
        if not any(abs(o["grams"] - std_g) < 0.01 for o in options):
            options.append({"label": f"{int(std_g)} {unit_suffix}", "grams": std_g})

    ref_qty = (
        float(reference_quantity)
        if reference_quantity is not None
        else (1.0 if unit_type == "count" else float(serving_g))
    )

    factor = serving_g / 100.0
    return {
        "food_name": name,
        "category": category,
        "calories_per_100g": round(cal100, 1),
        "protein_per_100g": round(pro100, 1),
        "carbohydrates_per_100g": round(carb100, 1),
        "fat_per_100g": round(fat100, 1),
        "fiber_per_100g": round(fib100, 1),
        "default_serving_size": float(serving_g),
        "default_serving_unit": serving_label,
        "serving_unit": serving_unit,
        "unit_type": unit_type,
        "reference_quantity": ref_qty,
        "serving_options_json": json.dumps(options),
        "is_vegetarian": veg,
        "preparation_method": prep,
        # Default serving totals for FoodDiary backward compatibility
        "serving_size": serving_label,
        "calories": round(cal100 * factor, 1),
        "protein": round(pro100 * factor, 1),
        "carbohydrates": round(carb100 * factor, 1),
        "fat": round(fat100 * factor, 1),
        "fiber": round(fib100 * factor, 1),
    }


FOOD_DATASET_100_PLUS: list[dict] = [
    # ==================== A. SOUTH INDIAN ====================
    _item("Idli", "South Indian", 130, 4.0, 25.0, 1.0, 1.7, 60, "1 piece (60 g)", "Steamed fermented rice-lentil batter", True, piece_label="1 piece (60 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Dosa", "South Indian", 168, 4.2, 29.0, 3.8, 1.8, 100, "1 piece (100 g)", "Pan-roasted fermented rice-urad crepe", True, piece_label="1 piece (100 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Masala Dosa", "South Indian", 195, 4.3, 28.5, 6.8, 2.3, 180, "1 piece (180 g)", "Crisp dosa with spiced potato filling & oil", True, piece_label="1 piece (180 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Plain Dosa", "South Indian", 165, 4.1, 28.8, 3.5, 1.7, 95, "1 piece (95 g)", "Thin pan-cooked rice-lentil crepe, light oil", True, piece_label="1 piece (95 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Pongal", "South Indian", 145, 3.8, 20.5, 5.2, 1.5, 200, "1 bowl (200 g)", "Cooked rice & moong dal tempered with ghee", True, bowl_g=200),
    _item("Upma", "South Indian", 128, 3.2, 21.0, 3.4, 1.8, 180, "1 bowl (180 g)", "Roasted semolina cooked with veggies & oil", True, bowl_g=180),
    _item("Appam", "South Indian", 142, 2.8, 27.5, 2.1, 1.2, 70, "1 piece (70 g)", "Steamed fermented rice-coconut hopper", True, piece_label="1 piece (70 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Puttu", "South Indian", 156, 3.4, 31.0, 2.0, 2.4, 150, "1 piece (150 g)", "Steamed rice flour layered with coconut", True, piece_label="1 piece (150 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Uttapam", "South Indian", 158, 4.4, 26.0, 3.9, 2.2, 140, "1 piece (140 g)", "Thick fermented batter pancake with onions", True, piece_label="1 piece (140 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Rava Dosa", "South Indian", 185, 3.9, 27.0, 6.5, 1.6, 110, "1 piece (110 g)", "Crisp semolina-rice flour crepe with oil", True, piece_label="1 piece (110 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Sambar", "South Indian", 65, 2.9, 9.5, 1.6, 2.3, 200, "1 bowl (200 g)", "Toor dal & mixed vegetable tamarind stew", True, cup_g=200, bowl_g=200),
    _item("Rasam", "South Indian", 32, 1.0, 5.2, 0.8, 0.9, 200, "1 bowl (200 g)", "Spiced tamarind-tomato broth with tempering", True, cup_g=200, bowl_g=200),
    _item("Coconut Chutney", "South Indian", 215, 3.1, 8.2, 19.2, 4.5, 45, "2 tbsp (45 g)", "Ground fresh coconut, roasted gram & oil", True, bowl_g=100),
    _item("Tomato Chutney", "South Indian", 92, 1.5, 10.4, 4.8, 1.8, 45, "2 tbsp (45 g)", "Sauteed tomato, onion, red chilli & oil", True, bowl_g=100),
    _item("Curd Rice", "South Indian", 118, 3.4, 18.2, 3.2, 0.5, 200, "1 bowl (200 g)", "Soft cooked rice mixed with yogurt & tempering", True, bowl_g=200, plate_g=250),
    _item("Lemon Rice", "South Indian", 162, 3.0, 26.5, 4.8, 1.2, 200, "1 bowl (200 g)", "Cooked rice tempered with lemon, peanuts & oil", True, bowl_g=200, plate_g=250),
    _item("Tamarind Rice", "South Indian", 174, 3.1, 28.0, 5.4, 1.6, 200, "1 bowl (200 g)", "Puliyogare rice with tamarind paste & sesame oil", True, bowl_g=200, plate_g=250),
    _item("Set Dosa", "South Indian", 155, 4.0, 27.5, 3.1, 1.6, 150, "2 pieces (150 g)", "Soft spongy fermented rice-poha pancakes", True, piece_label="2 pieces (150 g)", serving_unit="pieces", unit_type="count", reference_quantity=2),
    _item("Pesarattu", "South Indian", 152, 7.8, 22.4, 3.2, 4.1, 110, "1 piece (110 g)", "Whole green moong dal savory crepe", True, piece_label="1 piece (110 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Medu Vada", "South Indian", 275, 8.4, 28.5, 14.0, 3.5, 65, "1 piece (65 g)", "Deep-fried fermented urad dal donut", True, piece_label="1 piece (65 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Bisi Bele Bath", "South Indian", 136, 4.2, 20.5, 4.0, 2.8, 220, "1 bowl (220 g)", "Spiced rice, toor dal & vegetable medley", True, bowl_g=220, plate_g=280),
    _item("Avial", "South Indian", 96, 2.1, 9.8, 5.4, 2.9, 150, "1 bowl (150 g)", "Mixed vegetables simmered in coconut & curd", True, bowl_g=150),

    # ==================== B. NORTH INDIAN ====================
    _item("Chapati", "North Indian", 295, 8.8, 55.0, 4.2, 7.8, 40, "1 piece (40 g)", "Dry-roasted whole wheat flatbread", True, piece_label="1 piece (40 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Roti", "North Indian", 290, 8.6, 54.5, 3.8, 7.6, 40, "1 piece (40 g)", "Tawa-cooked whole wheat phulka without ghee", True, piece_label="1 piece (40 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Parotta", "North Indian", 315, 6.8, 46.0, 11.5, 2.1, 90, "1 piece (90 g)", "Layered refined flour flatbread with oil/ghee", True, piece_label="1 piece (90 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Naan", "North Indian", 292, 8.2, 51.0, 6.0, 2.4, 90, "1 piece (90 g)", "Tandoor-baked refined flour leavened flatbread", True, piece_label="1 piece (90 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Poori", "North Indian", 338, 6.9, 44.0, 15.0, 3.8, 35, "1 piece (35 g)", "Deep-fried puffed whole wheat bread", True, piece_label="1 piece (35 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Aloo Paratha", "North Indian", 245, 5.4, 36.0, 8.8, 3.6, 120, "1 piece (120 g)", "Whole wheat flatbread stuffed with spiced potato", True, piece_label="1 piece (120 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Paneer Butter Masala", "North Indian", 218, 8.2, 9.4, 16.5, 1.4, 200, "1 bowl (200 g)", "Paneer cubes in rich tomato-butter-cashew gravy", True, bowl_g=200),
    _item("Dal", "North Indian", 104, 5.6, 14.2, 2.4, 3.6, 200, "1 bowl (200 g)", "Home-style cooked yellow lentils with light tempering", True, cup_g=200, bowl_g=200),
    _item("Dal Tadka", "North Indian", 112, 5.8, 14.5, 3.4, 3.5, 200, "1 bowl (200 g)", "Yellow lentils tempered with cumin & ghee", True, cup_g=200, bowl_g=200),
    _item("Rajma", "North Indian", 124, 6.4, 17.8, 3.0, 5.2, 200, "1 bowl (200 g)", "Red kidney beans simmered in onion-tomato masala", True, cup_g=200, bowl_g=200),
    _item("Chole", "North Indian", 148, 6.8, 21.0, 4.2, 5.6, 200, "1 bowl (200 g)", "Spiced chickpea curry cooked with oil & aromatics", True, cup_g=200, bowl_g=200),
    _item("Chana Masala", "North Indian", 146, 6.7, 20.5, 4.1, 5.4, 200, "1 bowl (200 g)", "Tangy north-Indian chickpea tomato-onion masala", True, cup_g=200, bowl_g=200),
    _item("Palak Paneer", "North Indian", 142, 7.6, 6.2, 9.8, 2.6, 200, "1 bowl (200 g)", "Cottage cheese simmered in pureed spinach gravy", True, bowl_g=200),
    _item("Vegetable Kurma", "North Indian", 128, 3.2, 11.8, 7.4, 2.8, 200, "1 bowl (200 g)", "Mixed vegetables simmered in mildly spiced coconut-cashew gravy", True, bowl_g=200),
    _item("Dal Makhani", "North Indian", 156, 6.2, 15.4, 7.6, 4.0, 200, "1 bowl (200 g)", "Slow-simmered black lentils with butter & cream", True, bowl_g=200),
    _item("Tandoori Roti", "North Indian", 275, 8.4, 52.0, 3.5, 6.8, 50, "1 piece (50 g)", "Clay-oven baked whole wheat roti", True, piece_label="1 piece (50 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Garlic Naan", "North Indian", 315, 8.1, 49.5, 9.2, 2.3, 95, "1 piece (95 g)", "Tandoor naan brushed with butter & garlic", True, piece_label="1 piece (95 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Methi Paratha", "North Indian", 268, 7.2, 41.0, 8.4, 4.5, 80, "1 piece (80 g)", "Whole wheat paratha with fenugreek leaves & oil", True, piece_label="1 piece (80 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Bhindi Masala", "North Indian", 98, 2.4, 10.5, 5.2, 3.8, 150, "1 bowl (150 g)", "Stir-fried okra with onion, tomato & spices", True, bowl_g=150),
    _item("Baingan Bharta", "North Indian", 86, 1.8, 9.2, 4.6, 3.4, 150, "1 bowl (150 g)", "Fire-roasted mashed eggplant cooked in oil", True, bowl_g=150),
    _item("Matar Paneer", "North Indian", 162, 7.4, 11.2, 9.8, 2.8, 200, "1 bowl (200 g)", "Paneer & green peas in spiced tomato gravy", True, bowl_g=200),
    _item("Kadai Paneer", "North Indian", 184, 8.1, 8.8, 13.0, 2.1, 200, "1 bowl (200 g)", "Paneer tossed with bell peppers & kadai spices", True, bowl_g=200),
    _item("Mixed Veg Sabzi", "North Indian", 94, 2.6, 11.4, 4.2, 3.5, 160, "1 bowl (160 g)", "Seasonal vegetables sauteed with mild spices", True, bowl_g=160),

    # ==================== C. RICE AND MAIN MEALS ====================
    _item("White Rice", "Rice", 130, 2.7, 28.2, 0.3, 0.4, 150, "1 cup (150 g)", "Steamed polished white rice", True, cup_g=150, bowl_g=180, plate_g=250),
    _item("Brown Rice", "Rice", 112, 2.6, 23.5, 0.9, 1.8, 150, "1 cup (150 g)", "Steamed whole-grain brown rice", True, cup_g=150, bowl_g=180, plate_g=250),
    _item("Coconut Rice", "Rice", 178, 3.1, 25.4, 6.8, 1.9, 200, "1 bowl (200 g)", "Cooked rice tossed with grated coconut, curry leaves & oil", True, bowl_g=200, plate_g=250),
    _item("Biryani", "Rice", 158, 6.2, 21.0, 5.4, 1.2, 280, "1 plate (280 g)", "Spiced layered basmati rice dish with oil/ghee", True, bowl_g=220, plate_g=280),
    _item("Chicken Biryani", "Rice", 172, 9.8, 19.5, 6.0, 1.0, 300, "1 plate (300 g)", "Basmati rice layered with marinated spiced chicken", False, bowl_g=240, plate_g=300),
    _item("Vegetable Biryani", "Rice", 142, 3.5, 22.8, 4.1, 2.1, 280, "1 plate (280 g)", "Aromatic basmati rice cooked with mixed vegetables", True, bowl_g=220, plate_g=280),
    _item("Fried Rice", "Rice", 168, 3.8, 25.4, 5.6, 1.5, 250, "1 plate (250 g)", "Wok-tossed cooked rice with veggies & soy oil", True, bowl_g=200, plate_g=250),
    _item("Tomato Rice", "Rice", 148, 2.9, 24.5, 4.2, 1.4, 200, "1 bowl (200 g)", "Spiced tomato-onion masala mixed with rice", True, bowl_g=200, plate_g=250),
    _item("Jeera Rice", "Rice", 154, 2.8, 27.2, 3.6, 0.7, 180, "1 bowl (180 g)", "Basmati rice tempered with cumin seeds & ghee", True, cup_g=160, bowl_g=180),
    _item("Mutton Biryani", "Rice", 192, 10.4, 18.8, 8.2, 0.9, 300, "1 plate (300 g)", "Basmati rice cooked with spiced tender mutton", False, bowl_g=240, plate_g=300),
    _item("Egg Fried Rice", "Rice", 176, 6.4, 23.8, 6.1, 1.2, 250, "1 plate (250 g)", "Stir-fried rice tossed with scrambled egg & oil", False, bowl_g=200, plate_g=250),
    _item("Veg Pulao", "Rice", 138, 3.2, 23.0, 3.6, 1.9, 200, "1 bowl (200 g)", "Fragrant pilaf cooked with green peas & carrots", True, bowl_g=200, plate_g=250),
    _item("Peas Pulao", "Rice", 142, 3.5, 23.6, 3.7, 2.1, 200, "1 bowl (200 g)", "Basmati rice cooked with green peas & whole spices", True, bowl_g=200, plate_g=250),
    _item("Ghee Rice", "Rice", 182, 2.7, 26.5, 7.2, 0.5, 180, "1 bowl (180 g)", "Aromatic rice sauteed in clarified butter & cashews", True, bowl_g=180),
    _item("Moong Dal Khichdi", "Rice", 115, 4.4, 18.2, 2.6, 2.2, 220, "1 bowl (220 g)", "Comfort porridge of rice, yellow moong dal & ghee", True, bowl_g=220),
    _item("Rolled Oats", "Rice", 383, 13.3, 66.7, 7.0, 10.0, 60, "1 bowl dry (60 g)", "Whole-grain dry rolled oats", True, cup_g=80, bowl_g=60),

    # ==================== D. PROTEIN FOODS ====================
    _item("Boiled Egg", "Protein", 155, 12.6, 1.1, 10.6, 0.0, 50, "1 egg (50 g)", "Hard-boiled whole hen egg", False, piece_label="1 egg (50 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Omelette", "Protein", 164, 11.2, 1.8, 12.4, 0.3, 100, "1 omelette (100 g)", "Pan-cooked 2-egg omelette with light oil & onion", False, piece_label="1 omelette (100 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Chicken Breast", "Protein", 165, 31.0, 0.0, 3.6, 0.0, 150, "1 serving (150 g)", "Skinless boneless grilled chicken breast", False, piece_label="1 fillet (150 g)"),
    _item("Grilled Chicken", "Protein", 178, 29.0, 0.5, 5.8, 0.0, 150, "1 serving (150 g)", "Herb-marinated char-grilled chicken", False, piece_label="1 serving (150 g)"),
    _item("Chicken Curry", "Protein", 162, 16.5, 4.8, 8.6, 1.1, 200, "1 bowl (200 g)", "Bone-in or boneless chicken simmered in spiced onion-tomato gravy", False, bowl_g=200),
    _item("Fish", "Protein", 142, 22.5, 0.0, 5.4, 0.0, 140, "1 fillet (140 g)", "Pan-seared lean coastal fish fillet", False, piece_label="1 fillet (140 g)"),
    _item("Fish Curry", "Protein", 138, 15.8, 3.6, 6.4, 0.8, 200, "1 bowl (200 g)", "Coastal fish simmered in tamarind-coconut or tomato spice gravy", False, bowl_g=200),
    _item("Paneer", "Protein", 265, 18.3, 3.6, 20.8, 0.0, 100, "100 g", "Fresh unripened Indian cottage cheese", True, bowl_g=120),
    _item("Soya Chunks", "Protein", 345, 52.0, 33.0, 0.5, 13.0, 50, "50 g dry", "Defatted soy flour textured protein chunks (dry)", True, cup_g=50),
    _item("Chickpeas", "Protein", 164, 8.9, 27.4, 2.6, 7.6, 150, "1 cup boiled (150 g)", "Boiled Kabuli chana without added oil", True, cup_g=150, bowl_g=150),
    _item("Black Channa", "Protein", 158, 8.6, 26.2, 2.5, 8.4, 150, "1 cup boiled (150 g)", "Boiled Kala chana (desi black chickpeas)", True, cup_g=150, bowl_g=150),
    _item("Green Gram", "Protein", 105, 7.0, 19.2, 0.4, 7.6, 150, "1 cup boiled (150 g)", "Boiled whole green moong beans", True, cup_g=150, bowl_g=150),
    _item("Boiled Peanuts", "Protein", 318, 13.5, 21.3, 22.0, 8.8, 50, "1 handful (50 g)", "Salted water-boiled whole groundnuts", True, cup_g=100),
    _item("Milk", "Protein", 60, 3.2, 4.8, 3.0, 0.0, 250, "1 glass (250 ml)", "Pasteurized toned cow/buffalo milk", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Curd", "Protein", 65, 3.7, 4.7, 3.3, 0.0, 150, "1 bowl (150 g)", "Homemade plain set dairy dahi", True, cup_g=200, bowl_g=150),
    _item("Greek Yogurt", "Protein", 65, 10.6, 3.5, 0.9, 0.0, 170, "1 cup (170 g)", "Strained low-fat plain Greek yogurt", True, cup_g=170, bowl_g=170),
    _item("Egg Whites", "Protein", 52, 10.9, 0.7, 0.2, 0.0, 100, "3 whites (100 g)", "Boiled or cooked egg albumen", False, piece_label="3 egg whites (100 g)", serving_unit="pieces", unit_type="count", reference_quantity=3),
    _item("Egg Bhurji", "Protein", 172, 11.4, 3.4, 12.6, 0.6, 120, "1 bowl (120 g)", "Indian spiced scrambled eggs with onion & tomato", False, bowl_g=120),
    _item("Tandoori Chicken", "Protein", 186, 26.5, 2.2, 7.8, 0.2, 160, "2 pieces (160 g)", "Yogurt-spiced clay-oven roasted chicken", False, piece_label="2 pieces (160 g)", serving_unit="pieces", unit_type="count", reference_quantity=2),
    _item("Grilled Salmon", "Protein", 206, 22.1, 0.0, 12.4, 0.0, 140, "1 fillet (140 g)", "Oven-baked Atlantic salmon fillet", False, piece_label="1 fillet (140 g)"),
    _item("Tofu", "Protein", 76, 8.1, 1.9, 4.8, 0.3, 100, "100 g", "Firm soy bean curd", True),
    _item("Sprouted Moong", "Protein", 30, 3.0, 5.9, 0.2, 1.8, 100, "1 cup (100 g)", "Fresh raw sprouted green gram", True, cup_g=100, bowl_g=100),
    _item("Whey Protein Shake", "Protein", 385, 78.0, 7.5, 4.5, 1.0, 32, "1 scoop (32 g)", "Dry whey protein concentrate/isolate powder", True, piece_label="1 scoop (32 g)"),
    _item("Low-Fat Paneer", "Protein", 168, 20.0, 3.5, 8.2, 0.0, 100, "100 g", "Skim-milk cottage cheese", True),

    # ==================== E. FRUITS ====================
    _item("Apple", "Fruits", 52, 0.3, 13.8, 0.2, 2.4, 182, "1 medium (182 g)", "Fresh raw whole apple with skin", True, piece_label="1 medium (182 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Banana", "Fruits", 89, 1.1, 22.8, 0.3, 2.6, 118, "1 medium (118 g)", "Ripe peeled Robusta/Cavendish banana", True, piece_label="1 medium (118 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Orange", "Fruits", 47, 0.9, 11.8, 0.1, 2.4, 131, "1 medium (131 g)", "Fresh peeled sweet orange segments", True, piece_label="1 medium (131 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Mango", "Fruits", 60, 0.8, 15.0, 0.4, 1.6, 165, "1 cup (165 g)", "Ripe Alphonso/Banganapalli mango cubes", True, cup_g=165, bowl_g=165),
    _item("Papaya", "Fruits", 43, 0.5, 10.8, 0.3, 1.7, 145, "1 cup (145 g)", "Fresh ripe papaya cubes", True, cup_g=145, bowl_g=145),
    _item("Watermelon", "Fruits", 30, 0.6, 7.6, 0.2, 0.4, 152, "1 cup (152 g)", "Fresh diced seedless watermelon", True, cup_g=152, bowl_g=200),
    _item("Grapes", "Fruits", 69, 0.7, 18.1, 0.2, 0.9, 150, "1 cup (150 g)", "Fresh green or black seedless grapes", True, cup_g=150, bowl_g=150),
    _item("Guava", "Fruits", 68, 2.6, 14.3, 1.0, 5.4, 110, "1 medium (110 g)", "Fresh whole Indian guava", True, piece_label="1 medium (110 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Pomegranate", "Fruits", 83, 1.7, 18.7, 1.2, 4.0, 150, "1 cup arils (150 g)", "Fresh pomegranate seeds/arils", True, cup_g=150, bowl_g=150),
    _item("Pineapple", "Fruits", 50, 0.5, 13.1, 0.1, 1.4, 165, "1 cup (165 g)", "Fresh diced pineapple chunks", True, cup_g=165),
    _item("Kiwi", "Fruits", 61, 1.1, 14.7, 0.5, 3.0, 75, "1 medium (75 g)", "Peeled fresh green kiwi fruit", True, piece_label="1 medium (75 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Strawberries", "Fruits", 32, 0.7, 7.7, 0.3, 2.0, 150, "1 cup (150 g)", "Fresh whole strawberries", True, cup_g=150),
    _item("Pear", "Fruits", 57, 0.4, 15.2, 0.1, 3.1, 178, "1 medium (178 g)", "Fresh whole pear", True, piece_label="1 medium (178 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Chikoo (Sapota)", "Fruits", 83, 0.4, 20.0, 1.1, 5.3, 100, "1 medium (100 g)", "Ripe peeled sapodilla fruit", True, piece_label="1 medium (100 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),

    # ==================== F. VEGETABLES ====================
    _item("Carrot", "Vegetables", 41, 0.9, 9.6, 0.2, 2.8, 100, "1 medium (100 g)", "Raw or lightly steamed red/orange carrot", True, piece_label="1 medium (100 g)", cup_g=128),
    _item("Beans", "Vegetables", 31, 1.8, 7.0, 0.2, 2.7, 100, "1 cup (100 g)", "Fresh chopped green French beans", True, cup_g=100),
    _item("Broccoli", "Vegetables", 34, 2.8, 6.6, 0.4, 2.6, 150, "1 bowl (150 g)", "Steamed green broccoli florets", True, cup_g=90, bowl_g=150),
    _item("Spinach", "Vegetables", 23, 2.9, 3.6, 0.4, 2.2, 100, "1 bunch (100 g)", "Fresh raw or blanched palak leaves", True, cup_g=30),
    _item("Tomato", "Vegetables", 18, 0.9, 3.9, 0.2, 1.2, 120, "1 medium (120 g)", "Fresh ripe red tomato", True, piece_label="1 medium (120 g)"),
    _item("Cucumber", "Vegetables", 15, 0.7, 3.6, 0.1, 0.5, 150, "1 medium (150 g)", "Fresh raw sliced cucumber", True, piece_label="1 medium (150 g)"),
    _item("Potato", "Vegetables", 77, 2.0, 17.5, 0.1, 2.2, 150, "1 medium (150 g)", "Boiled skinless potato without oil", True, piece_label="1 medium (150 g)"),
    _item("Beetroot", "Vegetables", 43, 1.6, 9.6, 0.2, 2.8, 100, "1 medium (100 g)", "Boiled or raw red beetroot", True, piece_label="1 medium (100 g)"),
    _item("Cabbage", "Vegetables", 25, 1.3, 5.8, 0.1, 2.5, 100, "1 cup shredded (100 g)", "Fresh shredded green cabbage", True, cup_g=90),
    _item("Cauliflower", "Vegetables", 25, 1.9, 5.0, 0.3, 2.0, 100, "1 cup florets (100 g)", "Steamed or raw gobi florets", True, cup_g=100),
    _item("Sweet Potato", "Vegetables", 86, 1.6, 20.1, 0.1, 3.0, 130, "1 medium (130 g)", "Roasted or boiled shakarkandi", True, piece_label="1 medium (130 g)"),
    _item("Green Peas", "Vegetables", 81, 5.4, 14.5, 0.4, 5.7, 100, "1 cup (100 g)", "Boiled fresh or frozen green peas", True, cup_g=145),
    _item("Capsicum", "Vegetables", 26, 1.0, 6.0, 0.2, 2.1, 120, "1 medium (120 g)", "Fresh green/red bell pepper", True, piece_label="1 medium (120 g)"),
    _item("Bottle Gourd (Lauki)", "Vegetables", 14, 0.6, 3.4, 0.0, 0.5, 150, "1 cup cooked (150 g)", "Steamed diced bottle gourd", True, cup_g=150),
    _item("Okra (Bhindi)", "Vegetables", 33, 1.9, 7.5, 0.2, 3.2, 100, "1 cup (100 g)", "Fresh trimmed raw ladies finger", True, cup_g=100),
    _item("Onion", "Vegetables", 40, 1.1, 9.3, 0.1, 1.7, 110, "1 medium (110 g)", "Raw peeled red onion", True, piece_label="1 medium (110 g)"),

    # ==================== G. SNACKS & OTHER STAPLES ====================
    _item("Sundal", "Snacks", 138, 7.6, 21.0, 2.6, 6.2, 120, "1 bowl (120 g)", "Tempered boiled chickpeas/peas with grated coconut", True, bowl_g=120),
    _item("Samosa", "Snacks", 262, 4.8, 30.5, 13.5, 2.6, 85, "1 piece (85 g)", "Deep-fried pastry stuffed with spiced potato & peas", True, piece_label="1 piece (85 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Vada", "Snacks", 268, 7.8, 29.0, 13.4, 3.2, 65, "1 piece (65 g)", "Crispy deep-fried lentil fritter", True, piece_label="1 piece (65 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Bajji", "Snacks", 245, 5.2, 27.0, 12.8, 2.4, 70, "2 pieces (70 g)", "Gram-flour battered deep-fried vegetable fritters", True, piece_label="2 pieces (70 g)", serving_unit="pieces", unit_type="count", reference_quantity=2),
    _item("Bonda", "Snacks", 252, 5.0, 28.5, 13.0, 2.5, 75, "2 pieces (75 g)", "Deep-fried spiced potato balls in besan batter", True, piece_label="2 pieces (75 g)", serving_unit="pieces", unit_type="count", reference_quantity=2),
    _item("Pakoda", "Snacks", 295, 6.4, 29.0, 17.2, 3.0, 100, "1 plate (100 g)", "Crispy besan-battered onion and vegetable fritters", True, plate_g=100),
    _item("Biscuits", "Snacks", 455, 6.8, 73.0, 14.5, 2.2, 30, "4 biscuits (30 g)", "Standard sweet wheat tea biscuits (Marie/digestive)", True, piece_label="4 pieces (30 g)", serving_unit="pieces", unit_type="count", reference_quantity=4),
    _item("Popcorn", "Snacks", 412, 11.0, 68.0, 10.5, 12.5, 30, "1 bowl (30 g)", "Lightly salted popped corn with minimal oil", True, bowl_g=30),
    _item("Sandwich", "Snacks", 215, 7.2, 28.5, 7.8, 3.1, 140, "1 sandwich (140 g)", "2-slice vegetable & light butter/cheese sandwich", True, piece_label="1 piece (140 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Bread", "Snacks", 265, 8.8, 49.0, 3.2, 3.8, 30, "1 slice (30 g)", "Soft sliced bakery wheat or white bread", True, piece_label="1 slice (30 g)", serving_unit="slices", unit_type="count", reference_quantity=1),
    _item("Whole Wheat Toast", "Snacks", 252, 10.5, 44.0, 3.6, 6.8, 35, "1 slice (35 g)", "Toasted whole-wheat bread slice", True, piece_label="1 slice (35 g)", serving_unit="slices", unit_type="count", reference_quantity=1),
    _item("Peanut Butter", "Snacks", 588, 25.1, 20.0, 50.4, 6.0, 32, "2 tbsp (32 g)", "Smooth or crunchy roasted groundnut spread", True, bowl_g=50),
    _item("Oats", "Snacks", 379, 13.2, 67.7, 6.5, 10.1, 50, "1 bowl dry (50 g)", "Quick-cooking whole oats (dry base weight)", True, cup_g=80, bowl_g=50),
    _item("Almonds", "Snacks", 579, 21.2, 21.6, 49.9, 12.5, 28, "28 g", "Raw whole natural almonds", True),
    _item("Cashews", "Snacks", 553, 18.2, 30.2, 43.8, 3.3, 28, "28 g", "Whole shelled raw or lightly toasted cashews", True),
    _item("Roasted Peanuts", "Snacks", 585, 24.4, 21.5, 49.7, 8.4, 28, "1 handful (28 g)", "Dry-roasted shelled peanuts", True, piece_label="1 handful (28 g)"),
    _item("Murukku", "Snacks", 488, 7.5, 62.0, 23.0, 3.4, 30, "1 piece (30 g)", "Deep-fried rice & urad flour spiral snack", True, piece_label="1 piece (30 g)", serving_unit="pieces", unit_type="count", reference_quantity=1),
    _item("Dhokla", "Snacks", 152, 5.8, 25.0, 3.2, 2.1, 100, "3 pieces (100 g)", "Steamed fermented gram-flour spongy squares", True, piece_label="3 pieces (100 g)", serving_unit="pieces", unit_type="count", reference_quantity=3),
    _item("Poha", "Snacks", 132, 2.7, 23.5, 3.1, 1.8, 160, "1 bowl (160 g)", "Tempered flattened rice with peanuts & peas", True, bowl_g=160),
    _item("Roasted Makhana", "Snacks", 365, 9.7, 76.9, 1.5, 7.5, 30, "1 bowl (30 g)", "Dry-roasted fox nuts with light ghee & salt", True, bowl_g=30),
    _item("Roasted Almonds", "Snacks", 586, 21.4, 21.4, 50.7, 12.5, 28, "28 g", "Dry-roasted whole California/Indian almonds", True),
    _item("Sprouts Chaat", "Snacks", 82, 5.4, 13.8, 0.6, 3.4, 150, "1 bowl (150 g)", "Boiled sprouts tossed with onion, tomato & lemon", True, bowl_g=150),
    _item("Cooking Oil", "Snacks", 884, 0.0, 0.0, 100.0, 0.0, 13.8, "15 ml (1 tbsp)", "Refined vegetable, sunflower, or groundnut cooking oil", True, serving_unit="ml", unit_type="volume", reference_quantity=15),

    # ==================== H. BEVERAGES ====================
    _item("Tea", "Beverages", 42, 1.4, 6.2, 1.2, 0.0, 150, "1 cup (150 ml)", "Indian milk chai with moderate sugar (1 tsp)", True, cup_g=150, serving_unit="ml", unit_type="volume", reference_quantity=150),
    _item("Coffee", "Beverages", 48, 1.6, 6.8, 1.5, 0.0, 150, "1 cup (150 ml)", "Instant milk coffee with moderate sugar", True, cup_g=150, serving_unit="ml", unit_type="volume", reference_quantity=150),
    _item("Filter Coffee", "Beverages", 54, 1.8, 7.2, 1.9, 0.0, 150, "1 cup (150 ml)", "South Indian decoction coffee with whole milk & sugar", True, cup_g=150, serving_unit="ml", unit_type="volume", reference_quantity=150),
    _item("Toned Milk", "Beverages", 58, 3.1, 4.8, 3.0, 0.0, 250, "1 glass (250 ml)", "Unsweetened warm or chilled toned milk", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Buttermilk", "Beverages", 22, 1.2, 2.0, 1.0, 0.0, 250, "1 glass (250 ml)", "Spiced churned diluted curd (chaas/neer mor)", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Fresh Orange Juice", "Beverages", 45, 0.7, 10.4, 0.2, 0.2, 250, "1 glass (250 ml)", "Freshly squeezed orange juice, no added sugar", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Tender Coconut Water", "Beverages", 19, 0.7, 3.7, 0.2, 1.1, 250, "1 glass (250 ml)", "Natural unflavored green coconut water", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Lemon Juice", "Beverages", 28, 0.1, 7.2, 0.0, 0.1, 250, "1 glass (250 ml)", "Fresh lime water with light sugar (nimbu pani)", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Green Tea", "Beverages", 1, 0.0, 0.2, 0.0, 0.0, 200, "1 cup (200 ml)", "Brewed unsweetened green tea leaves", True, cup_g=200, serving_unit="ml", unit_type="volume", reference_quantity=200),
    _item("Black Coffee", "Beverages", 2, 0.1, 0.0, 0.0, 0.0, 200, "1 cup (200 ml)", "Brewed unsweetened black coffee", True, cup_g=200, serving_unit="ml", unit_type="volume", reference_quantity=200),
    _item("Sweet Lassi", "Beverages", 84, 2.8, 12.2, 2.6, 0.0, 250, "1 glass (250 ml)", "Blended yogurt drink with sugar", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Mango Lassi", "Beverages", 92, 2.5, 14.8, 2.4, 0.4, 250, "1 glass (250 ml)", "Yogurt blended with mango pulp & light sugar", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Badam Milk", "Beverages", 78, 3.2, 9.2, 3.2, 0.4, 250, "1 glass (250 ml)", "Milk simmered with ground almonds, saffron & sugar", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
    _item("Ragi Malt", "Beverages", 56, 1.8, 10.2, 0.8, 1.2, 250, "1 glass (250 ml)", "Finger millet porridge drink with diluted milk", True, cup_g=250, serving_unit="ml", unit_type="volume", reference_quantity=250),
]

