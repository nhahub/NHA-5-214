"""
Stateful conversation flow for Bremer Restaurant AI.

Responsibilities:
- Manage service selection and customer details.
- Browse database-backed menu categories and meals.
- Select meal variants, valid add-ons, and quantities.
- Manage the conversation stages and navigation.
- Support natural-language choices as well as numbered choices.
- Hand free-form orders to the LLM handler.
- Persist the flow inside conversation_sessions.conversation_state.

Database menu data is always the source of truth.
The LLM must not invent categories, meals, prices, variants, or add-ons.
"""

import json
import os
import re
import time
import traceback
from difflib import SequenceMatcher

from ai.message_understanding import (
    analyze_message,
    choose_option,
    fallback_analysis,
)


from backend.conversation_service import (
    get_conversation_session,
    update_conversation_session,
)

from backend.menu_service import (
    get_all_categories,
    get_meals_by_category,
    get_meal_by_id,
)

from backend.order_service import (
    add_meal_to_order,
    get_order,
    calculate_total,
)


# =========================================================
# CONFIGURATION
# =========================================================

MENU_URL = "https://bremer-eg.com/menu"

MAX_QUANTITY = 10
MAX_PARTY_SIZE = 30

# These are navigation / conversational phrases, not menu data.
YES_WORDS = {
    "yes", "yeah", "yep", "sure", "ok", "okay",
    "اه", "ايوه", "أيوه", "تمام", "ماشي", "موافق",
    "طبعا", "طبعاً",
}

NO_WORDS = {
    "no", "nope", "لا", "لأ", "لا شكرا", "لا شكراً",
    "مش عايز", "مش عاوز", "خلاص", "كده تمام",
    "that's all", "no more",
}

SKIP_WORDS = {
    "no", "none", "skip", "لا", "لأ", "لا شكرا",
    "لا شكراً", "مش عايز", "مش عاوز", "بدون",
    "من غير", "مفيش", "مش محتاج",
}

BACK_PHRASES = (
    "ارجع",
    "ارجع خطوه",
    "ارجع خطوة",
    "خطوه ورا",
    "خطوة ورا",
    "الخطوه السابقه",
    "الخطوة السابقة",
    "اللي قبلها",
    "اللي فاتت",
    "السابق",
    "القائمه السابقه",
    "القائمة السابقة",
    "رجعني",
    "go back",
    "back",
    "previous",
    "previous step",
    "go to previous step",
)

REPEAT_PHRASES = (
    "كرر",
    "عيد",
    "اعرض تاني",
    "اعرضها تاني",
    "وريني تاني",
    "اظهر تاني",
    "القائمه تاني",
    "القائمة تاني",
    "show again",
    "repeat",
    "repeat that",
    "show it again",
)

MENU_PHRASES = (
    "المنيو",
    "منيو",
    "قائمه الطعام",
    "قائمه الاكل",
    "قائمه الاسعار",
    "ابعتلي المنيو",
    "ابعت المنيو",
    "عايز المنيو",
    "عاوز المنيو",
    "ممكن المنيو",
    "وريني المنيو",
    "اشوف المنيو",
    "عايز اشوف المنيو",
    "عاوز اشوف المنيو",
    "ممكن اشوف المنيو",
    "فين المنيو",
    "اريد المنيو",
    "ارسل المنيو",
    "ابعث المنيو",
    "show menu",
    "show me the menu",
    "send me the menu",
    "food menu",
    "menu please",
)

BROWSE_PHRASES = (
    "اتصفح",
    "اتفرج",
    "اشوف الاصناف",
    "اختار من المنيو",
    "اختار من القائمة",
    "browse menu",
    "browse",
    "menu",
)

DIRECT_ORDER_PHRASES = (
    "اكتب طلبي",
    "اكتب الطلب",
    "عارف هطلب ايه",
    "عارف طلبي",
    "مباشره",
    "مباشر",
    "اطلب على طول",
    "هقولك طلبي",
    "هكتبلك الطلب",
    "direct order",
    "type my order",
    "i know what i want",
    "order directly",
)


# =========================================================
# NORMALIZATION
# =========================================================

def _normalize(text):
    """
    Normalize Arabic and English text for matching.

    This does not translate words. It only removes common
    spelling and formatting differences.
    """
    text = str(text or "").strip().casefold()

    digit_map = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )
    text = text.translate(digit_map)

    text = (
        text.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ى", "ي")
        .replace("ة", "ه")
        .replace("ؤ", "و")
        .replace("ئ", "ي")
    )

    text = re.sub(r"[؟?!.,،؛:()\[\]{}]+", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def _is_standalone_number(text):
    return bool(re.fullmatch(r"\s*[0-9٠-٩۰-۹]+\s*", str(text or "")))


def _extract_number(text):
    normalized = _normalize(text)

    match = re.search(r"\d+", normalized)
    if match:
        return int(match.group())

    number_words = {
        "واحد": 1,
        "واحده": 1,
        "واحدة": 1,
        "one": 1,

        "اتنين": 2,
        "اثنين": 2,
        "تنين": 2,
        "two": 2,

        "ثلاثه": 3,
        "ثلاثة": 3,
        "تلاته": 3,
        "three": 3,

        "اربعه": 4,
        "أربعة": 4,
        "four": 4,

        "خمسه": 5,
        "خمسة": 5,
        "five": 5,

        "سته": 6,
        "ستة": 6,
        "six": 6,

        "سبعه": 7,
        "سبعة": 7,
        "seven": 7,

        "تمانيه": 8,
        "ثمانيه": 8,
        "ثمانية": 8,
        "eight": 8,

        "تسعه": 9,
        "تسعة": 9,
        "nine": 9,

        "عشره": 10,
        "عشرة": 10,
        "ten": 10,
    }

    for word, number in number_words.items():
        normalized_word = _normalize(word)

        if normalized == normalized_word:
            return number

        if re.search(
            rf"(?<!\w){re.escape(normalized_word)}(?!\w)",
            normalized,
        ):
            return number

    return None


def _contains_any(text, phrases):
    normalized = _normalize(text)

    for phrase in phrases:
        candidate = _normalize(phrase)

        if not candidate:
            continue

        if normalized == candidate:
            return True

        if re.search(
            rf"(?<!\w){re.escape(candidate)}(?!\w)",
            normalized,
        ):
            return True

    return False


def _similarity(left, right):
    left = _normalize(left)
    right = _normalize(right)

    if not left or not right:
        return 0.0

    return SequenceMatcher(None, left, right).ratio()


# =========================================================
# INTENT HELPERS
# =========================================================

def _is_back_request(text):
    return _contains_any(text, BACK_PHRASES)


def _is_repeat_request(text):
    return _contains_any(text, REPEAT_PHRASES)


def _is_menu_request(text):
    normalized = _normalize(text)

    if _contains_any(normalized, MENU_PHRASES):
        return True

    return bool(
        re.search(
            r"\b(menu|food menu|show menu|show me the menu|"
            r"send me the menu|menu please)\b",
            normalized,
        )
    )


def _is_yes(text):
    normalized = _normalize(text)

    if normalized in {_normalize(word) for word in YES_WORDS}:
        return True

    return _contains_any(
        normalized,
        (
            "ايوه ضيف",
            "اه ضيف",
            "yes please",
            "add more",
            "another item",
            "عايز اضيف",
            "عاوز اضيف",
            "عايز حاجه تانيه",
            "عاوز حاجه تانيه",
            "ضيف كمان",
        ),
    )


def _is_no(text):
    normalized = _normalize(text)

    if normalized in {_normalize(word) for word in NO_WORDS}:
        return True

    return _contains_any(
        normalized,
        (
            "مش عايز اضيف",
            "مش عاوز اضيف",
            "مش عايز حاجه تانيه",
            "مش عاوز حاجه تانيه",
            "that's all",
            "no more",
        ),
    )


def _is_skip(text):
    normalized = _normalize(text)

    if normalized in {_normalize(word) for word in SKIP_WORDS}:
        return True

    return False


def _detect_service(text):
    normalized = _normalize(text)

    if normalized == "1" or _contains_any(
        normalized,
        ("دليفري", "توصيل", "توصيل للبيت", "delivery", "home delivery"),
    ):
        return "delivery"

    if normalized == "2" or _contains_any(
        normalized,
        (
            "صاله",
            "داخل المطعم",
            "في المطعم",
            "تناول الطعام",
            "dine in",
            "dine-in",
            "eat in",
            "inside",
        ),
    ):
        return "dine_in"

    if normalized == "3" or _contains_any(
        normalized,
        (
            "استلام",
            "استلم الطلب",
            "استلام الطلب",
            "من المطعم",
            "pickup",
            "pick up",
            "takeaway",
            "take away",
        ),
    ):
        return "pickup"

    return None


def _detect_order_method(text):
    normalized = _normalize(text)

    if normalized == "1" or _contains_any(normalized, BROWSE_PHRASES):
        return "browse"

    if normalized == "2" or _contains_any(normalized, DIRECT_ORDER_PHRASES):
        return "direct"

    return None


# =========================================================
# REPLIES
# =========================================================

GREETING_REPLY = (
    "وعليكم السلام ورحمة الله وبركاته ❤️\n"
    "أهلاً بيك في مطعم Bremer، يسعدنا نخدمك.\n"
    "تحب تطلب إزاي؟\n\n"
    "1️⃣ Delivery – توصيل للبيت\n"
    "2️⃣ Dine In – تناول الطعام داخل المطعم\n"
    "3️⃣ Pickup – استلام الطلب من المطعم\n\n"
    "اكتب رقم الاختيار أو اسمه."
)

SERVICE_OPTIONS_REPLY = GREETING_REPLY

ORDER_METHOD_REPLY = (
    "تمام يا فندم ❤️\n"
    "تحب تختار طلبك إزاي؟\n\n"
    "1️⃣ أتصفح المنيو وأختار الأصناف.\n"
    "2️⃣ أكتب طلبي مباشرة.\n\n"
    "وتقدر كمان تكتب اسم الأكل اللي عايزه مباشرة."
)

MENU_REPLY = (
    "طبعًا يا فندم ❤️\n\n"
    f"🔗 رابط منيو مطعم Bremer:\n{MENU_URL}\n\n"
    "📋 أقسام المنيو:"
)


# =========================================================
# CONVERSATION STATE
# =========================================================

def _session_value(session, key, default=None):
    if isinstance(session, dict):
        return session.get(key, default)

    return getattr(session, key, default)


def _get_flow_state(session):
    raw_state = _session_value(session, "conversation_state", {}) or {}

    if isinstance(raw_state, str):
        try:
            import json
            raw_state = json.loads(raw_state)
        except Exception:
            raw_state = {}

    if not isinstance(raw_state, dict):
        raw_state = {}

    state = dict(raw_state)

    flow = state.get("flow")
    if not isinstance(flow, dict):
        flow = {}

    return state, dict(flow)


def _save_flow(session_id, state, flow, service_type=None):
    state = dict(state or {})
    state["flow"] = dict(flow or {})
    state["flow"].pop("_last_text", None)

    # The 'unclear message' counter only lives while the customer
    # stays in the same stage.
    if state["flow"].get("unclear_stage") != state["flow"].get("stage"):
        state["flow"].pop("unclear_stage", None)
        state["flow"].pop("unclear_count", None)

    return update_conversation_session(
        session_id=session_id,
        conversation_state=state,
        service_type=service_type or flow.get("service_type"),
    )


def _response(reply, stage, service_type=None, **extra):
    result = {
        "success": True,
        "order_updated": False,
        "pending_confirmation": False,
        "reply": reply,
        "conversation_stage": stage,
    }

    if service_type:
        result["service_type"] = service_type

    result.update(extra)

    return result


def _set_stage(session_id, state, flow, stage):
    flow["stage"] = stage

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )


# =========================================================
# CUSTOMER DATA HELPERS
# =========================================================

def _extract_phone(text):
    digit_map = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )

    text = str(text or "").translate(digit_map)
    digits = re.sub(r"\D", "", text)

    if digits.startswith("0020"):
        digits = digits[4:]
    elif digits.startswith("20") and len(digits) >= 12:
        digits = digits[2:]

    if len(digits) == 11 and digits.startswith("01"):
        return digits

    return None


def _looks_like_name(text):
    value = str(text or "").strip()

    if len(value) < 2 or len(value) > 80:
        return False

    if re.search(r"\d", value):
        return False

    if len(value.split()) > 5:
        return False

    if _is_menu_request(value):
        return False

    return True


# =========================================================
# DATABASE MENU HELPERS
# =========================================================

def _load_categories():
    categories = get_all_categories() or []

    return [
        category
        for category in categories
        if isinstance(category, dict)
        and category.get("id") is not None
        and category.get("name")
    ]


def _load_category_meals(category_id):
    meals = get_meals_by_category(category_id) or []

    return [
        meal
        for meal in meals
        if isinstance(meal, dict)
        and meal.get("is_available", False)
    ]


def _show_categories(session_id, state, flow):
    try:
        categories = _load_categories()
    except Exception:
        return _response(
            "معلش يا فندم، حصلت مشكلة أثناء تحميل أقسام المنيو. حاول تاني بعد شوية.",
            flow.get("stage"),
            flow.get("service_type"),
        )

    if not categories:
        return _response(
            "حاليًا مش قادرين نعرض أقسام المنيو. ممكن تحاول مرة تانية؟",
            flow.get("stage"),
            flow.get("service_type"),
        )

    flow["categories"] = [
        {
            "id": category["id"],
            "name": category["name"],
        }
        for category in categories
    ]

    flow["stage"] = "select_category"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [
        MENU_REPLY,
        "",
    ]

    for index, category in enumerate(categories, start=1):
        lines.append(f"{index}. {category['name']}")

    lines.extend([
        "",
        "👉 اختار رقم القسم أو اكتب اسمه (عربي أو English).",
        "↩️ للرجوع خطوة: اكتب ارجع خطوة.",
    ])

    return _response(
        "\n".join(lines),
        "select_category",
        flow.get("service_type"),
        menu_url=MENU_URL,
        categories=flow["categories"],
    )


def _find_named_option(text, options, name_key="name"):
    """
    Match an option by exact name, contained name, or a cautious
    fuzzy match. A numeric choice is accepted only when the
    complete message is a number, so quantities in sentences
    are not mistaken for menu indexes.
    """
    if not options:
        return None

    normalized = _normalize(text)

    if _is_standalone_number(text):
        number = _extract_number(text)

        if number is not None and 1 <= number <= len(options):
            return options[number - 1]

    exact_matches = [
        option
        for option in options
        if _normalize(option.get(name_key)) == normalized
    ]

    if len(exact_matches) == 1:
        return exact_matches[0]

    contained_matches = [
        option
        for option in options
        if _normalize(option.get(name_key))
        and _normalize(option.get(name_key)) in normalized
    ]

    if len(contained_matches) == 1:
        return contained_matches[0]

    # Fuzzy matching is only used for a close single match.
    scored = [
        (_similarity(normalized, option.get(name_key)), option)
        for option in options
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)

    if scored and scored[0][0] >= 0.88:
        if len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.08:
            return scored[0][1]

    return None


# Customers write Arabic, the database stores English category names.
# alias (normalized Arabic/English words) -> normalized category name.
CATEGORY_ALIASES = {
    "appetizers": ("مقبلات", "مشهيات", "appetizer", "starters"),
    "asian dishes": ("اسيوي", "اسيويه", "اسيان", "asian"),
    "buns": ("بنز", "buns", "bun"),
    "cold drinks": (
        "مشروبات باردة", "مشروبات بارده", "مشاريب باردة", "مشاريب بارده",
        "مشروب بارد", "مشروبات ساقعه", "مشاريب ساقعه", "كولد درينك",
        "cold drink", "عصير", "عصاير", "juice", "soda",
    ),
    "desserts": ("حلويات", "حلو", "ديسرت", "dessert"),
    "hot coffee": (
        "قهوه ساخنه", "قهوه سخنه", "هوت كوفي", "hot coffee",
        "مشروبات ساخنه", "مشروبات سخنه", "مشاريب ساخنه", "مشاريب سخنه",
        "مشروب ساخن", "hot drink", "hot drinks",
    ),
    "iced coffee": ("ايس كوفي", "قهوه مثلجه", "قهوه بارده", "iced coffee", "ice coffee"),
    "main dishes": ("اطباق رئيسيه", "وجبات رئيسيه", "طبق رئيسي", "ماين", "main"),
    "oriental meals": ("شرقي", "شرقيه", "اكل شرقي", "oriental"),
    "pasta": ("باستا", "مكرونه", "pasta"),
    "pizza": ("بيتزا", "بيتزه", "بيتسا", "pizza"),
    "rice dishes": ("اطباق ارز", "ارز", "رز", "rice"),
    "salads": ("سلطات", "سلطه", "salad"),
    "sandwiches": ("ساندوتش", "ساندويتش", "سندوتش", "سندويتش", "sandwich"),
    "shakes": ("ميلك شيك", "شيكات", "شيك", "shake"),
    "side dishes": ("اطباق جانبيه", "جانبيه", "سايد", "side"),
    "soft ice cream": ("ايس كريم", "ايسكريم", "سوفت", "ice cream"),
}


ALIAS_FUZZY_THRESHOLD = 0.78
ALIAS_FUZZY_MIN_LENGTH = 4

# Words that must never be "corrected" into a category name
# (e.g. "جنيه" looks like "جانبيه").
_FUZZY_SKIP_WORDS = {
    "جنيه", "جنيها", "جنيهات", "egp", "pound", "pounds", "اسعار", "سعر",
    "بكام", "فلوس", "ساعه", "ساعات", "قطعه", "قطع", "كمان", "تاني",
    "دلوقتي", "النهارده", "طلب", "طلبي", "الطلب", "اوردر", "الاوردر",
}


def _fuzzy_alias_hits(normalized):
    """
    Match the words (and word pairs) of the message against the
    aliases, tolerating spelling mistakes. Very short words are never
    fuzzy-matched, to avoid false positives.
    """

    hits = {}
    tokens = []

    for token in normalized.split():
        # Remove the Arabic definite article / common prefixes.
        for prefix in ("وال", "ال", "لل"):
            if token.startswith(prefix) and len(token) - len(prefix) >= 3:
                token = token[len(prefix):]
                break

        tokens.append(token)

    for target, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            alias = _normalize(alias)
            alias_words = alias.split()
            size = len(alias_words)

            if size == 1:
                if len(alias) < ALIAS_FUZZY_MIN_LENGTH:
                    continue

                windows = [
                    token for token in tokens
                    if len(token) >= ALIAS_FUZZY_MIN_LENGTH
                    and token not in _FUZZY_SKIP_WORDS
                    # a typo keeps the length about the same
                    and min(len(token), len(alias)) / max(len(token), len(alias)) >= 0.75
                ]
                threshold = ALIAS_FUZZY_THRESHOLD
            else:
                windows = [
                    " ".join(tokens[i:i + size])
                    for i in range(len(tokens) - size + 1)
                ]
                threshold = 0.8

            for window in windows:
                if SequenceMatcher(None, window, alias).ratio() >= threshold:
                    hits[target] = max(hits.get(target, 0), len(alias))
                    break

    return hits


def _find_category_by_alias(text, categories):
    matches, _kind = _match_categories(text, categories)

    return matches[0] if len(matches) == 1 else None


def _find_selected_category(text, flow):
    categories = flow.get("categories") or []

    return _find_named_option(
        text,
        categories,
        name_key="name",
    ) or _find_category_by_alias(text, categories)


def _show_category_meals(session_id, state, flow, category):
    try:
        meals = _load_category_meals(category["id"])
    except Exception:
        return _response(
            "معلش يا فندم، حصلت مشكلة أثناء تحميل أصناف القسم.",
            "select_category",
            flow.get("service_type"),
        )

    if not meals:
        return _response(
            f"القسم {category['name']} مفيهوش أصناف متاحة حاليًا.\n"
            "اختار قسم تاني من فضلك.",
            "select_category",
            flow.get("service_type"),
        )

    flow["selected_category"] = {
        "id": category["id"],
        "name": category["name"],
    }

    flow["category_meals"] = [
        {
            "id": meal["id"],
            "name": meal["name"],
        }
        for meal in meals
    ]

    flow["stage"] = "select_meal"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [
        "تمام يا فندم ❤️",
        "",
        f"🍽️ أصناف قسم {category['name']}:",
        "",
    ]

    for index, meal in enumerate(meals, start=1):
        lines.append(f"{index}. {meal['name']}")

    lines.extend([
        "",
        "👉 اختار رقم الصنف أو اكتب اسمه.",
        "↩️ للرجوع خطوة: اكتب ارجع خطوة.",
    ])

    return _response(
        "\n".join(lines),
        "select_meal",
        flow.get("service_type"),
        category=flow["selected_category"],
        meals=flow["category_meals"],
    )


def _find_selected_meal(text, flow):
    return _find_named_option(
        text,
        flow.get("category_meals") or [],
        name_key="name",
    )


# =========================================================
# MEAL VARIANTS AND PRICES
# =========================================================

def _show_meal_variants(session_id, state, flow, meal_reference):
    try:
        meal = get_meal_by_id(meal_reference["id"])
    except Exception:
        meal = None

    if not meal:
        return _response(
            "معلش يا فندم، مش قادر أوصل للصنف ده حاليًا. اختار صنف تاني.",
            "select_meal",
            flow.get("service_type"),
        )

    if not meal.get("is_available", False):
        return _response(
            "الصنف ده مش متاح حاليًا. اختار صنف تاني من فضلك.",
            "select_meal",
            flow.get("service_type"),
        )

    prices = meal.get("prices") or []

    if not prices:
        return _response(
            "معلش يا فندم، أسعار الصنف ده مش متاحة حاليًا. اختار صنف تاني.",
            "select_meal",
            flow.get("service_type"),
        )

    flow["selected_meal"] = {
        "id": meal["id"],
        "name": meal["name"],
        "prices": prices,
        "addons": meal.get("addons") or [],
    }

    # A meal with exactly one size has nothing to choose:
    # select it automatically and continue to the add-ons.
    if len(prices) == 1:
        only_variant = prices[0].get("variant") or "Standard"
        flow["selected_variant"] = only_variant

        intro = (
            "اختيار ممتاز ❤️\n"
            f"{meal['name']} متاح بحجم واحد:\n"
            f"{only_variant} — {prices[0].get('price')} جنيه"
        )

        result = _show_addons(session_id, state, flow)
        result["reply"] = intro + "\n\n" + result["reply"]
        result["selected_meal"] = flow["selected_meal"]
        result["prices"] = prices

        return result

    flow["stage"] = "select_variant"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [
        "اختيار ممتاز ❤️",
        "",
        f"💰 أسعار وأحجام {meal['name']}:",
        "",
    ]

    for index, price in enumerate(prices, start=1):
        variant = price.get("variant") or "Standard"
        amount = price.get("price")

        lines.append(f"{index}. {variant} — {amount} جنيه")

    lines.extend([
        "",
        "👉 اختار رقم الحجم أو اكتب اسمه.",
        "❓ تقدر تسأل عن الإضافات في أي وقت.",
    ])

    return _response(
        "\n".join(lines),
        "select_variant",
        flow.get("service_type"),
        selected_meal=flow["selected_meal"],
        prices=prices,
    )


def _find_selected_variant(text, flow):
    meal = flow.get("selected_meal") or {}
    prices = meal.get("prices") or []

    if not prices:
        return None

    normalized = _normalize(text)

    # A single available variant can be selected naturally
    # when the customer confirms the displayed option.
    if len(prices) == 1 and (
        _is_standalone_number(text)
        and _extract_number(text) == 1
        or normalized in {
            _normalize(prices[0].get("variant")),
            "standard",
            "عادي",
            "العادي",
            "تمام",
            "ماشي",
            "اه",
            "ايوه",
            "اختاره",
        }
    ):
        return prices[0]

    return _find_named_option(
        text,
        prices,
        name_key="variant",
    )


# =========================================================
# MEAL ADD-ONS
# =========================================================

def _show_addons(session_id, state, flow):
    meal = flow.get("selected_meal") or {}
    addons = meal.get("addons") or []

    if not addons:
        flow["selected_addons"] = []
        flow["stage"] = "collect_quantity"

        _save_flow(
            session_id,
            state,
            flow,
            service_type=flow.get("service_type"),
        )

        return _response(
            "الصنف ده مفيهوش إضافات متاحة حاليًا.\n"
            "تحب تطلب كام قطعة؟",
            "collect_quantity",
            flow.get("service_type"),
        )

    flow["stage"] = "select_addons"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [
        f"➕ إضافات {meal.get('name')}:",
        "",
    ]

    for index, addon in enumerate(addons, start=1):
        name = addon.get("name", "إضافة")
        price = addon.get("extra_price", 0)

        lines.append(f"{index}. {name} — {price} جنيه")

    lines.extend([
        "",
        "👉 اكتب أرقام الإضافات أو أسماءها.",
        "🚫 ولو مش عايز إضافات، اكتب: لا.",
        "✂️ ولو عايز تشيل مكوّن من الأكل، اكتب: من غير + المكوّن.",
    ])

    return _response(
        "\n".join(lines),
        "select_addons",
        flow.get("service_type"),
        addons=addons,
    )


def _find_selected_addons(text, flow):
    meal = flow.get("selected_meal") or {}
    addons = meal.get("addons") or []

    if _is_skip(text):
        return []

    normalized = _normalize(text)
    selected = []

    # Accept multiple numeric choices, e.g. "1 و 3".
    digit_map = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )
    digit_text = str(text or "").translate(digit_map)

    numbers = [
        int(number)
        for number in re.findall(r"\d+", digit_text)
    ]

    for number in numbers:
        if 1 <= number <= len(addons):
            selected.append(addons[number - 1])

    # Also match addon names in natural-language messages.
    for addon in addons:
        addon_name = _normalize(addon.get("name"))

        if addon_name and addon_name in normalized:
            selected.append(addon)

    unique = {}

    for addon in selected:
        if addon.get("id") is not None:
            unique[addon["id"]] = addon

    return list(unique.values())


# =========================================================
# CART HELPERS
# =========================================================

def _cart_summary(session_id):
    cart = get_order(session_id) or []
    total = calculate_total(session_id)

    if not cart:
        return "السلة لسه فاضية يا فندم.", [], total

    lines = [
        "🛒 مراجعة طلبك يا فندم ❤️",
        "",
    ]

    notes = _load_item_notes(session_id)
    used_notes = set()

    for index, item in enumerate(cart, start=1):
        name = item.get("meal_name") or item.get("name") or "صنف"
        quantity = item.get("quantity", 1)
        variant = item.get("variant") or "Standard"

        line_total = item.get("total_price")
        if line_total is None:
            line_total = item.get("subtotal")

        lines.append(f"{index}. {name}")
        lines.append(f"   • الحجم: {variant}")
        lines.append(f"   • الكمية: {quantity}")

        item_addons = item.get("addons") or []
        if item_addons:
            addon_names = [
                addon.get("name", "إضافة")
                for addon in item_addons
            ]
            lines.append(f"   • الإضافات: {', '.join(addon_names)}")

        removed = _match_item_note(
            notes,
            used_notes,
            name,
            variant,
            quantity,
        )

        if removed:
            lines.append("   • بدون: " + "، ".join(removed))

        if line_total is not None:
            lines.append(f"   • السعر: {line_total} جنيه")

        lines.append("")

    lines.extend([
        "━━━━━━━━━━━━━━",
        f"💵 الإجمالي: {total} جنيه",
    ])

    return "\n".join(lines), cart, total


def _add_selected_meal(session_id, state, flow):
    meal = flow.get("selected_meal") or {}
    variant = flow.get("selected_variant")
    addons = flow.get("selected_addons") or []
    quantity = flow.get("quantity", 1)

    addon_ids = [
        addon["id"]
        for addon in addons
        if addon.get("id") is not None
    ]

    try:
        result = add_meal_to_order(
            meal_name=meal.get("name"),
            meal_id=meal.get("id"),
            quantity=quantity,
            session_id=session_id,
            variant=variant,
            addon_ids=addon_ids,
        )
    except Exception:
        result = None

    if result is None:
        return _response(
            "معلش يا فندم، مقدرتش أضيف الصنف للسلة. ممكن نحاول تاني؟",
            "collect_quantity",
            flow.get("service_type"),
        )

    exclusions = flow.pop("pending_exclusions", None) or []

    if exclusions:
        item_notes = state.get("item_notes")
        item_notes = list(item_notes) if isinstance(item_notes, list) else []

        item_notes.append({
            "meal_name": meal.get("name"),
            "variant": variant,
            "quantity": quantity,
            "exclusions": exclusions,
        })

        state["item_notes"] = item_notes

    flow.pop("selected_meal", None)
    flow.pop("selected_variant", None)
    flow.pop("selected_addons", None)
    flow.pop("quantity", None)

    flow["stage"] = "ask_add_more"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    summary, cart, total = _cart_summary(session_id)

    return _response(
        (
            "تم إضافة الصنف للسلة بنجاح ❤️\n\n"
            f"{summary}\n\n"
            "تحب تضيف صنف تاني؟"
        ),
        "ask_add_more",
        flow.get("service_type"),
        order_updated=True,
        cart=cart,
        total=total,
    )


# =========================================================
# SERVICE FLOW
# =========================================================

def _start_service(session_id, state, old_flow, service_type):
    flow = {
        "stage": None,
        "greeted": True,
        "service_type": service_type,
    }

    if service_type in {"delivery", "pickup"}:
        flow["stage"] = "collect_name"

        if service_type == "delivery":
            message = (
                "تحت أمرك ❤️ هنجهز طلب التوصيل.\n"
                "ممكن أعرف اسم حضرتك؟"
            )
        else:
            message = (
                "تحت أمرك ❤️ هنجهز طلب الاستلام من المطعم.\n"
                "ممكن أعرف اسم حضرتك؟"
            )

    elif service_type == "dine_in":
        flow["stage"] = "collect_party_size"
        message = (
            "أهلاً بيك في صالة Bremer ❤️\n"
            "الطلب هيكون لكام شخص؟"
        )

    else:
        return _response(SERVICE_OPTIONS_REPLY, "service_selection")

    _save_flow(
        session_id,
        state,
        flow,
        service_type=service_type,
    )

    return _response(
        message,
        flow["stage"],
        service_type,
    )


def _start_order_method(session_id, state, flow):
    flow["stage"] = "choose_order_method"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    return _response(
        ORDER_METHOD_REPLY,
        "choose_order_method",
        flow.get("service_type"),
    )


# =========================================================
# NAVIGATION: BACK / REPEAT
# =========================================================

def _repeat_current_stage(session_id, state, flow):
    stage = flow.get("stage")
    service_type = flow.get("service_type")

    if stage == "service_selection":
        return _response(GREETING_REPLY, stage)

    if stage == "choose_order_method":
        return _response(ORDER_METHOD_REPLY, stage, service_type)

    if stage == "select_category":
        return _show_categories(session_id, state, flow)

    if stage == "select_meal":
        category = flow.get("selected_category")
        if category:
            return _show_category_meals(
                session_id,
                state,
                flow,
                category,
            )

    if stage == "select_variant":
        meal = flow.get("selected_meal") or {}
        prices = meal.get("prices") or []

        lines = [
            f"دي الأحجام والأسعار المتاحة لـ {meal.get('name', 'الصنف')}:",
            "",
        ]

        for index, price in enumerate(prices, start=1):
            lines.append(
                f"{index}. {price.get('variant') or 'Standard'}"
                f" — {price.get('price')} جنيه"
            )

        lines.append("")
        lines.append("اختار الحجم أو اكتب اسمه.")

        return _response("\n".join(lines), stage, service_type, prices=prices)

    if stage == "select_addons":
        return _show_addons(session_id, state, flow)

    if stage == "collect_quantity":
        return _response(
            "تحب تطلب كام قطعة من الصنف ده؟",
            stage,
            service_type,
        )

    if stage == "ask_add_more":
        summary, cart, total = _cart_summary(session_id)
        return _response(
            f"{summary}\n\nتحب تضيف صنف تاني؟",
            stage,
            service_type,
            cart=cart,
            total=total,
        )

    if stage in {"cart_review", "order_ready_for_confirmation"}:
        summary, cart, total = _cart_summary(session_id)
        return _response(
            f"{summary}\n\nهل الطلب كده تمام؟",
            "cart_review",
            service_type,
            cart=cart,
            total=total,
        )

    prompts = {
        "collect_name": "ممكن أعرف اسم حضرتك؟",
        "collect_phone": "ممكن رقم الموبايل للتواصل مع حضرتك؟",
        "collect_address": "ممكن تبعت عنوان التوصيل بالتفصيل؟",
        "collect_pickup_time": "تحب تستلم الطلب في وقت معين؟",
        "collect_party_size": "الطلب هيكون لكام شخص؟",
        "dine_in_reservation_question": (
            "هل عندك حجز مسبق في المطعم؟\n"
            "1. أيوه، عندي حجز.\n"
            "2. لا، هطلب مباشرة."
        ),
        "collect_reservation_details": "ابعت اسم الحجز أو رقم الحجز.",
    }

    if stage in prompts:
        return _response(prompts[stage], stage, service_type)

    return _response(
        "ممكن توضحلي تحب نكمل منين؟",
        stage or "greeting",
        service_type,
    )


def _go_back(session_id, state, flow):
    """
    Return to the previous meaningful screen without deleting
    customer information or the cart.
    """
    stage = flow.get("stage")
    service_type = flow.get("service_type")

    if stage == "select_meal":
        return _show_categories(session_id, state, flow)

    if stage == "select_variant":
        return _back_to_meal_list(session_id, state, flow)

    if stage == "select_addons":
        meal = flow.get("selected_meal") or {}
        prices = meal.get("prices") or []

        # One size only: there is no size screen to return to.
        if len(prices) == 1:
            return _back_to_meal_list(session_id, state, flow)

        flow.pop("selected_addons", None)
        flow.pop("selected_variant", None)
        flow["stage"] = "select_variant"

        _save_flow(session_id, state, flow, service_type=service_type)

        lines = [
            f"نرجع لاختيار حجم {meal.get('name', 'الصنف')} ❤️",
            "",
        ]

        for index, price in enumerate(prices, start=1):
            lines.append(
                f"{index}. {price.get('variant') or 'Standard'}"
                f" — {price.get('price')} جنيه"
            )

        lines.extend(["", "اختار الحجم أو اكتب اسمه."])

        return _response("\n".join(lines), "select_variant", service_type)

    if stage == "collect_quantity":
        meal = flow.get("selected_meal") or {}

        if meal.get("addons"):
            return _show_addons(session_id, state, flow)

        return _go_back_to_variant(session_id, state, flow)

    if stage == "select_category":
        flow["stage"] = "choose_order_method"
        return _start_order_method(session_id, state, flow)

    if stage == "choose_order_method":
        if service_type == "delivery":
            flow["stage"] = "collect_address"
            prompt = (
                "نرجع لبيانات التوصيل.\n"
                "ممكن تبعت عنوان التوصيل بالتفصيل؟"
            )
        elif service_type == "pickup":
            flow["stage"] = "collect_pickup_time"
            prompt = (
                "نرجع لميعاد الاستلام.\n"
                "تحب تستلم الطلب في وقت معين؟"
            )
        elif service_type == "dine_in":
            flow["stage"] = "dine_in_reservation_question"
            prompt = (
                "هل عندك حجز مسبق في المطعم؟\n"
                "1. أيوه، عندي حجز.\n"
                "2. لا، هطلب مباشرة."
            )
        else:
            flow["stage"] = "service_selection"
            prompt = GREETING_REPLY

        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(prompt, flow["stage"], service_type)

    if stage == "collect_phone":
        flow["stage"] = "collect_name"
        prompt = "ممكن أعرف اسم حضرتك؟"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(prompt, flow["stage"], service_type)

    if stage == "collect_address":
        flow["stage"] = "collect_phone"
        prompt = "ممكن رقم الموبايل للتواصل مع حضرتك؟"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(prompt, flow["stage"], service_type)

    if stage == "collect_pickup_time":
        flow["stage"] = "collect_phone"
        prompt = "ممكن رقم الموبايل للتواصل بخصوص طلب الاستلام؟"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(prompt, flow["stage"], service_type)

    if stage == "collect_party_size":
        flow["stage"] = "service_selection"
        flow.pop("service_type", None)
        _save_flow(session_id, state, flow)
        return _response(GREETING_REPLY, "service_selection")

    if stage == "dine_in_reservation_question":
        flow["stage"] = "collect_party_size"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(
            "الطلب هيكون لكام شخص؟",
            flow["stage"],
            service_type,
        )

    if stage == "collect_reservation_details":
        flow["stage"] = "dine_in_reservation_question"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(
            "هل عندك حجز مسبق في المطعم؟\n"
            "1. أيوه، عندي حجز.\n"
            "2. لا، هطلب مباشرة.",
            flow["stage"],
            service_type,
        )

    if stage == "ask_add_more":
        return _show_categories(session_id, state, flow)

    if stage == "cart_review":
        flow["stage"] = "ask_add_more"
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(
            "تحب تضيف صنف تاني أو تعدل طلبك؟",
            flow["stage"],
            service_type,
        )

    if stage == "order_ready_for_confirmation":
        flow["stage"] = "cart_review"
        _save_flow(session_id, state, flow, service_type=service_type)
        summary, cart, total = _cart_summary(session_id)
        return _response(
            f"{summary}\n\nتقدر تأكد الطلب أو ترجع تعدله.",
            "cart_review",
            service_type,
            cart=cart,
            total=total,
        )

    return _response(
        "دي أول خطوة متاحة في المرحلة الحالية. تحب أعرض الاختيارات الموجودة؟",
        stage,
        service_type,
    )


def _go_back_to_variant(session_id, state, flow):
    meal = flow.get("selected_meal") or {}
    prices = meal.get("prices") or []

    if len(prices) == 1:
        return _back_to_meal_list(session_id, state, flow)

    flow["stage"] = "select_variant"
    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [
        f"اختار حجم {meal.get('name', 'الصنف')}:",
        "",
    ]

    for index, price in enumerate(prices, start=1):
        lines.append(
            f"{index}. {price.get('variant') or 'Standard'}"
            f" — {price.get('price')} جنيه"
        )

    return _response(
        "\n".join(lines),
        "select_variant",
        flow.get("service_type"),
        prices=prices,
    )


# =========================================================
# MESSAGE UNDERSTANDING: MODERATION + CONTEXTUAL INTENTS
# =========================================================
#
# Principle: the LLM interprets, the code validates and executes.
#
# 1. Every message that is not an obvious fast-path choice is
#    classified once by ai.message_understanding.analyze_message().
# 2. The moderation policy (warnings / temporary lock) runs BEFORE
#    any stage logic, so no stage can swallow an insult.
# 3. Questions (add-ons, sizes, price, availability, cart) are
#    answered from the database in any browsing stage and never
#    change the stage or the cart.
# 4. Selections are still validated against database-backed lists.

LOCK_MINUTES = 10
MAX_VIOLATIONS_BEFORE_LOCK = 3
ABUSE_CONFIDENCE = 0.6
INTENT_CONFIDENCE = 0.55
CLEAN_MESSAGES_TO_FORGIVE = 5
UNCLEAR_BEFORE_SHOWING_OPTIONS = 2

# Stages whose messages continue to understand_order() (free-form
# ordering). That function makes the single LLM call for the message
# and also classifies it, so the flow must not call the model again.
SINGLE_CALL_STAGES = {
    "choose_order_method",
    "ordering",
    "completed",
}

# Stages that collect personal data. Odd names or addresses must not
# be rejected as off-topic, only abuse is enforced here.
DATA_STAGES = {
    "service_selection",
    "collect_name",
    "collect_phone",
    "collect_address",
    "collect_pickup_time",
    "collect_party_size",
    "dine_in_reservation_question",
    "collect_reservation_details",
    "choose_order_method",
}

BROWSE_STAGES = {
    "select_category",
    "select_meal",
    "select_variant",
    "select_addons",
    "collect_quantity",
    "ask_add_more",
    "cart_review",
}

STAGE_DESCRIPTIONS = {
    "service_selection": "assistant asked: delivery, dine in, or pickup",
    "collect_name": "assistant asked for the customer's name",
    "collect_phone": "assistant asked for the phone number",
    "collect_address": "assistant asked for the delivery address",
    "collect_pickup_time": "assistant asked for the pickup time",
    "collect_party_size": "assistant asked how many people",
    "dine_in_reservation_question": "assistant asked if there is a reservation",
    "collect_reservation_details": "assistant asked for the reservation name or number",
    "choose_order_method": "assistant asked: browse the menu or type the order",
    "select_category": "assistant showed menu categories and asked to choose one",
    "select_meal": "assistant showed meals of a category and asked to choose one",
    "select_variant": "assistant showed the sizes and prices of the current meal and asked to choose a size",
    "select_addons": "assistant showed the add-ons of the current meal and asked which to add, or none",
    "collect_quantity": "assistant asked how many pieces",
    "ask_add_more": "assistant asked whether to add another item or review the cart",
    "cart_review": "assistant showed the cart and asked to confirm or edit",
    "ordering": "customer is typing the order freely",
}

REPROMPT_LINES = {
    "select_category": "اختار رقم القسم أو اكتب اسمه.",
    "select_meal": "اختار رقم الصنف أو اكتب اسمه.",
    "select_variant": "اختار رقم الحجم أو اكتب اسمه.",
    "select_addons": "اكتب أرقام الإضافات أو أسماءها، أو اكتب: لا.",
    "collect_quantity": "تحب تطلب كام قطعة؟",
    "ask_add_more": "تحب تضيف صنف تاني ولا نراجع السلة؟",
    "cart_review": "تحب تأكد الطلب ولا تعدل فيه؟",
}

WARNING_FIRST = (
    "يا فندم من فضلك التزم بالأسلوب المحترم عشان نقدر نخدمك 🙏\n"
    "أنا موجود أساعدك في أي حاجة تخص الطلب."
)

WARNING_SECOND = (
    "ده تنبيه تاني يا فندم، الألفاظ دي مش مقبولة.\n"
    "لو استمر الأسلوب ده هضطر أوقف المحادثة مؤقتًا."
)

WARNING_HARASSMENT = (
    "الكلام ده مش مقبول إطلاقًا يا فندم.\n"
    "المحادثة هنا مخصصة لخدمة الطلبات فقط، ولو استمر الأسلوب ده "
    "هضطر أوقف المحادثة."
)

OFF_TOPIC_REPLY = (
    "معلش يا فندم، أنا مساعد مطعم Bremer وأقدر أساعدك في المنيو "
    "والأسعار والطلبات والتوصيل بس 🙏"
)

COMPLAINT_REPLY = (
    "آسفين جدًا لو حصلت لحضرتك أي مشكلة، وكلامك مهم عندنا ❤️\n"
    "أنا مش بقدر أتابع الشكاوى من هنا، فياريت تتواصل مع المطعم "
    "مباشرة علشان يتابعوا معاك."
)

GIBBERISH_REPLY = "مش فاهم رسالتك يا فندم، ممكن توضحلي تقصد إيه؟"

NOT_SUPPORTED_YET_REPLY = (
    "تعديل الكمية أو حذف صنف أو إلغاء الطلب لسه مش متاح من هنا يا فندم.\n"
    "تقدر تضيف أصناف تانية أو تراجع الطلب وتكمل."
)


def _get_moderation(state):
    moderation = state.get("moderation")

    if not isinstance(moderation, dict):
        moderation = {}

    return {
        "violation_count": int(moderation.get("violation_count") or 0),
        "clean_streak": int(moderation.get("clean_streak") or 0),
        "locked_until": float(moderation.get("locked_until") or 0),
    }


def _store_moderation(state, moderation):
    state["moderation"] = dict(moderation)


def _check_lock(state, flow):
    """Return a reply while the session is temporarily locked."""

    moderation = _get_moderation(state)
    locked_until = moderation["locked_until"]

    if not locked_until:
        return None

    remaining = locked_until - time.time()

    if remaining > 0:
        minutes = max(1, int(remaining // 60) + 1)

        return _response(
            "المحادثة متوقفة مؤقتًا بسبب الألفاظ المسيئة.\n"
            f"تقدر تكمل بعد حوالي {minutes} دقيقة، والسلة محفوظة. 🙏",
            flow.get("stage") or "locked",
            flow.get("service_type"),
            locked=True,
        )

    # The lock expired: the customer keeps one strike.
    moderation["locked_until"] = 0
    moderation["violation_count"] = 1
    _store_moderation(state, moderation)

    return None


def _stage_prompt(session_id, state, flow):
    """Text that brings the customer back to the current question."""

    stage = flow.get("stage")

    if stage in {"ordering", "completed"}:
        return "اكتب اللي تحب تطلبه وأنا أساعدك."

    try:
        # _repeat_current_stage re-renders the current screen.
        # It does not change the stage.
        result = _repeat_current_stage(session_id, state, dict(flow))
        return result.get("reply") or ""
    except Exception:
        return ""


def _with_prompt(prefix, session_id, state, flow, **extra):
    prompt = _stage_prompt(session_id, state, flow)
    reply = prefix if not prompt else f"{prefix}\n\n{prompt}"

    return _response(
        reply,
        flow.get("stage") or "greeting",
        flow.get("service_type"),
        **extra,
    )


def _analysis_is(analysis, *intents):
    return bool(
        isinstance(analysis, dict)
        and analysis.get("intent") in intents
        and float(analysis.get("confidence") or 0) >= INTENT_CONFIDENCE
    )


def _entities(analysis):
    if isinstance(analysis, dict) and isinstance(
        analysis.get("entities"), dict
    ):
        return analysis["entities"]

    return {}


def _build_llm_context(session_id, flow):
    stage = flow.get("stage")
    meal = flow.get("selected_meal") or {}
    prices = meal.get("prices") or []
    addons = meal.get("addons") or []

    try:
        cart_items = len(get_order(session_id) or [])
    except Exception:
        cart_items = 0

    context = {
        "stage": stage,
        "stage_meaning": STAGE_DESCRIPTIONS.get(stage, ""),
        "service_type": flow.get("service_type"),
        "current_meal": meal.get("name"),
        "variants": [p.get("variant") or "Standard" for p in prices],
        "has_addons": bool(addons),
        "addons": [a.get("name") for a in addons],
        "selected_category": (flow.get("selected_category") or {}).get("name"),
        "categories": [
            c.get("name") for c in (flow.get("categories") or [])
        ][:30],
        "category_meals": [
            m.get("name") for m in (flow.get("category_meals") or [])
        ][:40],
        "cart_items": cart_items,
    }

    # While the customer is choosing a category or a meal he may name
    # any item of the menu, in Arabic or English.
    if stage in {"select_category", "select_meal"}:
        context["menu_items"] = [m["name"] for m in _all_meals()]

    return context


def _option_names(flow):
    names = []

    for key in ("categories", "category_meals"):
        names.extend(o.get("name") for o in (flow.get(key) or []))

    meal = flow.get("selected_meal") or {}
    names.extend(p.get("variant") for p in (meal.get("prices") or []))
    names.extend(a.get("name") for a in (meal.get("addons") or []))

    return {_normalize(n) for n in names if n}


def _is_fast_path(text, flow):
    """
    Messages that are obviously a plain choice, and carry no room
    for abuse, skip the LLM call.
    """

    normalized = _normalize(text)

    if not normalized:
        return True

    if _is_standalone_number(text):
        return True

    # Phone numbers: digits and separators only.
    if re.fullmatch(r"[\d\s\-+()٠-٩۰-۹]+", str(text)) and _extract_phone(text):
        return True

    simple_words = (
        {_normalize(w) for w in YES_WORDS}
        | {_normalize(w) for w in NO_WORDS}
        | {_normalize(w) for w in SKIP_WORDS}
    )

    if normalized in simple_words:
        return True

    # Exact name of something currently on screen.
    if normalized in _option_names(flow):
        return True

    # Short navigation phrases.
    if len(normalized.split()) <= 4 and (
        _is_back_request(text)
        or _is_repeat_request(text)
        or _is_menu_request(text)
    ):
        return True

    return False


def _analyze(text, session_id, flow):
    try:
        result = analyze_message(
            text,
            _build_llm_context(session_id, flow),
        )

        # Visible in the uvicorn window: source=llm means Ollama
        # answered; source=fallback means it did not.
        print(
            "ANALYSIS",
            f"stage={flow.get('stage')}",
            f"text={text[:40]!r}",
            f"-> {result.get('message_type')}/{result.get('intent')}",
            f"conf={result.get('confidence')}",
            f"source={result.get('source')}",
        )

        return result
    except Exception as error:
        print("ANALYZE ERROR:", str(error))

        return {
            "message_type": "normal",
            "severity": 0,
            "intent": "unclear",
            "entities": {},
            "confidence": 0.0,
            "source": "error",
        }


def _note_clean_message(session_id, state, flow):
    """Forgive one violation after several clean messages."""

    moderation = _get_moderation(state)

    if moderation["violation_count"] <= 0:
        return

    moderation["clean_streak"] += 1

    if moderation["clean_streak"] >= CLEAN_MESSAGES_TO_FORGIVE:
        moderation["violation_count"] -= 1
        moderation["clean_streak"] = 0

    _store_moderation(state, moderation)
    _save_flow(session_id, state, flow, service_type=flow.get("service_type"))


def _apply_moderation(session_id, state, flow, analysis):
    """
    Enforce the conversation policy.

    Returns a response when the message must be answered by the
    policy (warning, lock, off-topic, complaint, gibberish) and must
    NOT be processed by the stage logic. Returns None otherwise.
    The stage and the cart are never changed here.
    """

    stage = flow.get("stage")
    message_type = analysis.get("message_type", "normal")
    confidence = float(analysis.get("confidence") or 0)

    if message_type in {"abusive", "harassment"} and confidence >= ABUSE_CONFIDENCE:
        moderation = _get_moderation(state)
        moderation["violation_count"] += 1
        moderation["clean_streak"] = 0

        if message_type == "harassment":
            moderation["violation_count"] = max(
                moderation["violation_count"], 2
            )

        count = moderation["violation_count"]

        if count >= MAX_VIOLATIONS_BEFORE_LOCK:
            moderation["locked_until"] = time.time() + LOCK_MINUTES * 60
            _store_moderation(state, moderation)
            _save_flow(
                session_id,
                state,
                flow,
                service_type=flow.get("service_type"),
            )

            return _response(
                "للأسف هنوقف المحادثة "
                f"{LOCK_MINUTES} دقايق بسبب الألفاظ المسيئة.\n"
                "السلة محفوظة وتقدر تكمل بعد كده بإذن الله. 🙏",
                stage or "locked",
                flow.get("service_type"),
                locked=True,
                warning=True,
            )

        _store_moderation(state, moderation)
        _save_flow(
            session_id,
            state,
            flow,
            service_type=flow.get("service_type"),
        )

        if message_type == "harassment":
            warning = WARNING_HARASSMENT
        elif count == 1:
            warning = WARNING_FIRST
        else:
            warning = WARNING_SECOND

        return _with_prompt(
            warning,
            session_id,
            state,
            flow,
            warning=True,
        )

    # The message is clean from the abuse point of view.
    _note_clean_message(session_id, state, flow)

    # Data-collection stages accept unusual text (names, addresses).
    if stage in DATA_STAGES:
        return None

    if message_type == "off_topic" and confidence >= INTENT_CONFIDENCE:
        return _with_prompt(OFF_TOPIC_REPLY, session_id, state, flow)

    if message_type == "complaint" and confidence >= INTENT_CONFIDENCE:
        return _with_prompt(COMPLAINT_REPLY, session_id, state, flow)

    if message_type == "gibberish" and confidence >= INTENT_CONFIDENCE:
        return _with_prompt(GIBBERISH_REPLY, session_id, state, flow)

    return None


# ---------------------------------------------------------
# Resolving references from the customer against the database
# ---------------------------------------------------------

def _lookup_meal_by_reference(reference, flow):
    """
    Turn the customer's words into a real database meal.
    The LLM reference is never trusted by itself.
    """

    reference = str(reference or "").strip()

    if not reference:
        return None

    match = _find_named_option(
        reference,
        flow.get("category_meals") or [],
        name_key="name",
    )

    if match:
        return match

    try:
        from backend.menu_service import get_meal_by_name

        meal = get_meal_by_name(reference)
    except Exception:
        meal = None

    if isinstance(meal, dict) and meal.get("id") is not None:
        return {"id": meal["id"], "name": meal.get("name")}

    return None


def _resolve_meal_for_question(flow, analysis):
    """
    The meal a question is about: the one the customer named, or the
    meal currently being configured. Returns (meal, is_current).
    """

    reference = _entities(analysis).get("item_ref")
    current = flow.get("selected_meal")

    if reference:
        found = _lookup_meal_by_reference(reference, flow)

        if found:
            if current and found.get("id") == current.get("id"):
                return current, True

            try:
                full = get_meal_by_id(found["id"])
            except Exception:
                full = None

            if isinstance(full, dict):
                return full, False

    if current:
        return current, True

    return None, False


def _format_variants(meal):
    lines = []

    for index, price in enumerate(meal.get("prices") or [], start=1):
        lines.append(
            f"{index}. {price.get('variant') or 'Standard'}"
            f" — {price.get('price')} جنيه"
        )

    return lines


def _format_addons(meal):
    lines = []

    for index, addon in enumerate(meal.get("addons") or [], start=1):
        lines.append(
            f"{index}. {addon.get('name', 'إضافة')}"
            f" — {addon.get('extra_price', 0)} جنيه"
        )

    return lines


def _reprompt_line(flow):
    return REPROMPT_LINES.get(flow.get("stage"), "")


def _join_reply(*parts):
    return "\n\n".join(part for part in parts if part)


_REVIEW_ROOTS = (
    "راجع", "مراجع", "سله", "حساب", "اكد", "تاكيد", "كفايه", "خلصت",
    "خلاص", "نخلص", "كده تمام", "كدا تمام", "تمام كده", "تمام كدا",
    "confirm", "review", "checkout", "finish", "done", "that s all",
)

_ADD_ROOTS = (
    "اضيف", "ضيف", "اضافه", "زود", "عايز صنف", "عاوز صنف",
    "حاجه تانيه", "صنف تاني", "صنف تانيه", "add", "another",
)

_CONFIRM_ROOTS = (
    "اكد", "تاكيد", "confirm", "خلاص", "كده تمام", "كدا تمام",
)

_EDIT_ROOTS = ("عدل", "تعديل", "غير", "اضيف", "ضيف", "modify", "edit")


def _is_negated(text):
    return bool(
        re.search(r"(^| )(مش|لا|ما|بدون|no|not)( |$)", _normalize(text))
    )


def _has_root(text, roots):
    normalized = _normalize(text)
    return any(root in normalized for root in roots)


def _starts_with_no(text):
    """True for answers like "لا تمام شكرا" / "no thanks"."""

    return bool(
        re.match(r"^(لا|لأ|لاء|no|nope|nah)( |$)", _normalize(text))
    )


def _wants_review(text):
    return _has_root(text, _REVIEW_ROOTS)


def _wants_add(text):
    return _has_root(text, _ADD_ROOTS)


def _wants_confirm(text):
    return not _is_negated(text) and _has_root(text, _CONFIRM_ROOTS)


def _wants_edit(text):
    return _has_root(text, _EDIT_ROOTS)


def _go_cart_review(session_id, state, flow):
    """Move to the cart review screen (the confirmation step)."""

    service_type = flow.get("service_type")
    summary, cart, total = _cart_summary(session_id)

    if not cart:
        return _response(
            "السلة لسه فاضية يا فندم. تحب تضيف صنف؟",
            flow.get("stage"),
            service_type,
        )

    flow["stage"] = "cart_review"

    _save_flow(session_id, state, flow, service_type=service_type)

    return _response(
        summary
        + "\n\n"
        + "هل الطلب كده تمام؟\n"
        + "1. تأكيد الطلب.\n"
        + "2. عايز أضيف أو أعدل حاجة.",
        "cart_review",
        service_type,
        cart=cart,
        total=total,
    )


def _back_to_meal_list(session_id, state, flow):
    """Drop the meal being configured and show the meal list again."""

    for key in (
        "selected_meal",
        "selected_variant",
        "selected_addons",
        "quantity",
        "pending_exclusions",
    ):
        flow.pop(key, None)

    category = flow.get("selected_category")

    if category:
        return _show_category_meals(session_id, state, flow, category)

    return _show_categories(session_id, state, flow)


def _handle_contextual_intent(session_id, state, flow, analysis, text=""):
    """
    Answer questions and handle context-dependent requests in any
    browsing stage, using database data only.

    Returns a response, or None when the normal stage logic should
    continue. Questions never change the cart.
    """

    if not isinstance(analysis, dict):
        return None

    stage = flow.get("stage")
    service_type = flow.get("service_type")

    if stage not in BROWSE_STAGES:
        return None

    intent = analysis.get("intent")

    if float(analysis.get("confidence") or 0) < INTENT_CONFIDENCE:
        return None

    # In these stages the stage logic owns the meaning of the
    # message ("review", "confirm", "add more" move the flow forward).
    if stage == "ask_add_more" and intent in {
        "view_cart", "review_order", "done_adding",
        "confirm_order", "add_more", "select_category",
    }:
        return None

    if stage == "cart_review" and intent in {
        "confirm_order", "add_more", "change_item", "done_adding",
    }:
        return None

    followup = _reprompt_line(flow)

    # ---- cart -------------------------------------------------
    if intent == "view_cart":
        summary, cart, total = _cart_summary(session_id)

        return _response(
            _join_reply(summary, followup),
            stage,
            service_type,
            cart=cart,
            total=total,
        )

    # ---- menu -------------------------------------------------
    if intent == "view_menu":
        return _show_categories(session_id, state, flow)

    # ---- add-ons ----------------------------------------------
    if intent == "ask_addons":
        meal, is_current = _resolve_meal_for_question(flow, analysis)

        if not meal:
            return _response(
                "تحب تعرف إضافات أنهي صنف؟ اختار الصنف الأول "
                "وأنا أعرضلك الإضافات المتاحة له.",
                stage,
                service_type,
            )

        prices = meal.get("prices") or []

        # Legacy sessions: one size, still waiting for a size.
        if stage == "select_variant" and is_current and len(prices) == 1:
            flow["selected_variant"] = prices[0].get("variant") or "Standard"
            return _show_addons(session_id, state, flow)

        if stage == "select_addons" and is_current:
            return _show_addons(session_id, state, flow)

        addons = meal.get("addons") or []

        if not addons:
            return _response(
                _join_reply(
                    f"{meal.get('name')} مفيهوش إضافات متاحة حاليًا.",
                    followup,
                ),
                stage,
                service_type,
            )

        note = ""

        if stage == "select_variant" and is_current:
            note = (
                "اختار الحجم الأول، وبعدها هتختار الإضافات اللي تعجبك."
            )

        return _response(
            _join_reply(
                f"الإضافات المتاحة لـ {meal.get('name')}:\n"
                + "\n".join(_format_addons(meal)),
                note or followup,
            ),
            stage,
            service_type,
            addons=addons,
        )

    # ---- sizes and prices -------------------------------------
    if intent in {"ask_sizes", "ask_price"}:
        meal, _ = _resolve_meal_for_question(flow, analysis)

        if not meal or not (meal.get("prices") or []):
            return None

        return _response(
            _join_reply(
                f"الأحجام والأسعار المتاحة لـ {meal.get('name')}:\n"
                + "\n".join(_format_variants(meal)),
                followup,
            ),
            stage,
            service_type,
            prices=meal.get("prices"),
        )

    # ---- availability -----------------------------------------
    if intent == "ask_availability":
        # A long sentence without a named item is probably about
        # something else; do not answer about the current meal.
        if (
            not _entities(analysis).get("item_ref")
            and len(_normalize(text).split()) > 3
        ):
            return None

        meal, _ = _resolve_meal_for_question(flow, analysis)

        if not meal:
            return None

        if "is_available" in meal and not meal.get("is_available"):
            text = f"للأسف {meal.get('name')} مش متاح حاليًا."
        else:
            text = f"{meal.get('name')} متاح حاليًا ❤️"

        return _response(
            _join_reply(text, followup),
            stage,
            service_type,
        )

    # ---- changing the current item ----------------------------
    if intent == "change_item" and stage in {
        "select_meal",
        "select_variant",
        "select_addons",
        "collect_quantity",
    }:
        return _back_to_meal_list(session_id, state, flow)

    if intent == "change_variant" and stage in {
        "select_addons",
        "collect_quantity",
    } and flow.get("selected_meal"):
        return _go_back_to_variant(session_id, state, flow)

    # ---- cart editing is not wired yet -------------------------
    if intent in {"remove_item", "cancel_order"} or (
        intent == "change_quantity"
        and stage in {"ask_add_more", "cart_review"}
    ):
        return _response(
            _join_reply(NOT_SUPPORTED_YET_REPLY, followup),
            stage,
            service_type,
        )

    # ---- small talk -------------------------------------------
    if intent == "chitchat":
        return _response(
            _join_reply("تحت أمرك يا فندم ❤️", followup),
            stage,
            service_type,
        )

    return None


def _log_unmatched(session_id, stage, text):
    """
    Keep a record of messages nobody could understand, so the owner
    can review them and teach the system (aliases, phrases).
    File: logs/unmatched_messages.jsonl (one JSON object per line).
    """

    try:
        os.makedirs("logs", exist_ok=True)

        with open(
            os.path.join("logs", "unmatched_messages.jsonl"),
            "a",
            encoding="utf-8",
        ) as handle:
            handle.write(
                json.dumps(
                    {
                        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "session_id": session_id,
                        "stage": stage,
                        "text": str(text or "")[:300],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    except Exception:
        pass


def _unclear_response(session_id, state, flow, default_reply):
    """
    Never answer the same sentence forever. The first time the
    default reply is used; after repeated failures the options are
    shown again together with what the customer can ask.
    """

    stage = flow.get("stage")
    service_type = flow.get("service_type")

    _log_unmatched(session_id, stage, flow.get("_last_text"))

    count = 0

    if flow.get("unclear_stage") == stage:
        count = int(flow.get("unclear_count") or 0)

    count += 1

    flow["unclear_stage"] = stage
    flow["unclear_count"] = count

    if count < UNCLEAR_BEFORE_SHOWING_OPTIONS:
        _save_flow(session_id, state, flow, service_type=service_type)
        return _response(default_reply, stage, service_type)

    result = _repeat_current_stage(session_id, state, flow)

    flow["unclear_stage"] = stage
    flow["unclear_count"] = count
    _save_flow(session_id, state, flow, service_type=service_type)

    hints = {
        "select_category": "💡 تقدر تكتب اسم القسم بالعربي، مثلًا: بيتزا.",
        "select_meal": "💡 تقدر تكتب اسم الصنف أو تسأل عن سعره.",
        "select_variant": "💡 تقدر تسأل عن الإضافات أو الأسعار في أي وقت.",
        "select_addons": "💡 تقدر تسأل عن السعر، أو تكتب: لا.",
    }

    reply_text = result.get("reply") or ""

    # Drop the intro of the menu screen ("طبعًا يا فندم ...") because
    # this message is not an answer to a menu request.
    reply_text = reply_text.replace("طبعًا يا فندم ❤️\n", "", 1).strip()

    result["reply"] = _join_reply(
        "🤔 مش متأكد فهمت قصدك، فهعرضلك الاختيارات تاني:",
        reply_text,
        hints.get(stage, ""),
    )

    return result


def apply_message_policy(session_id, message_type, confidence=0.7):
    """
    Apply the moderation policy to a message that was classified by
    understand_order() (free-form ordering path).

    Returns a response dict when the policy answers the message
    (warning, lock, off-topic, complaint, gibberish), otherwise None.
    """

    session = get_conversation_session(session_id)

    if not session:
        return None

    state, flow = _get_flow_state(session)

    analysis = {
        "message_type": message_type or "normal",
        "severity": 0,
        "intent": "unclear",
        "entities": {},
        "confidence": confidence if confidence is not None else 0.7,
        "source": "understand_order",
    }

    return _apply_moderation(session_id, state, flow, analysis)


# =========================================================
# UNDERSTANDING CONFIRMATION + INGREDIENT REMOVAL
# =========================================================
#
# When the system understood a category or a meal from a free
# sentence (typo, mixed Arabic/English, model interpretation, or a
# sentence with ingredient removal), it repeats what it understood
# and asks the customer to confirm before moving on.
# Clear choices (a number, an exact name) are accepted directly.

_EXCLUSION_TRIGGERS = (
    r"(?:من غير|من غيير|بدون|بلا|شيل|شيلي|اشيل|احذف|"
    r"ماتحطش|ما تحطش|ماتحطوش|ما تحطوش|without|remove|hold the|no)"
)

_EXCLUSION_STOP = (
    r"(?=\s+(?:و?(?:عايز|عاوز)|بس|لكن|مع|كمان|وكمان|but|with)(?:\s|$)"
    r"|\s+\d+(?:\s|$)|[.؟?!\n]|$)"
)

_EXCLUSION_RE = re.compile(
    rf"(?<!\S)({_EXCLUSION_TRIGGERS})\s+(.+?){_EXCLUSION_STOP}",
    re.IGNORECASE,
)

# Words that follow "no/without" but are not ingredients.
_EXCLUSION_STOPLIST = {
    "اضافات", "اضافه", "addons", "add ons", "addon", "extras", "extra",
    "حاجه", "اي حاجه", "شكرا", "شكراً", "thanks", "thank you",
    "something", "anything", "شيء", "شي", "مشكله",
}

# Words that start with "و" but are not "and + word".
_WAW_WORDS = {"ورق", "ورد", "وردي", "وسط", "وجبه", "ورك", "وجه"}

_FILLER_WORDS = {
    "عايز", "عاوز", "ممكن", "لو", "سمحت", "من", "فضلك", "و", "طب",
    "يا", "فندم", "اه", "ايوه", "تمام", "ok", "please", "i", "want",
    "need", "with", "الاكل", "الصنف", "ده",
}


def _split_ingredients(chunk):
    chunk = re.sub(r"[,،/&]+", " و ", chunk)

    groups = []
    current = []

    def flush():
        if current:
            groups.append(" ".join(current))
            current.clear()

    for token in chunk.split():
        low = _normalize(token)

        if low in {"و", "and"}:
            flush()
            continue

        # "وطماطم" = "و" + "طماطم"
        if token.startswith("و") and len(token) > 3 and low not in _WAW_WORDS:
            flush()
            current.append(token[1:])
            continue

        current.append(token)

    flush()

    return groups


def _split_exclusions(text):
    """
    Find ingredients the customer wants removed.

    Returns (ingredients, remaining_text). The remaining text is the
    message without the "without ..." phrases, so the rest of the
    sentence can still be understood.
    """

    original = str(text or "").strip()

    loose = re.sub(r"[أإآ]", "ا", original)
    loose = re.sub(r"[\u064B-\u0652\u0640]", "", loose)

    found = []
    spans = []

    for match in _EXCLUSION_RE.finditer(loose):
        ingredients = []

        for group in _split_ingredients(match.group(2)):
            if not group or len(group.split()) > 3 or len(group) > 30:
                continue

            if _normalize(group) in _EXCLUSION_STOPLIST:
                continue

            ingredients.append(group)

        if ingredients:
            found.extend(ingredients)
            spans.append(match.span())

    if not found:
        return [], original

    remaining = loose

    for start, end in reversed(spans):
        remaining = remaining[:start] + " " + remaining[end:]

    remaining = re.sub(r"\s+", " ", remaining).strip()

    unique = []
    seen = set()

    for item in found:
        key = _normalize(item)

        if key not in seen:
            seen.add(key)
            unique.append(item)

    return unique[:6], remaining


def _collect_exclusions(text, analysis):
    """Rules first; the model's suggestion only if it is in the text."""

    exclusions, remaining = _split_exclusions(text)

    if exclusions:
        return exclusions, remaining

    if (
        isinstance(analysis, dict)
        and float(analysis.get("confidence") or 0) >= 0.7
    ):
        normalized = _normalize(text)
        extra = []

        for item in _entities(analysis).get("exclusions") or []:
            key = _normalize(item)

            if (
                key
                and key in normalized
                and key not in _EXCLUSION_STOPLIST
            ):
                extra.append(item)

        if extra:
            return extra[:6], str(text or "").strip()

    return [], str(text or "").strip()


def _is_trivial_remainder(text):
    filler = {_normalize(word) for word in _FILLER_WORDS}

    return all(token in filler for token in _normalize(text).split())


def _merge_unique(existing, new_items):
    merged = list(existing or [])
    seen = {_normalize(item) for item in merged}

    for item in new_items:
        if _normalize(item) not in seen:
            seen.add(_normalize(item))
            merged.append(item)

    return merged[:8]


def _remember_exclusions(session_id, state, flow, exclusions):
    flow["pending_exclusions"] = _merge_unique(
        flow.get("pending_exclusions"),
        exclusions,
    )

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    return _with_prompt(
        "✂️ تمام، هسجّل: بدون "
        + "، ".join(flow["pending_exclusions"])
        + "\n(هتتسجل على الصنف اللي هتختاره)",
        session_id,
        state,
        flow,
    )


# ---------------------------------------------------------
# Notes shown in the cart (stored with the conversation)
# ---------------------------------------------------------

def _load_item_notes(session_id):
    try:
        session = get_conversation_session(session_id)
        notes = ((session or {}).get("conversation_state") or {}).get(
            "item_notes"
        )

        return notes if isinstance(notes, list) else []
    except Exception:
        return []


def _match_item_note(notes, used, name, variant, quantity):
    """First unused note that belongs to this cart line."""

    for index, note in enumerate(notes):
        if index in used:
            continue

        if (
            _normalize(note.get("meal_name")) == _normalize(name)
            and _normalize(note.get("variant")) == _normalize(variant)
            and str(note.get("quantity")) == str(quantity)
        ):
            used.add(index)
            return note.get("exclusions") or []

    return []


# ---------------------------------------------------------
# Menu lookups (Arabic or English, also inside a sentence)
# ---------------------------------------------------------

_MEALS_CACHE = {"time": 0.0, "items": []}


def _all_meals():
    """All meal names from the database, cached for 5 minutes."""

    now = time.time()

    if _MEALS_CACHE["items"] and now - _MEALS_CACHE["time"] < 300:
        return _MEALS_CACHE["items"]

    try:
        from backend.menu_service import get_all_meals

        meals = [
            {"id": meal.get("id"), "name": meal.get("name")}
            for meal in (get_all_meals() or [])
            if meal.get("id") is not None and meal.get("name")
        ]
    except Exception:
        meals = []

    if meals:
        _MEALS_CACHE["items"] = meals
        _MEALS_CACHE["time"] = now

    return meals


def _find_meal_in_text(text):
    """A meal name (as stored in the database) inside a sentence."""

    normalized = f" {_normalize(text)} "
    found = []

    for meal in _all_meals():
        name = _normalize(meal["name"])

        if name and f" {name} " in normalized:
            found.append((len(name), meal))

    if not found:
        return None

    found.sort(key=lambda pair: pair[0], reverse=True)

    if len(found) > 1 and found[0][0] == found[1][0]:
        return None

    return found[0][1]


def _detect_switch(text, flow):
    """
    The customer talks about another meal or category while he is
    still configuring an item ("I want hot drinks").
    """

    current = flow.get("selected_meal") or {}

    meal = _find_meal_in_text(text)

    if meal and meal.get("id") != current.get("id"):
        return "meal", meal

    matches, _kind = _match_categories(text, flow.get("categories") or [])

    if len(matches) == 1:
        return "category", matches[0]

    return None, None


def _find_exact_option(text, options, name_key="name"):
    """A number from the list, or the option's exact name."""

    if not options:
        return None

    if _is_standalone_number(text):
        number = _extract_number(text)

        if number is not None and 1 <= number <= len(options):
            return options[number - 1]

        return None

    normalized = _normalize(text)

    for option in options:
        if _normalize(option.get(name_key)) == normalized:
            return option

    return None


def _is_skip_addons_phrase(text):
    """"بدون إضافات" / "مش عايز إضافات" / "no extras"."""

    return bool(
        re.search(
            r"(?<!\S)(?:من غير|بدون|بلا|مش عايز|مش عاوز|مش محتاج|"
            r"مفيش|no|without|skip)\s+"
            r"(?:اضاف\w*|addons?|add ons|extras?|حاجه|اي حاجه)",
            _normalize(text),
        )
    )


_QUERY_STOPWORDS = {
    "عايز", "عاوز", "ممكن", "اطلب", "طب", "هل", "يوجد", "في", "فيه",
    "لو", "سمحت", "من", "فضلك", "واحد", "واحده", "ده", "دي", "يا",
    "فندم", "ايه", "اي", "عندكم", "عندك", "كمان", "بس", "مع", "و",
    "i", "want", "need", "can", "please", "the", "a", "an", "do",
    "you", "have", "with", "and", "order", "get", "some",
}


def _category_words():
    words = set()

    for target, aliases in CATEGORY_ALIASES.items():
        words.update(_normalize(target).split())

        for alias in aliases:
            words.update(_normalize(alias).split())

    return words


def _query_tokens(text, drop_category_words=True):
    stop = {_normalize(word) for word in _QUERY_STOPWORDS}
    category = _category_words() if drop_category_words else set()

    tokens = []

    for token in _normalize(text).split():
        if len(token) < 3 or token in stop or token in category:
            continue

        tokens.append(token)

    return tokens


def _token_matches(query, name_token):
    if query == name_token:
        return True

    if len(query) >= 3 and name_token.startswith(query):
        return True

    return (
        len(query) >= 5
        and len(name_token) >= 5
        and SequenceMatcher(None, query, name_token).ratio() >= 0.85
    )


def _partial_meal_matches(text, meals, drop_category_words=True):
    """
    Meals whose names contain all the meaningful words of the text.
    "special" -> Special Quattro; "chicken" -> every chicken meal.
    """

    tokens = _query_tokens(text, drop_category_words)

    if not tokens:
        return []

    matches = []

    for meal in meals or []:
        name_tokens = _normalize(meal.get("name")).split()

        if all(
            any(_token_matches(token, name) for name in name_tokens)
            for token in tokens
        ):
            matches.append(meal)

    return matches


def _llm_pick(text, options, kind):
    """
    Second chance: ask the model to choose from the real options.
    Returns the chosen option, or None. The caller must confirm it.
    """

    if not options or _is_standalone_number(text):
        return None

    try:
        result = choose_option(
            text,
            [option.get("name") for option in options],
            kind,
        )
    except Exception:
        result = None

    if not result or result.get("index") is None:
        return None

    if float(result.get("confidence") or 0) < 0.6:
        return None

    index = result["index"]

    return options[index] if 0 <= index < len(options) else None


def _rank_suggestions(text, options, limit=3):
    """The closest options by spelling, best first."""

    normalized = _normalize(text)
    scored = []

    for option in options or []:
        name = _normalize(option.get("name"))

        if not name:
            continue

        whole = SequenceMatcher(None, normalized, name).ratio()

        token = max(
            (
                SequenceMatcher(None, word, part).ratio()
                for word in normalized.split()
                for part in name.split()
                if len(word) >= 3 and len(part) >= 3
            ),
            default=0,
        )

        if whole >= 0.5 or token >= 0.7:
            scored.append((max(whole, token), option))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    return [option for _score, option in scored[:limit]]


def _exact_alias_hits(normalized):
    hits = {}

    for target, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            # Arabic prefixes (ال/لل/و/ب) may appear before EVERY word:
            # "المشروبات الباردة".
            words = [re.escape(w) for w in _normalize(alias).split()]
            pattern = (
                r"(?<!\S)(?:وال|ال|لل|ل|و|ب)?"
                + r"\s+(?:ال)?".join(words)
            )
            match = re.search(pattern, normalized)

            if match:
                hits[target] = match.start()
                break

    return hits


def _match_categories(text, categories):
    """
    All categories mentioned in the text.

    Returns (matches, kind). kind is "exact" for clean alias hits and
    "fuzzy" when spelling mistakes had to be tolerated.
    """

    normalized = _normalize(text)

    hits = _exact_alias_hits(normalized)
    kind = "exact"

    # The category's own name, written as stored in the database.
    for category in categories:
        name = _normalize(category.get("name"))

        if not name:
            continue

        found = re.search(
            rf"(?<!\S){re.escape(name)}(?!\S)",
            normalized,
        )

        if found:
            hits.setdefault(name, found.start())

    if not hits:
        hits = _fuzzy_alias_hits(normalized)
        kind = "fuzzy"

    # "قهوة" / "coffee" alone: hot or iced? (the customer chooses)
    if "hot coffee" not in hits and "iced coffee" not in hits:
        if re.search(r"(?<!\S)(?:ال)?(?:قهوه|كوفي|coffee)(?!\S)", normalized):
            hits["hot coffee"] = 0
            hits["iced coffee"] = 1

    matches = []

    for target, _ in sorted(hits.items(), key=lambda pair: pair[1]):
        for category in categories:
            if _normalize(category.get("name")) == target:
                matches.append(category)
                break

    return matches, kind


# ---------------------------------------------------------
# "Did you mean ...?" confirmation
# ---------------------------------------------------------

def _ask_understanding(
    session_id,
    state,
    flow,
    kind,
    target,
    exclusions=None,
    switch=False,
):
    exclusions = list(exclusions or [])

    flow["pending_understanding"] = {
        "kind": kind,
        "target": {
            "id": target.get("id"),
            "name": target.get("name"),
        },
        "exclusions": exclusions,
        "switch": bool(switch),
    }

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    if kind == "category":
        lines = [f"📂 قسم {target.get('name')}"]
    elif kind == "variant":
        lines = [f"📏 الحجم: {target.get('name')}"]
    else:
        lines = [f"🍽️ {target.get('name')}"]

    if exclusions:
        lines.append("✂️ بدون: " + "، ".join(exclusions))

    if switch:
        current = (flow.get("selected_meal") or {}).get("name")

        if current:
            lines.append(
                f"⚠️ ده هيلغي {current} لأنه لسه ما اتضافش للسلة."
            )

    reply = "\n".join(
        ["فهمت إنك تقصد:", ""]
        + lines
        + ["", "صح كده؟", "1. أيوه", "2. لا"]
    )

    return _response(
        reply,
        flow.get("stage"),
        flow.get("service_type"),
        understanding=flow["pending_understanding"],
    )


def _ask_choose_category(
    session_id,
    state,
    flow,
    matches,
    header=None,
    price_query=None,
):
    flow["pending_understanding"] = {
        "kind": "choose_category",
        "options": [
            {"id": category["id"], "name": category["name"]}
            for category in matches
        ],
    }

    if price_query:
        flow["pending_understanding"]["price_query"] = price_query

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [header or "لقيت أكتر من قسم في رسالتك 🤔", ""]

    for index, category in enumerate(matches, start=1):
        lines.append(f"{index}. {category['name']}")

    lines.extend([
        "",
        "👉 تحب تبدأ بأنهي؟ اكتب رقمه.",
        "وتقدر تضيف الباقي بعدها.",
    ])

    return _response(
        "\n".join(lines),
        flow.get("stage"),
        flow.get("service_type"),
    )


def _ask_choose_meal(
    session_id,
    state,
    flow,
    meals,
    exclusions=None,
    header=None,
):
    flow["pending_understanding"] = {
        "kind": "choose_meal",
        "options": [
            {"id": meal["id"], "name": meal["name"]} for meal in meals
        ],
        "exclusions": list(exclusions or []),
    }

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [header or "لقيت أكتر من صنف قريب من كلامك 🤔", ""]

    for index, meal in enumerate(meals, start=1):
        lines.append(f"{index}. {meal['name']}")

    if exclusions:
        lines.extend(["", "✂️ بدون: " + "، ".join(exclusions)])

    lines.extend(["", "👉 تقصد أنهي واحد؟ اكتب رقمه."])

    return _response(
        "\n".join(lines),
        flow.get("stage"),
        flow.get("service_type"),
    )


def _resolve_pending_understanding(session_id, state, flow, text):
    """
    Handle the customer's answer to "did you mean ...?".

    Returns a response, or None when the customer ignored the question
    (the pending question is dropped and the message is processed
    normally).
    """

    pending = flow.get("pending_understanding")

    if not isinstance(pending, dict):
        return None

    kind = pending.get("kind")

    # ---- several candidates: pick one ------------------------------
    if kind in {"choose_category", "choose_meal"}:
        options = pending.get("options") or []
        chosen = _find_named_option(text, options, name_key="name")

        flow.pop("pending_understanding", None)

        if not chosen:
            return None

        if kind == "choose_category":
            if pending.get("price_query"):
                return _answer_price_query(
                    session_id,
                    state,
                    flow,
                    pending["price_query"],
                    chosen,
                    flow.get("categories") or [],
                )

            return _show_category_meals(session_id, state, flow, chosen)

        exclusions = pending.get("exclusions") or []

        if exclusions:
            flow["pending_exclusions"] = _merge_unique(
                flow.get("pending_exclusions"),
                exclusions,
            )

        return _show_meal_variants(session_id, state, flow, chosen)

    # ---- confirmation ----------------------------------------------
    if _is_standalone_number(text):
        number = _extract_number(text)
        answered_yes = number == 1
        answered_no = number == 2
    else:
        answered_yes = _is_yes(text)
        answered_no = (not answered_yes) and _is_no(text)

    flow.pop("pending_understanding", None)

    if answered_yes:
        target = pending.get("target") or {}
        exclusions = pending.get("exclusions") or []

        # Changing the item: the unfinished one is dropped.
        if pending.get("switch"):
            for key in (
                "selected_meal",
                "selected_variant",
                "selected_addons",
                "quantity",
                "pending_exclusions",
            ):
                flow.pop(key, None)

        if exclusions:
            flow["pending_exclusions"] = _merge_unique(
                flow.get("pending_exclusions"),
                exclusions,
            )

        if kind == "category":
            result = _show_category_meals(session_id, state, flow, target)
        elif kind == "variant":
            flow["selected_variant"] = target.get("name")
            result = _show_addons(session_id, state, flow)
        else:
            result = _show_meal_variants(session_id, state, flow, target)

        if exclusions:
            result["reply"] = (
                "✂️ هسجّل على الصنف: بدون "
                + "، ".join(exclusions)
                + "\n\n"
                + result["reply"]
            )

        return result

    if answered_no:
        _save_flow(
            session_id,
            state,
            flow,
            service_type=flow.get("service_type"),
        )

        return _with_prompt(
            "تمام يا فندم، مفيش مشكلة 🙏\n"
            "اكتب اللي تقصده تاني أو اختار من القائمة.",
            session_id,
            state,
            flow,
        )

    return None


# =========================================================
# MENU QUESTIONS: PRICE FILTERS AND CATEGORY NAMES
# =========================================================
#
# These are answered straight from the database, in free ordering
# mode too, so the customer never gets a generic "what do you want?"
# for a clear menu question:
#   "هل في تحت 200 جنيه"   "ارخص بيتزا"   "بكام البيتزا"   "البيتزا"

_PRICE_MAX_RE = re.compile(
    r"(?<!\S)(?:تحت|اقل من|اقل|لحد|حتي|ما يزيدش|مايزيدش|معايا|"
    r"ميزانيتي|ميزانيه|budget|under|below|less than|up to|within|"
    r"max|maximum)(?!\S)"
)
_PRICE_MIN_RE = re.compile(
    r"(?<!\S)(?:فوق|اكتر من|اعلي من|above|over|more than|at least|"
    r"minimum)(?!\S)"
)
_CHEAP_RE = re.compile(
    r"(?<!\S)(?:ارخص|رخيص|رخيصه|اوفر|cheapest|cheap|cheaper)(?!\S)"
)
_EXPENSIVE_RE = re.compile(
    r"(?<!\S)(?:اغلي|غالي|غاليه|expensive|priciest)(?!\S)"
)
_PRICE_WORDS = ("بكام", "سعر", "اسعار", "price", "how much", "cost")

_CATEGORY_ONLY_STOP = {
    "وريني", "اشوف", "شوف", "اعرض", "show", "see", "menu", "list",
    "اكل", "طلب", "منيو",
}

PRICE_LIST_LIMIT = 15

_MEALS_FULL_CACHE = {"time": 0.0, "items": []}


def _all_meals_full():
    """All meals with prices and category (cached for 5 minutes)."""

    now = time.time()

    if _MEALS_FULL_CACHE["items"] and now - _MEALS_FULL_CACHE["time"] < 300:
        return _MEALS_FULL_CACHE["items"]

    try:
        from backend.menu_service import get_all_meals

        meals = [
            meal for meal in (get_all_meals() or [])
            if meal.get("id") is not None and meal.get("name")
        ]
    except Exception:
        meals = []

    if meals:
        _MEALS_FULL_CACHE["items"] = meals
        _MEALS_FULL_CACHE["time"] = now

    return meals


def _safe_load_categories():
    try:
        return _load_categories() or []
    except Exception:
        return []


def _parse_price_query(text):
    """
    "تحت 200" -> {"max": 200}, "فوق 150" -> {"min": 150},
    "ارخص بيتزا" -> {"sort": "asc"}, "اغلى" -> {"sort": "desc"}.
    """

    normalized = _normalize(text)
    numbers = [
        float(number)
        for number in re.findall(r"\d+(?:\.\d+)?", normalized)
    ]

    query = {}

    if numbers:
        if _PRICE_MIN_RE.search(normalized):
            query["min"] = numbers[0]
        elif _PRICE_MAX_RE.search(normalized):
            query["max"] = numbers[0]

    if not query:
        if _CHEAP_RE.search(normalized):
            query["sort"] = "asc"
        elif _EXPENSIVE_RE.search(normalized):
            query["sort"] = "desc"

    return query or None


def _meal_price_range(meal):
    values = []

    for price in meal.get("prices") or []:
        try:
            if price.get("price") is not None:
                values.append(float(price.get("price")))
        except (TypeError, ValueError):
            continue

    if not values:
        return None, None

    return min(values), max(values)


def _money(value):
    value = float(value)

    return str(int(value)) if value == int(value) else str(value)


def _price_text(low, high):
    if low == high:
        return f"{_money(low)} جنيه"

    return f"من {_money(low)} إلى {_money(high)} جنيه"


def _show_priced_meals(session_id, state, flow, rows, title, scope):
    """List meals with prices; the customer can pick one by number."""

    flow["categories"] = flow.get("categories") or _safe_load_categories()

    flow["category_meals"] = [
        {"id": meal["id"], "name": meal["name"]}
        for _low, _high, meal in rows
    ]

    if scope:
        flow["selected_category"] = {
            "id": scope["id"],
            "name": scope["name"],
        }
    else:
        flow.pop("selected_category", None)

    flow["stage"] = "select_meal"

    _save_flow(
        session_id,
        state,
        flow,
        service_type=flow.get("service_type"),
    )

    lines = [title, ""]

    for index, (low, high, meal) in enumerate(rows, start=1):
        lines.append(f"{index}. {meal['name']} — {_price_text(low, high)}")

    lines.extend([
        "",
        "👉 اختار رقم الصنف أو اكتب اسمه.",
        "↩️ للرجوع خطوة: اكتب ارجع خطوة.",
    ])

    return _response(
        "\n".join(lines),
        "select_meal",
        flow.get("service_type"),
    )


def _answer_price_query(session_id, state, flow, query, scope, categories):
    pool = [
        meal for meal in _all_meals_full()
        if meal.get("is_available", True)
    ]

    if scope:
        pool = [
            meal for meal in pool
            if _normalize(meal.get("category")) == _normalize(scope["name"])
        ]

    rows = []

    for meal in pool:
        low, high = _meal_price_range(meal)

        if low is None:
            continue

        if "max" in query and low > query["max"]:
            continue

        if "min" in query and high < query["min"]:
            continue

        rows.append((low, high, meal))

    place = f" في قسم {scope['name']}" if scope else ""

    if "max" in query:
        title = f"💵 الأصناف اللي سعرها لحد {_money(query['max'])} جنيه{place}:"
    elif "min" in query:
        title = f"💵 الأصناف اللي سعرها من {_money(query['min'])} جنيه فأكتر{place}:"
    elif query.get("sort") == "asc":
        title = f"💵 أرخص الأصناف{place}:"
    else:
        title = f"💵 أغلى الأصناف{place}:"

    if query.get("sort") == "asc":
        rows.sort(key=lambda row: row[0])
        rows = rows[:5]
    elif query.get("sort") == "desc":
        rows.sort(key=lambda row: -row[1])
        rows = rows[:5]
    else:
        rows.sort(key=lambda row: row[0])

    if not rows:
        extra = ""

        priced = [
            (low, meal)
            for meal in pool
            for low, _high in [_meal_price_range(meal)]
            if low is not None
        ]

        if priced and "max" in query:
            cheapest_low, cheapest = min(priced, key=lambda pair: pair[0])
            extra = (
                f"\nأرخص صنف{place} هو {cheapest['name']} "
                f"بـ {_money(cheapest_low)} جنيه."
            )

        return _response(
            f"للأسف مفيش أصناف بالسعر ده{place} 😕{extra}",
            flow.get("stage") or "ordering",
            flow.get("service_type"),
        )

    # Too many results without a category: ask which category first.
    if not scope and len(rows) > PRICE_LIST_LIMIT:
        counts = {}

        for _low, _high, meal in rows:
            name = _normalize(meal.get("category"))
            counts[name] = counts.get(name, 0) + 1

        options = [
            category for category in categories
            if _normalize(category.get("name")) in counts
        ]

        if options:
            flow["categories"] = categories

            return _ask_choose_category(
                session_id,
                state,
                flow,
                options,
                header=(
                    f"لقيت {len(rows)} صنف بالسعر ده 🤔\n"
                    "تحب أعرضلك أصناف أنهي قسم؟"
                ),
                price_query=query,
            )

        rows = rows[:PRICE_LIST_LIMIT]

    return _show_priced_meals(session_id, state, flow, rows, title, scope)


def _is_category_only(text, categories):
    """
    True when every meaningful word of the message is a category word
    ("البيتزا", "عايز بيتزا", "وريني المشروبات"). A message that also
    names something else ("2 بيتزا مارجريتا") is a real order and is
    left to the order handler.
    """

    words = set(_category_words())

    for category in categories or []:
        words.update(_normalize(category.get("name")).split())

    stop = {_normalize(word) for word in _CATEGORY_ONLY_STOP}

    tokens = [
        token for token in _query_tokens(text, drop_category_words=False)
        if token not in stop
    ]

    if not tokens:
        return False

    for token in tokens:
        base = token

        for prefix in ("وال", "ال", "لل"):
            if base.startswith(prefix) and len(base) - len(prefix) >= 3:
                base = base[len(prefix):]
                break

        if base in words or token in words:
            continue

        if len(base) >= 4 and any(
            SequenceMatcher(None, base, word).ratio() >= 0.78
            for word in words
            if len(word) >= 4
        ):
            continue

        return False

    return True


def _handle_menu_questions(session_id, state, flow, text, stage):
    """
    Answer clear menu questions from the database before the message
    goes to the free-form order handler. Returns a response or None.
    Never raises: on any problem the message continues normally.
    """

    try:
        if len(_normalize(text).split()) > 10:
            return None

        # Abuse is classified by the order handler: do not answer it.
        if fallback_analysis(text).get("message_type") in {
            "abusive",
            "harassment",
        }:
            return None

        categories = flow.get("categories") or _safe_load_categories()

        matches, kind = (
            _match_categories(text, categories) if categories else ([], "exact")
        )

        # ---- price filters --------------------------------------
        query = _parse_price_query(text)

        if query:
            scope = None

            if len(matches) == 1:
                scope = matches[0]
            elif len(matches) > 1:
                flow["categories"] = categories

                return _ask_choose_category(
                    session_id,
                    state,
                    flow,
                    matches,
                    price_query=query,
                )
            elif stage in {"select_meal", "ask_add_more"}:
                scope = flow.get("selected_category")

            return _answer_price_query(
                session_id,
                state,
                flow,
                query,
                scope,
                categories,
            )

        # ---- "بكام البيتزا" -------------------------------------
        if len(matches) == 1 and _has_root(text, _PRICE_WORDS):
            category = matches[0]

            rows = []

            for meal in _all_meals_full():
                if (
                    meal.get("is_available", True)
                    and _normalize(meal.get("category"))
                    == _normalize(category["name"])
                ):
                    low, high = _meal_price_range(meal)

                    if low is not None:
                        rows.append((low, high, meal))

            if rows:
                rows.sort(key=lambda row: row[0])

                return _show_priced_meals(
                    session_id,
                    state,
                    flow,
                    rows,
                    f"💵 أسعار قسم {category['name']}:",
                    category,
                )

        # ---- a category name on its own -------------------------
        if (
            stage in {"choose_order_method", "ordering", "ask_add_more"}
            and matches
            and _is_category_only(text, categories)
        ):
            flow["categories"] = categories

            if len(matches) > 1:
                return _ask_choose_category(
                    session_id,
                    state,
                    flow,
                    matches,
                )

            if kind == "exact":
                return _show_category_meals(
                    session_id,
                    state,
                    flow,
                    matches[0],
                )

            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                matches[0],
            )

    except Exception:
        print("MENU QUESTION ERROR")
        traceback.print_exc()

    return None


# =========================================================
# MAIN CONVERSATION FLOW
# =========================================================

def _handle_conversation_flow_impl(customer_text, session_id):
    """
    Handle turns belonging to the stateful conversation flow.

    Returns:
        dict: when this flow handles the message.
        None: when the message should be handled by the LLM order handler.

    Important:
    - Free-form food orders are handed to the LLM.
    - Browsing selections are checked against the current DB-backed
      list of valid options.
    - Navigation commands are interpreted using the current stage.
    """

    session = get_conversation_session(session_id)

    if not session:
        return None

    state, flow = _get_flow_state(session)

    stage = flow.get("stage")
    text = str(customer_text or "").strip()

    if not text:
        return _response(
            "معلش يا فندم، ممكن تبعت رسالتك تاني؟",
            stage or "greeting",
            flow.get("service_type"),
        )

    # -----------------------------------------------------
    # TEMPORARY LOCK (after repeated abuse)
    # -----------------------------------------------------

    flow["_last_text"] = text

    locked_reply = _check_lock(state, flow)

    if locked_reply is not None:
        return locked_reply

    # -----------------------------------------------------
    # UNDERSTAND THE MESSAGE (one LLM call, skipped for
    # obvious choices such as "2" or an exact option name)
    # -----------------------------------------------------

    analysis = None

    if stage not in SINGLE_CALL_STAGES and not _is_fast_path(text, flow):
        analysis = _analyze(text, session_id, flow)

        policy_reply = _apply_moderation(
            session_id,
            state,
            flow,
            analysis,
        )

        if policy_reply is not None:
            return policy_reply

    # -----------------------------------------------------
    # ANSWER TO "DID YOU MEAN ...?"
    # -----------------------------------------------------

    pending_reply = _resolve_pending_understanding(
        session_id,
        state,
        flow,
        text,
    )

    if pending_reply is not None:
        return pending_reply

    # -----------------------------------------------------
    # NAVIGATION COMMANDS
    # -----------------------------------------------------

    if _is_back_request(text) or _analysis_is(analysis, "go_back"):
        return _go_back(session_id, state, flow)

    if _is_repeat_request(text) or _analysis_is(
        analysis,
        "repeat_options",
        "show_previous_options",
    ):
        return _repeat_current_stage(session_id, state, flow)

    # -----------------------------------------------------
    # FIRST MESSAGE / GREETING
    # -----------------------------------------------------

    if not stage:
        selected_service = _detect_service(text)

        if selected_service:
            return _start_service(
                session_id,
                state,
                flow,
                selected_service,
            )

        flow = {
            "stage": "service_selection",
            "greeted": True,
        }

        _save_flow(session_id, state, flow)

        return _response(
            GREETING_REPLY,
            "service_selection",
        )

    # -----------------------------------------------------
    # SERVICE SELECTION
    # -----------------------------------------------------

    if stage == "service_selection":
        selected_service = _detect_service(text)

        if selected_service:
            return _start_service(
                session_id,
                state,
                flow,
                selected_service,
            )

        return _response(
            "اختار طريقة الطلب من فضلك:\n\n"
            "1. Delivery – توصيل\n"
            "2. Dine In – داخل المطعم\n"
            "3. Pickup – استلام\n\n"
            "ممكن تكتب الاسم أو الرقم.",
            stage,
        )

    service_type = flow.get("service_type")

    # -----------------------------------------------------
    # COLLECT NAME
    # -----------------------------------------------------

    if stage == "collect_name":
        if not _looks_like_name(text):
            return _response(
                "ممكن أعرف اسم حضرتك؟ اكتب الاسم من فضلك.",
                stage,
                service_type,
            )

        flow["customer_name"] = text
        flow["stage"] = "collect_phone"

        if service_type == "delivery":
            message = (
                f"تشرفنا يا {text} ❤️\n"
                "ممكن رقم الموبايل للتواصل مع حضرتك؟"
            )
        else:
            message = (
                f"تشرفنا يا {text} ❤️\n"
                "ممكن رقم الموبايل للتواصل بخصوص طلب الاستلام؟"
            )

        _save_flow(
            session_id,
            state,
            flow,
            service_type=service_type,
        )

        return _response(message, flow["stage"], service_type)

    # -----------------------------------------------------
    # COLLECT PHONE
    # -----------------------------------------------------

    if stage == "collect_phone":
        phone = _extract_phone(text)

        if not phone:
            return _response(
                "من فضلك ابعت رقم موبايل مصري صحيح مكوّن من 11 رقم ويبدأ بـ 01.",
                stage,
                service_type,
            )

        flow["customer_phone"] = phone

        if service_type == "delivery":
            flow["stage"] = "collect_address"
            message = (
                "تمام يا فندم.\n"
                "ممكن تبعت عنوان التوصيل بالتفصيل، "
                "مع المنطقة وأقرب علامة مميزة؟"
            )
        else:
            flow["stage"] = "collect_pickup_time"
            message = (
                "تمام يا فندم.\n"
                "تحب تستلم الطلب في وقت معين؟ "
                "اكتب الموعد، أو اكتب في أقرب وقت."
            )

        _save_flow(
            session_id,
            state,
            flow,
            service_type=service_type,
        )

        return _response(message, flow["stage"], service_type)

    # -----------------------------------------------------
    # COLLECT DELIVERY ADDRESS
    # -----------------------------------------------------

    if stage == "collect_address":
        if len(text) < 8:
            return _response(
                "ممكن تكتب العنوان بتفصيل أكتر، مع المنطقة وأقرب علامة مميزة؟",
                stage,
                service_type,
            )

        flow["delivery_address"] = text

        return _start_order_method(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # COLLECT PICKUP TIME
    # -----------------------------------------------------

    if stage == "collect_pickup_time":
        flow["pickup_time"] = text

        return _start_order_method(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # DINE IN: PARTY SIZE
    # -----------------------------------------------------

    if stage == "collect_party_size":
        number = _extract_number(text)

        if number is None or not 1 <= number <= MAX_PARTY_SIZE:
            return _response(
                f"من فضلك حدد عدد الأشخاص من 1 إلى {MAX_PARTY_SIZE}.",
                stage,
                service_type,
            )

        flow["party_size"] = number
        flow["stage"] = "dine_in_reservation_question"

        _save_flow(
            session_id,
            state,
            flow,
            service_type=service_type,
        )

        return _response(
            "تمام ❤️\n"
            "هل عندك حجز مسبق في المطعم؟\n\n"
            "1. أيوه، عندي حجز.\n"
            "2. لا، هطلب مباشرة.",
            flow["stage"],
            service_type,
        )

    # -----------------------------------------------------
    # DINE IN: EXISTING RESERVATION OR DIRECT ORDER
    # -----------------------------------------------------

    if stage == "dine_in_reservation_question":
        normalized = _normalize(text)

        if normalized in {"1", "ايوه", "اه", "yes", "عندي حجز"} or _contains_any(
            text,
            ("عندي حجز", "عامل حجز", "حجز مسبق", "i have a reservation"),
        ):
            flow["stage"] = "collect_reservation_details"

            _save_flow(
                session_id,
                state,
                flow,
                service_type=service_type,
            )

            return _response(
                "تمام يا فندم. ابعت اسم الحجز أو رقم الحجز علشان نقدر نراجعه.",
                flow["stage"],
                service_type,
            )

        if normalized in {"2", "لا", "no", "مش عندي", "طلب مباشر"} or _contains_any(
            text,
            ("هطلب مباشرة", "من غير حجز", "مش عامل حجز", "no reservation"),
        ):
            return _start_order_method(
                session_id,
                state,
                flow,
            )

        return _response(
            "من فضلك وضحلي:\n"
            "1. عندي حجز مسبق.\n"
            "2. هطلب مباشرة.",
            stage,
            service_type,
        )

    # -----------------------------------------------------
    # DINE IN: RESERVATION DETAILS
    # -----------------------------------------------------

    if stage == "collect_reservation_details":
        if len(text) < 2:
            return _response(
                "ابعت اسم الحجز أو رقم الحجز من فضلك.",
                stage,
                service_type,
            )

        flow["existing_reservation_details"] = text

        return _start_order_method(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # MENU QUESTIONS (price filters, category names)
    # -----------------------------------------------------

    if stage in {
        "choose_order_method",
        "ordering",
        "select_category",
        "select_meal",
        "ask_add_more",
    }:
        menu_reply = _handle_menu_questions(
            session_id,
            state,
            flow,
            text,
            stage,
        )

        if menu_reply is not None:
            return menu_reply

    # -----------------------------------------------------
    # CHOOSE ORDER METHOD
    # -----------------------------------------------------

    if stage == "choose_order_method":
        method = _detect_order_method(text)

        if method == "browse" or _is_menu_request(text):
            return _show_categories(
                session_id,
                state,
                flow,
            )

        if method == "direct":
            flow["stage"] = "ordering"

            _save_flow(
                session_id,
                state,
                flow,
                service_type=service_type,
            )

            return None

        # A food order typed directly should reach the LLM.
        # Do not reject it merely because it isn't option 1 or 2.
        if not _is_menu_request(text):
            flow["stage"] = "ordering"

            _save_flow(
                session_id,
                state,
                flow,
                service_type=service_type,
            )

            return None

        return _response(
            ORDER_METHOD_REPLY,
            stage,
            service_type,
        )

    # -----------------------------------------------------
    # MENU REQUEST DURING BROWSING
    # -----------------------------------------------------

    if _is_menu_request(text):
        return _show_categories(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # INGREDIENT REMOVAL ("من غير بصل") for the current meal
    # -----------------------------------------------------

    if stage in {
        "select_variant",
        "select_addons",
        "collect_quantity",
    } and flow.get("selected_meal"):
        exclusions, remaining = _collect_exclusions(text, analysis)

        if exclusions:
            if _is_trivial_remainder(remaining):
                return _remember_exclusions(
                    session_id,
                    state,
                    flow,
                    exclusions,
                )

            flow["pending_exclusions"] = _merge_unique(
                flow.get("pending_exclusions"),
                exclusions,
            )

            _save_flow(
                session_id,
                state,
                flow,
                service_type=service_type,
            )

            text = remaining

    # -----------------------------------------------------
    # CHANGING THE ITEM OR CATEGORY IN THE MIDDLE OF AN ITEM
    # -----------------------------------------------------
    #
    # Only when the message is not a valid answer to the current
    # question (size / add-on / quantity).

    if stage in {
        "select_variant",
        "select_addons",
        "collect_quantity",
    } and flow.get("selected_meal") and not _is_standalone_number(text):
        answers_current_question = (
            (stage == "select_variant" and _find_selected_variant(text, flow))
            or (
                stage == "select_addons"
                and (
                    _find_selected_addons(text, flow)
                    or _is_skip(text)
                    or _is_skip_addons_phrase(text)
                )
            )
            or (stage == "collect_quantity" and _extract_number(text) is not None)
        )

        if not answers_current_question:
            switch_kind, switch_target = _detect_switch(text, flow)

            if switch_target:
                return _ask_understanding(
                    session_id,
                    state,
                    flow,
                    switch_kind,
                    switch_target,
                    flow.get("pending_exclusions"),
                    switch=True,
                )

    # -----------------------------------------------------
    # CONTEXTUAL QUESTIONS (add-ons, sizes, price, cart ...)
    # -----------------------------------------------------
    #
    # A customer may ask about add-ons, sizes, prices,
    # availability or the cart in any browsing stage.
    # These are answered from the database without changing
    # the stage or the cart.

    contextual_reply = _handle_contextual_intent(
        session_id,
        state,
        flow,
        analysis,
        text,
    )

    if contextual_reply is not None:
        return contextual_reply

    # -----------------------------------------------------
    # SELECT CATEGORY
    # -----------------------------------------------------
    #
    # Arabic, English, typos and mixed sentences are accepted.
    # Order of decisions (most specific first):
    #   1. a number or the exact category name
    #   2. a meal named inside the sentence
    #   3. category words (several -> ask which one first)
    #   4. the model's reading (always confirmed)
    # Anything the system had to interpret is repeated back as
    # "did you mean ...?" before the flow moves on.

    if stage == "select_category":
        categories = flow.get("categories") or []
        entities = _entities(analysis)

        exclusions, remaining = _collect_exclusions(text, analysis)

        if exclusions and _is_trivial_remainder(remaining):
            return _remember_exclusions(
                session_id,
                state,
                flow,
                exclusions,
            )

        search_text = remaining if exclusions else text

        chosen = _find_exact_option(search_text, categories)

        if chosen and not exclusions:
            return _show_category_meals(
                session_id,
                state,
                flow,
                chosen,
            )

        meal = None if chosen else _find_meal_in_text(search_text)

        if meal:
            only_the_name = (
                _normalize(search_text) == _normalize(meal.get("name"))
            )

            if only_the_name and not exclusions:
                return _show_meal_variants(
                    session_id,
                    state,
                    flow,
                    meal,
                )

            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                meal,
                exclusions,
            )

        matches, kind = _match_categories(search_text, categories)

        if len(matches) > 1:
            return _ask_choose_category(
                session_id,
                state,
                flow,
                matches,
            )

        if chosen or len(matches) == 1:
            category = chosen or matches[0]

            if (chosen or kind == "exact") and not exclusions:
                return _show_category_meals(
                    session_id,
                    state,
                    flow,
                    category,
                )

            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                category,
                exclusions,
            )

        # A part of a category name ("dishes" -> all the *Dishes*).
        partial_categories = _partial_meal_matches(
            search_text,
            categories,
            drop_category_words=False,
        )

        if len(partial_categories) == 1:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                partial_categories[0],
                exclusions,
            )

        if 2 <= len(partial_categories) <= 6:
            return _ask_choose_category(
                session_id,
                state,
                flow,
                partial_categories,
            )

        # A part of a meal name, anywhere on the menu.
        partial = _partial_meal_matches(search_text, _all_meals())

        if len(partial) == 1:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                partial[0],
                exclusions,
            )

        if 2 <= len(partial) <= 6:
            return _ask_choose_meal(
                session_id,
                state,
                flow,
                partial,
                exclusions,
            )

        # The model's reading of the message (always confirmed).
        meal = _lookup_meal_by_reference(
            entities.get("item_ref"),
            flow,
        )

        if meal:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                meal,
                exclusions,
            )

        category_ref = entities.get("category_ref")

        if category_ref:
            category = _find_named_option(
                category_ref,
                categories,
                name_key="name",
            )

            if not category:
                ref_matches, _kind = _match_categories(
                    category_ref,
                    categories,
                )
                category = ref_matches[0] if len(ref_matches) == 1 else None

            if category:
                return _ask_understanding(
                    session_id,
                    state,
                    flow,
                    "category",
                    category,
                    exclusions,
                )

        # Last resorts: ask the model to choose from the real lists,
        # then offer the closest spellings.
        picked = _llm_pick(search_text, categories, "category")

        if picked:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                picked,
                exclusions,
            )

        picked = _llm_pick(search_text, _all_meals(), "meal")

        if picked:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                picked,
                exclusions,
            )

        suggestions = _rank_suggestions(search_text, categories)

        if suggestions:
            return _ask_choose_category(
                session_id,
                state,
                flow,
                suggestions,
                header="مش متأكد فهمت قصدك 🤔 تقصد واحد من دول؟",
            )

        return _unclear_response(
            session_id,
            state,
            flow,
            "مش قادر أحدد القسم المطلوب.\n"
            "اكتب اسم القسم أو رقمه، بالعربي أو بالإنجليزي.\n"
            "وتقدر تقول مثلًا: عايز قسم البيتزا.",
        )

    # -----------------------------------------------------
    # SELECT MEAL
    # -----------------------------------------------------

    if stage == "select_meal":
        categories = flow.get("categories") or []
        entities = _entities(analysis)

        exclusions, remaining = _collect_exclusions(text, analysis)

        if exclusions and _is_trivial_remainder(remaining):
            return _remember_exclusions(
                session_id,
                state,
                flow,
                exclusions,
            )

        search_text = remaining if exclusions else text

        meal = _find_selected_meal(search_text, flow)
        via_model = False

        if not meal:
            meal = _find_meal_in_text(search_text)

        if not meal:
            meal = _lookup_meal_by_reference(
                entities.get("item_ref"),
                flow,
            )
            via_model = bool(meal)

        if meal:
            if exclusions or via_model:
                return _ask_understanding(
                    session_id,
                    state,
                    flow,
                    "meal",
                    meal,
                    exclusions,
                )

            return _show_meal_variants(
                session_id,
                state,
                flow,
                meal,
            )

        # A part of a meal name ("special" -> Special Quattro).
        partial = _partial_meal_matches(
            search_text,
            flow.get("category_meals") or [],
        )

        if len(partial) == 1:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                partial[0],
                exclusions,
            )

        if 2 <= len(partial) <= 6:
            return _ask_choose_meal(
                session_id,
                state,
                flow,
                partial,
                exclusions,
            )

        # The customer may switch to another category.
        matches, kind = _match_categories(search_text, categories)

        if len(matches) > 1:
            return _ask_choose_category(
                session_id,
                state,
                flow,
                matches,
            )

        if len(matches) == 1:
            if kind == "exact":
                return _show_category_meals(
                    session_id,
                    state,
                    flow,
                    matches[0],
                )

            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                matches[0],
            )

        category = _find_named_option(
            entities.get("category_ref"),
            categories,
            name_key="name",
        )

        if category:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                category,
            )

        picked = _llm_pick(
            search_text,
            flow.get("category_meals") or [],
            "meal",
        )

        if picked:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "meal",
                picked,
                exclusions,
            )

        picked = _llm_pick(search_text, categories, "category")

        if picked:
            return _ask_understanding(
                session_id,
                state,
                flow,
                "category",
                picked,
            )

        suggestions = _rank_suggestions(
            search_text,
            flow.get("category_meals") or [],
        )

        if suggestions:
            return _ask_choose_meal(
                session_id,
                state,
                flow,
                suggestions,
                exclusions,
                header="مش متأكد فهمت قصدك 🤔 تقصد واحد من دول؟",
            )

        return _unclear_response(
            session_id,
            state,
            flow,
            "مش قادر أحدد الصنف المطلوب.\n"
            "اختار رقم الصنف أو اكتب اسمه من القائمة.",
        )

    # -----------------------------------------------------
    # SELECT VARIANT
    # -----------------------------------------------------

    if stage == "select_variant":
        variant = _find_selected_variant(text, flow)

        if not variant:
            meal = flow.get("selected_meal") or {}
            prices = meal.get("prices") or []

            variant = _find_named_option(
                _entities(analysis).get("variant_ref"),
                prices,
                name_key="variant",
            )

            # Only one size exists: the choice is already known.
            if not variant and len(prices) == 1 and _analysis_is(
                analysis,
                "select_variant",
            ):
                variant = prices[0]

        if not variant:
            meal = flow.get("selected_meal") or {}
            prices = meal.get("prices") or []

            size_options = [
                {"id": None, "name": p.get("variant") or "Standard"}
                for p in prices
            ]

            picked = _llm_pick(text, size_options, "size")

            if picked:
                return _ask_understanding(
                    session_id,
                    state,
                    flow,
                    "variant",
                    picked,
                )

            lines = [
                "ممكن توضحلي تقصد أنهي حجم؟",
                "الأحجام المتاحة:",
                "",
            ]

            lines.extend(_format_variants(meal))

            lines.extend([
                "",
                "اكتب رقم الحجم أو اسمه.",
                "وتقدر تسأل عن الإضافات أو الأسعار في أي وقت.",
            ])

            return _unclear_response(
                session_id,
                state,
                flow,
                "\n".join(lines),
            )

        flow["selected_variant"] = variant.get("variant") or "Standard"

        return _show_addons(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # SELECT ADD-ONS
    # -----------------------------------------------------

    if stage == "select_addons":
        selected_addons = _find_selected_addons(text, flow)

        if not selected_addons:
            meal = flow.get("selected_meal") or {}
            addons = meal.get("addons") or []

            for reference in _entities(analysis).get("addon_refs") or []:
                match = _find_named_option(
                    reference,
                    addons,
                    name_key="name",
                )

                if match and match not in selected_addons:
                    selected_addons.append(match)

        wants_skip = (
            _is_skip(text)
            or _is_skip_addons_phrase(text)
            or _analysis_is(analysis, "skip_addons")
        )

        if not selected_addons and not wants_skip:
            return _unclear_response(
                session_id,
                state,
                flow,
                "مش قادر أحدد الإضافات المطلوبة.\n"
                "اكتب أرقام الإضافات أو أسماءها، "
                "أو اكتب لا للمتابعة بدون إضافات.",
            )

        flow["selected_addons"] = [
            {
                "id": addon["id"],
                "name": addon.get("name"),
                "extra_price": addon.get("extra_price", 0),
            }
            for addon in selected_addons
        ]

        flow["stage"] = "collect_quantity"

        _save_flow(
            session_id,
            state,
            flow,
            service_type=service_type,
        )

        return _response(
            "تمام يا فندم ❤️\n"
            "تحب تطلب كام قطعة من الصنف ده؟",
            flow["stage"],
            service_type,
        )

    # -----------------------------------------------------
    # COLLECT QUANTITY
    # -----------------------------------------------------

    if stage == "collect_quantity":
        quantity = _extract_number(text)

        if quantity is None:
            quantity = _entities(analysis).get("quantity")

        if quantity is None or not 1 <= quantity <= MAX_QUANTITY:
            return _response(
                f"من فضلك حدد كمية من 1 إلى {MAX_QUANTITY}.",
                stage,
                service_type,
            )

        flow["quantity"] = quantity

        return _add_selected_meal(
            session_id,
            state,
            flow,
        )

    # -----------------------------------------------------
    # ASK ADD MORE
    # -----------------------------------------------------
    #
    # Order of decisions: explicit "no more" -> clear add/review
    # wording -> the model's intent -> plain yes -> ask again with
    # different wording (never the same sentence forever).

    if stage == "ask_add_more":
        if _is_no(text):
            return _go_cart_review(session_id, state, flow)

        if _wants_add(text) and not _is_negated(text):
            return _show_categories(session_id, state, flow)

        if _wants_review(text) or _starts_with_no(text):
            return _go_cart_review(session_id, state, flow)

        if _analysis_is(
            analysis,
            "done_adding",
            "review_order",
            "confirm_order",
            "view_cart",
        ):
            return _go_cart_review(session_id, state, flow)

        if _analysis_is(analysis, "add_more", "select_category") or _is_yes(text):
            return _show_categories(session_id, state, flow)

        return _unclear_response(
            session_id,
            state,
            flow,
            "تحب تضيف صنف تاني ولا نراجع السلة؟\n"
            "اكتب: أضيف صنف، أو: راجع الطلب.",
        )

    # -----------------------------------------------------
    # CART REVIEW
    # -----------------------------------------------------

    if stage == "cart_review":
        normalized = _normalize(text)

        if normalized in {
            "1",
            "ايوه",
            "اه",
            "تمام",
            "اكد",
            "تاكيد",
            "confirm",
            "yes",
            "confirm order",
        } or _analysis_is(analysis, "confirm_order") or _wants_confirm(text) or _contains_any(
            text,
            ("اكد الطلب", "أكد الطلب", "تأكيد الطلب", "confirm my order"),
        ):
            flow["stage"] = "order_ready_for_confirmation"

            _save_flow(
                session_id,
                state,
                flow,
                service_type=service_type,
            )

            summary, cart, total = _cart_summary(session_id)

            return _response(
                "تمام يا فندم ❤️\n"
                "تمت مراجعة تفاصيل طلبك.\n\n"
                f"{summary}\n\n"
                "الطلب جاهز للتأكيد النهائي من المطعم.",
                "order_ready_for_confirmation",
                service_type,
                cart=cart,
                total=total,
            )

        if normalized in {
            "2",
            "لا",
            "تعديل",
            "اضافه",
            "اضيف",
            "عايز اضيف",
            "عاوز اضيف",
            "modify",
            "edit",
            "add more",
        } or _analysis_is(
            analysis,
            "add_more",
            "change_item",
        ) or _wants_add(text) or _wants_edit(text) or _contains_any(
            text,
            ("عايز اعدل", "عاوز اعدل", "اضيف صنف", "تعديل الطلب"),
        ):
            return _show_categories(
                session_id,
                state,
                flow,
            )

        return _unclear_response(
            session_id,
            state,
            flow,
            "من فضلك وضحلي تحب تعمل إيه:\n"
            "1. تأكيد الطلب.\n"
            "2. إضافة أصناف أو تعديل الطلب.",
        )

    # -----------------------------------------------------
    # ORDER READY
    # -----------------------------------------------------

    if stage == "order_ready_for_confirmation":
        return _response(
            "طلبك جاهز للمراجعة النهائية يا فندم. "
            "تأكيد وإرسال الطلب للمطعم يحتاج ربطه بنظام استقبال الطلبات.",
            stage,
            service_type,
        )

    # -----------------------------------------------------
    # FREE-FORM ORDERING
    # -----------------------------------------------------

    if stage in {
        "ordering",
        "completed",
    }:
        return None

    # Unknown stage: let the LLM try to understand the message
    # rather than trapping the customer in a rigid flow.
    return None


def handle_conversation_flow(customer_text, session_id):
    """
    Public entry point. Same contract as before:

        dict -> the flow answered
        None -> hand the message to the LLM order handler

    A programming error inside the flow must not turn into a generic
    "connection problem" for the customer: it is printed (with the
    full traceback) in the server window and the customer gets a
    polite answer. Validation errors (ValueError) keep propagating,
    because the API handles them.
    """

    try:
        return _handle_conversation_flow_impl(customer_text, session_id)

    except ValueError:
        raise

    except Exception:
        print("CONVERSATION FLOW ERROR for session", session_id)
        traceback.print_exc()

        return _response(
            "حصلت مشكلة صغيرة عندي يا فندم 🙏\n"
            "ممكن تعيد رسالتك؟",
            "error",
            None,
        )
