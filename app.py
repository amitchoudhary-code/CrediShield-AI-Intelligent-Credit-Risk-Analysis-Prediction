# app.py — Production-Ready AI Credit Risk Backend
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import joblib
import os
import numpy as np
import traceback

app = Flask(__name__)
CORS(app)

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
MODEL_PATH   = os.path.join(BASE_DIR, "best_model.pkl")
THRESH_PATH  = os.path.join(BASE_DIR, "best_threshold.pkl")
SCALER_PATH  = os.path.join(BASE_DIR, "scaler.pkl")

# ── Load Model + Assets ──────────────────────────────────────────────────────
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError("best_model.pkl not found")

model = joblib.load(MODEL_PATH)

best_threshold = 0.5
if os.path.exists(THRESH_PATH):
    best_threshold = joblib.load(THRESH_PATH)

scaler = None
if os.path.exists(SCALER_PATH):
    try:
        scaler = joblib.load(SCALER_PATH)
    except Exception:
        scaler = None

# ── Utilities ────────────────────────────────────────────────────────────────
def to_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return default


def rule_based_override(pay_status, payment_ratio, avg_util,
                        total_overdue_months, model_proba):
    """
    When the ML model contradicts clear financial signals, apply a weighted
    blend so obvious cases are handled correctly.

    Returns (adjusted_proba, was_overridden, override_note)
    """
    # ── Positive signals ─────────────────────────────────────────────────────
    all_paid_in_full   = all(v <= 0 for v in pay_status)      # -1 or -2 every month
    no_overdue         = total_overdue_months == 0
    good_payment_ratio = payment_ratio >= 0.80                 # paying ≥80% of bills
    low_utilization    = avg_util <= 0.40
    perfect_history    = all(v < 0 for v in pay_status)       # strictly negative

    good_signals = sum([
        all_paid_in_full,
        no_overdue,
        good_payment_ratio,
        low_utilization,
        perfect_history,
    ])

    # ── Negative signals ─────────────────────────────────────────────────────
    severe_delinquency = any(v >= 3 for v in pay_status)
    many_overdue       = total_overdue_months >= 4
    very_low_payment   = payment_ratio < 0.20
    very_high_util     = avg_util > 0.90

    bad_signals = sum([
        severe_delinquency,
        many_overdue,
        very_low_payment,
        very_high_util,
    ])

    override_note = None

    # Case 1 — Model says risky but customer fundamentals are clearly strong
    if model_proba >= best_threshold and good_signals >= 3 and bad_signals == 0:
        # Blend heavily toward 0.15 (low base risk for perfect customers)
        adjusted = model_proba * 0.25 + 0.15 * 0.75
        adjusted = min(adjusted, best_threshold - 0.01)   # ensure LOW prediction
        override_note = (
            "Score adjusted downward: customer shows strong repayment signals "
            "(all payments on time, no overdue months, good payment-to-bill ratio)."
        )
        return adjusted, True, override_note

    # Case 2 — Model says safe but fundamentals are clearly bad
    if model_proba < best_threshold and bad_signals >= 3 and good_signals == 0:
        adjusted = model_proba * 0.25 + 0.75 * 0.75
        adjusted = max(adjusted, best_threshold + 0.01)
        override_note = (
            "Score adjusted upward: customer shows multiple serious delinquency "
            "and over-utilisation signals."
        )
        return adjusted, True, override_note

    return model_proba, False, None


# ── Routes ───────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "predict.html")


@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"success": False, "error": "Invalid JSON"}), 400

        # ── Input keys ───────────────────────────────────────────────────────
        user_keys = [
            "LIMIT_BAL", "age", "sex", "marriage", "education",
            "pay_0",     "pay_2",    "pay_3",    "pay_4",    "pay_5",    "pay_6",
            "Bill_amt1", "Bill_amt2","Bill_amt3","Bill_amt4","Bill_amt5","Bill_amt6",
            "pay_amt1",  "pay_amt2", "pay_amt3", "pay_amt4", "pay_amt5", "pay_amt6",
        ]
        payload = {k: to_float(data.get(k, 0)) for k in user_keys}

        bill_cols       = ["Bill_amt1","Bill_amt2","Bill_amt3","Bill_amt4","Bill_amt5","Bill_amt6"]
        pay_cols        = ["pay_amt1", "pay_amt2", "pay_amt3", "pay_amt4", "pay_amt5", "pay_amt6"]
        pay_status_cols = ["pay_0",    "pay_2",    "pay_3",    "pay_4",    "pay_5",    "pay_6"]

        bills      = np.array([payload[c] for c in bill_cols])
        pays       = np.array([payload[c] for c in pay_cols])
        pay_status = np.array([payload[c] for c in pay_status_cols])

        # ── Feature Engineering ───────────────────────────────────────────────
        avg_bill  = float(np.mean(bills))
        total_pay = float(np.sum(pays))

        # Per-month payment ratio — clamp at 1.0 so overpayments don't inflate
        per_month_ratios = np.where(
            bills > 0,
            np.minimum(pays / (bills + 1e-9), 1.0),
            1.0   # no bill that month → treat as fully covered
        )
        payment_ratio = float(np.mean(per_month_ratios))

        # Delinquency streak — strictly positive values only
        delinquency_streak = 0
        streak = 0
        for v in pay_status:
            if v > 0:
                streak += 1
                delinquency_streak = max(delinquency_streak, streak)
            else:
                streak = 0

        credit_utils         = bills / (payload["LIMIT_BAL"] + 1e-9)
        avg_util             = float(np.mean(credit_utils))
        total_overdue_months = int(np.sum(pay_status > 0))   # only > 0 counts
        payment_volatility   = float(np.std(pays))

        # ── Build Feature Row ─────────────────────────────────────────────────
        row = []
        row.append(payload["LIMIT_BAL"])
        row.append(payload["age"])
        for c in pay_status_cols:
            row.append(payload[c])
        for c in bill_cols:
            row.append(payload[c])
        for c in pay_cols:
            row.append(payload[c])
        row.extend([
            avg_bill,
            payment_ratio,
            total_pay,
            delinquency_streak,
            *credit_utils,
            payment_volatility,
            float(np.mean(pay_status)),
            total_overdue_months,
        ])
        # One-hot encoding
        row.extend([
            1 if payload["sex"]       == 1 else 0,
            1 if payload["marriage"]  == 2 else 0,
            1 if payload["marriage"]  == 3 else 0,
            1 if payload["education"] == 2 else 0,
            1 if payload["education"] == 3 else 0,
            1 if payload["education"] == 4 else 0,
        ])

        X = np.array(row).reshape(1, -1)
        if scaler:
            X = scaler.transform(X)

        # ── Raw Model Prediction ──────────────────────────────────────────────
        if hasattr(model, "predict_proba"):
            raw_proba = float(model.predict_proba(X)[0][1])
        else:
            raw_proba = float(model.predict(X)[0])

        # ── Rule-Based Sanity Override ────────────────────────────────────────
        proba, was_overridden, override_note = rule_based_override(
            pay_status, payment_ratio, avg_util,
            total_overdue_months, raw_proba
        )

        prediction = int(proba >= best_threshold)

        # ── Risk Level aligned to threshold ───────────────────────────────────
        high_cutoff = min(best_threshold + 0.15, 0.95)
        if proba >= high_cutoff:
            risk_level = "HIGH"
        elif proba >= best_threshold:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        # ── Confidence ────────────────────────────────────────────────────────
        confidence_score = round(abs(proba - 0.5) * 2, 4)

        # ── Risk Factors ──────────────────────────────────────────────────────
        risk_factors = []
        if avg_util > 0.7:
            risk_factors.append(f"High credit utilization ({avg_util*100:.1f}%)")
        if delinquency_streak >= 2:
            risk_factors.append(f"{delinquency_streak}-month delinquency streak")
        if payment_ratio < 0.5:
            risk_factors.append(f"Low payment-to-bill ratio ({payment_ratio*100:.1f}%)")
        if total_overdue_months >= 3:
            risk_factors.append(f"{total_overdue_months} overdue months detected")
        if not risk_factors:
            risk_factors.append("Stable repayment behaviour")

        # ── Recommended Actions ───────────────────────────────────────────────
        recommended_actions = []
        if avg_util > 0.7:
            recommended_actions.append("Reduce credit utilization below 30%")
        if payment_ratio < 0.5:
            recommended_actions.append("Increase monthly payment amount")
        if total_overdue_months > 0:
            recommended_actions.append("Clear overdue balances promptly")
        if not recommended_actions:
            recommended_actions.append("Maintain consistent repayment habits")

        # ── Financial Health Score ────────────────────────────────────────────
        health_score = max(0, min(100, int((1 - proba) * 100)))

        return jsonify({
            "success":                True,
            "probability":            round(proba, 6),
            "raw_model_probability":  round(raw_proba, 6),
            "was_overridden":         was_overridden,
            "prediction":             prediction,
            "threshold":              float(best_threshold),
            "risk_level":             risk_level,
            "confidence_score":       confidence_score,
            "risk_factors":           risk_factors,
            "recommended_actions":    recommended_actions,
            "financial_health_score": health_score,
            "debug": {
                "avg_util":             round(avg_util, 4),
                "payment_ratio":        round(payment_ratio, 4),
                "total_overdue_months": total_overdue_months,
                "delinquency_streak":   delinquency_streak,
                "pay_status_received":  pay_status.tolist(),
                "override_note":        override_note,
            }
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error":   str(e),
            "trace":   traceback.format_exc()
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)