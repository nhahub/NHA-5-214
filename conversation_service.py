
import json

from sqlalchemy import text

from backend.db import engine


# =====================================================
# CONFIGURATION
# =====================================================

MAX_SESSION_ID_LENGTH = 100

VALID_SERVICE_TYPES = {
    "delivery",
    "dine_in",
    "pickup",
    "reservation",
    "unknown",
}

VALID_SESSION_STATUSES = {
    "active",
    "completed",
    "expired",
}


# =====================================================
# VALIDATION HELPERS
# =====================================================

def _validate_session_id(session_id):
    """Validate and normalize a session ID."""

    if not isinstance(session_id, str):
        raise ValueError("Session ID must be text.")

    session_id = session_id.strip()

    if not session_id:
        raise ValueError("Session ID is required.")

    if len(session_id) > MAX_SESSION_ID_LENGTH:
        raise ValueError(
            f"Session ID cannot exceed {MAX_SESSION_ID_LENGTH} characters."
        )

    return session_id


def _decode_conversation_state(state):
    """Decode database JSON safely."""

    if state is None:
        return {}

    if isinstance(state, dict):
        return state

    if isinstance(state, str):
        try:
            decoded = json.loads(state)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Stored conversation state contains invalid JSON."
            ) from error

        if not isinstance(decoded, dict):
            raise ValueError(
                "Conversation state must be a JSON object."
            )

        return decoded

    raise ValueError("Unsupported conversation state format.")


def _validate_conversation_state(state):
    """Ensure conversation state is a JSON object."""

    if not isinstance(state, dict):
        raise ValueError(
            "Conversation state must be a dictionary."
        )

    try:
        json.dumps(state, ensure_ascii=False)
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Conversation state contains unsupported data."
        ) from error

    return state


def _serialize_state(state):
    """Convert state dictionary to JSON text."""

    _validate_conversation_state(state)

    return json.dumps(
        state,
        ensure_ascii=False
    )


def _get_session_in_connection(connection, session_id, for_update=False):
    """Retrieve a session using an existing database connection."""

    lock_clause = "FOR UPDATE" if for_update else ""

    query = text(f"""
        SELECT
            id,
            session_id,
            customer_id,
            service_type,
            conversation_state,
            status,
            last_activity,
            created_at
        FROM conversation_sessions
        WHERE session_id = :session_id
        LIMIT 1
        {lock_clause}
    """)

    result = connection.execute(
        query,
        {"session_id": session_id}
    ).mappings().first()

    if not result:
        return None

    session = dict(result)

    session["conversation_state"] = _decode_conversation_state(
        session["conversation_state"]
    )

    return session


def _require_active_session(session):
    """Ensure a session exists and is active."""

    if not session:
        raise ValueError("Conversation session does not exist.")

    if session["status"] != "active":
        raise ValueError(
            "This conversation session is no longer active."
        )

    return session


# =====================================================
# GET CONVERSATION SESSION
# =====================================================

def get_conversation_session(session_id):
    """Retrieve a conversation session from the database."""

    session_id = _validate_session_id(session_id)

    with engine.connect() as connection:
        return _get_session_in_connection(
            connection,
            session_id
        )


# =====================================================
# CREATE OR GET SESSION
# =====================================================

def create_or_get_session(session_id):
    """Create a session if it does not already exist."""

    session_id = _validate_session_id(session_id)

    query = text("""
        INSERT INTO conversation_sessions (
            session_id,
            service_type,
            conversation_state,
            status
        )
        VALUES (
            :session_id,
            'unknown',
            :conversation_state,
            'active'
        )
        ON DUPLICATE KEY UPDATE
            session_id = VALUES(session_id)
    """)

    with engine.begin() as connection:
        connection.execute(
            query,
            {
                "session_id": session_id,
                "conversation_state": _serialize_state({}),
            }
        )

        session = _get_session_in_connection(
            connection,
            session_id
        )

    if not session:
        raise RuntimeError(
            "Could not create or retrieve session."
        )

    if session["status"] not in VALID_SESSION_STATUSES:
        raise ValueError("Invalid stored session status.")

    _require_active_session(session)

    return session


# =====================================================
# UPDATE CONVERSATION SESSION
# =====================================================

def update_conversation_session(
    session_id,
    conversation_state=None,
    service_type=None,
    customer_id=None
):
    """
    Update conversation context and customer information.

    The session is locked while updating to prevent
    simultaneous updates from overwriting each other.
    """

    session_id = _validate_session_id(session_id)

    updates = {}
    allowed_fields = []

    if conversation_state is not None:
        conversation_state = _validate_conversation_state(
            conversation_state
        )

        allowed_fields.append(
            "conversation_state = :conversation_state"
        )

        updates["conversation_state"] = _serialize_state(
            conversation_state
        )

    if service_type is not None:
        if (
            not isinstance(service_type, str)
            or service_type not in VALID_SERVICE_TYPES
        ):
            raise ValueError("Invalid service type.")

        allowed_fields.append(
            "service_type = :service_type"
        )

        updates["service_type"] = service_type

    if customer_id is not None:
        if isinstance(customer_id, bool):
            raise ValueError("Invalid customer ID.")

        try:
            customer_id = int(customer_id)
        except (TypeError, ValueError) as error:
            raise ValueError("Invalid customer ID.") from error

        if customer_id <= 0:
            raise ValueError("Invalid customer ID.")

        allowed_fields.append(
            "customer_id = :customer_id"
        )

        updates["customer_id"] = customer_id

    if not allowed_fields:
        return get_conversation_session(session_id)

    updates["session_id"] = session_id

    with engine.begin() as connection:

        session = _get_session_in_connection(
            connection,
            session_id,
            for_update=True
        )

        _require_active_session(session)

        if customer_id is not None:
            customer = connection.execute(
                text("""
                    SELECT id
                    FROM customers
                    WHERE id = :customer_id
                    LIMIT 1
                """),
                {"customer_id": customer_id}
            ).fetchone()

            if not customer:
                raise ValueError("Customer does not exist.")

        query = text(f"""
            UPDATE conversation_sessions
            SET {", ".join(allowed_fields)},
                last_activity = CURRENT_TIMESTAMP
            WHERE session_id = :session_id
              AND status = 'active'
        """)

        result = connection.execute(query, updates)

        if result.rowcount == 0:
            raise RuntimeError(
                "Conversation session was not updated."
            )

        updated_session = _get_session_in_connection(
            connection,
            session_id
        )

    return updated_session


# =====================================================
# TOUCH SESSION ACTIVITY
# =====================================================

def touch_conversation_session(session_id):
    """Update last_activity for an active session."""

    session_id = _validate_session_id(session_id)

    query = text("""
        UPDATE conversation_sessions
        SET last_activity = CURRENT_TIMESTAMP
        WHERE session_id = :session_id
          AND status = 'active'
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {"session_id": session_id}
        )

    return result.rowcount > 0


# =====================================================
# CLOSE CONVERSATION SESSION
# =====================================================

def close_conversation_session(session_id):
    """Mark an active conversation as completed."""

    session_id = _validate_session_id(session_id)

    query = text("""
        UPDATE conversation_sessions
        SET status = 'completed',
            last_activity = CURRENT_TIMESTAMP
        WHERE session_id = :session_id
          AND status = 'active'
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {"session_id": session_id}
        )

    return result.rowcount > 0


# =====================================================
# EXPIRE CONVERSATION SESSION
# =====================================================

def expire_conversation_session(session_id):
    """Mark an active conversation as expired."""

    session_id = _validate_session_id(session_id)

    query = text("""
        UPDATE conversation_sessions
        SET status = 'expired',
            last_activity = CURRENT_TIMESTAMP
        WHERE session_id = :session_id
          AND status = 'active'
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {"session_id": session_id}
        )

    return result.rowcount > 0


# =====================================================
# PENDING ORDER CONFIRMATION
# =====================================================

def save_pending_confirmation(session_id, available_items):
    """
    Save available items while waiting for customer approval.

    This function does NOT add anything to the cart.

    Existing conversation state is preserved.
    The session is locked to avoid overwriting concurrent changes.
    """

    session_id = _validate_session_id(session_id)

    if not isinstance(available_items, list) or not available_items:
        raise ValueError(
            "Available items must be a non-empty list."
        )

    # Ensure items can safely be stored as JSON.
    try:
        json.dumps(available_items, ensure_ascii=False)
    except (TypeError, ValueError) as error:
        raise ValueError(
            "Pending items contain unsupported data."
        ) from error

    with engine.begin() as connection:

        session = _get_session_in_connection(
            connection,
            session_id,
            for_update=True
        )

        _require_active_session(session)

        state = dict(session["conversation_state"])

        state["pending_confirmation"] = {
            "type": "available_items",
            "items": available_items,
        }

        connection.execute(
            text("""
                UPDATE conversation_sessions
                SET conversation_state = :conversation_state,
                    last_activity = CURRENT_TIMESTAMP
                WHERE session_id = :session_id
                  AND status = 'active'
            """),
            {
                "session_id": session_id,
                "conversation_state": _serialize_state(state),
            }
        )

        updated_session = _get_session_in_connection(
            connection,
            session_id
        )

    return updated_session["conversation_state"].get(
        "pending_confirmation"
    )


def get_pending_confirmation(session_id):
    """Retrieve pending confirmation data for a session."""

    session_id = _validate_session_id(session_id)

    session = get_conversation_session(session_id)

    if not session:
        return None

    if session["status"] != "active":
        return None

    state = session.get("conversation_state", {})

    if not isinstance(state, dict):
        return None

    return state.get("pending_confirmation")


def clear_pending_confirmation(session_id):
    """
    Remove pending confirmation without affecting
    other conversation state.
    """

    session_id = _validate_session_id(session_id)

    with engine.begin() as connection:

        session = _get_session_in_connection(
            connection,
            session_id,
            for_update=True
        )

        if not session:
            return False

        if session["status"] != "active":
            return False

        state = dict(session["conversation_state"])

        if "pending_confirmation" not in state:
            return False

        del state["pending_confirmation"]

        connection.execute(
            text("""
                UPDATE conversation_sessions
                SET conversation_state = :conversation_state,
                    last_activity = CURRENT_TIMESTAMP
                WHERE session_id = :session_id
                  AND status = 'active'
            """),
            {
                "session_id": session_id,
                "conversation_state": _serialize_state(state),
            }
        )

    return True
