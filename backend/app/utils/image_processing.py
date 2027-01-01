"""Image processing utilities using Pillow."""
import io
import os
import uuid
import hashlib
from typing import Optional, Tuple
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from backend.app.core.config import settings


def ensure_dirs():
    """Create upload/generated/thumbnail directories if they don't exist."""
    for d in [settings.upload_dir, settings.generated_dir, settings.thumbnail_dir]:
        os.makedirs(d, exist_ok=True)


def generate_filename(prefix: str = "img", ext: str = "png") -> str:
    """Generate a unique filename."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"


def save_image(img: Image.Image, directory: str, filename: Optional[str] = None) -> str:
    """Save a PIL image and return the filename."""
    ensure_dirs()
    if filename is None:
        filename = generate_filename()
    filepath = os.path.join(directory, filename)
    img.save(filepath, quality=95)
    return filename


def create_thumbnail(img: Image.Image, size: Tuple[int, int] = (256, 256)) -> Image.Image:
    """Create a thumbnail preserving aspect ratio."""
    thumb = img.copy()
    thumb.thumbnail(size, Image.Resampling.LANCZOS)
    return thumb


def save_thumbnail(img: Image.Image, filename: str) -> str:
    """Save a thumbnail and return the filename."""
    thumb = create_thumbnail(img)
    thumb_name = f"thumb_{filename}"
    return save_image(thumb, settings.thumbnail_dir, thumb_name)


def get_image_hash(img: Image.Image) -> str:
    """Get a perceptual hash of an image for deduplication."""
    small = img.resize((8, 8), Image.Resampling.LANCZOS).convert("L")
    pixels = list(small.getdata())
    avg = sum(pixels) / len(pixels)
    bits = "".join("1" if p > avg else "0" for p in pixels)
    return hashlib.md5(bits.encode()).hexdigest()


# --- Image Editing Operations ---

def apply_blur(img: Image.Image, radius: float = 2.0) -> Image.Image:
    return img.filter(ImageFilter.GaussianBlur(radius=radius))


def apply_sharpen(img: Image.Image, factor: float = 2.0) -> Image.Image:
    enhancer = ImageEnhance.Sharpness(img)
    return enhancer.enhance(factor)


def adjust_brightness(img: Image.Image, factor: float = 1.2) -> Image.Image:
    enhancer = ImageEnhance.Brightness(img)
    return enhancer.enhance(factor)


def adjust_contrast(img: Image.Image, factor: float = 1.2) -> Image.Image:
    enhancer = ImageEnhance.Contrast(img)
    return enhancer.enhance(factor)


def adjust_saturation(img: Image.Image, factor: float = 1.2) -> Image.Image:
    enhancer = ImageEnhance.Color(img)
    return enhancer.enhance(factor)


def apply_grayscale(img: Image.Image) -> Image.Image:
    return ImageOps.grayscale(img).convert("RGB")


def apply_sepia(img: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(img)
    sepia_r = gray.point(lambda x: min(255, int(x * 1.2)))
    sepia_g = gray.point(lambda x: min(255, int(x * 1.0)))
    sepia_b = gray.point(lambda x: min(255, int(x * 0.8)))
    return Image.merge("RGB", (sepia_r, sepia_g, sepia_b))


def apply_invert(img: Image.Image) -> Image.Image:
    if img.mode == "RGBA":
        r, g, b, a = img.split()
        rgb = Image.merge("RGB", (r, g, b))
        inverted = ImageOps.invert(rgb)
        ir, ig, ib = inverted.split()
        return Image.merge("RGBA", (ir, ig, ib, a))
    return ImageOps.invert(img.convert("RGB"))


def apply_edge_detect(img: Image.Image) -> Image.Image:
    return img.filter(ImageFilter.FIND_EDGES).convert("RGB")


def apply_emboss(img: Image.Image) -> Image.Image:
    return img.filter(ImageFilter.EMBOSS)


def resize_image(img: Image.Image, width: int, height: int) -> Image.Image:
    return img.resize((width, height), Image.Resampling.LANCZOS)


def crop_image(img: Image.Image, left: int, top: int, right: int, bottom: int) -> Image.Image:
    return img.crop((left, top, right, bottom))


def rotate_image(img: Image.Image, degrees: float) -> Image.Image:
    return img.rotate(degrees, expand=True, fillcolor=(0, 0, 0))


def flip_image(img: Image.Image, direction: str = "horizontal") -> Image.Image:
    if direction == "horizontal":
        return ImageOps.mirror(img)
    return ImageOps.flip(img)


def apply_vignette(img: Image.Image, intensity: float = 0.5) -> Image.Image:
    """Apply a vignette effect."""
    width, height = img.size
    mask = Image.new("L", (width, height), 255)
    from PIL import ImageDraw
    draw = ImageDraw.Draw(mask)
    for i in range(min(width, height) // 2):
        alpha = int(255 * (1 - intensity * (1 - i / (min(width, height) / 2)) ** 2))
        draw.rectangle([i, i, width - i, height - i], outline=alpha)
    darkened = ImageEnhance.Brightness(img).enhance(1 - intensity * 0.3)
    return Image.composite(img, darkened, mask)


def upscale_image(img: Image.Image, scale: int = 2) -> Image.Image:
    """Basic upscale using Lanczos resampling (AI upscaling is via providers)."""
    new_size = (img.width * scale, img.height * scale)
    return img.resize(new_size, Image.Resampling.LANCZOS)


EDIT_OPERATIONS = {
    "blur": apply_blur,
    "sharpen": apply_sharpen,
    "brightness": adjust_brightness,
    "contrast": adjust_contrast,
    "saturation": adjust_saturation,
    "grayscale": apply_grayscale,
    "sepia": apply_sepia,
    "invert": apply_invert,
    "edge_detect": apply_edge_detect,
    "emboss": apply_emboss,
    "vignette": apply_vignette,
}
