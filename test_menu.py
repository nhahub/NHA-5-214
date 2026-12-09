from backend.db import engine
from sqlalchemy import text
from backend.order_service import (
    add_meal_to_order,
    current_order,
    calculate_total
)
from backend.menu_service import get_all_meals

meals = get_all_meals()

print("Menu:")
print(meals)

print("\nTotal Meals:", len(meals))
with engine.connect() as connection:
    connection.execute(
        text("""
            UPDATE menu
            SET is_available = TRUE
            WHERE name = 'Burger'
        """)
    )
    connection.commit()

add_meal_to_order("Burger")
add_meal_to_order("Burger")

add_meal_to_order("Pizza")

 
result = add_meal_to_order("Burger")
total = calculate_total()

print("Total Price:", total)

print("Burger result:", result)