
from uuid import uuid4
import math
import re

from backend.menu_service import (
    get_all_meals,
    get_meal_by_id,
)


# =========================================================
# CONFIGURATION
# =========================================================

MAX_QUANTITY = 10

# Each customer has an independent shopping cart.
# Note: carts are currently stored in memory.
# They will reset if the API process restarts.
_orders = {
    "default": []
}


# =========================================================
# 1. GET CUSTOMER ORDER
# =========================================================

def get_order(session_id="default"):
    """Get or create a customer's order."""

    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Invalid session_id")

    session_id = session_id.strip()

    if session_id not in _orders:
        _orders[session_id] = []

    return _orders[session_id]


# =========================================================
# 2. VALIDATE QUANTITY
# =========================================================

def _validate_quantity(quantity):
    """Accept only whole-number quantities from 1 to MAX_QUANTITY."""

    if isinstance(quantity, bool):
        return False

    if isinstance(quantity, int):
        parsed_quantity = quantity

    elif isinstance(quantity, float):
        if not math.isfinite(quantity) or not quantity.is_integer():
            return False

        parsed_quantity = int(quantity)

    elif isinstance(quantity, str):
        quantity = quantity.strip()

        if not re.fullmatch(r"\d+", quantity):
            return False

        parsed_quantity = int(quantity)

    else:
        return False

    return 1 <= parsed_quantity <= MAX_QUANTITY


# =========================================================
# 3. VALIDATE PRICE
# =========================================================

def _safe_price(value):
    """Convert a price to a valid non-negative float."""

    try:
        price = float(value)
    except (ValueError, TypeError):
        return None

    if not math.isfinite(price) or price < 0:
        return None

    return round(price, 2)


# =========================================================
# 4. FIND MEAL
# =========================================================

def _find_meal(meal_name=None, meal_id=None, category=None):
    """
    Find a meal using its database ID or exact name.

    meal_id:
        Safest option, especially when meal names are duplicated.

    meal_name:
        Accepted only when it identifies one unique meal.
        If multiple meals have the same name, category is required
        to distinguish them.
    """

    # Prefer database ID whenever supplied.
    if meal_id is not None:

        if isinstance(meal_id, bool):
            return None

        try:
            parsed_id = int(meal_id)
        except (ValueError, TypeError):
            return None

        if parsed_id <= 0:
            return None

        try:
            meal = get_meal_by_id(parsed_id)
        except Exception:
            return None

        if not meal:
            return None

        # If category was also supplied, verify it.
        if category is not None:
            meal_category = str(meal.get("category", "")).strip()

            if meal_category.casefold() != str(category).strip().casefold():
                return None

        return meal

    # Name-based lookup.
    if not isinstance(meal_name, str) or not meal_name.strip():
        return None

    target_name = meal_name.strip().casefold()

    try:
        all_meals = get_all_meals()
    except Exception:
        return None

    if not isinstance(all_meals, list):
        return None

    matches = [
        meal for meal in all_meals
        if isinstance(meal, dict)
        and str(meal.get("name", "")).strip().casefold() == target_name
    ]

    # Optional category disambiguation.
    if category is not None:
        target_category = str(category).strip().casefold()

        matches = [
            meal for meal in matches
            if str(meal.get("category", "")).strip().casefold()
            == target_category
        ]

    # Do not silently select the first duplicate meal.
    if len(matches) != 1:
        return None

    return matches[0]


# =========================================================
# 5. FIND SELECTED VARIANT
# =========================================================

def _get_selected_variant(meal, variant=None):
    """
    Find a valid price variant from the database.

    If no variant is supplied:
    - Use Standard if available.
    - Otherwise use the only available variant.
    - If multiple variants exist, require customer selection.
    """

    prices = meal.get("prices", [])

    if not isinstance(prices, list) or not prices:
        return None

    # Customer explicitly selected a variant.
    if variant is not None:

        if not isinstance(variant, str) or not variant.strip():
            return None

        target = variant.strip().casefold()

        for price_data in prices:

            if not isinstance(price_data, dict):
                continue

            database_variant = str(
                price_data.get("variant", "")
            ).strip()

            if database_variant.casefold() != target:
                continue

            valid_price = _safe_price(
                price_data.get("price")
            )

            if valid_price is None:
                return None

            return {
                "variant": database_variant,
                "price": valid_price
            }

        return None

    # Automatically select Standard when available.
    standard = next(
        (
            price_data for price_data in prices
            if isinstance(price_data, dict)
            and str(price_data.get("variant", "")).strip().casefold()
            == "standard"
        ),
        None
    )

    if standard is not None:

        valid_price = _safe_price(
            standard.get("price")
        )

        if valid_price is None:
            return None

        return {
            "variant": str(standard["variant"]).strip(),
            "price": valid_price
        }

    # Automatically select when there is only one variant.
    if len(prices) == 1:

        only_variant = prices[0]

        if not isinstance(only_variant, dict):
            return None

        valid_price = _safe_price(
            only_variant.get("price")
        )

        if valid_price is None:
            return None

        return {
            "variant": str(
                only_variant.get("variant", "")
            ).strip(),
            "price": valid_price
        }

    # Multiple variants require customer selection.
    return None


# =========================================================
# 6. VALIDATE ADDONS
# =========================================================

def _get_selected_addons(meal, addon_ids=None):
    """Validate that selected addon IDs belong to this meal."""

    if addon_ids is None:
        addon_ids = []

    if not isinstance(addon_ids, (list, tuple, set)):
        return None

    available_addons = meal.get("addons", [])

    if not isinstance(available_addons, list):
        return None

    selected_ids = set()

    for addon_id in addon_ids:

        if isinstance(addon_id, bool):
            return None

        try:
            parsed_id = int(addon_id)
        except (ValueError, TypeError):
            return None

        if parsed_id <= 0:
            return None

        selected_ids.add(parsed_id)

    selected_addons = []

    for addon_id in selected_ids:

        matching_addon = next(
            (
                addon for addon in available_addons
                if isinstance(addon, dict)
                and str(addon.get("id")) == str(addon_id)
            ),
            None
        )

        # Add-on does not belong to the selected meal.
        if matching_addon is None:
            return None

        extra_price = _safe_price(
            matching_addon.get("extra_price")
        )

        if extra_price is None:
            return None

        selected_addons.append({
            "id": addon_id,
            "name": str(matching_addon.get("name", "")),
            "extra_price": extra_price
        })

    selected_addons.sort(key=lambda addon: addon["id"])

    return selected_addons


# =========================================================
# 7. ADD MEAL TO ORDER
# =========================================================

def add_meal_to_order(
    meal_name=None,
    quantity=1,
    session_id="default",
    variant=None,
    addon_ids=None,
    meal_id=None,
    category=None
):
    """
    Add a customized meal to a customer's cart.

    Use meal_id whenever possible.

    meal_name:
        Supports existing API calls.

    meal_id:
        Identifies the exact database meal and avoids duplicate-name
        problems.

    category:
        Can distinguish meals with the same name.

    Returns:
        Cart item dictionary on success.
        None if validation fails.
    """

    # Validate quantity.
    if not _validate_quantity(quantity):
        return None

    quantity = int(quantity)

    # Validate session.
    if not isinstance(session_id, str) or not session_id.strip():
        return None

    session_id = session_id.strip()

    # Find exact meal.
    meal = _find_meal(
        meal_name=meal_name,
        meal_id=meal_id,
        category=category
    )

    if not meal:
        return None

    # Check availability.
    if not meal.get("is_available", False):
        return None

    # Select valid variant.
    selected_variant = _get_selected_variant(
        meal,
        variant
    )

    if selected_variant is None:
        return None

    # Validate add-ons.
    selected_addons = _get_selected_addons(
        meal,
        addon_ids
    )

    if selected_addons is None:
        return None

    # Calculate prices.
    base_price = selected_variant["price"]

    addons_total = round(
        sum(addon["extra_price"] for addon in selected_addons),
        2
    )

    unit_total = round(
        base_price + addons_total,
        2
    )

    # Get customer's cart.
    customer_order = get_order(session_id)

    # Check whether an identical customized item already exists.
    for item in customer_order:

        same_meal = item["id"] == meal["id"]

        same_variant = (
            item["selected_variant"]
            == selected_variant["variant"]
        )

        existing_addon_ids = sorted(
            addon["id"]
            for addon in item["selected_addons"]
        )

        new_addon_ids = sorted(
            addon["id"]
            for addon in selected_addons
        )

        same_addons = (
            existing_addon_ids == new_addon_ids
        )

        if same_meal and same_variant and same_addons:

            new_quantity = item["quantity"] + quantity

            if new_quantity > MAX_QUANTITY:
                return None

            item["quantity"] = new_quantity

            item["line_total"] = round(
                item["unit_total"] * new_quantity,
                2
            )

            return item

    # Create a new independent cart line.
    new_item = {
        "cart_item_id": str(uuid4()),

        "id": meal["id"],
        "name": meal["name"],
        "category": meal["category"],

        "selected_variant": selected_variant["variant"],

        "base_price": base_price,

        "selected_addons": selected_addons,
        "addons_total": addons_total,

        "unit_total": unit_total,

        # Compatibility with older API code.
        "price": unit_total,

        "quantity": quantity,

        "line_total": round(
            unit_total * quantity,
            2
        )
    }

    customer_order.append(new_item)

    return new_item


# =========================================================
# 8. CALCULATE ORDER TOTAL
# =========================================================

def calculate_total(session_id="default"):
    """Calculate the total for a specific customer's order."""

    customer_order = get_order(session_id)

    total = sum(
        item["line_total"]
        for item in customer_order
    )

    total = round(total, 2)

    print(f"ORDER FOR SESSION {session_id}: {customer_order}")
    print(f"TOTAL: {total}")

    return total


# =========================================================
# 9. UPDATE ITEM QUANTITY
# =========================================================

def update_order_item_quantity(
    cart_item_id,
    quantity,
    session_id="default"
):
    """Update the quantity of a specific cart line."""

    if not _validate_quantity(quantity):
        return None

    quantity = int(quantity)

    customer_order = get_order(session_id)

    for item in customer_order:

        if item["cart_item_id"] == str(cart_item_id):

            item["quantity"] = quantity

            item["line_total"] = round(
                item["unit_total"] * quantity,
                2
            )

            return item

    return None


# =========================================================
# 10. REMOVE ITEM FROM ORDER
# =========================================================

def remove_order_item(
    cart_item_id,
    session_id="default"
):
    """Remove a specific cart line from a customer's order."""

    customer_order = get_order(session_id)

    for index, item in enumerate(customer_order):

        if item["cart_item_id"] == str(cart_item_id):

            return customer_order.pop(index)

    return None


# =========================================================
# 11. CLEAR CUSTOMER ORDER
# =========================================================

def clear_order(session_id="default"):
    """Clear only the specified customer's order."""

    get_order(session_id).clear()

    return True
