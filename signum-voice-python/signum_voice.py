"""
Signum Voice - Sign Language Translator (Python version)
========================================================

Part 2 of the Pinion Learn "Signum Voice" project, written in Python instead
of Scratch. It uses your Machine Learning for Kids project
("Recognising images as thankyou or please") to recognise the sign you make
in front of the webcam and say it out loud.

You need this file in the SAME folder as this program:
    mlforkidsimages.py   (download it from ML4K: Make -> Python)

How to run it:
    python signum_voice.py                    # use the webcam
    python signum_voice.py --image photo.jpg  # recognise a saved photo

Keys (webcam mode):
    SPACE     translate the sign you are making
    A         turn automatic mode on/off (translates without pressing keys)
    Q or ESC  quit
"""

import argparse
import os
import sys
import tempfile
import time

# ---------------------------------------------------------------------------
# 1) YOUR MACHINE LEARNING FOR KIDS API KEY
#    Find it in your project: Make -> Python. Paste it here between the quotes,
#    or save it in an environment variable called ML4K_API_KEY.
#    Treat it like a password and keep it secret!
# ---------------------------------------------------------------------------
API_KEY = os.environ.get("ML4K_API_KEY", "PASTE-YOUR-API-KEY-HERE")

# ---------------------------------------------------------------------------
# 2) WHAT TO SAY FOR EACH LABEL
#    Labels must be spelled exactly like in your ML4K project.
#    If you add a new label (for example "hello"), add it here too.
# ---------------------------------------------------------------------------
PHRASES = {
    "thankyou": "Thank you",
    "please": "Please",
}
NOT_SURE = "I'm not sure, try again"

# If the model is less confident than this (in %), we don't guess.
MIN_CONFIDENCE = 60

# In automatic mode, how many seconds to wait between checks.
SECONDS_BETWEEN_CHECKS = 1.5

WINDOW = "Signum Voice"
TEMP_PHOTO = os.path.join(tempfile.gettempdir(), "signum_voice_capture.jpg")


# ---------------------------------------------------------------------------
# The machine learning model
# (in Scratch this is the "recognise image (...) (label)" block)
# ---------------------------------------------------------------------------
class Translator:
    def __init__(self, api_key):
        try:
            from mlforkidsimages import MLforKidsImageProject
        except ImportError as error:
            if error.name == "mlforkidsimages":
                sys.exit("mlforkidsimages.py is missing. Download it from ML4K "
                         "(Make -> Python) and save it in the same folder as signum_voice.py.")
            sys.exit(f"A module is not installed: {error.name}. Run:\n"
                     "  pip install -r mlforkids-images-requirements.txt\n"
                     "  pip install -r requirements.txt")

        # Downloads your training images from ML4K and trains the model
        # on your computer. The first time takes a bit longer.
        self.project = MLforKidsImageProject(api_key)
        self.project.train_model()

        # Hide the "1/1 ====" progress bars TensorFlow prints for every prediction
        try:
            import tensorflow as tf
            tf.keras.utils.disable_interactive_logging()
        except Exception:
            pass

    def recognise(self, image_path):
        """Returns (label, confidence in %) for the image saved at image_path."""
        result = self.project.prediction(image_path)
        return result["class_name"], float(result["confidence"])


def choose_phrase(label, confidence):
    """Decides what to say, based on the label and how sure the model is."""
    if confidence < MIN_CONFIDENCE or label not in PHRASES:
        return NOT_SURE
    return PHRASES[label]


# ---------------------------------------------------------------------------
# Voice (offline text to speech, with pyttsx3)
# (in Scratch this is the "speak (...)" block)
# ---------------------------------------------------------------------------
class Voice:
    def __init__(self):
        self.engine = None
        try:
            import pyttsx3

            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 160)
            self._choose_english_voice()
        except Exception as error:  # no speakers or no pyttsx3: text only
            print(f"(Could not turn on the voice, I will only show text: {error})")
            self.engine = None

    def _choose_english_voice(self):
        """Picks an English voice installed on the computer (US first)."""
        voices = self.engine.getProperty("voices")

        # 1) By language code (Mac and Linux voices have one): "en-us", "en-gb"...
        for code in ("en-us", "en-gb", "en"):
            for voice in voices:
                if any(c == code or c.startswith(code + "-") for c in language_codes(voice)):
                    return self._use(voice)

        # 2) By name (Windows voices): "Microsoft Zira Desktop - English (United States)"
        for voice in voices:
            text = f"{voice.id} {voice.name}".lower().replace("_", "-")
            if "english" in text or "en-us" in text or "en-gb" in text:
                return self._use(voice)

        print("(No English voice found, using the default voice)")

    def _use(self, voice):
        self.engine.setProperty("voice", voice.id)
        print(f"(Voice: {voice.name})")

    def say(self, text):
        print(f"[voice] {text}")
        if self.engine:
            self.engine.say(text)
            self.engine.runAndWait()


def language_codes(voice):
    """Turns a voice's languages into codes like 'en-us' or 'en-gb'."""
    codes = []
    for language in getattr(voice, "languages", None) or []:
        if isinstance(language, bytes):
            language = language.decode("utf-8", "ignore")
        codes.append(str(language).strip("\x05 ").lower().replace("_", "-"))
    return codes


# ---------------------------------------------------------------------------
# Screen helpers (OpenCV)
# ---------------------------------------------------------------------------
def draw(cv2, image, message, automatic):
    """Writes the big message at the top and the instructions at the bottom."""
    height, width = image.shape[:2]
    cv2.rectangle(image, (0, 0), (width, 60), (0, 0, 0), -1)
    cv2.putText(image, message, (15, 42),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2, cv2.LINE_AA)
    mode = "AUTO: ON" if automatic else "AUTO: OFF"
    help_text = f"SPACE: translate   A: {mode}   Q: quit"
    cv2.rectangle(image, (0, height - 35), (width, height), (0, 0, 0), -1)
    cv2.putText(image, help_text, (15, height - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)


def show(cv2, image, message, automatic):
    draw(cv2, image, message, automatic)
    cv2.imshow(WINDOW, image)
    return cv2.waitKey(1) & 0xFF


# ---------------------------------------------------------------------------
# Webcam mode: the live translator
# ---------------------------------------------------------------------------
def webcam_mode(translator, voice, camera_number):
    import cv2

    camera = cv2.VideoCapture(camera_number)
    if not camera.isOpened():
        sys.exit("Could not open the webcam. Check that it is connected and that "
                 "no other app (Zoom, Teams, the web browser) is using it.")

    message = "Make a sign and press SPACE"
    automatic = False
    last_check = 0.0
    last_phrase = None

    print("Webcam ready. SPACE = translate, A = automatic mode, Q = quit")
    try:
        while True:
            ok, image = camera.read()
            if not ok:
                print("Lost the webcam image.")
                break

            image = cv2.flip(image, 1)   # like a mirror
            clean_photo = image.copy()   # without text on top, for the model

            key = show(cv2, image, message, automatic)

            if key in (ord("q"), ord("Q"), 27):
                break
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break  # the window was closed with the X
            if key in (ord("a"), ord("A")):
                automatic = not automatic
                last_phrase = None

            auto_time = automatic and time.time() - last_check >= SECONDS_BETWEEN_CHECKS
            if key != ord(" ") and not auto_time:
                continue

            # --- Translate the sign ---
            last_check = time.time()
            cv2.imwrite(TEMP_PHOTO, clean_photo)
            label, confidence = translator.recognise(TEMP_PHOTO)

            phrase = choose_phrase(label, confidence)
            print(f"Sign: {label} ({confidence:.0f}% confidence)")
            message = f"{phrase}  ({label} {confidence:.0f}%)"

            # In automatic mode we only speak when the sign changes and we are sure,
            # so it doesn't repeat the same thing again and again.
            sure = phrase != NOT_SURE
            if not automatic or (sure and phrase != last_phrase):
                show(cv2, clean_photo.copy(), message, automatic)
                voice.say(phrase)
            if sure:
                last_phrase = phrase
    finally:
        camera.release()
        cv2.destroyAllWindows()
        if os.path.exists(TEMP_PHOTO):
            os.remove(TEMP_PHOTO)


# ---------------------------------------------------------------------------
# Image mode: recognise a saved photo (useful for testing without a webcam)
# ---------------------------------------------------------------------------
def image_mode(translator, voice, path):
    label, confidence = translator.recognise(path)
    phrase = choose_phrase(label, confidence)
    print(f"Sign: {label} ({confidence:.0f}% confidence)")
    voice.say(phrase)


def main():
    parser = argparse.ArgumentParser(description="Signum Voice: sign language translator with ML4K")
    parser.add_argument("--image", help="recognise a saved photo instead of using the webcam")
    parser.add_argument("--camera", type=int, default=0,
                        help="webcam number (try 1 if 0 does not work)")
    args = parser.parse_args()

    if not API_KEY or API_KEY.startswith("PASTE-YOUR"):
        sys.exit("Your API key is missing. Paste it on the API_KEY line of signum_voice.py "
                 "(ML4K -> your project -> Make -> Python).")
    if args.image and not os.path.isfile(args.image):
        sys.exit(f"File not found: {args.image}")

    print("Getting the model ready (this can take 1 or 2 minutes)...")
    translator = Translator(API_KEY)
    voice = Voice()

    if args.image:
        image_mode(translator, voice, args.image)
    else:
        webcam_mode(translator, voice, args.camera)


if __name__ == "__main__":
    main()
