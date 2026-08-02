import cv2
import numpy as np
from PIL import Image

def canny_preprocessor(image: Image.Image, low_threshold=100, high_threshold=200) -> Image.Image:
    """
    Applies Canny edge detection to an image.
    Good for preserving general shapes and outlines of a room.
    """
    # Convert PIL Image to OpenCV format (numpy array)
    image_np = np.array(image)
    
    # Convert to grayscale
    gray_image = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
    
    # Apply Canny Edge Detection
    edges = cv2.Canny(gray_image, low_threshold, high_threshold)
    
    # Convert back to RGB for ControlNet (it expects 3 channels)
    edges_rgb = cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB)
    
    return Image.fromarray(edges_rgb)

def mlsd_preprocessor(image: Image.Image) -> Image.Image:
    """
    Applies MLSD (Mobile Line Segment Detection).
    Excellent for interior design as it detects straight lines (walls, windows, furniture edges)
    while ignoring textures and organic shapes.
    
    Requires controlnet_aux: `pip install controlnet-aux`
    """
    try:
        from controlnet_aux import MLSDdetector
    except ImportError:
        raise ImportError("Please install controlnet_aux to use MLSD: pip install controlnet-aux")
        
    processor = MLSDdetector.from_pretrained("lllyasviel/ControlNet")
    mlsd_image = processor(image)
    return mlsd_image

def get_preprocessor(preprocessor_type="canny"):
    """
    Factory function to get the requested preprocessor.
    """
    if preprocessor_type.lower() == "canny":
        return canny_preprocessor
    elif preprocessor_type.lower() == "mlsd":
        return mlsd_preprocessor
    else:
        raise ValueError(f"Unknown preprocessor type: {preprocessor_type}")
