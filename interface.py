"""Springfield Vision: classify Simpsons character images with a local CNN."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError
from tensorflow.keras.models import load_model

ROOT = Path(__file__).resolve().parent
MODEL_PATH = Path(os.environ.get("SIMPSONS_MODEL_PATH", ROOT / "simpsons_classifier.h5"))
IMAGE_SIZE = (80, 80)
MAX_UPLOAD_BYTES = 8 * 1024 * 1024 + 64 * 1024
ALLOWED_FORMATS = {"PNG", "JPEG", "GIF", "WEBP"}

# Must stay in the same index order as the output layer used to train the model.
CHARACTERS = [
    "homer_simpson",
    "bart_simpson",
    "marge_simpson",
    "lisa_simpson",
    "maggie_simpson",
    "ned_flanders",
    "charles_montgomery_burns",
    "moe_szyslak",
    "krusty_the_clown",
    "principal_skinner",
]

app = Flask(__name__, static_folder="static", static_url_path="/static", template_folder="static")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

try:
    model = load_model(MODEL_PATH, compile=False) if MODEL_PATH.is_file() else None
except Exception as exc:  # health endpoint should still explain a missing or broken local model
    app.logger.exception("Could not load classifier at %s", MODEL_PATH)
    model = None
    model_load_error = str(exc)
else:
    model_load_error = None


def prepare_image(image: Image.Image) -> np.ndarray:
    """Match the training pipeline: grayscale, 80x80, float pixels in [0, 1]."""
    image = image.convert("L").resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
    array = np.asarray(image, dtype=np.float32) / 255.0
    return array.reshape(1, IMAGE_SIZE[0], IMAGE_SIZE[1], 1)


def predict_character(image: Image.Image) -> dict[str, object]:
    if model is None:
        raise RuntimeError("The CNN weights are unavailable. Set SIMPSONS_MODEL_PATH to a valid .h5 model.")
    probabilities = np.asarray(model.predict(prepare_image(image), verbose=0))[0]
    if probabilities.ndim != 1 or len(probabilities) != len(CHARACTERS):
        raise RuntimeError(
            f"Model has {len(probabilities)} outputs but {len(CHARACTERS)} class names are configured."
        )
    order = np.argsort(probabilities)[::-1]
    predicted_index = int(order[0])
    return {
        "character": CHARACTERS[predicted_index],
        "confidence": f"{float(probabilities[predicted_index]) * 100:.2f}%",
        "all_predictions": {
            CHARACTERS[int(index)]: f"{float(probabilities[index]) * 100:.2f}%"
            for index in order
        },
        "top_predictions": [
            {"character": CHARACTERS[int(index)], "probability": float(probabilities[index])}
            for index in order[:3]
        ],
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/about")
def about():
    return render_template("about.html")


@app.get("/characters")
def characters_page():
    return render_template("characters.html", characters=CHARACTERS)


@app.get("/news")
def news():
    return render_template("news.html")


@app.post("/predict")
def predict():
    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Choose an image file in the image field."}), 400
    try:
        image = Image.open(uploaded.stream)
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        return jsonify({"error": "The uploaded file is not a readable image."}), 415
    if image.format not in ALLOWED_FORMATS:
        return jsonify({"error": "Supported image formats: PNG, JPEG, GIF and WebP."}), 415
    try:
        return jsonify(predict_character(image))
    except RuntimeError as exc:
        app.logger.warning("Prediction unavailable: %s", exc)
        return jsonify({"error": str(exc)}), 503


@app.errorhandler(413)
def upload_too_large(_error):
    return jsonify({"error": "Image exceeds the 8 MiB upload limit."}), 413


@app.get("/health")
def health():
    response = {
        "status": "ok" if model is not None else "model_unavailable",
        "model_loaded": model is not None,
        "model_path": str(MODEL_PATH),
        "num_classes": len(CHARACTERS),
    }
    if model_load_error:
        response["model_error"] = model_load_error
    return jsonify(response), (200 if model is not None else 503)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)