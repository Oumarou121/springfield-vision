# Springfield Vision

A small Flask application that serves an existing convolutional neural network for 10-class Simpsons character recognition. It keeps the original grayscale 80×80 inference contract and adds a bounded, validated upload API with ranked predictions.

## What is included

- Flask pages and `POST /predict` image inference.
- Existing Keras weights (`simpsons_classifier.h5`); set `SIMPSONS_MODEL_PATH` to choose another `.h5` file.
- `GET /health` reports whether the weights loaded and the expected output count.
- Image files are limited to 8 MiB and decoded as images before inference (with a small multipart-form overhead allowance).

The character-to-output-index list in `interface.py` is an important model contract. The training notebook selects classes dynamically by dataset frequency, while the saved H5 file does not store class names. Confirm this list against the exact training run before using the predictions as labelled results. No validation accuracy is claimed here because the repository does not include a reproducible held-out evaluation report.

## Run locally (Windows PowerShell)

Python 3.10–3.12 is recommended for the TensorFlow range in `requirements.txt`.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python interface.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Upload an image from one of the supported formats: PNG, JPEG, GIF, or WebP. The API can be checked at `/health`.

To use a different weights file:

```powershell
$env:SIMPSONS_MODEL_PATH = "models\47_simpsons_classifier_best.h5"
python interface.py
```

## API

```powershell
curl.exe -F "image=@sample.jpg" http://127.0.0.1:5000/predict
```

The response includes the top class, its confidence, the full probability list, and the top three candidates. Softmax scores are model scores, not calibrated probabilities.

## Training and data

The notebooks document experiments based on the [Simpsons Characters Dataset](https://www.kaggle.com/datasets/alexattia/the-simpsons-characters-dataset). The source dataset and training directory are not included in this clone. `simpsons.py` reflects an older Kaggle/Canaro workflow and contains unresolved notebook merge markers; prefer the notebooks as experiment notes until a clean, deterministic training script and class manifest are added.

Project code retains the upstream repository's license. Check the dataset and model terms before redistribution.

## Origin, standalone status and attribution

This is a newly created standalone GitHub repository, not a GitHub fork. Its Git history retains earlier commits by AhmedLaminou from the original Simpsons recognizer project. Oumarou's commits add the Springfield Vision branding, safer Flask inference handling, and clearer limitations. The existing notebooks and Keras weights were inherited rather than retrained here. See `UPSTREAM.md` for commit-level provenance; retain the applicable code, dataset, and model credits and licences.

## Maintainer

Oumarou Mamoudou Saidou — [@Oumarou121](https://github.com/Oumarou121)
