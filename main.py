
from ai.recorder import record_audio
from ai.speech_to_text import transcribe_audio
from ai.llm_service import understand_order
from ai.text_to_speech import speak

from backend.menu_service import get_meal_by_name
from backend.order_service import add_meal_to_order, calculate_total


def main():

    print("==============================")
    print("       VOICE WAITER AI")
    print("==============================")

    # Step 1: Record customer voice
    audio_file = record_audio()

    # Step 2: Convert voice to text
    customer_text = transcribe_audio(audio_file)

    if not customer_text.strip():
        print("No speech detected!")
        return

    # Step 3: Understand customer order using LLM
    print("\nUnderstanding customer order...")

    response = understand_order(customer_text)

    print("DEBUG RESPONSE:", response)

    # Step 4: Extract order information
    meal_name = response["meal_name"]
    quantity = response["quantity"]

    print("\nRequested meal:", meal_name)
    print("Requested quantity:", quantity)

    # Step 5: Search for meal in database
    meal = get_meal_by_name(meal_name)

    if meal and meal["is_available"]:

        print("Meal found:", meal["name"])
        print("Price:", meal["price"])
        print("Available:", meal["is_available"])

        # Step 6: Add meal to order
        for _ in range(quantity):
            add_meal_to_order(meal_name)

        total = calculate_total()

        print("\nOrder added successfully!")
        print("Total Price:", total)

    else:
        print("\nMeal not found or unavailable!")

    # Step 7: Display LLM response
    print("\nLlama 3 Response:")
    print("Meal:", meal_name)
    print("Quantity:", quantity)
    print("Reply:", response["reply"])

    # Step 8: Speak response
    speak(response["reply"])


if __name__ == "__main__":
    main()
