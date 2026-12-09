 
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
)

from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

import shutil
import os
import uuid
import logging
import threading
import re

from backend.order_service import (
    add_meal_to_order,
    calculate_total,
    get_order,
)

from backend.menu_service import get_all_meals

from backend.conversation_service import (
    create_or_get_session,
    touch_conversation_session,
    save_pending_confirmation,
    get_pending_confirmation,
    clear_pending_confirmation,
)

from backend.conversation_flow import (
    handle_conversation_flow,
    apply_message_policy,
)

from ai.llm_service import understand_order
from ai.speech_to_text import transcribe_audio
from ai.text_to_speech import speak


# =====================================================
# CONFIGURATION
# =====================================================

APP_TITLE = "Restaurant AI Customer Service API"
APP_VERSION = "3.5.0"

MAX_MESSAGE_LENGTH = 2000
MAX_QUANTITY = 10
MAX_SESSION_LENGTH = 100

TEMP_AUDIO_PREFIX = "customer_audio_"
TEMP_AUDIO_EXTENSION = ".webm"


# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("restaurant_api")


# =====================================================
# CONFIRMATION LOCKS
# =====================================================

_session_locks = {}
_session_locks_guard = threading.Lock()


def get_session_lock(session_id):

    with _session_locks_guard:

        if session_id not in _session_locks:
            _session_locks[session_id] = threading.Lock()

        return _session_locks[session_id]


# =====================================================
# FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title=APP_TITLE,
    description=(
        "AI-powered restaurant customer service API "
        "with database-backed menu browsing and ordering."
    ),
    version=APP_VERSION,
)


# =====================================================
# CORS
# =====================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# REQUEST MODELS
# =====================================================

class TextOrderRequest(BaseModel):

    customer_text: str = Field(
        ...,
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
    )

    session_id: str = Field(
        default="default",
        min_length=1,
        max_length=MAX_SESSION_LENGTH,
    )

    @field_validator("customer_text")
    @classmethod
    def validate_customer_text(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Customer message cannot be empty."
            )

        return value

    @field_validator("session_id")
    @classmethod
    def validate_session_id(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Session ID cannot be empty."
            )

        return value


# =====================================================
# RESPONSE HELPERS
# =====================================================

def success_response(reply, session_id=None, **extra):

    response = {
        "success": True,
        "reply": reply,
    }

    if session_id:
        response["session_id"] = session_id

    response.update(extra)

    return response


def error_response(reply, session_id=None, message=None):

    response = {
        "success": False,
        "order_updated": False,
        "reply": reply,
    }

    if session_id:
        response["session_id"] = session_id

    if message:
        response["message"] = message

    return response


# =====================================================
# CART MANAGEMENT
# =====================================================

def get_cart_response(session_id):

    meals = [
        dict(item)
        for item in get_order(session_id)
    ]

    total = calculate_total(session_id)

    return {
        "meals": meals,
        "meal": meals[0] if meals else None,
        "total": total,
        "cart_count": sum(
            item.get("quantity", 0)
            for item in meals
        ),
    }


# =====================================================
# MENU LOOKUP
# =====================================================

def find_menu_meal(meal_name, meals=None):

    if not isinstance(meal_name, str):
        return None

    if meals is None:
        meals = get_all_meals()

    normalized_name = meal_name.strip().casefold()

    matches = [
        meal
        for meal in meals
        if isinstance(meal.get("name"), str)
        and meal["name"].strip().casefold() == normalized_name
    ]

    # Never guess between duplicate menu names.
    if len(matches) != 1:
        return None

    return matches[0]


# =====================================================
# DIRECT ORDER DETECTION
# =====================================================

def message_mentions_menu_item(customer_text):

    if not isinstance(customer_text, str):
        return False

    text = customer_text.casefold()

    try:
        meals = get_all_meals()

    except Exception:

        logger.exception(
            "Could not load menu for direct-order detection."
        )

        return False

    for meal in meals:

        name = meal.get("name")

        if (
            isinstance(name, str)
            and name.strip()
            and name.casefold() in text
        ):
            return True

    return False


# =====================================================
# DETERMINISTIC ORDER RECOVERY
# =====================================================

def recover_order_without_llm(order_data):

    if not isinstance(order_data, dict):
        return order_data

    if order_data.get("intent") != "place_order":
        return order_data

    if order_data.get("items"):
        return order_data

    available_items = order_data.get("available_items") or []

    if not available_items:
        return order_data

    # Never ignore unknown or unavailable items.
    if (
        order_data.get("unknown_items")
        or order_data.get("unavailable_items")
    ):
        return order_data

    try:
        meals = get_all_meals()

    except Exception:

        logger.exception(
            "Could not load menu for order recovery."
        )

        return order_data

    recovered_items = []

    for requested in available_items:

        if not isinstance(requested, dict):
            return order_data

        meal_name = requested.get("meal_name")

        meal = find_menu_meal(
            meal_name,
            meals,
        )

        if meal is None:
            return order_data

        if not meal.get("is_available"):
            return order_data

        prices = meal.get("prices") or []

        # Automatically recover only when one variant exists.
        if len(prices) != 1:
            return order_data

        # Do not guess add-ons.
        if meal.get("addons"):
            return order_data

        quantity = requested.get("quantity", 1)

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity < 1
            or quantity > MAX_QUANTITY
        ):
            return order_data

        variant = prices[0].get("variant")

        recovered_items.append({
            "meal_name": meal["name"],
            "quantity": quantity,
            "variant": variant,
            "addon_ids": [],
        })

    if not recovered_items:
        return order_data

    order_data["items"] = recovered_items
    order_data["needs_clarification"] = False
    order_data["should_add_to_cart"] = True
    order_data["clarification_question"] = None

    order_data["reply"] = (
        "تمام يا فندم، فهمت طلبك وهضيفه للسلة."
    )

    logger.info(
        "Order recovered without LLM."
    )

    return order_data


# =====================================================
# ORDER VALIDATION
# =====================================================

def validate_order_items(items):

    if not isinstance(items, list) or not items:
        return False

    try:
        meals = get_all_meals()

    except Exception:

        logger.exception(
            "Could not load restaurant menu."
        )

        return False

    for item in items:

        if not isinstance(item, dict):
            return False

        meal_name = item.get("meal_name")
        quantity = item.get("quantity")
        variant = item.get("variant")
        addon_ids = item.get("addon_ids", [])

        if (
            not isinstance(meal_name, str)
            or not meal_name.strip()
        ):
            return False

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity < 1
            or quantity > MAX_QUANTITY
        ):
            return False

        if not isinstance(addon_ids, list):
            return False

        if any(
            not isinstance(addon_id, int)
            or isinstance(addon_id, bool)
            for addon_id in addon_ids
        ):
            return False

        meal = find_menu_meal(
            meal_name,
            meals,
        )

        if meal is None:

            logger.warning(
                "Meal not found or ambiguous: %s",
                meal_name,
            )

            return False

        if not meal.get("is_available", False):
            return False

        prices = meal.get("prices", [])

        if not isinstance(prices, list) or not prices:
            return False

        valid_variants = {
            str(price.get("variant", "")).strip().casefold()
            for price in prices
            if isinstance(price, dict)
        }

        if variant is None:

            if len(valid_variants) != 1:
                return False

        else:

            if not isinstance(variant, str):
                return False

            if variant.strip().casefold() not in valid_variants:
                return False

        available_addon_ids = {
            addon.get("id")
            for addon in meal.get("addons", [])
            if isinstance(addon, dict)
        }

        for addon_id in addon_ids:

            if addon_id not in available_addon_ids:

                logger.warning(
                    "Invalid add-on ID %s for meal %s",
                    addon_id,
                    meal_name,
                )

                return False

    return True


# =====================================================
# CONFIRMATION MESSAGE NORMALIZATION
# =====================================================

def normalize_confirmation_text(text):

    text = str(text).strip().casefold()

    digit_map = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )

    text = text.translate(digit_map)

    text = re.sub(
        r"[؟?!.,،؛:]+",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


# =====================================================
# CONFIRMATION INTENT
# =====================================================

def classify_confirmation(text):

    text = normalize_confirmation_text(text)

    yes_phrases = {
        "yes",
        "yeah",
        "yep",
        "ok",
        "okay",
        "sure",
        "continue",
        "go ahead",
        "confirm",
        "أيوه",
        "ايوه",
        "اه",
        "أه",
        "أجل",
        "تمام",
        "ماشي",
        "كمل",
        "كمل الطلب",
        "موافق",
        "موافقه",
        "بالأصناف المتاحة",
        "بالمتاح بس",
        "ضيف المتاح",
        "ضيفهم",
    }

    no_phrases = {
        "no",
        "nope",
        "cancel",
        "stop",
        "don't",
        "لا",
        "لأ",
        "لا شكرا",
        "خلاص",
        "الغيه",
        "الغاء",
        "إلغاء",
        "مش عايز",
        "مش عايزة",
        "مش عاوز",
        "مش عاوزة",
        "مش موافق",
    }

    choose_other_phrases = {
        "choose another",
        "another item",
        "different items",
        "change the order",
        "عايز اختار حاجة تانية",
        "عايزة اختار حاجة تانية",
        "اختار حاجة تانية",
        "اختاري حاجة تانية",
        "حاجة تانية",
        "مش دول",
        "غيرهم",
        "عايز غيرهم",
        "عايزة غيرهم",
    }

    if text in yes_phrases:
        return "yes"

    if text in no_phrases:
        return "no"

    if text in choose_other_phrases:
        return "choose_other"

    return "unknown"


# =====================================================
# ORDER PROCESSING
# =====================================================

def process_order(order_data, session_id):

    if not isinstance(order_data, dict):

        return {
            "success": False,
            "order_updated": False,
            "reply": (
                "معلش يا فندم، حصل خطأ أثناء فهم رسالتك."
            ),
            **get_cart_response(session_id),
        }

    reply = order_data.get("reply", "")
    intent = order_data.get("intent", "other")

    if intent != "place_order":

        return {
            "success": True,
            "order_updated": False,
            "reply": (
                reply
                or "تفضل يا فندم، أقدر أساعد حضرتك في إيه؟"
            ),
            **get_cart_response(session_id),
        }

    if order_data.get("should_add_to_cart") is not True:

        return {
            "success": True,
            "order_updated": False,
            "reply": (
                reply
                or "محتاج تأكيد حضرتك قبل إضافة الطلب."
            ),
            **get_cart_response(session_id),
        }

    items = order_data.get("items", [])

    if not validate_order_items(items):

        return {
            "success": True,
            "order_updated": False,
            "reply": (
                reply
                or "ممكن توضح الأصناف والكميات والاختيارات المطلوبة يا فندم؟"
            ),
            **get_cart_response(session_id),
        }

    logger.info(
        "Processing order for session: %s",
        session_id,
    )

    customer_order = get_order(session_id)

    previous_cart = [
        dict(item)
        for item in customer_order
    ]

    try:

        for item in items:

            result = add_meal_to_order(
                meal_name=item["meal_name"],
                quantity=item["quantity"],
                session_id=session_id,
                variant=item.get("variant"),
                addon_ids=item.get("addon_ids", []),
            )

            if result is None:
                raise ValueError(
                    "An order item could not be added."
                )

    except Exception:

        logger.exception(
            "Order processing failed."
        )

        customer_order.clear()
        customer_order.extend(previous_cart)

        return {
            "success": False,
            "order_updated": False,
            "reply": (
                "معلش يا فندم، حصلت مشكلة أثناء إضافة الطلب. "
                "حاول مرة تانية."
            ),
            **get_cart_response(session_id),
        }

    cart = get_cart_response(session_id)

    logger.info(
        "Order updated successfully. Session: %s | Total: %s",
        session_id,
        cart["total"],
    )

    return {
        "success": True,
        "order_updated": True,
        "reply": (
            reply
            or "حاضر يا فندم، تم إضافة طلبك!"
        ),
        **cart,
    }


# =====================================================
# PENDING CONFIRMATION HANDLER
# =====================================================

def handle_pending_confirmation(customer_text, session_id):

    lock = get_session_lock(session_id)

    with lock:

        pending = get_pending_confirmation(session_id)

        if not pending:
            return None

        pending_items = pending.get("items", [])

        if (
            not isinstance(pending_items, list)
            or not pending_items
        ):
            clear_pending_confirmation(session_id)
            return None

        confirmation = classify_confirmation(
            customer_text
        )

        # YES
        if confirmation == "yes":

            logger.info(
                "Customer confirmed pending order. Session: %s",
                session_id,
            )

            if not validate_order_items(pending_items):

                clear_pending_confirmation(session_id)

                return {
                    "success": True,
                    "order_updated": False,
                    "pending_confirmation": False,
                    "reply": (
                        "معلش يا فندم، حالة الأصناف اتغيرت. "
                        "ممكن تختار الأصناف المتاحة من جديد؟"
                    ),
                    **get_cart_response(session_id),
                }

            confirmation_order = {
                "intent": "place_order",
                "items": pending_items,
                "should_add_to_cart": True,
                "reply": (
                    "تمام يا فندم، تم تأكيد الأصناف "
                    "وإضافتها لطلبك."
                ),
            }

            result = process_order(
                confirmation_order,
                session_id,
            )

            if result.get("order_updated") is True:
                clear_pending_confirmation(session_id)

            result["pending_confirmation"] = (
                result.get("order_updated") is not True
            )

            return result

        # NO
        if confirmation == "no":

            clear_pending_confirmation(session_id)

            return {
                "success": True,
                "order_updated": False,
                "pending_confirmation": False,
                "reply": (
                    "تمام يا فندم، ألغيت تأكيد الأصناف. "
                    "تحب أساعدك تختار حاجة تانية؟"
                ),
                **get_cart_response(session_id),
            }

        # CHOOSE OTHER
        if confirmation == "choose_other":

            clear_pending_confirmation(session_id)

            return {
                "success": True,
                "order_updated": False,
                "pending_confirmation": False,
                "reply": (
                    "ولا يهمك يا فندم. "
                    "قولّي تحب تطلب إيه بدل الأصناف دي؟"
                ),
                **get_cart_response(session_id),
            }

        # UNKNOWN
        return {
            "success": True,
            "order_updated": False,
            "pending_confirmation": True,
            "reply": (
                "لسه محتاج تأكيد حضرتك. "
                "هل أضيف الأصناف المتاحة فقط، "
                "ولا نلغي الطلب؟"
            ),
            **get_cart_response(session_id),
        }


# =====================================================
# CONVERSATION FLOW RESPONSE
# =====================================================

def enrich_flow_response(flow_result, session_id):

    if not isinstance(flow_result, dict):
        return flow_result

    result = dict(flow_result)

    # Keep the cart information available to the frontend
    # even when the conversation flow handles the message.
    if "meals" not in result:
        result.update(get_cart_response(session_id))

    return result


# =====================================================
# UNIFIED CUSTOMER MESSAGE HANDLER
# =====================================================

def handle_customer_message(customer_text, session_id):

    # -------------------------------------------------
    # CREATE / RETRIEVE SESSION
    # -------------------------------------------------

    create_or_get_session(session_id)
    touch_conversation_session(session_id)

    # -------------------------------------------------
    # STEP 1: CONVERSATION FLOW HAS FIRST PRIORITY
    # -------------------------------------------------
    #
    # This is the important integration change.
    #
    # The flow manager must process service selection,
    # customer information, category selection, meal
    # selection, variants, add-ons, quantity and cart
    # review before the LLM gets the message.
    #
    # Do not bypass the flow just because the customer
    # mentions a meal name.
    # -------------------------------------------------

    flow_result = handle_conversation_flow(
        customer_text,
        session_id,
    )

    if flow_result is not None:

        result = enrich_flow_response(
            flow_result,
            session_id,
        )

        return result, {
            "intent": "conversation_flow",
            "customer_text": customer_text,
            "conversation_stage": result.get(
                "conversation_stage"
            ),
            "service_type": result.get("service_type"),
            "menu_url": result.get("menu_url"),
        }

    # -------------------------------------------------
    # STEP 2: PENDING CONFIRMATION
    # -------------------------------------------------

    pending_result = handle_pending_confirmation(
        customer_text,
        session_id,
    )

    if pending_result is not None:

        return pending_result, {
            "intent": "pending_confirmation",
            "customer_text": customer_text,
        }

    # -------------------------------------------------
    # STEP 3: LLM UNDERSTANDING
    # -------------------------------------------------
    #
    # Reaching this point means the conversation flow
    # has handed the message to the order handler.
    # -------------------------------------------------

    order_data = understand_order(
        customer_text,
        session_id=session_id,
    )

    if not isinstance(order_data, dict):

        raise ValueError(
            "The language model returned an invalid response."
        )

    # -------------------------------------------------
    # STEP 3B: MESSAGE POLICY (abuse, off-topic, ...)
    # -------------------------------------------------
    #
    # understand_order() classified the message in the same
    # model call, so no extra LLM request is needed. If the
    # policy answers (warning / temporary lock / redirect),
    # the order is not processed.
    # -------------------------------------------------

    policy_result = apply_message_policy(
        session_id,
        order_data.get("message_type"),
        order_data.get("message_confidence"),
    )

    if policy_result is not None:

        return enrich_flow_response(
            policy_result,
            session_id,
        ), {
            "intent": "message_policy",
            "customer_text": customer_text,
            "message_type": order_data.get("message_type"),
        }

    # -------------------------------------------------
    # STEP 4: RECOVER CLEAR ORDERS IF POSSIBLE
    # -------------------------------------------------

    order_data = recover_order_without_llm(
        order_data,
    )

    # -------------------------------------------------
    # STEP 5: PENDING CONFIRMATION
    # -------------------------------------------------

    available_items = order_data.get(
        "available_items",
        [],
    )

    needs_confirmation = (
        order_data.get("intent") == "place_order"
        and order_data.get("needs_clarification") is True
        and isinstance(available_items, list)
        and len(available_items) > 0
    )

    if needs_confirmation:

        save_pending_confirmation(
            session_id,
            available_items,
        )

        logger.info(
            "Pending confirmation saved. Session: %s",
            session_id,
        )

    # -------------------------------------------------
    # STEP 6: PROCESS ORDER
    # -------------------------------------------------

    result = process_order(
        order_data,
        session_id,
    )

    result["pending_confirmation"] = needs_confirmation

    return result, order_data


# =====================================================
# HEALTH CHECK
# =====================================================

@app.get("/")
async def home():

    return {
        "success": True,
        "application": APP_TITLE,
        "version": APP_VERSION,
        "status": "running",
    }


@app.get("/health")
async def health_check():

    return {
        "success": True,
        "api": "online",
    }


# =====================================================
# MENU ENDPOINT
# =====================================================

@app.get("/menu")
async def get_menu():

    try:

        meals = get_all_meals()

        return {
            "success": True,
            "count": len(meals),
            "menu": meals,
        }

    except Exception:

        logger.exception(
            "Menu endpoint failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve restaurant menu.",
        )


# =====================================================
# CART ENDPOINT
# =====================================================

@app.get("/cart/{session_id}")
async def get_customer_cart(session_id: str):

    if not session_id.strip():

        raise HTTPException(
            status_code=400,
            detail="Invalid session ID.",
        )

    if len(session_id) > MAX_SESSION_LENGTH:

        raise HTTPException(
            status_code=400,
            detail="Session ID is too long.",
        )

    return {
        "success": True,
        "session_id": session_id,
        **get_cart_response(session_id),
    }


# =====================================================
# TEXT CUSTOMER SERVICE
# =====================================================

@app.post("/text-order")
async def text_order(request: TextOrderRequest):

    session_id = request.session_id
    customer_text = request.customer_text

    logger.info(
        "New text message received. Session: %s",
        session_id,
    )

    logger.info(
        "Customer message: %s",
        customer_text,
    )

    try:

        result, order_data = handle_customer_message(
            customer_text,
            session_id,
        )

        return {
            **result,
            "customer_text": customer_text,
            "session_id": session_id,
            "order_data": order_data,
        }

    except Exception as error:

        logger.exception(
            "Text customer service failed."
        )

        return error_response(
            reply=(
                "معلش يا فندم، حصلت مشكلة أثناء معالجة رسالتك. "
                "حاول مرة تانية."
            ),
            session_id=session_id,
            message=str(error),
        )


# =====================================================
# VOICE CUSTOMER SERVICE
# =====================================================

@app.post("/voice-order")
async def voice_order(
    audio: UploadFile = File(...),
    session_id: str = Form("default"),
):

    session_id = session_id.strip() or "default"

    if len(session_id) > MAX_SESSION_LENGTH:

        raise HTTPException(
            status_code=400,
            detail="Session ID is too long.",
        )

    audio_path = (
        TEMP_AUDIO_PREFIX
        + uuid.uuid4().hex
        + TEMP_AUDIO_EXTENSION
    )

    try:

        logger.info(
            "New voice message received. Session: %s",
            session_id,
        )

        # Save temporary audio
        with open(audio_path, "wb") as buffer:

            shutil.copyfileobj(
                audio.file,
                buffer,
            )

        # Speech to text
        customer_text = transcribe_audio(
            audio_path,
        )

        if not customer_text or not customer_text.strip():

            return error_response(
                reply="معلش يا فندم، ممكن تعيد كلامك؟",
                session_id=session_id,
                message="No speech detected.",
            )

        logger.info(
            "Transcribed customer message: %s",
            customer_text,
        )

        # Unified message handling
        result, order_data = handle_customer_message(
            customer_text,
            session_id,
        )

        # Speak response in voice mode only
        reply = result.get("reply", "")

        if reply:
            speak(reply)

        return {
            **result,
            "customer_text": customer_text,
            "session_id": session_id,
            "order_data": order_data,
        }

    except Exception as error:

        logger.exception(
            "Voice customer service failed."
        )

        return error_response(
            reply=(
                "معلش يا فندم، حصلت مشكلة أثناء معالجة الصوت."
            ),
            session_id=session_id,
            message=str(error),
        )

    finally:

        if os.path.exists(audio_path):

            try:
                os.remove(audio_path)

            except OSError:

                logger.warning(
                    "Could not remove temporary audio file."
                )

        await audio.close()
