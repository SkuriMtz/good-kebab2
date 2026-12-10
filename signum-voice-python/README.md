# Signum Voice – Sign Language Translator in Python

Part 2 of the Pinion Learn **Signum Voice** activity, written in Python instead of Scratch.

The program uses your Machine Learning for Kids (ML4K) project
**"Recognising images as thankyou or please"**. It does three things:

1. It watches you through the webcam.
2. It recognises the sign you make (**thankyou** or **please**).
3. It says the word out loud and shows it on the screen.

## Why it trains on your computer

ML4K image projects can only be recognised inside the web browser. If you ask
the ML4K website to recognise an image from Python, it answers:
*"Classification for this project is only available in the browser"*.

That is why ML4K gives you the file `mlforkidsimages.py`. It downloads your
training images and trains the same kind of model on your computer, with
TensorFlow. This program uses that file.

## Setup (only once)

1. **Install Python 3.11.** ML4K says "Python 3.11 works best".
2. **Download two files from ML4K** into this folder. They are on your project's
   page: *Make → Python*.
   - `mlforkidsimages.py`
   - `mlforkids-images-requirements.txt` (the "list of other Python modules you need" link)
3. **Install the modules.** Open a terminal in this folder and run:

   ```bash
   pip install -r mlforkids-images-requirements.txt
   ```

   ```bash
   pip install -r requirements.txt
   ```

   ```bash
   pip install "setuptools<81"
   ```

   The last command is needed with newer Python versions. Without it you get
   `No module named 'pkg_resources'`.
4. **Paste your API key** into `signum_voice.py`, on the line
   `API_KEY = ...` (replace `PASTE-YOUR-API-KEY-HERE`).
   You find the key on the *Make → Python* page.
   Treat it like a password: don't share it or upload it.

## Run it

```bash
python signum_voice.py
```

On Windows you can also use `py signum_voice.py`.

The first time it downloads your training images, and then it trains the model.
This takes about 1 or 2 minutes. When the webcam window opens:

| Key        | What it does                                                  |
|------------|---------------------------------------------------------------|
| `SPACE`    | Translate the sign you are making                             |
| `A`        | Turn automatic mode on/off (it speaks when your sign changes) |
| `Q` / `ESC`| Quit                                                          |

To test with a photo instead of the webcam:

```bash
python signum_voice.py --image my-test-image.jpg
```

If the webcam doesn't open, try another camera number:

```bash
python signum_voice.py --camera 1
```

## From Scratch blocks to Python

| Scratch block                               | Python in `signum_voice.py`                  |
|---------------------------------------------|----------------------------------------------|
| `when green flag clicked`                   | `main()`                                     |
| `turn video on`                             | `cv2.VideoCapture(...)` in `webcam_mode()`   |
| `when space key pressed`                    | `if key != ord(" ") ...`                     |
| `recognise image (...) (label)`             | `translator.recognise(...)`                  |
| `recognise image (...) (confidence)`        | the second value of `translator.recognise()` |
| `if <label = thankyou> then`                | `PHRASES` and `choose_phrase()`              |
| `speak (...)` (Text to Speech)              | `voice.say(...)`                             |
| `say (...)`                                 | `print(...)` and the text on the screen      |
| `forever`                                   | `while True:`                                |

## Make it recognise you better

Most of your training images come from the internet (drawings and photos of
other people). The model learns faster to recognise **you** if you add photos
of yourself:

1. In ML4K, open *Train* and use the **webcam** button in each label.
   Take about 10 photos for each sign.
2. Run `python signum_voice.py` again. It trains again every time it starts,
   so it always uses your newest photos.

You can also change `MIN_CONFIDENCE` (60 by default). If the model is less sure
than that, it says "I'm not sure, try again" instead of guessing.

## Problems?

| Message                                             | What to do                                                       |
|-----------------------------------------------------|------------------------------------------------------------------|
| `mlforkidsimages.py is missing`                     | Download it from ML4K (Make → Python) into this folder.          |
| `No module named 'pkg_resources'`                   | Run `pip install "setuptools<81"`.                               |
| `Unable to retrieve machine learning project`       | Check your API key.                                              |
| `Could not open the webcam`                         | Close Zoom/Teams/the browser, or try `--camera 1`.               |
| `Could not turn on the voice`                       | The program still works, it only shows text. On Linux install `espeak-ng`. |
