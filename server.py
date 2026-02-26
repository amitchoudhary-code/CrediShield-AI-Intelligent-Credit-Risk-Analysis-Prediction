from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib
import numpy as np
import pandas as pd

app = Flask(__name__)
CORS(app)

# Load model + threshold
model = joblib.load("best_model.pkl")
best_threshold = joblib.load("best_threshold.pkl")

@app.route("/")
def home():
    return "Credit Default Prediction API Running!"

@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json

        # Convert to DataFrame
        df = pd.DataFrame([data])

        # Model prediction (probability)
        prob = model.predict_proba(df)[:, 1][0]

        # Apply threshold
        prediction = 1 if prob >= best_threshold else 0

        return jsonify({
            "default_probability": float(prob),
            "prediction": int(prediction)
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

