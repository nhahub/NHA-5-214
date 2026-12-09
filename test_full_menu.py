from backend.menu_service import get_all_meals

meals = get_all_meals()

print("Total meals:", len(meals))

print("\nAll meal names:\n")

for index, meal in enumerate(meals, start=1):
    print(index, "-", meal["name"])