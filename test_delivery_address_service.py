
from backend.delivery_address_service import (
    add_delivery_address,
    get_delivery_addresses,
    get_delivery_address
)

CUSTOMER_ID = 1

# Add a test delivery address
address = add_delivery_address(
    customer_id=CUSTOMER_ID,
    governorate="Dakahlia",
    city="Mansoura",
    street_address="Test Street",
    building_details="Building 10, Floor 2",
    landmark="Near Test Landmark",
    is_default=True
)

print("ADDRESS CREATED:")
print(address)

# Retrieve customer addresses
addresses = get_delivery_addresses(CUSTOMER_ID)

print("\nCUSTOMER ADDRESSES:")
for item in addresses:
    print(item)

# Retrieve one specific address
if address:
    retrieved = get_delivery_address(
        CUSTOMER_ID,
        address["id"]
    )

    print("\nADDRESS RETRIEVED:")
    print(retrieved)
