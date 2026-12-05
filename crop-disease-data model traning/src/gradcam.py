import os
import json
import torch
import numpy as np
import cv2

from PIL import Image
from torchvision import models, transforms

# ============================================================
# PATHS
# ============================================================

BASE_DIR = r"C:\PlantDiseaseProject"

MODEL_PATH = os.path.join(BASE_DIR, "models", "model_best.pth")
LABEL_MAP_PATH = os.path.join(BASE_DIR, "models", "label_map.json")

# ============================================================
# CHANGE THIS TO YOUR TEST IMAGE
# ============================================================

IMAGE_PATH = r"C:\PlantDiseaseProject\test_leaf.jpg"

OUTPUT_DIR = os.path.join(BASE_DIR, "results", "gradcam")
os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_PATH = os.path.join(
    OUTPUT_DIR,
    "gradcam_result.jpg"
)

# ============================================================
# DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("=" * 70)
print("GRAD-CAM PLANT DISEASE VISUALIZATION")
print("=" * 70)

print(f"Device: {device}")

if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")

# ============================================================
# LOAD LABEL MAP
# ============================================================

with open(LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

class_names = [
    label_map[str(i)]
    for i in range(len(label_map))
]

NUM_CLASSES = len(class_names)

# ============================================================
# LOAD MODEL
# ============================================================

print("\nLoading ResNet18...")

model = models.resnet18(weights=None)

model.fc = torch.nn.Linear(
    model.fc.in_features,
    NUM_CLASSES
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=False
)

if "model_state_dict" in checkpoint:
    model.load_state_dict(
        checkpoint["model_state_dict"]
    )
else:
    model.load_state_dict(checkpoint)

model = model.to(device)
model.eval()

print("✓ Model loaded")

# ============================================================
# PREPROCESSING
# ============================================================

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# ============================================================
# LOAD IMAGE
# ============================================================

if not os.path.exists(IMAGE_PATH):
    print("\nERROR: Test image not found!")
    print(f"Expected image at:")
    print(IMAGE_PATH)
    print("\nPut a leaf image there and run the script again.")
    raise SystemExit

original_image = Image.open(
    IMAGE_PATH
).convert("RGB")

input_tensor = transform(
    original_image
).unsqueeze(0).to(device)

# ============================================================
# GRAD-CAM TARGET LAYER
# ============================================================

target_layer = model.layer4

activations = []
gradients = []

# ============================================================
# FORWARD HOOK
# ============================================================

def forward_hook(module, input, output):
    activations.append(
        output.detach()
    )

# ============================================================
# BACKWARD HOOK
# ============================================================

def backward_hook(module, grad_input, grad_output):
    gradients.append(
        grad_output[0].detach()
    )

forward_handle = target_layer.register_forward_hook(
    forward_hook
)

backward_handle = target_layer.register_full_backward_hook(
    backward_hook
)

# ============================================================
# FORWARD PASS
# ============================================================

output = model(input_tensor)

probabilities = torch.softmax(
    output,
    dim=1
)

predicted_index = torch.argmax(
    probabilities,
    dim=1
).item()

confidence = probabilities[
    0,
    predicted_index
].item()

predicted_class = class_names[
    predicted_index
]

print("\nPrediction:")
print(f"Class: {predicted_class}")
print(f"Confidence: {confidence * 100:.2f}%")

# ============================================================
# BACKWARD PASS
# ============================================================

model.zero_grad()

target_score = output[
    0,
    predicted_index
]

target_score.backward()

# Remove hooks
forward_handle.remove()
backward_handle.remove()

# ============================================================
# GET ACTIVATIONS AND GRADIENTS
# ============================================================

activation = activations[0]
gradient = gradients[0]

# Global average pooling of gradients
weights = torch.mean(
    gradient,
    dim=(2, 3),
    keepdim=True
)

cam = torch.sum(
    weights * activation,
    dim=1
).squeeze()

# ReLU
cam = torch.relu(cam)

# Normalize
cam -= cam.min()

if cam.max() != 0:
    cam /= cam.max()

cam = cam.cpu().numpy()

# ============================================================
# RESIZE HEATMAP
# ============================================================

original_np = np.array(
    original_image
)

height, width = original_np.shape[:2]

cam = cv2.resize(
    cam,
    (width, height)
)

heatmap = np.uint8(
    255 * cam
)

heatmap = cv2.applyColorMap(
    heatmap,
    cv2.COLORMAP_JET
)

# Convert RGB image to BGR
original_bgr = cv2.cvtColor(
    original_np,
    cv2.COLOR_RGB2BGR
)

# ============================================================
# OVERLAY
# ============================================================

overlay = cv2.addWeighted(
    original_bgr,
    0.6,
    heatmap,
    0.4,
    0
)

# ============================================================
# ADD TEXT
# ============================================================

text = (
    f"{predicted_class} "
    f"({confidence * 100:.2f}%)"
)

cv2.putText(
    overlay,
    text,
    (20, 40),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.8,
    (255, 255, 255),
    2,
    cv2.LINE_AA
)

# ============================================================
# SAVE RESULT
# ============================================================

cv2.imwrite(
    OUTPUT_PATH,
    overlay
)

print("\n✓ Grad-CAM generated successfully!")

print("\nTarget layer:")
print("ResNet18 → layer4")

print("\nSaved to:")
print(OUTPUT_PATH)

print("\n" + "=" * 70)
print("GRAD-CAM COMPLETE")
print("=" * 70)