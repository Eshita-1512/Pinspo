import torch
from diffusers import StableDiffusionControlNetPipeline, ControlNetModel, UniPCMultistepScheduler
from PIL import Image

class RoomGenerationPipeline:
    def __init__(self, 
                 base_model="runwayml/stable-diffusion-v1-5", 
                 controlnet_model="lllyasviel/sd-controlnet-canny",
                 device="cuda" if torch.cuda.is_available() else "cpu"):
        """
        Initializes the Stable Diffusion ControlNet pipeline.
        
        Args:
            base_model: The base SD model.
            controlnet_model: The ControlNet model to use (e.g., Canny, MLSD, Depth).
            device: 'cuda' for GPU or 'cpu'. Colab will use 'cuda'.
        """
        self.device = device
        
        # Load ControlNet
        self.controlnet = ControlNetModel.from_pretrained(
            controlnet_model, torch_dtype=torch.float16 if device == "cuda" else torch.float32
        )
        
        # Load the base Stable Diffusion pipeline with ControlNet
        self.pipe = StableDiffusionControlNetPipeline.from_pretrained(
            base_model, controlnet=self.controlnet, torch_dtype=torch.float16 if device == "cuda" else torch.float32
        )
        
        # Speed up generation using UniPCMultistepScheduler
        self.pipe.scheduler = UniPCMultistepScheduler.from_config(self.pipe.scheduler.config)
        
        # CPU Offloading or Direct Device Placement
        if self.device == "cuda":
            # Enable xformers memory efficient attention if available in environment
            try:
                self.pipe.enable_xformers_memory_efficient_attention()
            except ImportError:
                pass
            
            # Offload to save VRAM if needed, or simply send to device
            self.pipe.to("cuda")

    def generate(self, 
                 prompt: str, 
                 control_image: Image.Image, 
                 negative_prompt: str = "", 
                 num_inference_steps: int = 20, 
                 guidance_scale: float = 7.5,
                 controlnet_conditioning_scale: float = 1.0,
                 seed: int = None) -> Image.Image:
        """
        Generates an image using the loaded pipeline.
        
        Args:
            prompt: Text description of the desired room.
            control_image: The preprocessed image (e.g., Canny edge image) for conditioning.
            negative_prompt: What to avoid in the generation.
            num_inference_steps: Number of denoising steps (higher = better quality but slower).
            guidance_scale: How closely to follow the prompt.
            controlnet_conditioning_scale: How strongly to apply the ControlNet image.
            seed: For reproducible results.
            
        Returns:
            The generated PIL Image.
        """
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
            
        # Run inference
        result = self.pipe(
            prompt,
            image=control_image,
            negative_prompt=negative_prompt,
            num_inference_steps=num_inference_steps,
            guidance_scale=guidance_scale,
            controlnet_conditioning_scale=controlnet_conditioning_scale,
            generator=generator
        ).images[0]
        
        return result

# Example usage (usually this will be instantiated in the Colab API server):
# if __name__ == "__main__":
#     pipeline = RoomGenerationPipeline()
#     # processed_image = canny_preprocessor(original_image)
#     # result = pipeline.generate(prompt="A modern bedroom...", control_image=processed_image)
