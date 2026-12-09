
from backend.conversation_service import (
    create_or_get_session,
    update_conversation_session,
    get_conversation_session
)

session_id = "test_session_001"

# Create session
session = create_or_get_session(session_id)
print("SESSION CREATED:")
print(session)

# Save conversation context
state = {
    "stage": "browsing_menu",
    "last_intent": "place_order",
    "last_item": "Chicken Pizza"
}

updated = update_conversation_session(
    session_id=session_id,
    conversation_state=state,
    service_type="delivery"
)

print("\nSESSION UPDATED:")
print(updated)

# Retrieve saved context
retrieved = get_conversation_session(session_id)

print("\nSAVED CONTEXT:")
print(retrieved["conversation_state"])
