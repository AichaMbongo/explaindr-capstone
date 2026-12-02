"""
ExplainDR Inference Module
──────────────────────────
Ports the notebook pipeline (ExplainDR_clean_v7) into a production-ready
module for the FastAPI backend.

Pipeline:  Upload → CLAHE preprocess → EfficientNet-B0 → bias-adjusted
           prediction → Grad-CAM + LIME explanations → JSON response
"""

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models, transforms
from PIL import Image
from lime import lime_image
from skimage.segmentation import mark_boundaries
import base64
import io
import os
import time
import hashlib
from runtime_paths import resource_path

# ── Constants ────────────────────────────────────────────────────────────

MODELS_DIR = resource_path("models")
CHECKPOINT_NAME = "weighted_best_model.pth"
TARGET_SIZE = 380
NUM_CLASSES = 5

# Optimal bias vector from grid search (Cell 31 of notebook).
# Updated automatically when you re-run the grid search — copy the
# best_bias_vector values here.
DEFAULT_BIAS = [0.0, 0.0, 0.0, 0.50, 1.20]

STAGE_LABELS = {
    0: {"name": "No DR",          "severity": "normal",      "description": "No signs of diabetic retinopathy detected."},
    1: {"name": "Mild NPDR",      "severity": "mild",        "description": "Microaneurysms detected. Routine monitoring recommended."},
    2: {"name": "Moderate NPDR",  "severity": "moderate",    "description": "Microaneurysms, dot/blot haemorrhages, or hard exudates present. Refer for specialist review."},
    3: {"name": "Severe NPDR",    "severity": "severe",      "description": "Extensive haemorrhages or venous beading. Urgent referral required."},
    4: {"name": "Proliferative DR","severity": "proliferative","description": "Neovascularisation or vitreous haemorrhage. Immediate referral required."},
}

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


# ── Preprocessing (mirrors notebook Cell 14) ─────────────────────────────

def clahe_preprocess(image: Image.Image) -> np.ndarray:
    """
    Applies CLAHE contrast enhancement on the LAB lightness channel (FR-09)
    and resizes to TARGET_SIZE × TARGET_SIZE (FR-07).

    Args:
        image: PIL Image (RGB)

    Returns:
        CLAHE-enhanced RGB image as numpy array (H, W, 3), uint8
    """
    img = np.array(image.convert("RGB"))
    img = cv2.resize(img, (TARGET_SIZE, TARGET_SIZE), interpolation=cv2.INTER_AREA)

    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l_channel)

    lab_enhanced = cv2.merge((l_enhanced, a_channel, b_channel))
    img_enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2RGB)

    return img_enhanced


def image_to_tensor(img_array: np.ndarray) -> torch.Tensor:
    """Converts preprocessed numpy image to normalized tensor for inference."""
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    return transform(img_array).unsqueeze(0)  # Add batch dimension


# ── Fundus validation (OOD guard) ────────────────────────────────────────

def validate_fundus_image(img_array: np.ndarray) -> tuple[bool, str]:
    """
    Checks whether a preprocessed image has the colour profile of a retinal
    fundus photograph.  Fundus images are characteristically warm-toned:
    high red channel, moderate green, low blue, with the red channel
    consistently dominant.

    This catches obvious non-fundus uploads (landscapes, selfies, documents)
    before they reach the model.  It is NOT a trained classifier — just a
    fast heuristic sanity check.

    Returns:
        (is_valid, reason)  — True if the image looks like a fundus photo,
        False with a human-readable reason if not.
    """
    # Work on the centre crop (60%) to ignore dark circular borders
    h, w = img_array.shape[:2]
    margin_y, margin_x = int(h * 0.2), int(w * 0.2)
    centre = img_array[margin_y:h - margin_y, margin_x:w - margin_x]

    mean_r = float(np.mean(centre[:, :, 0]))
    mean_g = float(np.mean(centre[:, :, 1]))
    mean_b = float(np.mean(centre[:, :, 2]))

    # 1. Red channel should dominate — fundus images are warm
    if mean_r < mean_g:
        return False, (
            "This does not appear to be a retinal fundus image. "
            "The colour profile suggests a non-medical photograph "
            f"(R={mean_r:.0f}, G={mean_g:.0f}, B={mean_b:.0f})."
        )

    # 2. Red channel should be reasonably bright (not a dark/grey image)
    if mean_r < 50:
        return False, (
            "The image is too dark to be a valid fundus photograph. "
            "Please upload a well-lit retinal scan."
        )

    # 3. Blue should not be close to red — screens, sky, etc.
    if mean_b > mean_r * 0.85:
        return False, (
            "This does not appear to be a retinal fundus image. "
            "The blue channel intensity is unusually high for a fundus photograph "
            f"(R={mean_r:.0f}, G={mean_g:.0f}, B={mean_b:.0f})."
        )

    return True, "OK"


# ── Grad-CAM (mirrors notebook Cell 35) ──────────────────────────────────

class GradCAM:
    """
    Custom Grad-CAM that supports bias-adjusted inference.
    Hooks are stored for cleanup after use.
    """

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.gradients = None
        self.activations = None

        self._fwd_handle = target_layer.register_forward_hook(self._save_activation)
        self._bwd_handle = target_layer.register_full_backward_hook(self._save_gradient)

    def _save_activation(self, module, input, output):
        self.activations = output

    def _save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]

    def generate(self, input_tensor: torch.Tensor, target_class: int,
                 bias_vector: torch.Tensor) -> np.ndarray:
        """
        Generates a Grad-CAM heatmap for the given input and target class.

        Returns:
            Normalized heatmap as numpy array (H, W), values in [0, 1]
        """
        self.model.eval()
        output = self.model(input_tensor)
        adjusted = output + bias_vector

        self.model.zero_grad()
        score = adjusted[0, target_class]
        score.backward()

        gradients = self.gradients.data.cpu().numpy()[0]
        activations = self.activations.data.cpu().numpy()[0]

        weights = np.mean(gradients, axis=(1, 2))
        cam = np.zeros(activations.shape[1:], dtype=np.float32)
        for i, w in enumerate(weights):
            cam += w * activations[i]

        cam = np.maximum(cam, 0)
        cam = cv2.resize(cam, (input_tensor.shape[3], input_tensor.shape[2]))
        cam -= cam.min()
        cam /= (cam.max() + 1e-8)
        return cam

    def remove_hooks(self):
        self._fwd_handle.remove()
        self._bwd_handle.remove()


# ── LIME Explainer ────────────────────────────────────────────────────────

class LIMEExplainer:
    """
    LIME (Local Interpretable Model-agnostic Explanations) for fundus images.

    Unlike Grad-CAM which uses gradient flow through the network, LIME is
    model-agnostic: it perturbs superpixel regions of the input, observes
    how the prediction changes, and fits a local linear model to identify
    which regions most influenced the classification.

    This gives a complementary view to Grad-CAM — LIME shows discrete
    regions of importance rather than a continuous gradient heatmap.
    """

    def __init__(self, model: nn.Module, device: torch.device,
                 bias_vector: torch.Tensor):
        self.model = model
        self.device = device
        self.bias_vector = bias_vector
        self.explainer = lime_image.LimeImageExplainer()

    def _batch_predict(self, images: np.ndarray) -> np.ndarray:
        """
        Prediction function for LIME. Takes a batch of perturbed images
        (numpy, RGB) and returns bias-adjusted probabilities.

        LIME calls this many times with different superpixel masks to
        learn which regions matter.
        """
        self.model.eval()

        # LIME passes float64 arrays — convert to uint8 for ToTensor
        if not isinstance(images, np.ndarray):
            images = np.array(images)
        if images.dtype != np.uint8:
            images = np.clip(images, 0, 255).astype(np.uint8)

        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])

        batch = torch.stack([transform(img) for img in images]).to(self.device)

        with torch.no_grad():
            logits = self.model(batch)
            adjusted = logits + self.bias_vector
            probs = F.softmax(adjusted, dim=1)

        return probs.cpu().numpy()

    def generate(self, preprocessed: np.ndarray, predicted_class: int,
                 num_samples: int = 200, num_features: int = 8) -> dict:
        """
        Generates LIME explanation for the predicted class.

        Args:
            preprocessed:   CLAHE-preprocessed image (H, W, 3), uint8
            predicted_class: The predicted DR stage
            num_samples:    Number of perturbations (lower = faster, less precise)
            num_features:   Number of superpixel regions to highlight

        Returns:
            dict with:
              - "overlay": RGB image with positive/negative superpixels marked
              - "positive_only": RGB image showing only supportive regions
              - "mask": binary mask of the most important regions
        """
        # Create fundus mask to exclude background regions
        fundus_mask = create_fundus_mask(preprocessed)

        explanation = self.explainer.explain_instance(
            preprocessed,
            self._batch_predict,
            labels=[predicted_class],
            hide_color=0,
            num_samples=num_samples,
            batch_size=16,
        )

        # Full explanation: green = supports prediction, red = contradicts
        temp, mask = explanation.get_image_and_mask(
            predicted_class,
            positive_only=False,
            num_features=num_features,
            hide_rest=False,
        )
        temp = np.array(temp, dtype=np.float64)
        mask = np.array(mask)
        # Zero out LIME highlights outside the fundus
        mask[~fundus_mask] = 0
        overlay = np.uint8(
            np.clip(mark_boundaries(temp / 255.0, mask, color=(0, 1, 0)), 0, 1) * 255
        )

        # Positive-only: shows just the regions that support the prediction
        temp_pos, mask_pos = explanation.get_image_and_mask(
            predicted_class,
            positive_only=True,
            num_features=num_features,
            hide_rest=True,
        )
        temp_pos = np.array(temp_pos, dtype=np.float64)
        mask_pos = np.array(mask_pos)
        # Zero out and restore original image outside the fundus
        mask_pos[~fundus_mask] = 0
        temp_pos_img = temp_pos / 255.0
        orig_normed = preprocessed.astype(np.float64) / 255.0
        temp_pos_img[~fundus_mask] = orig_normed[~fundus_mask]
        positive_only = np.uint8(
            np.clip(mark_boundaries(temp_pos_img, mask_pos, color=(0, 1, 0)), 0, 1) * 255
        )

        return {
            "overlay": overlay,
            "positive_only": positive_only,
            "mask": mask,
        }


# ── Fundus mask ───────────────────────────────────────────────────────────

def create_fundus_mask(img_array: np.ndarray, threshold: int = 15) -> np.ndarray:
    """
    Creates a binary mask that isolates the circular fundus region from the
    black background.  Pixels brighter than `threshold` across any channel
    are considered part of the retina.

    Returns:
        Boolean mask (H, W) — True inside the fundus, False in the background.
    """
    grey = np.max(img_array, axis=2)  # brightest channel per pixel
    raw_mask = grey > threshold

    # Clean up with morphological closing to fill small holes
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    cleaned = cv2.morphologyEx(raw_mask.astype(np.uint8), cv2.MORPH_CLOSE, kernel)
    return cleaned.astype(bool)


# ── Overlay generation ────────────────────────────────────────────────────

def create_heatmap_overlay(original: np.ndarray, heatmap: np.ndarray,
                           alpha: float = 0.4) -> np.ndarray:
    """
    Superimposes a Grad-CAM heatmap on the original image.

    Args:
        original: RGB image (H, W, 3), uint8
        heatmap:  Normalized heatmap (H, W), float [0, 1]
        alpha:    Heatmap opacity

    Returns:
        Overlay image as RGB numpy array, uint8
    """
    heatmap_colored = cv2.applyColorMap(np.uint8(255 * heatmap), cv2.COLORMAP_JET)
    heatmap_colored = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)

    overlay = cv2.addWeighted(
        original.astype(np.float32) / 255.0, 1 - alpha,
        heatmap_colored.astype(np.float32) / 255.0, alpha,
        0
    )
    return np.uint8(np.clip(overlay * 255, 0, 255))


def numpy_to_base64(img_array: np.ndarray) -> str:
    """Encodes an RGB numpy array as a base64 PNG data URI."""
    pil_img = Image.fromarray(img_array)
    buffer = io.BytesIO()
    pil_img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"


# ── Model Manager ────────────────────────────────────────────────────────

class ExplainDRModel:
    """
    Manages model loading, inference, and Grad-CAM generation.
    Designed to be instantiated once at app startup and reused for every request.
    """

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.bias_vector = None
        self._loaded = False

    def load(self, checkpoint_path: str = None, bias: list = None):
        """
        Loads the EfficientNet-B0 checkpoint and prepares the bias vector.
        Call once at startup.
        """
        self._loaded = False
        if checkpoint_path is None:
            checkpoint_path = str(MODELS_DIR / CHECKPOINT_NAME)

        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(
                f"Model checkpoint not found at {checkpoint_path}. "
                f"Copy your weighted_best_model.pth into the backend/models/ directory."
            )

        # Build architecture (mirrors notebook Cell 25)
        self.model = models.efficientnet_b0(weights=None)
        num_features = self.model.classifier[1].in_features
        self.model.classifier[1] = nn.Linear(num_features, NUM_CLASSES)

        # Fingerprint the exact bytes loaded, even if the file later changes.
        with open(checkpoint_path, 'rb') as checkpoint_file:
            checkpoint_bytes = checkpoint_file.read()
        # Load weights
        self.model.load_state_dict(
            torch.load(io.BytesIO(checkpoint_bytes), map_location=self.device, weights_only=True)
        )
        self.model.to(self.device)
        self.model.eval()

        # Bias vector
        bias = bias or DEFAULT_BIAS
        self.bias_vector = torch.tensor(bias, dtype=torch.float32).to(self.device)

        self.checkpoint_sha256 = hashlib.sha256(checkpoint_bytes).hexdigest()
        self._loaded = True
        print(f"ExplainDR model loaded on {self.device} | Bias: {bias}")

    def predict(self, image: Image.Image) -> dict:
        """
        Full inference pipeline: preprocess → classify → Grad-CAM → response dict.

        Args:
            image: PIL Image uploaded by the user

        Returns:
            dict with prediction, confidence scores, and base64 images
        """
        if not self._loaded:
            raise RuntimeError("Model not loaded. Call .load() first.")

        start_time = time.time()

        # 1. Preprocess
        preprocessed = clahe_preprocess(image)

        # 1b. Validate that this looks like a fundus image (OOD guard)
        is_fundus, rejection_reason = validate_fundus_image(preprocessed)
        if not is_fundus:
            raise ValueError(rejection_reason)

        input_tensor = image_to_tensor(preprocessed).to(self.device)
        t_preprocess = time.time()

        # 2. Forward pass with bias
        with torch.no_grad():
            raw_logits = self.model(input_tensor)
            adjusted_logits = raw_logits + self.bias_vector
            probabilities = F.softmax(adjusted_logits, dim=1).cpu().numpy()[0]
            predicted_class = int(np.argmax(probabilities))
        t_inference = time.time()

        # 3. Grad-CAM
        target_layer = None
        for module in self.model.modules():
            if isinstance(module, nn.Conv2d):
                target_layer = module

        grad_cam = GradCAM(self.model, target_layer)
        try:
            heatmap = grad_cam.generate(input_tensor, predicted_class, self.bias_vector)
        finally:
            grad_cam.remove_hooks()

        # 4. Build Grad-CAM overlay
        gradcam_overlay = create_heatmap_overlay(preprocessed, heatmap)
        t_gradcam = time.time()

        # 5. LIME explanation
        lime_explainer = LIMEExplainer(self.model, self.device, self.bias_vector)
        lime_result = lime_explainer.generate(preprocessed, predicted_class)
        t_lime = time.time()

        total_time = t_lime - start_time
        timing = {
            "preprocess": round(t_preprocess - start_time, 2),
            "inference": round(t_inference - t_preprocess, 2),
            "gradcam": round(t_gradcam - t_inference, 2),
            "lime": round(t_lime - t_gradcam, 2),
            "total": round(total_time, 2),
        }

        # 6. Package response
        stage_info = STAGE_LABELS[predicted_class]

        return {
            "prediction": {
                "stage": predicted_class,
                "label": stage_info["name"],
                "severity": stage_info["severity"],
                "description": stage_info["description"],
                "confidence": round(float(probabilities[predicted_class]) * 100, 1),
            },
            "confidence_scores": [
                {
                    "stage": i,
                    "label": STAGE_LABELS[i]["name"],
                    "score": round(float(probabilities[i]) * 100, 1),
                }
                for i in range(NUM_CLASSES)
            ],
            "images": {
                "preprocessed": numpy_to_base64(preprocessed),
                "heatmap_overlay": numpy_to_base64(gradcam_overlay),
                "lime_overlay": numpy_to_base64(lime_result["overlay"]),
                "lime_positive": numpy_to_base64(lime_result["positive_only"]),
            },
            "explanations": {
                "gradcam": {
                    "method": "Grad-CAM",
                    "description": (
                        "The highlighted areas show which parts of the retina "
                        "the system examined most closely when making its assessment. "
                        "Warm colours (red, yellow) mark regions with features "
                        "consistent with the detected stage."
                    ),
                },
                "lime": {
                    "method": "LIME",
                    "description": (
                        "The outlined areas show specific parts of the retina that "
                        "most influenced the system's assessment. Highlighted regions "
                        "contain features associated with the detected stage of "
                        "diabetic retinopathy."
                    ),
                },
            },
            "metadata": {
                "model": "EfficientNet-B0",
                "bias_vector": [round(x, 2) for x in self.bias_vector.cpu().tolist()],
                "device": str(self.device),
                "processing_time": round(total_time, 1),
                "timing": timing,
            },
        }


# ── Singleton instance ───────────────────────────────────────────────────

explaindr_model = ExplainDRModel()
