from random import choice


MODEL_STATUS = {
    "prediction_mode": "mock",
    "model_loaded": False,
    "model_name": None,
    "message": (
        "Temporary mock prediction mode is active. "
        "The trained crop-disease model has not been connected yet."
    )
}


MOCK_PREDICTIONS = [
    {
        "disease_id": 0,
        "class_key": "Paddy_Blast",
        "disease_name": "Paddy – Blast",
        "crop": "Paddy",
        "disease": "Blast",
        "confidence": 91.47
    },
    {
        "disease_id": 1,
        "class_key": "Coconut_Gray_Leaf_Spot",
        "disease_name": "Coconut – Gray Leaf Spot",
        "crop": "Coconut",
        "disease": "Gray Leaf Spot",
        "confidence": 88.63
    },
    {
        "disease_id": 2,
        "class_key": "Arecanut_Mahali",
        "disease_name": "Arecanut – Mahali (Koleroga)",
        "crop": "Arecanut",
        "disease": "Mahali (Koleroga)",
        "confidence": 90.11
    },
    {
        "disease_id": 3,
        "class_key": "Tomato_Early_Blight",
        "disease_name": "Tomato – Early Blight",
        "crop": "Tomato",
        "disease": "Early Blight",
        "confidence": 96.74
    }
]


def get_model_status() -> dict:
    return MODEL_STATUS


def predict_image(image_bytes: bytes) -> dict:
    """
    Temporary mock inference.

    This entire function will be replaced by actual CV model
    prediction after Member 1 provides the trained model artifacts.
    """
    return choice(MOCK_PREDICTIONS)


def get_supported_classes() -> list[dict]:
    """
    Return supported crop-disease classes without mock confidence.
    """
    supported_classes = []

    for item in MOCK_PREDICTIONS:
        supported_classes.append(
            {
                "disease_id": item["disease_id"],
                "class_key": item["class_key"],
                "disease_name": item["disease_name"],
                "crop": item["crop"],
                "disease": item["disease"]
            }
        )

    return supported_classes