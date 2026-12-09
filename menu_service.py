
from sqlalchemy import text
from backend.db import engine


# =========================================================
# 1. GET ALL CATEGORIES
# =========================================================

def get_all_categories():
    """Return all menu categories from the database."""

    query = text("""
        SELECT
            id,
            name
        FROM menu_categories
        ORDER BY name
    """)

    with engine.connect() as connection:
        categories = connection.execute(
            query
        ).mappings().all()

    return [
        {
            "id": category["id"],
            "name": category["name"]
        }
        for category in categories
    ]


# =========================================================
# 2. GET ALL MEALS
# =========================================================

def get_all_meals():
    """Return all menu items with prices, variants, and addons."""

    meals_query = text("""
        SELECT
            mi.id,
            mi.category_id,
            mi.name,
            mi.description,
            mi.is_available,
            mc.name AS category
        FROM menu_items mi
        JOIN menu_categories mc
            ON mi.category_id = mc.id
        ORDER BY mc.name, mi.name
    """)

    prices_query = text("""
        SELECT
            item_id,
            variant,
            price
        FROM menu_item_prices
        ORDER BY item_id, price
    """)

    addons_query = text("""
        SELECT
            id,
            item_id,
            name,
            extra_price
        FROM menu_item_addons
        ORDER BY item_id, name
    """)

    with engine.connect() as connection:
        meals = connection.execute(
            meals_query
        ).mappings().all()

        prices = connection.execute(
            prices_query
        ).mappings().all()

        addons = connection.execute(
            addons_query
        ).mappings().all()

    # Group prices by meal ID
    prices_by_item = {}

    for price in prices:
        item_id = price["item_id"]

        prices_by_item.setdefault(item_id, []).append({
            "variant": price["variant"],
            "price": float(price["price"])
        })

    # Group addons by meal ID
    addons_by_item = {}

    for addon in addons:
        item_id = addon["item_id"]

        addons_by_item.setdefault(item_id, []).append({
            "id": addon["id"],
            "name": addon["name"],
            "extra_price": float(addon["extra_price"])
        })

    result = []

    for meal in meals:
        meal_id = meal["id"]

        meal_prices = prices_by_item.get(meal_id, [])

        # Prefer Standard price
        standard_price = next(
            (
                p["price"]
                for p in meal_prices
                if (p["variant"] or "").strip().lower() == "standard"
            ),
            None
        )

        # Otherwise use the lowest available variant price
        if standard_price is not None:
            main_price = standard_price
        elif meal_prices:
            main_price = min(
                p["price"] for p in meal_prices
            )
        else:
            main_price = None

        result.append({
            "id": meal_id,
            "category_id": meal["category_id"],
            "name": meal["name"],
            "description": meal["description"],
            "category": meal["category"],
            "price": main_price,
            "prices": meal_prices,
            "addons": addons_by_item.get(meal_id, []),
            "is_available": bool(meal["is_available"])
        })

    return result


# =========================================================
# 3. GET MEALS BY CATEGORY
# =========================================================

def get_meals_by_category(category, available_only=False):
    """
    Return meals belonging to a category.

    category can be:
    - Category ID
    - Category name

    available_only=True returns available meals only.
    """

    if category is None:
        return []

    meals = get_all_meals()

    if isinstance(category, int):
        filtered_meals = [
            meal for meal in meals
            if meal["category_id"] == category
        ]

    elif isinstance(category, str):
        target = category.strip().casefold()

        if not target:
            return []

        filtered_meals = [
            meal for meal in meals
            if meal["category"].strip().casefold() == target
        ]

    else:
        return []

    if available_only:
        filtered_meals = [
            meal for meal in filtered_meals
            if meal["is_available"]
        ]

    return filtered_meals


# =========================================================
# 4. GET MEAL BY ID
# =========================================================

def get_meal_by_id(meal_id):
    """Find a meal using its database ID."""

    if meal_id is None:
        return None

    try:
        target_id = int(meal_id)
    except (ValueError, TypeError):
        return None

    meals = get_all_meals()

    for meal in meals:
        if meal["id"] == target_id:
            return meal

    return None


# =========================================================
# 5. GET MEAL BY NAME
# =========================================================

def get_meal_by_name(meal_name):
    """Find a menu item by its exact name, ignoring letter case."""

    if not isinstance(meal_name, str) or not meal_name.strip():
        return None

    target_name = meal_name.strip().casefold()

    meals = get_all_meals()

    for meal in meals:
        if meal["name"].strip().casefold() == target_name:
            return meal

    return None
