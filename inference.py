"""Zero-shot image classification using multilingual OpenCLIP.

The public get_class(model_path, labels_path, image_path) interface is kept for
compatibility with the course assignment. `labels_path` points to a JSON class
catalog; `model_path` is the OpenCLIP architecture name.
"""
from __future__ import annotations

import io
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

DEFAULT_MODEL = "hf-hub:laion/CLIP-ViT-B-32-xlm-roberta-base-laion5B-s13B-b90k"
DEFAULT_PRETRAINED = ""
DEFAULT_CATALOG = Path(__file__).parent / "models" / "classes.json"


def load_class_catalog(path: str | Path) -> list[dict[str, str]]:
    """Load and validate class names and prompts from a JSON catalog."""
    catalog_path = Path(path)
    if not catalog_path.is_file():
        raise FileNotFoundError(f"Catálogo de classes não encontrado: {catalog_path}")

    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"O catálogo JSON é inválido: {catalog_path}") from exc

    if not isinstance(raw, list) or not raw:
        raise ValueError("O catálogo precisa ser uma lista com pelo menos uma classe.")

    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"A classe na posição {index} precisa ser um objeto JSON.")
        name = str(item.get("name", "")).strip()
        portuguese = str(item.get("prompt_pt", "")).strip()
        english = str(item.get("prompt_en", "")).strip()
        group = str(item.get("group", "outros")).strip()
        if not name or not portuguese or not english:
            raise ValueError(f"A classe na posição {index} precisa de name, prompt_pt e prompt_en.")
        key = name.casefold()
        if key in seen:
            raise ValueError(f"Classe duplicada no catálogo: {name}")
        seen.add(key)
        result.append({"name": name, "prompt_pt": portuguese, "prompt_en": english, "group": group})
    return result


@lru_cache(maxsize=2)
def _load_clip_model(model_name: str, pretrained: str) -> tuple[Any, Any, Any, str]:
    """Load model, preprocessing, tokenizer and device once per process."""
    try:
        import open_clip
        import torch
    except ImportError as exc:
        raise RuntimeError(
            "O mecanismo de IA não está instalado. Execute instalar_windows.bat "
            "ou instale as dependências de requirements.txt."
        ) from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if model_name.startswith("hf-hub:"):
        # Use the exact Hub identifier and loading pattern from the model card.
        model, _, preprocess = open_clip.create_model_and_transforms(model_name, device=device)
        tokenizer = open_clip.get_tokenizer(model_name)
    else:
        model, _, preprocess = open_clip.create_model_and_transforms(
            model_name,
            pretrained=pretrained or None,
            device=device,
        )
        tokenizer = open_clip.get_tokenizer(model_name)
    model.eval()
    return model, preprocess, tokenizer, device


@lru_cache(maxsize=4)
def _make_text_features(model_name: str, pretrained: str, catalog_json: str) -> tuple[Any, list[dict[str, str]], str]:
    """Encode two prompt languages per class and cache the resulting vectors."""
    import torch

    catalog = json.loads(catalog_json)
    model, _, tokenizer, device = _load_clip_model(model_name, pretrained)
    prompts: list[str] = []
    for item in catalog:
        prompts.append(f"Uma fotografia de {item['prompt_pt']}.")
        prompts.append(f"A photo of {item['prompt_en']}.")

    tokens = tokenizer(prompts).to(device)
    with torch.inference_mode():
        features = model.encode_text(tokens)
        features = features / features.norm(dim=-1, keepdim=True)
        # Average Portuguese and English prompt embeddings for each class.
        features = features.reshape(len(catalog), 2, -1).mean(dim=1)
        features = features / features.norm(dim=-1, keepdim=True)
    return features, catalog, device


def get_class(
    model_path: str, labels_path: str, image_path: str, pretrained: str | None = None
) -> dict[str, Any]:
    """Return the best class and top alternatives for one image.

    `score` is cosine similarity, not a calibrated probability. Do not present it
    as a percentage chance of being correct.
    """
    import torch

    model_name = model_path or os.getenv("CLIP_MODEL_NAME", DEFAULT_MODEL)
    pretrained = pretrained if pretrained is not None else os.getenv("CLIP_PRETRAINED", DEFAULT_PRETRAINED)
    catalog_path = Path(labels_path) if labels_path else DEFAULT_CATALOG
    catalog = load_class_catalog(catalog_path)
    catalog_json = json.dumps(catalog, ensure_ascii=False, sort_keys=True)
    text_features, catalog, device = _make_text_features(model_name, pretrained, catalog_json)
    model, preprocess, _, _ = _load_clip_model(model_name, pretrained)

    with Image.open(image_path) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    image_tensor = preprocess(image).unsqueeze(0).to(device)

    with torch.inference_mode():
        image_features = model.encode_image(image_tensor)
        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        similarities = (image_features @ text_features.T).squeeze(0).float().cpu().numpy()

    count = min(5, len(catalog))
    indices = np.argsort(similarities)[::-1][:count]
    top_predictions = [
        {
            "label": catalog[int(index)]["name"],
            "group": catalog[int(index)]["group"],
            "score": float(similarities[int(index)]),
        }
        for index in indices
    ]
    return {
        "label": top_predictions[0]["label"],
        "score": top_predictions[0]["score"],
        "top_predictions": top_predictions,
    }


class ImageInference:
    """Classify a complete image against animals, objects, food and scenes."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        pretrained: str = DEFAULT_PRETRAINED,
        catalog_path: str | Path = DEFAULT_CATALOG,
        minimum_similarity: float = 0.18,
        minimum_margin: float = 0.012,
    ) -> None:
        self.model_name = model_name
        self.pretrained = pretrained
        self.catalog_path = str(catalog_path)
        self.minimum_similarity = float(minimum_similarity)
        self.minimum_margin = float(minimum_margin)
        # Validate the catalog and load the model at startup so setup errors are visible.
        catalog = load_class_catalog(self.catalog_path)
        _load_clip_model(self.model_name, self.pretrained)
        catalog_json = json.dumps(catalog, ensure_ascii=False, sort_keys=True)
        _make_text_features(self.model_name, self.pretrained, catalog_json)

    @classmethod
    def from_environment(cls) -> "ImageInference":
        return cls(
            model_name=os.getenv("CLIP_MODEL_NAME", DEFAULT_MODEL),
            pretrained=os.getenv("CLIP_PRETRAINED", DEFAULT_PRETRAINED),
            catalog_path=os.getenv("CLASS_CATALOG_PATH", str(DEFAULT_CATALOG)),
            minimum_similarity=float(os.getenv("MINIMUM_SIMILARITY", "0.18")),
            minimum_margin=float(os.getenv("MINIMUM_SIMILARITY_MARGIN", "0.012")),
        )

    def analyze_image(self, image_path: str | Path) -> dict[str, Any]:
        prediction = get_class(
            self.model_name, self.catalog_path, str(image_path), pretrained=self.pretrained
        )
        predictions = prediction["top_predictions"]
        best_score = float(prediction["score"])
        second_score = float(predictions[1]["score"]) if len(predictions) > 1 else -1.0
        confident = (
            best_score >= self.minimum_similarity
            and (best_score - second_score) >= self.minimum_margin
        )
        item = {
            "label": str(prediction["label"]) if confident else "classificação incerta",
            "guess_label": str(prediction["label"]),
            "score": best_score,
            "confident": confident,
            "group": predictions[0]["group"],
            "top_predictions": predictions,
        }
        with Image.open(image_path) as opened:
            original = ImageOps.exif_transpose(opened).convert("RGB")
        return {
            "status": "ok" if confident else "uncertain",
            "objects": [item],
            "total_detected": 1,
            "confident_count": int(confident),
            "annotated_image": self._draw_result(original, predictions, confident),
        }

    @staticmethod
    def _draw_result(image: Image.Image, predictions: list[dict[str, Any]], confident: bool) -> bytes:
        """Create a simple visual summary; it does not claim object localization."""
        canvas = image.copy()
        max_width = min(canvas.width, 900)
        if canvas.width > max_width:
            height = int(canvas.height * max_width / canvas.width)
            canvas = canvas.resize((max_width, height), Image.Resampling.LANCZOS)
        band_height = max(64, 26 * min(3, len(predictions)) + 28)
        result = Image.new("RGB", (canvas.width, canvas.height + band_height), (18, 25, 38))
        result.paste(canvas, (0, band_height))
        draw = ImageDraw.Draw(result)
        font = ImageFont.load_default()
        heading = "Classificação sugerida" if confident else "Resultado incerto — confira as alternativas"
        draw.text((12, 9), heading, fill=(255, 255, 255), font=font)
        for position, item in enumerate(predictions[:3], start=1):
            label = str(item["label"])
            score = float(item["score"])
            draw.text(
                (12, 27 + (position - 1) * 17),
                f"{position}. {label}  |  similaridade {score:.3f}",
                fill=(185, 220, 255),
                font=font,
            )
        output = io.BytesIO()
        result.save(output, format="JPEG", quality=88, optimize=True)
        return output.getvalue()
