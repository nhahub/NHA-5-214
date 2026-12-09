
from unittest.mock import patch

from ai.llm_service import understand_order


# =====================================================
# TEST MENU
# =====================================================

FAKE_MENU = [
    {
        "id": 999,
        "name": "Test Unavailable Meal",
        "description": "Test meal",
        "category": "Test",
        "price": 100.0,
        "prices": [
            {"variant": "Standard", "price": 100.0}
        ],
        "addons": [],
        "is_available": False,
    }
]


MIXED_MENU = [
    {
        "id": 1,
        "name": "Available Test Meal",
        "description": "Available meal",
        "category": "Test",
        "price": 100.0,
        "prices": [
            {"variant": "Standard", "price": 100.0}
        ],
        "addons": [],
        "is_available": True,
    },
    {
        "id": 2,
        "name": "Unavailable Test Meal",
        "description": "Unavailable meal",
        "category": "Test",
        "price": 120.0,
        "prices": [
            {"variant": "Standard", "price": 120.0}
        ],
        "addons": [],
        "is_available": False,
    },
]


# =====================================================
# MOCK OLLAMA
# =====================================================

def fake_ollama(customer_text, menu):
    return {
        "intent": "place_order",
        "language": "English",
        "items": [],
        "needs_clarification": False,
        "customer_message": "I understood your request."
    }


# =====================================================
# TEST 1: UNAVAILABLE EXACT MATCH
# =====================================================

def test_unavailable_exact_match_blocked():

    with patch(
        "ai.llm_service.load_menu",
        return_value=FAKE_MENU
    ), patch(
        "ai.llm_service.call_ollama",
        side_effect=fake_ollama
    ):

        result = understand_order(
            "I want Test Unavailable Meal"
        )

    print("\nTEST 1: UNAVAILABLE EXACT MATCH")
    print("-" * 45)
    print(result)

    assert result["intent"] == "place_order"
    assert result["items"] == []
    assert result["should_add_to_cart"] is False
    assert result["needs_clarification"] is True
    assert "Test Unavailable Meal" in result["reply"]

    print("\nPASS: Unavailable exact-match order blocked")


# =====================================================
# TEST 2: MIXED AVAILABLE + UNAVAILABLE ORDER
# =====================================================

def test_mixed_order_blocked():

    with patch(
        "ai.llm_service.load_menu",
        return_value=MIXED_MENU
    ), patch(
        "ai.llm_service.call_ollama",
        side_effect=fake_ollama
    ):

        result = understand_order(
            "I want Available Test Meal and Unavailable Test Meal"
        )

    print("\nTEST 2: MIXED ORDER")
    print("-" * 45)
    print(result)

    assert result["intent"] == "place_order"
    assert result["items"] == []
    assert result["should_add_to_cart"] is False
    assert result["needs_clarification"] is True

    assert "Unavailable Test Meal" in result["reply"]
    assert "Available Test Meal" in result["reply"]

    print("\nPASS: Mixed order safely blocked")


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":

    print("=" * 55)
    print("UNAVAILABLE ORDER BLOCK TESTS")
    print("=" * 55)

    test_unavailable_exact_match_blocked()

    test_mixed_order_blocked()

    print("\n" + "=" * 55)
    print("ALL TESTS PASSED")
    print("=" * 55)
