"""Multi-provider image generation abstraction."""
import io
import base64
import time
import httpx
from typing import Optional, List, Tuple
from PIL import Image
from backend.app.core.config import settings
from backend.app.utils.logger import logger


class ImageProviderError(Exception):
    pass


class BaseProvider:
    """Base class for image generation providers."""

    async def generate(self, prompt: str, negative_prompt: str = "", width: int = 1024,
                       height: int = 1024, steps: int = 30, guidance_scale: float = 7.5,
                       seed: Optional[int] = None, model: str = "", num_images: int = 1,
                       **kwargs) -> List[Tuple[Image.Image, dict]]:
        raise NotImplementedError

    async def inpaint(self, image: Image.Image, mask: Image.Image, prompt: str,
                      model: str = "", **kwargs) -> Image.Image:
        raise NotImplementedError

    async def variation(self, image: Image.Image, model: str = "",
                        num_images: int = 1, **kwargs) -> List[Image.Image]:
        raise NotImplementedError

    async def upscale(self, image: Image.Image, scale: int = 2,
                      **kwargs) -> Image.Image:
        raise NotImplementedError


class OpenAIProvider(BaseProvider):
    """OpenAI DALL-E provider."""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.base_url = "https://api.openai.com/v1"

    def _headers(self):
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    async def generate(self, prompt: str, negative_prompt: str = "", width: int = 1024,
                       height: int = 1024, steps: int = 30, guidance_scale: float = 7.5,
                       seed: Optional[int] = None, model: str = "dall-e-3",
                       num_images: int = 1, **kwargs) -> List[Tuple[Image.Image, dict]]:
        if not self.api_key:
            raise ImageProviderError("OpenAI API key not configured")

        # DALL-E 3 only supports 1 image at a time
        actual_n = 1 if model == "dall-e-3" else min(num_images, 4)

        # Map dimensions to DALL-E supported sizes
        size = self._map_size(width, height, model)

        full_prompt = prompt
        if negative_prompt:
            full_prompt += f"\n\nAvoid: {negative_prompt}"

        body = {
            "model": model,
            "prompt": full_prompt,
            "n": actual_n,
            "size": size,
            "response_format": "b64_json",
        }
        if model == "dall-e-3":
            body["quality"] = "hd" if steps > 35 else "standard"

        results = []
        iterations = num_images if model == "dall-e-3" else 1

        async with httpx.AsyncClient(timeout=120) as client:
            for _ in range(iterations):
                start = time.time()
                resp = await client.post(f"{self.base_url}/images/generations",
                                         headers=self._headers(), json=body)
                gen_time = time.time() - start

                if resp.status_code != 200:
                    raise ImageProviderError(f"OpenAI error: {resp.text}")

                data = resp.json()
                for item in data.get("data", []):
                    img_bytes = base64.b64decode(item["b64_json"])
                    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                    meta = {
                        "revised_prompt": item.get("revised_prompt", prompt),
                        "generation_time": gen_time,
                        "seed": seed,
                    }
                    results.append((img, meta))

        return results

    async def inpaint(self, image: Image.Image, mask: Image.Image, prompt: str,
                      model: str = "dall-e-2", **kwargs) -> Image.Image:
        if not self.api_key:
            raise ImageProviderError("OpenAI API key not configured")

        img_bytes = io.BytesIO()
        image.convert("RGBA").save(img_bytes, format="PNG")
        img_bytes.seek(0)

        mask_bytes = io.BytesIO()
        mask.convert("RGBA").save(mask_bytes, format="PNG")
        mask_bytes.seek(0)

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/images/edits",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"image": ("image.png", img_bytes), "mask": ("mask.png", mask_bytes)},
                data={"prompt": prompt, "model": model, "response_format": "b64_json", "n": 1,
                      "size": "1024x1024"}
            )
            if resp.status_code != 200:
                raise ImageProviderError(f"OpenAI inpaint error: {resp.text}")

            data = resp.json()
            img_data = base64.b64decode(data["data"][0]["b64_json"])
            return Image.open(io.BytesIO(img_data)).convert("RGB")

    async def variation(self, image: Image.Image, model: str = "dall-e-2",
                        num_images: int = 1, **kwargs) -> List[Image.Image]:
        if not self.api_key:
            raise ImageProviderError("OpenAI API key not configured")

        img_bytes = io.BytesIO()
        image.convert("RGBA").save(img_bytes, format="PNG")
        img_bytes.seek(0)

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/images/variations",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"image": ("image.png", img_bytes)},
                data={"model": model, "n": min(num_images, 4),
                      "response_format": "b64_json", "size": "1024x1024"}
            )
            if resp.status_code != 200:
                raise ImageProviderError(f"OpenAI variation error: {resp.text}")

            results = []
            for item in resp.json().get("data", []):
                img_data = base64.b64decode(item["b64_json"])
                results.append(Image.open(io.BytesIO(img_data)).convert("RGB"))
            return results

    @staticmethod
    def _map_size(width: int, height: int, model: str) -> str:
        if model == "dall-e-3":
            if width > height * 1.3:
                return "1792x1024"
            elif height > width * 1.3:
                return "1024x1792"
            return "1024x1024"
        return "1024x1024"


class StabilityProvider(BaseProvider):
    """Stability AI provider."""

    def __init__(self):
        self.api_key = settings.stability_api_key
        self.base_url = "https://api.stability.ai/v1"

    def _headers(self):
        return {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}

    async def generate(self, prompt: str, negative_prompt: str = "", width: int = 1024,
                       height: int = 1024, steps: int = 30, guidance_scale: float = 7.5,
                       seed: Optional[int] = None, model: str = "stable-diffusion-xl-1024-v1-0",
                       num_images: int = 1, **kwargs) -> List[Tuple[Image.Image, dict]]:
        if not self.api_key:
            raise ImageProviderError("Stability API key not configured")

        # Ensure dimensions are multiples of 64
        width = (width // 64) * 64
        height = (height // 64) * 64

        body = {
            "text_prompts": [
                {"text": prompt, "weight": 1.0},
            ],
            "cfg_scale": guidance_scale,
            "width": min(width, 1536),
            "height": min(height, 1536),
            "steps": min(steps, 50),
            "samples": min(num_images, 4),
        }
        if negative_prompt:
            body["text_prompts"].append({"text": negative_prompt, "weight": -1.0})
        if seed is not None:
            body["seed"] = seed

        async with httpx.AsyncClient(timeout=120) as client:
            start = time.time()
            resp = await client.post(
                f"{self.base_url}/generation/{model}/text-to-image",
                headers={**self._headers(), "Content-Type": "application/json"},
                json=body
            )
            gen_time = time.time() - start

            if resp.status_code != 200:
                raise ImageProviderError(f"Stability error: {resp.text}")

            results = []
            for artifact in resp.json().get("artifacts", []):
                img_data = base64.b64decode(artifact["base64"])
                img = Image.open(io.BytesIO(img_data)).convert("RGB")
                meta = {
                    "seed": artifact.get("seed"),
                    "finish_reason": artifact.get("finishReason"),
                    "generation_time": gen_time,
                }
                results.append((img, meta))

            return results

    async def upscale(self, image: Image.Image, scale: int = 2, **kwargs) -> Image.Image:
        if not self.api_key:
            raise ImageProviderError("Stability API key not configured")

        img_bytes = io.BytesIO()
        image.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        target_w = min(image.width * scale, 4096)

        async with httpx.AsyncClient(timeout=180) as client:
            resp = await client.post(
                f"{self.base_url}/generation/esrgan-v1-x2plus/image-to-image/upscale",
                headers={"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"},
                files={"image": ("image.png", img_bytes)},
                data={"width": target_w}
            )
            if resp.status_code != 200:
                raise ImageProviderError(f"Stability upscale error: {resp.text}")

            artifact = resp.json()["artifacts"][0]
            img_data = base64.b64decode(artifact["base64"])
            return Image.open(io.BytesIO(img_data)).convert("RGB")


class ReplicateProvider(BaseProvider):
    """Replicate provider for SDXL and other models."""

    def __init__(self):
        self.api_token = settings.replicate_api_token
        self.base_url = "https://api.replicate.com/v1"

    def _headers(self):
        return {"Authorization": f"Bearer {self.api_token}", "Content-Type": "application/json"}

    async def generate(self, prompt: str, negative_prompt: str = "", width: int = 1024,
                       height: int = 1024, steps: int = 30, guidance_scale: float = 7.5,
                       seed: Optional[int] = None, model: str = "stability-ai/sdxl:latest",
                       num_images: int = 1, **kwargs) -> List[Tuple[Image.Image, dict]]:
        if not self.api_token:
            raise ImageProviderError("Replicate API token not configured")

        inp = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": width,
            "height": height,
            "num_inference_steps": steps,
            "guidance_scale": guidance_scale,
            "num_outputs": min(num_images, 4),
        }
        if seed is not None:
            inp["seed"] = seed

        body = {"version": model.split(":")[-1] if ":" in model else model, "input": inp}

        async with httpx.AsyncClient(timeout=300) as client:
            start = time.time()

            # Create prediction
            resp = await client.post(f"{self.base_url}/predictions",
                                      headers=self._headers(), json=body)
            if resp.status_code not in (200, 201):
                raise ImageProviderError(f"Replicate error: {resp.text}")

            prediction = resp.json()
            pred_id = prediction["id"]

            # Poll for completion
            import asyncio
            for _ in range(120):  # 10 min max
                await asyncio.sleep(5)
                poll = await client.get(f"{self.base_url}/predictions/{pred_id}",
                                         headers=self._headers())
                pred_data = poll.json()
                status = pred_data.get("status")
                if status == "succeeded":
                    gen_time = time.time() - start
                    results = []
                    for url in pred_data.get("output", []):
                        img_resp = await client.get(url)
                        img = Image.open(io.BytesIO(img_resp.content)).convert("RGB")
                        results.append((img, {"generation_time": gen_time, "seed": seed}))
                    return results
                elif status in ("failed", "canceled"):
                    raise ImageProviderError(f"Replicate failed: {pred_data.get('error', 'Unknown')}")

            raise ImageProviderError("Replicate generation timed out")


# Provider registry
PROVIDERS = {
    "openai": OpenAIProvider,
    "stability": StabilityProvider,
    "replicate": ReplicateProvider,
}


def get_provider(name: str) -> BaseProvider:
    """Get a provider instance by name."""
    cls = PROVIDERS.get(name)
    if not cls:
        raise ImageProviderError(f"Unknown provider: {name}. Available: {list(PROVIDERS.keys())}")
    return cls()
