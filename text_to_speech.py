
import asyncio
import edge_tts
import pygame


async def generate_voice(text, language):

    if language == "Arabic":
        voice = "ar-EG-SalmaNeural"
    else:
        voice = "en-US-AriaNeural"

    communicate = edge_tts.Communicate(
        text,
        voice
    )

    await communicate.save("response.mp3")


def speak(text):
    import threading

    print("Waiter is speaking...")

    def play_voice():
        if any('\u0600' <= char <= '\u06FF' for char in text):
            language = "Arabic"
        else:
            language = "English"

        asyncio.run(generate_voice(text, language))

        pygame.mixer.init()
        pygame.mixer.music.load("response.mp3")
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        pygame.mixer.quit()

    thread = threading.Thread(target=play_voice)
    thread.start()
    thread.join()
