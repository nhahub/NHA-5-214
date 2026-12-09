
import re
import unicodedata


PHRASE_VARIATIONS = {
    "عايز": ["عاوز", "عايز", "عاوزة", "عايزة"],
    "هاتلي": ["هات لي", "اديني", "جيبلي"],
    "لو سمحت": ["من فضلك", "بعد اذنك", "بعد إذنك"],
}


def normalize_text(text):

    text = unicodedata.normalize("NFKC", text)
    text = text.lower().strip()

    # Normalize spaces
    text = re.sub(r"\s+", " ", text)

    # Normalize common Egyptian expressions
    for correct_phrase, variations in PHRASE_VARIATIONS.items():

        for variation in variations:

            text = re.sub(
                re.escape(variation),
                correct_phrase,
                text,
                flags=re.IGNORECASE
            )

    return text
