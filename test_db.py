
from backend.menu_service import get_all_meals, get_meal_by_name

# Test 1: Get all meals
print("========== ALL MEALS ==========")

meals = get_all_meals()

print(meals)
print("Total Meals:", len(meals))


# Test 2: Search for a meal
print("\n========== SEARCH MEAL ==========")

meal = get_meal_by_name("Burger")

print(meal)
