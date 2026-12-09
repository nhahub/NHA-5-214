
from decimal import Decimal, InvalidOperation
from sqlalchemy import text

from backend.db import engine


# =====================================================
# CONFIGURATION
# =====================================================

VALID_ORDER_TYPES = {
    "delivery",
    "dine_in",
    "pickup"
}

VALID_ORDER_STATUSES = {
    "pending",
    "confirmed",
    "preparing",
    "ready",
    "out_for_delivery",
    "completed",
    "cancelled"
}

MAX_ITEM_QUANTITY = 99
MAX_ADDON_QUANTITY = 20
MAX_ORDER_ITEMS = 50


# =====================================================
# VALIDATION HELPERS
# =====================================================

def _validate_positive_integer(value, field_name, maximum):
    """Validate a positive integer quantity."""

    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer.")

    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be an integer.")

    if str(number) != str(value).strip():
        raise ValueError(f"{field_name} must be a valid integer.")

    if number < 1 or number > maximum:
        raise ValueError(
            f"{field_name} must be between 1 and {maximum}."
        )

    return number


def _to_money(value, field_name="Amount"):
    """Convert a value into a valid non-negative Decimal."""

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number.")

    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    return amount.quantize(Decimal("0.01"))


def _resolve_variant(connection, item_id, requested_variant):
    """
    Resolve the requested variant using database records.

    Rules:
    1. Use the requested variant if provided.
    2. Otherwise prefer Standard.
    3. Otherwise use the only available variant.
    4. If multiple variants exist, require customer clarification.
    """

    variants = connection.execute(
        text("""
            SELECT variant, price
            FROM menu_item_prices
            WHERE item_id = :item_id
            ORDER BY price
        """),
        {"item_id": item_id}
    ).mappings().all()

    if not variants:
        raise ValueError(
            f"No prices are configured for menu item {item_id}."
        )

    if requested_variant is not None:
        if not isinstance(requested_variant, str):
            raise ValueError("Invalid item variant.")

        requested_variant = requested_variant.strip()

        if not requested_variant:
            raise ValueError("Invalid item variant.")

        for variant in variants:
            if variant["variant"].casefold() == requested_variant.casefold():
                return variant["variant"], Decimal(str(variant["price"]))

        available = ", ".join(v["variant"] for v in variants)

        raise ValueError(
            f"Variant '{requested_variant}' is unavailable. "
            f"Available variants: {available}."
        )

    standard = next(
        (
            variant for variant in variants
            if variant["variant"].strip().casefold() == "standard"
        ),
        None
    )

    if standard:
        return standard["variant"], Decimal(str(standard["price"]))

    if len(variants) == 1:
        variant = variants[0]
        return variant["variant"], Decimal(str(variant["price"]))

    available = ", ".join(v["variant"] for v in variants)

    raise ValueError(
        "Please specify a variant. "
        f"Available variants: {available}."
    )


# =====================================================
# INTERNAL ORDER RETRIEVAL
# =====================================================

def _get_order_details(connection, order_id):
    """Retrieve an order with its items and addons."""

    order_row = connection.execute(
        text("""
            SELECT *
            FROM orders
            WHERE id = :order_id
        """),
        {"order_id": order_id}
    ).mappings().first()

    if not order_row:
        return None

    order = dict(order_row)

    item_rows = connection.execute(
        text("""
            SELECT
                oi.*,
                mi.name AS item_name
            FROM order_items oi
            JOIN menu_items mi
                ON mi.id = oi.menu_item_id
            WHERE oi.order_id = :order_id
            ORDER BY oi.id
        """),
        {"order_id": order_id}
    ).mappings().all()

    order["items"] = []

    for item_row in item_rows:
        item = dict(item_row)

        addon_rows = connection.execute(
            text("""
                SELECT
                    id,
                    menu_addon_id,
                    addon_name,
                    extra_price,
                    quantity
                FROM order_item_addons
                WHERE order_item_id = :order_item_id
                ORDER BY id
            """),
            {"order_item_id": item["id"]}
        ).mappings().all()

        item["addons"] = [
            dict(addon)
            for addon in addon_rows
        ]

        order["items"].append(item)

    return order


# =====================================================
# CREATE ORDER
# =====================================================

def create_order(
    customer_id,
    order_type,
    items,
    delivery_address_id=None,
    delivery_fee=0,
    customer_notes=None
):
    """
    Create an order using database menu prices.

    Expected items format:

    [
        {
            "item_id": 94,
            "quantity": 2,
            "variant": "Original",
            "addons": [
                {
                    "addon_id": 1,
                    "quantity": 1
                }
            ]
        }
    ]

    Addon quantity means quantity per meal unit.
    """

    if order_type not in VALID_ORDER_TYPES:
        raise ValueError("Invalid order type.")

    if not isinstance(items, list) or not items:
        raise ValueError("Order must contain at least one item.")

    if len(items) > MAX_ORDER_ITEMS:
        raise ValueError(
            f"An order cannot contain more than {MAX_ORDER_ITEMS} item lines."
        )

    fee = _to_money(delivery_fee, "Delivery fee")

    if order_type == "delivery":
        if delivery_address_id is None:
            raise ValueError(
                "A delivery address is required for delivery orders."
            )
    else:
        if delivery_address_id is not None:
            raise ValueError(
                "Only delivery orders can have a delivery address."
            )

        if fee != Decimal("0.00"):
            raise ValueError(
                "Delivery fee must be zero for non-delivery orders."
            )

    if customer_notes is not None:
        if not isinstance(customer_notes, str):
            raise ValueError("Customer notes must be text.")

        customer_notes = customer_notes.strip()

        if len(customer_notes) > 1000:
            raise ValueError("Customer notes are too long.")

    prepared_items = []
    subtotal = Decimal("0.00")

    with engine.begin() as connection:

        # Verify customer
        customer = connection.execute(
            text("""
                SELECT id
                FROM customers
                WHERE id = :customer_id
            """),
            {"customer_id": customer_id}
        ).fetchone()

        if not customer:
            raise ValueError("Customer does not exist.")

        # Verify delivery address ownership
        if order_type == "delivery":

            address = connection.execute(
                text("""
                    SELECT id
                    FROM delivery_addresses
                    WHERE id = :address_id
                      AND customer_id = :customer_id
                """),
                {
                    "address_id": delivery_address_id,
                    "customer_id": customer_id
                }
            ).fetchone()

            if not address:
                raise ValueError(
                    "Delivery address does not belong to this customer."
                )

        # Validate every requested item
        for requested_item in items:

            if not isinstance(requested_item, dict):
                raise ValueError(
                    "Each order item must be an object."
                )

            item_id = requested_item.get("item_id")

            if item_id is None:
                raise ValueError("Every item needs an item_id.")

            quantity = _validate_positive_integer(
                requested_item.get("quantity", 1),
                "Item quantity",
                MAX_ITEM_QUANTITY
            )

            # Verify menu item
            menu_item = connection.execute(
                text("""
                    SELECT id, name, is_available
                    FROM menu_items
                    WHERE id = :item_id
                """),
                {"item_id": item_id}
            ).mappings().first()

            if not menu_item:
                raise ValueError(
                    f"Menu item {item_id} does not exist."
                )

            if not menu_item["is_available"]:
                raise ValueError(
                    f"{menu_item['name']} is currently unavailable."
                )

            # Resolve variant and retrieve its real database price
            variant, unit_price = _resolve_variant(
                connection,
                item_id,
                requested_item.get("variant")
            )

            item_base_total = unit_price * quantity

            requested_addons = requested_item.get("addons", [])

            if not isinstance(requested_addons, list):
                raise ValueError("Addons must be a list.")

            prepared_addons = []
            addons_total = Decimal("0.00")

            for requested_addon in requested_addons:

                if not isinstance(requested_addon, dict):
                    raise ValueError(
                        "Each addon must be an object."
                    )

                addon_id = requested_addon.get("addon_id")

                if addon_id is None:
                    raise ValueError(
                        "Every addon needs an addon_id."
                    )

                addon_quantity = _validate_positive_integer(
                    requested_addon.get("quantity", 1),
                    "Addon quantity",
                    MAX_ADDON_QUANTITY
                )

                # Verify addon belongs to this exact menu item
                addon_row = connection.execute(
                    text("""
                        SELECT id, name, extra_price
                        FROM menu_item_addons
                        WHERE id = :addon_id
                          AND item_id = :item_id
                    """),
                    {
                        "addon_id": addon_id,
                        "item_id": item_id
                    }
                ).mappings().first()

                if not addon_row:
                    raise ValueError(
                        f"Addon {addon_id} does not belong "
                        f"to {menu_item['name']}."
                    )

                addon_price = Decimal(
                    str(addon_row["extra_price"])
                )

                prepared_addons.append({
                    "addon_id": addon_row["id"],
                    "name": addon_row["name"],
                    "extra_price": addon_price,
                    "quantity": addon_quantity
                })

                # Addon quantity applies to each meal unit
                addons_total += (
                    addon_price * addon_quantity * quantity
                )

            line_total = item_base_total + addons_total

            prepared_items.append({
                "item_id": menu_item["id"],
                "name": menu_item["name"],
                "variant": variant,
                "quantity": quantity,
                "unit_price": unit_price,
                "total_price": line_total,
                "addons": prepared_addons
            })

            subtotal += line_total

        subtotal = subtotal.quantize(Decimal("0.01"))
        total = (subtotal + fee).quantize(Decimal("0.01"))

        # Create order with pending status
        order_result = connection.execute(
            text("""
                INSERT INTO orders (
                    customer_id,
                    order_type,
                    status,
                    subtotal,
                    delivery_fee,
                    total,
                    delivery_address_id,
                    customer_notes
                )
                VALUES (
                    :customer_id,
                    :order_type,
                    'pending',
                    :subtotal,
                    :delivery_fee,
                    :total,
                    :delivery_address_id,
                    :customer_notes
                )
            """),
            {
                "customer_id": customer_id,
                "order_type": order_type,
                "subtotal": subtotal,
                "delivery_fee": fee,
                "total": total,
                "delivery_address_id": delivery_address_id,
                "customer_notes": customer_notes
            }
        )

        order_id = order_result.lastrowid

        # Save order items and addons
        for item in prepared_items:

            item_result = connection.execute(
                text("""
                    INSERT INTO order_items (
                        order_id,
                        menu_item_id,
                        variant,
                        quantity,
                        unit_price,
                        total_price
                    )
                    VALUES (
                        :order_id,
                        :menu_item_id,
                        :variant,
                        :quantity,
                        :unit_price,
                        :total_price
                    )
                """),
                {
                    "order_id": order_id,
                    "menu_item_id": item["item_id"],
                    "variant": item["variant"],
                    "quantity": item["quantity"],
                    "unit_price": item["unit_price"],
                    "total_price": item["total_price"]
                }
            )

            order_item_id = item_result.lastrowid

            for addon in item["addons"]:

                connection.execute(
                    text("""
                        INSERT INTO order_item_addons (
                            order_item_id,
                            menu_addon_id,
                            addon_name,
                            extra_price,
                            quantity
                        )
                        VALUES (
                            :order_item_id,
                            :menu_addon_id,
                            :addon_name,
                            :extra_price,
                            :quantity
                        )
                    """),
                    {
                        "order_item_id": order_item_id,
                        "menu_addon_id": addon["addon_id"],
                        "addon_name": addon["name"],
                        "extra_price": addon["extra_price"],
                        "quantity": addon["quantity"]
                    }
                )

    # Transaction committed successfully
    return get_order_details(order_id)


# =====================================================
# GET ORDER DETAILS
# =====================================================

def get_order_details(order_id):
    """Get one complete order."""

    with engine.connect() as connection:
        return _get_order_details(connection, order_id)


# =====================================================
# GET CUSTOMER ORDERS
# =====================================================

def get_customer_orders(customer_id):
    """Get all orders belonging to one customer."""

    with engine.connect() as connection:

        order_ids = connection.execute(
            text("""
                SELECT id
                FROM orders
                WHERE customer_id = :customer_id
                ORDER BY id DESC
            """),
            {"customer_id": customer_id}
        ).scalars().all()

        return [
            _get_order_details(connection, order_id)
            for order_id in order_ids
        ]


# =====================================================
# UPDATE ORDER STATUS
# =====================================================

def update_order_status(order_id, new_status):
    """Update the status of an existing order."""

    if new_status not in VALID_ORDER_STATUSES:
        raise ValueError("Invalid order status.")

    with engine.begin() as connection:

        result = connection.execute(
            text("""
                UPDATE orders
                SET status = :status
                WHERE id = :order_id
            """),
            {
                "order_id": order_id,
                "status": new_status
            }
        )

        if result.rowcount == 0:
            return None

    return get_order_details(order_id)
