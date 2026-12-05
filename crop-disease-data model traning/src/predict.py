import torch
from torchvision import models, transforms
from PIL import Image
import json

# -----------------------------
# File paths
# -----------------------------
MODEL_PATH = r"C:\PlantDiseaseProject\models\model_best.pth"
LABEL_MAP_PATH = r"C:\PlantDiseaseProject\models\label_map.json"
IMAGE_PATH = r"C:\PlantDiseaseProject\test_leaf.jpg"

# -----------------------------
# Device
# -----------------------------
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Device:", device)

# -----------------------------
# Load label map
# -----------------------------
with open(LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

num_classes = len(label_map)

# -----------------------------
# Create ResNet18 model
# -----------------------------
model = models.resnet18(weights=None)
model.fc = torch.nn.Linear(model.fc.in_features, num_classes)

# -----------------------------
# Load trained model
# -----------------------------
checkpoint = torch.load(MODEL_PATH, map_location=device)

if "model_state_dict" in checkpoint:
    model.load_state_dict(checkpoint["model_state_dict"])
else:
    model.load_state_dict(checkpoint)

model = model.to(device)
model.eval()

# -----------------------------
# Image preprocessing
# -----------------------------
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# -----------------------------
# Load image
# -----------------------------
image = Image.open(IMAGE_PATH).convert("RGB")
image_tensor = transform(image).unsqueeze(0).to(device)

# -----------------------------
# Prediction
# -----------------------------
with torch.no_grad():
    output = model(image_tensor)
    probabilities = torch.softmax(output, dim=1)

confidence, predicted_index = torch.max(probabilities, 1)

predicted_index = predicted_index.item()
confidence = confidence.item() * 100

predicted_class = label_map[str(predicted_index)]

# -----------------------------
# Display result
# -----------------------------
print("\n==============================")
print("PLANT DISEASE PREDICTION")
print("==============================")
print("Image:", IMAGE_PATH)
print("Predicted disease:", predicted_class)
print(f"Confidence: {confidence:.2f}%")
print("==============================")