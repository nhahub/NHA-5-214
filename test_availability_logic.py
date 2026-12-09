
def check_availability(meal):
    return bool(meal["is_available"])


def test_available_meal():
    meal = {
        "name": "BR Fries",
        "is_available": True
    }

    assert check_availability(meal) is True
    print("PASS: Available meal")


def test_unavailable_meal():
    meal = {
        "name": "Test Meal",
        "is_available": False
    }

    assert check_availability(meal) is False
    print("PASS: Unavailable meal")


if __name__ == "__main__":
    test_available_meal()
    test_unavailable_meal()

    print("\nALL AVAILABILITY TESTS PASSED")
