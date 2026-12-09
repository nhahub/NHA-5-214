
from faster_whisper import WhisperModel

print("Loading Whisper model...")

model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)

print("Whisper model loaded!")


def transcribe_audio(audio_file):

    print("Converting voice to text...")

    segments, info = model.transcribe(
    audio_file,
    language="ar",
    task="transcribe",
    beam_size=5,
    vad_filter=False,
    condition_on_previous_text=False
)

    text = " ".join(
        segment.text.strip()
        for segment in segments
    )

    text = text.strip()

    print("Detected speech language:", info.language)
    print("Customer said:", text)

    return text
