from backend.customer_service import (
    create_customer,
    get_customer_by_phone
)

customer = create_customer(
    name="Test Customer",
    phone="01000000000"
)

print("CUSTOMER CREATED / FOUND:")
print(customer)

print("\nCUSTOMER SEARCH TEST:")

result = get_customer_by_phone("01000000000")

print(result)