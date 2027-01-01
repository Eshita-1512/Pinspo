
import torch
from PIL import Image
from transformers import CLIPProcessor,CLIPModel

MODEL_ID="openai/clip-vit-base-patch32"
#cache the model & processor
_model=None
_processor=None

def _load_clip():
    global _model,_processor
    if _model is None:
        print("Loading model")
        _processor=CLIPProcessor.from_pretrained(MODEL_ID)
        _model = CLIPModel.from_pretrained(MODEL_ID)
        _model.eval()
    return _model, _processor


def get_embedding(image:Image.Image)->list[float]:
    model, processor= _load_clip()

    inputs=processor(images=image.convert("RGB"),return_tensors="pt")
    with torch.no_grad():
        outputs = model.get_image_features(**inputs)
        features = outputs.pooler_output
    features = features / features.norm(p=2, dim=-1, keepdim=True)

    return features[0].cpu().tolist()
def get_text_embedding(text: str) -> list[float]:
    model, processor = _load_clip()

    inputs = processor(text=[text], return_tensors="pt", padding=True, truncation=True)
    with torch.no_grad():
        outputs = model.get_text_features(**inputs)
        features = outputs.pooler_output
    features = features / features.norm(p=2, dim=-1, keepdim=True)

    return features[0].cpu().tolist()


def get_hybrid_embedding(image: Image.Image, text: str, image_weight: float = 0.75) -> list[float]:
    import math

    img_emb = get_embedding(image)
    txt_emb = get_text_embedding(text)

    w_txt = 1.0 - image_weight
    blended = [image_weight * i + w_txt * t for i, t in zip(img_emb, txt_emb)]

    # Re-normalize because the weighted sum of two unit vectors can have length < 1.0
    norm = math.sqrt(sum(x * x for x in blended)) or 1.0
    return [x / norm for x in blended]
if __name__ == "__main__":
    img = Image.open("download (25).jpeg")
    emb = get_embedding(img)
    print(f"Embedding length: {len(emb)}")
    print(f"First 5 values: {emb[:5]}")
