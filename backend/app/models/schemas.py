from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


# --- Auth ---

class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: str
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    avatar_url: Optional[str] = None


# --- Image Generation ---

class ImageProvider(str, Enum):
    OPENAI = "openai"
    STABILITY = "stability"
    REPLICATE = "replicate"


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    negative_prompt: str = ""
    provider: ImageProvider = ImageProvider.OPENAI
    model: str = "dall-e-3"
    width: int = Field(default=1024, ge=256, le=2048)
    height: int = Field(default=1024, ge=256, le=2048)
    steps: int = Field(default=30, ge=1, le=100)
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0)
    seed: Optional[int] = None
    style_preset_id: Optional[int] = None
    num_images: int = Field(default=1, ge=1, le=4)
    title: Optional[str] = None


class ImageResponse(BaseModel):
    id: int
    user_id: int
    title: Optional[str]
    prompt: str
    negative_prompt: str
    provider: str
    model: str
    width: int
    height: int
    steps: int
    guidance_scale: float
    seed: Optional[int]
    style_preset: Optional[str]
    filename: str
    thumbnail: Optional[str]
    file_size: int
    generation_time: float
    is_favorite: bool
    is_public: bool
    parent_id: Optional[int]
    edit_type: Optional[str]
    tags: str
    created_at: str


# --- Image Editing ---

class EditOperation(str, Enum):
    BLUR = "blur"
    SHARPEN = "sharpen"
    BRIGHTNESS = "brightness"
    CONTRAST = "contrast"
    SATURATION = "saturation"
    GRAYSCALE = "grayscale"
    SEPIA = "sepia"
    INVERT = "invert"
    EDGE_DETECT = "edge_detect"
    EMBOSS = "emboss"
    VIGNETTE = "vignette"
    RESIZE = "resize"
    CROP = "crop"
    ROTATE = "rotate"
    FLIP = "flip"
    UPSCALE = "upscale"


class EditRequest(BaseModel):
    operation: EditOperation
    params: dict = Field(default_factory=dict)


class InpaintRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    provider: ImageProvider = ImageProvider.OPENAI
    model: str = "dall-e-2"


class VariationRequest(BaseModel):
    provider: ImageProvider = ImageProvider.OPENAI
    model: str = "dall-e-2"
    num_images: int = Field(default=1, ge=1, le=4)


class UpscaleRequest(BaseModel):
    scale: int = Field(default=2, ge=2, le=4)
    provider: str = "pillow"  # pillow or stability


class StyleTransferRequest(BaseModel):
    style_image_id: int
    strength: float = Field(default=0.7, ge=0.1, le=1.0)
    provider: ImageProvider = ImageProvider.REPLICATE


# --- Collections ---

class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""


class CollectionResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    cover_image_id: Optional[int]
    is_public: bool
    image_count: int = 0
    created_at: str


class AddToCollection(BaseModel):
    image_ids: List[int]


# --- Prompt Templates ---

class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    prompt: str
    negative_prompt: str = ""
    style_preset: Optional[str] = None
    width: int = 1024
    height: int = 1024
    steps: int = 30
    guidance_scale: float = 7.5
    provider: Optional[str] = None
    model: Optional[str] = None


class TemplateResponse(BaseModel):
    id: int
    user_id: int
    name: str
    prompt: str
    negative_prompt: str
    style_preset: Optional[str]
    width: int
    height: int
    steps: int
    guidance_scale: float
    provider: Optional[str]
    model: Optional[str]
    use_count: int
    created_at: str


# --- Style Presets ---

class StylePresetResponse(BaseModel):
    id: int
    name: str
    category: str
    prompt_prefix: str
    prompt_suffix: str
    negative_prompt: str
    default_steps: int
    default_guidance: float
    is_system: bool


class StylePresetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    category: str = "custom"
    prompt_prefix: str = ""
    prompt_suffix: str = ""
    negative_prompt: str = ""
    default_steps: int = 30
    default_guidance: float = 7.5


# --- Gallery ---

class GalleryFilter(BaseModel):
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=20, ge=1, le=100)
    sort_by: str = "created_at"
    sort_order: str = "desc"
    provider: Optional[str] = None
    style_preset: Optional[str] = None
    favorites_only: bool = False
    search: Optional[str] = None
    tag: Optional[str] = None


# --- Batch Operations ---

class BatchDelete(BaseModel):
    image_ids: List[int]


class BatchTag(BaseModel):
    image_ids: List[int]
    tags: List[str]


class BatchFavorite(BaseModel):
    image_ids: List[int]
    is_favorite: bool


# --- Jobs ---

class JobResponse(BaseModel):
    id: int
    job_type: str
    status: str
    prompt: Optional[str]
    result_image_id: Optional[int]
    error: Optional[str]
    created_at: str


# --- Prompt Enhancement ---

class EnhancePromptRequest(BaseModel):
    prompt: str
    style: Optional[str] = None
    detail_level: str = "medium"  # low, medium, high


class EnhancePromptResponse(BaseModel):
    original: str
    enhanced: str
    negative_prompt: str
