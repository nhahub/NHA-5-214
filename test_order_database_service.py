
from backend.order_database_service import (
    create_order,
    get_order_details
)

print("STARTING ORDER DATABASE TEST...")

try:
    order = create_order(
        customer_id=1,
        order_type="delivery",
        delivery_address_id=2,
        delivery_fee=0,
        customer_notes="TEST ORDER ONLY",
        items=[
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
    )

    print("\nORDER CREATED SUCCESSFULLY!")
    print("ORDER ID:", order["id"])
    print("STATUS:", order["status"])
    print("ITEMS:", order["items"])
    print("SUBTOTAL:", order["subtotal"])
    print("DELIVERY FEE:", order["delivery_fee"])
    print("TOTAL:", order["total"])

    print("\nVERIFYING ORDER FROM DATABASE...")

    saved_order = get_order_details(order["id"])

    print("SAVED ORDER:", saved_order)

except Exception as error:
    print("\nORDER TEST FAILED!")
    print(type(error).__name__, error)
