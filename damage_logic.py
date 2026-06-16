import cv2
import numpy as np
from PIL import Image


def preprocess_image(image: Image.Image):
    """
    Convert PIL image to OpenCV BGR format.
    """
    img = np.array(image.convert("RGB"))
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    return img


def calculate_image_features(image: Image.Image):
    """
    Extract image features for prototype damage analysis.
    This is not a trained AI model yet.
    """
    img = preprocess_image(image)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    edges = cv2.Canny(gray, 80, 160)
    edge_density = float(np.sum(edges > 0) / edges.size)

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    saturation = float(np.mean(hsv[:, :, 1]))

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    return {
        "brightness": brightness,
        "contrast": contrast,
        "edge_density": edge_density,
        "saturation": saturation,
        "blur_score": blur_score
    }


def image_quality_check(features):
    """
    Basic image quality validation.
    """
    issues = []

    if features["blur_score"] < 40:
        issues.append("Image appears blurry. Please upload a clearer image.")

    if features["brightness"] < 35:
        issues.append("Image is too dark. Capture in better lighting.")

    if features["brightness"] > 230:
        issues.append("Image is too bright or overexposed. Try again with proper lighting.")

    return issues


def calculate_confidence(features, severity):
    """
    Prototype confidence score based on image quality and feature strength.
    This is not ML probability.
    """
    confidence = 65

    if features["blur_score"] > 80:
        confidence += 10

    if 60 <= features["brightness"] <= 190:
        confidence += 10

    if features["edge_density"] > 0.05:
        confidence += 8

    if severity in ["Medium", "Major"]:
        confidence += 5

    return min(confidence, 96)


def predict_damage(image: Image.Image, affected_part: str):
    """
    Prototype damage prediction using image-processing rules.
    Later this can be replaced with CNN/MobileNet/YOLO model.
    """

    features = calculate_image_features(image)
    quality_issues = image_quality_check(features)

    contrast = features["contrast"]
    edge_density = features["edge_density"]
    saturation = features["saturation"]

    if edge_density < 0.030 and contrast < 42:
        damage_type = "No Major Visible Damage"
        severity = "Low"
        suggested_action = "No immediate repair required. Manual inspection is still recommended."
        repair_action = "Inspect"

    elif 0.030 <= edge_density < 0.070:
        damage_type = "Scratch / Paint Damage"
        severity = "Minor"
        suggested_action = "Polishing or repainting may be required."
        repair_action = "Polish / Repaint"

    elif 0.070 <= edge_density < 0.110 and contrast < 75:
        damage_type = "Dent + Scratch"
        severity = "Medium"
        suggested_action = "Dent removal and repainting recommended."
        repair_action = "Dent removal + Repaint"

    else:
        damage_type = "Crack / Broken Part / Major Damage"
        severity = "Major"
        suggested_action = "Part replacement or professional garage inspection recommended."
        repair_action = "Replace / Garage inspection"

    if saturation < 35 and edge_density > 0.095:
        damage_type = "Crack / Broken Part / Major Damage"
        severity = "Major"
        suggested_action = "Part replacement or professional garage inspection recommended."
        repair_action = "Replace / Garage inspection"

    cost_range = estimate_cost(severity, affected_part)
    claim_recommendation = insurance_recommendation(severity)
    confidence = calculate_confidence(features, severity)

    return {
        "affected_part": affected_part,
        "damage_type": damage_type,
        "severity": severity,
        "suggested_action": suggested_action,
        "repair_action": repair_action,
        "estimated_cost": cost_range,
        "insurance_claim": claim_recommendation,
        "confidence": confidence,
        "quality_issues": quality_issues,
        "features": features
    }


def estimate_cost(severity: str, affected_part: str):
    """
    Rule-based repair cost estimation for two-wheeler parts.
    """

    part_multiplier = {
        "Fuel Tank": 1.30,
        "Mudguard": 0.80,
        "Side Panel": 1.00,
        "Headlight": 1.20,
        "Indicator": 0.60,
        "Mirror": 0.50,
        "Silencer": 1.40,
        "Handlebar": 1.20,
        "Leg Guard": 0.90,
        "Seat / Body Cover": 0.85,
        "Tail Light": 0.75,
        "Other": 1.00
    }

    multiplier = part_multiplier.get(affected_part, 1.0)

    if severity == "Low":
        low, high = 300, 800

    elif severity == "Minor":
        low, high = 500, 1800

    elif severity == "Medium":
        low, high = 1500, 4500

    else:
        low, high = 4000, 12000

    low = int(low * multiplier)
    high = int(high * multiplier)

    return {
        "low": low,
        "high": high,
        "display": f"Rs. {low:,} - Rs. {high:,}"
    }


def insurance_recommendation(severity: str):
    """
    Simple claim recommendation.
    """

    if severity == "Major":
        return "Recommended"

    elif severity == "Medium":
        return "May be recommended after checking policy deductible and NCB loss"

    else:
        return "Usually not recommended for small repair cost"


def get_severity_color(severity: str):
    """
    Returns color name based on severity level for UI badge.
    """

    if severity == "Low":
        return "green"

    elif severity == "Minor":
        return "blue"

    elif severity == "Medium":
        return "orange"

    else:
        return "red"