
from sqlalchemy import text
from backend.db import engine


# =====================================================
# ADD DELIVERY ADDRESS
# =====================================================

def add_delivery_address(
    customer_id,
    governorate,
    city,
    street_address,
    building_details=None,
    landmark=None,
    is_default=False
):
    """Add a delivery address for an existing customer."""

    with engine.begin() as connection:

        # Verify customer exists
        customer = connection.execute(
            text("""
                SELECT id
                FROM customers
                WHERE id = :customer_id
            """),
            {"customer_id": customer_id}
        ).fetchone()

        if not customer:
            return None

        # Reset previous default address
        if is_default:
            connection.execute(
                text("""
                    UPDATE delivery_addresses
                    SET is_default = 0
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id}
            )

        # Insert new address
        result = connection.execute(
            text("""
                INSERT INTO delivery_addresses (
                    customer_id,
                    governorate,
                    city,
                    street_address,
                    building_details,
                    landmark,
                    is_default
                )
                VALUES (
                    :customer_id,
                    :governorate,
                    :city,
                    :street_address,
                    :building_details,
                    :landmark,
                    :is_default
                )
            """),
            {
                "customer_id": customer_id,
                "governorate": governorate,
                "city": city,
                "street_address": street_address,
                "building_details": building_details,
                "landmark": landmark,
                "is_default": is_default
            }
        )

        address_id = result.lastrowid

    # Retrieve after transaction commit
    return get_delivery_address(customer_id, address_id)


# =====================================================
# GET ALL CUSTOMER ADDRESSES
# =====================================================

def get_delivery_addresses(customer_id):
    """Get all addresses belonging to a customer."""

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT *
                FROM delivery_addresses
                WHERE customer_id = :customer_id
                ORDER BY is_default DESC, id DESC
            """),
            {"customer_id": customer_id}
        )

        return [
            dict(row)
            for row in result.mappings().all()
        ]


# =====================================================
# GET ONE CUSTOMER ADDRESS
# =====================================================

def get_delivery_address(customer_id, address_id):
    """Get an address only if it belongs to the customer."""

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT *
                FROM delivery_addresses
                WHERE id = :address_id
                AND customer_id = :customer_id
            """),
            {
                "address_id": address_id,
                "customer_id": customer_id
            }
        )

        row = result.mappings().first()

        return dict(row) if row else None


# =====================================================
# UPDATE DELIVERY ADDRESS
# =====================================================

def update_delivery_address(
    customer_id,
    address_id,
    governorate=None,
    city=None,
    street_address=None,
    building_details=None,
    landmark=None
):
    """Update an address belonging to the specified customer."""

    fields = {
        "governorate": governorate,
        "city": city,
        "street_address": street_address,
        "building_details": building_details,
        "landmark": landmark
    }

    updates = {
        key: value
        for key, value in fields.items()
        if value is not None
    }

    if not updates:
        return get_delivery_address(customer_id, address_id)

    set_clause = ", ".join(
        f"{column} = :{column}"
        for column in updates
    )

    updates["customer_id"] = customer_id
    updates["address_id"] = address_id

    with engine.begin() as connection:

        result = connection.execute(
            text(f"""
                UPDATE delivery_addresses
                SET {set_clause}
                WHERE id = :address_id
                AND customer_id = :customer_id
            """),
            updates
        )

        if result.rowcount == 0:
            return None

    return get_delivery_address(customer_id, address_id)


# =====================================================
# SET DEFAULT DELIVERY ADDRESS
# =====================================================

def set_default_delivery_address(customer_id, address_id):
    """Set a customer's address as the default address."""

    with engine.begin() as connection:

        address = connection.execute(
            text("""
                SELECT id
                FROM delivery_addresses
                WHERE id = :address_id
                AND customer_id = :customer_id
            """),
            {
                "address_id": address_id,
                "customer_id": customer_id
            }
        ).fetchone()

        if not address:
            return False

        # Remove previous default
        connection.execute(
            text("""
                UPDATE delivery_addresses
                SET is_default = 0
                WHERE customer_id = :customer_id
            """),
            {"customer_id": customer_id}
        )

        # Set new default
        connection.execute(
            text("""
                UPDATE delivery_addresses
                SET is_default = 1
                WHERE id = :address_id
                AND customer_id = :customer_id
            """),
            {
                "address_id": address_id,
                "customer_id": customer_id
            }
        )

    return True


# =====================================================
# DELETE DELIVERY ADDRESS
# =====================================================

def delete_delivery_address(customer_id, address_id):
    """Delete an address only if it belongs to the customer."""

    with engine.begin() as connection:

        result = connection.execute(
            text("""
                DELETE FROM delivery_addresses
                WHERE id = :address_id
                AND customer_id = :customer_id
            """),
            {
                "address_id": address_id,
                "customer_id": customer_id
            }
        )

        return result.rowcount > 0
