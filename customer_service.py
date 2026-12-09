 
from sqlalchemy import text
from backend.db import engine


def get_customer_by_phone(phone):
    """
    Find a customer using their phone number.
    """
    if not phone:
        return None

    query = text("""
        SELECT id, name, phone, email
        FROM customers
        WHERE phone = :phone
        LIMIT 1
    """)

    with engine.connect() as connection:
        customer = connection.execute(
            query,
            {"phone": phone.strip()}
        ).mappings().first()

    return dict(customer) if customer else None


def create_customer(name, phone, email=None):
    """
    Create a new customer or return the existing customer.
    """
    name = name.strip() if name else ""
    phone = phone.strip() if phone else ""

    if not name:
        raise ValueError("Customer name is required.")

    if not phone:
        raise ValueError("Customer phone is required.")

    existing_customer = get_customer_by_phone(phone)

    if existing_customer:
        return existing_customer

    query = text("""
        INSERT INTO customers (name, phone, email)
        VALUES (:name, :phone, :email)
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {
                "name": name,
                "phone": phone,
                "email": email
            }
        )

        customer_id = result.lastrowid

    return {
        "id": customer_id,
        "name": name,
        "phone": phone,
        "email": email
    }


def update_customer(customer_id, name=None, email=None):
    """
    Update customer information.
    """
    updates = {}
    fields = []

    if name is not None:
        if not name.strip():
            raise ValueError("Customer name cannot be empty.")

        fields.append("name = :name")
        updates["name"] = name.strip()

    if email is not None:
        fields.append("email = :email")
        updates["email"] = email

    if not fields:
        return get_customer_by_id(customer_id)

    updates["customer_id"] = customer_id

    query = text(f"""
        UPDATE customers
        SET {", ".join(fields)}
        WHERE id = :customer_id
    """)

    with engine.begin() as connection:
        connection.execute(query, updates)

    return get_customer_by_id(customer_id)


def get_customer_by_id(customer_id):
    """
    Find a customer by database ID.
    """
    query = text("""
        SELECT id, name, phone, email
        FROM customers
        WHERE id = :customer_id
        LIMIT 1
    """)

    with engine.connect() as connection:
        customer = connection.execute(
            query,
            {"customer_id": customer_id}
        ).mappings().first()

    return dict(customer) if customer else None
