
from backend.conversation_service import (
    save_pending_confirmation,
    get_pending_confirmation,
    clear_pending_confirmation
)

print("=" * 50)
print("PENDING CONFIRMATION SERVICE TEST")
print("=" * 50)

SESSION_ID = "pending_test_001"

AVAILABLE_ITEMS = [
    {
        "meal_name": "Available Test Meal",
        "quantity": 1
    }
]

# 1. Save pending confirmation
saved = save_pending_confirmation(
    SESSION_ID,
    AVAILABLE_ITEMS
)

print("\n1. SAVED:")
print(saved["conversation_state"])

# 2. Retrieve pending confirmation
pending = get_pending_confirmation(SESSION_ID)

assert pending is not None
assert pending["items"] == AVAILABLE_ITEMS

print("\n2. RETRIEVED:")
print(pending)

# 3. Clear pending confirmation
cleared = clear_pending_confirmation(SESSION_ID)

assert cleared is True

# 4. Verify removal
pending_after_clear = get_pending_confirmation(SESSION_ID)

assert pending_after_clear is None

print("\n3. CLEARED SUCCESSFULLY")

print("\nALL TESTS PASSED")
