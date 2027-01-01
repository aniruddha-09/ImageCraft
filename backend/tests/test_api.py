"""Tests for ImageCraft API."""
import pytest
import os
import sys
import asyncio

# Ensure backend is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from backend.app.core.config import settings
from backend.app.utils.image_processing import (
    generate_filename, EDIT_OPERATIONS, resize_image, crop_image,
    rotate_image, flip_image, upscale_image
)
from backend.app.services.prompt_engine import (
    enhance_prompt_rules, generate_negative_prompt, expand_shorthand,
    enhance_prompt_full
)
from backend.app.models.schemas import (
    GenerateRequest, EditRequest, UserRegister, GalleryFilter, ImageProvider
)

# Optional imports for tests that need them
try:
    import aiosqlite
    from jose import jwt as jose_jwt
    from backend.app.core.auth import create_access_token
    from backend.app.core.database import init_db, get_db
    HAS_BACKEND_DEPS = True
except ImportError:
    HAS_BACKEND_DEPS = False

requires_deps = pytest.mark.skipif(not HAS_BACKEND_DEPS, reason="aiosqlite/jose not installed")


# ─── Config Tests ───────────────────────────────────────────────

class TestConfig:
    def test_settings_defaults(self):
        assert settings.algorithm == "HS256"
        assert settings.max_file_size == 10 * 1024 * 1024
        assert settings.rate_limit == "30/minute"

    def test_settings_types(self):
        assert isinstance(settings.access_token_expire_minutes, int)
        assert isinstance(settings.max_file_size, int)

    def test_settings_dirs(self):
        assert settings.upload_dir == "./uploads"
        assert settings.generated_dir == "./generated"
        assert settings.thumbnail_dir == "./thumbnails"

    def test_settings_jwt(self):
        assert settings.access_token_expire_minutes == 1440
        assert settings.algorithm == "HS256"
        assert settings.secret_key != ""


# ─── Auth Tests ─────────────────────────────────────────────────

@requires_deps
class TestAuth:
    def test_create_access_token(self):
        token = create_access_token({"sub": "1"})
        assert isinstance(token, str)
        assert len(token) > 20

    def test_token_format(self):
        token = create_access_token({"sub": "42"})
        parts = token.split(".")
        assert len(parts) == 3  # header.payload.signature

    def test_token_different_per_user(self):
        t1 = create_access_token({"sub": "1"})
        t2 = create_access_token({"sub": "2"})
        assert t1 != t2


# ─── Database Tests ─────────────────────────────────────────────

@requires_deps
class TestDatabase:
    def test_init_db(self):
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(init_db())
        finally:
            loop.close()

    def test_get_db(self):
        loop = asyncio.new_event_loop()
        try:
            async def _test():
                await init_db()
                async for db in get_db():
                    cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = [r[0] for r in await cursor.fetchall()]
                    assert 'users' in tables
                    assert 'images' in tables
                    assert 'collections' in tables
                    assert 'style_presets' in tables
                    break
            loop.run_until_complete(_test())
        finally:
            loop.close()

    def test_style_presets_seeded(self):
        loop = asyncio.new_event_loop()
        try:
            async def _test():
                await init_db()
                async for db in get_db():
                    cursor = await db.execute("SELECT COUNT(*) FROM style_presets WHERE is_system = 1")
                    count = (await cursor.fetchone())[0]
                    assert count == 16
                    break
            loop.run_until_complete(_test())
        finally:
            loop.close()


# ─── Image Processing Tests ─────────────────────────────────────

class TestImageProcessing:
    def test_generate_filename(self):
        name = generate_filename("test")
        assert name.startswith("test_")
        assert name.endswith(".png")

    def test_generate_filename_unique(self):
        n1 = generate_filename("img")
        n2 = generate_filename("img")
        assert n1 != n2

    def test_edit_operations_registered(self):
        expected = {"blur", "sharpen", "brightness", "contrast", "saturation",
                    "grayscale", "sepia", "invert", "edge_detect", "emboss", "vignette"}
        assert expected.issubset(set(EDIT_OPERATIONS.keys()))

    def test_edit_operations_callable(self):
        for name, func in EDIT_OPERATIONS.items():
            assert callable(func), f"{name} is not callable"

    def test_resize_image(self):
        from PIL import Image
        img = Image.new("RGB", (200, 200), "red")
        result = resize_image(img, 100, 50)
        assert result.size == (100, 50)

    def test_crop_image(self):
        from PIL import Image
        img = Image.new("RGB", (200, 200), "blue")
        result = crop_image(img, 10, 10, 100, 100)
        assert result.size == (90, 90)

    def test_rotate_image(self):
        from PIL import Image
        img = Image.new("RGB", (200, 100), "green")
        result = rotate_image(img, 90)
        assert result.size[0] != 200 or result.size[1] != 100

    def test_flip_image(self):
        from PIL import Image
        img = Image.new("RGB", (200, 100), "white")
        h = flip_image(img, "horizontal")
        v = flip_image(img, "vertical")
        assert h.size == (200, 100)
        assert v.size == (200, 100)

    def test_upscale_image(self):
        from PIL import Image
        img = Image.new("RGB", (50, 50), "black")
        result = upscale_image(img, 2)
        assert result.size == (100, 100)

    def test_filter_operations(self):
        from PIL import Image
        img = Image.new("RGB", (100, 100), (128, 64, 32))
        for name, func in EDIT_OPERATIONS.items():
            if name in ("blur", "sharpen", "brightness", "contrast", "saturation", "vignette"):
                result = func(img, 1.5)
            else:
                result = func(img)
            assert result.size == (100, 100), f"{name} changed size"


# ─── Prompt Engine Tests ────────────────────────────────────────

class TestPromptEngine:
    def test_enhance_prompt_basic(self):
        result = enhance_prompt_rules("a cat")
        assert "a cat" in result
        assert "high quality" in result

    def test_enhance_with_style(self):
        result = enhance_prompt_rules("a sunset", style="cyberpunk")
        assert "neon lights" in result

    def test_negative_prompt_default(self):
        neg = generate_negative_prompt()
        assert "low quality" in neg
        assert "blurry" in neg

    def test_negative_prompt_with_style(self):
        neg = generate_negative_prompt(style="photorealistic")
        assert "cartoon" in neg

    def test_negative_prompt_with_user(self):
        neg = generate_negative_prompt(user_negative="no people")
        assert "no people" in neg

    def test_expand_shorthand(self):
        assert "background" in expand_shorthand("nice bg")
        assert "foreground" in expand_shorthand("add fg")
        assert "high quality" in expand_shorthand("make it hq")

    def test_full_enhancement(self):
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                enhance_prompt_full("a mountain", style="cinematic")
            )
        finally:
            loop.close()
        assert result["original"] == "a mountain"
        assert len(result["enhanced"]) > len("a mountain")
        assert "low quality" in result["negative_prompt"]
        assert len(result["suggestions"]) > 0


# ─── Schemas Tests ──────────────────────────────────────────────

class TestSchemas:
    def test_generate_request(self):
        req = GenerateRequest(prompt="test prompt")
        assert req.prompt == "test prompt"
        assert req.provider == "openai"
        assert req.width == 1024

    def test_edit_request(self):
        req = EditRequest(operation="blur", params={"factor": 2.0})
        assert req.operation == "blur"
        assert req.params["factor"] == 2.0

    def test_user_register(self):
        user = UserRegister(username="test", email="t@t.com", password="123456")
        assert user.username == "test"

    def test_gallery_filter_defaults(self):
        gf = GalleryFilter()
        assert gf.page == 1
        assert gf.per_page == 20
        assert gf.sort_order == "desc"

    def test_image_provider_enum(self):
        assert ImageProvider.OPENAI == "openai"
        assert ImageProvider.STABILITY == "stability"
        assert ImageProvider.REPLICATE == "replicate"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
