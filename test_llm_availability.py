
from unittest.mock import patch

from ai.llm_service import (
    understand_order,
    get_availability_reply,
    validate_model_items,
    make_response,
)


def test_available_meal():
    """Test availability response for an available meal."""

    meal = {
        "id": 1,
        "name": "BR Fries",
        "is_available": True,
        "prices": [{"variant": "Standard", "price": 150}],
        "addons": [],
    }

    reply = get_availability_reply(meal, "English")

    assert reply == "Yes, BR Fries is currently available."

    print("PASS: Available meal response")


def test_unavailable_meal():
    """Test availability response for an unavailable meal."""

    meal = {
        "id": 999,
        "name": "Test Meal",
        "is_available": False,
        "prices": [],
        "addons": [],
    }

    reply = get_availability_reply(meal, "English")

    assert reply == "Sorry, Test Meal is currently unavailable."

    print("PASS: Unavailable meal response")


def test_unavailable_meal_cannot_be_ordered():
    """Ensure unavailable items are rejected by validation."""

    menu = [
        {
            "id": 999,
            "name": "Test Meal",
            "is_available": False,
            "prices": [],
            "addons": [],
        }
    ]

    raw_items = [
        {
            "meal_name": "Test Meal",
            "quantity": 2,
        }
    ]

    validated_items, needs_clarification = validate_model_items(
        raw_items,
        menu,
    )

    assert validated_items == []
    assert needs_clarification is True

    print("PASS: Unavailable meal rejected from order")


def test_unavailable_order_cannot_be_added():
    """Ensure clarification prevents cart addition."""

    result = make_response(
        intent="place_order",
        language="English",
        items=[],
        reply="Sorry, this item is unavailable.",
        needs_clarification=True,
    )

    assert result["should_add_to_cart"] is False

    print("PASS: Unavailable order cannot be added")


def test_real_database_availability():
    """Check actual availability using the database."""

    from backend.menu_service import get_all_meals

    meals = get_all_meals()

    assert meals, "Database menu is empty."

    available = sum(
        1 for meal in meals if meal["is_available"]
    )

    unavailable = sum(
        1 for meal in meals if not meal["is_available"]
    )

    print("\nDATABASE RESULTS")
    print("-" * 40)
    print("Total meals:", len(meals))
    print("Available:", available)
    print("Unavailable:", unavailable)

    print("PASS: Database availability check")


def test_real_llm_availability():
    """Test the actual LLM service with a real menu item."""

    result = understand_order(
        "Is BR Fries available?"
    )

    assert result["intent"] == "availability_inquiry"
    assert result["should_add_to_cart"] is False
    assert "available" in result["reply"].lower()

    print("PASS: Real LLM availability inquiry")


if __name__ == "__main__":

    print("=" * 50)
    print("RESTAURANT AVAILABILITY TEST SUITE")
    print("=" * 50)

    tests = [
        test_available_meal,
        test_unavailable_meal,
        test_unavailable_meal_cannot_be_ordered,
        test_unavailable_order_cannot_be_added,
        test_real_database_availability,
        test_real_llm_availability,
    ]

    passed = 0

    for test in tests:
        try:
            test()
            passed += 1

        except Exception as error:
            print(f"\nFAILED: {test.__name__}")
            print("Reason:", error)

    print("\n" + "=" * 50)
    print(f"RESULT: {passed}/{len(tests)} TESTS PASSED")
    print("=" * 50)

    if passed == len(tests):
        print("ALL AVAILABILITY TESTS PASSED")
    else:
        print("SOME TESTS FAILED")
