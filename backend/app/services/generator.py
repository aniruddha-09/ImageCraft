"""Image generation service — orchestrates providers with style presets and prompt enhancement."""
import json
import time
from typing import Optional, List, Tuple
from PIL import Image
from backend.app.services.providers import get_provider, ImageProviderError
from backend.app.utils.image_processing import save_image, save_thumbnail, generate_filename
from backend.app.core.config import settings
from backend.app.utils.logger import logger


async def enhance_prompt_with_style(db, prompt: str, negative_prompt: str,
                                     style_preset_id: Optional[int] = None) -> Tuple[str, str]:
    """Apply a style preset to the prompt."""
    if not style_preset_id:
        return prompt, negative_prompt

    cursor = await db.execute("SELECT * FROM style_presets WHERE id = ?", (style_preset_id,))
    preset = await cursor.fetchone()
    if not preset:
        return prompt, negative_prompt

    enhanced = f"{preset['prompt_prefix']}, {prompt}{preset['prompt_suffix']}"
    neg = f"{negative_prompt}, {preset['negative_prompt']}" if negative_prompt else preset['negative_prompt']
    return enhanced.strip(", "), neg.strip(", ")


async def generate_images(db, user_id: int, prompt: str, negative_prompt: str = "",
                          provider: str = "openai", model: str = "dall-e-3",
                          width: int = 1024, height: int = 1024, steps: int = 30,
                          guidance_scale: float = 7.5, seed: Optional[int] = None,
                          style_preset_id: Optional[int] = None, num_images: int = 1,
                          title: Optional[str] = None) -> List[dict]:
    """Generate images and save to database."""
    import os
    os.makedirs(settings.generated_dir, exist_ok=True)
    os.makedirs(settings.thumbnail_dir, exist_ok=True)

    # Apply style preset
    enhanced_prompt, enhanced_neg = await enhance_prompt_with_style(
        db, prompt, negative_prompt, style_preset_id
    )

    # Get style preset name
    style_name = None
    if style_preset_id:
        cursor = await db.execute("SELECT name FROM style_presets WHERE id = ?", (style_preset_id,))
        row = await cursor.fetchone()
        if row:
            style_name = row["name"]

    # Create generation job
    job_cursor = await db.execute(
        "INSERT INTO generation_jobs (user_id, job_type, status, prompt, params) VALUES (?,?,?,?,?)",
        (user_id, "generate", "processing", prompt, json.dumps({
            "provider": provider, "model": model, "width": width, "height": height,
            "steps": steps, "guidance_scale": guidance_scale, "num_images": num_images
        }))
    )
    job_id = job_cursor.lastrowid
    await db.commit()

    try:
        prov = get_provider(provider)
        start = time.time()
        results = await prov.generate(
            prompt=enhanced_prompt, negative_prompt=enhanced_neg,
            width=width, height=height, steps=steps, guidance_scale=guidance_scale,
            seed=seed, model=model, num_images=num_images
        )
        total_time = time.time() - start

        saved_images = []
        for img, meta in results:
            filename = generate_filename("gen")
            save_image(img, settings.generated_dir, filename)
            thumb_name = save_thumbnail(img, filename)
            file_size = os.path.getsize(os.path.join(settings.generated_dir, filename))

            cursor = await db.execute("""
                INSERT INTO images (user_id, title, prompt, negative_prompt, provider, model,
                    width, height, steps, guidance_scale, seed, style_preset,
                    filename, thumbnail, file_size, generation_time, tags, metadata)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                user_id, title or prompt[:80], prompt, negative_prompt, provider, model,
                img.width, img.height, steps, guidance_scale,
                meta.get("seed", seed), style_name,
                filename, thumb_name, file_size,
                meta.get("generation_time", total_time / max(len(results), 1)),
                "", json.dumps(meta)
            ))
            image_id = cursor.lastrowid
            await db.commit()

            img_cursor = await db.execute("SELECT * FROM images WHERE id = ?", (image_id,))
            img_row = await img_cursor.fetchone()
            saved_images.append(dict(img_row))

        # Update job
        await db.execute(
            "UPDATE generation_jobs SET status = 'completed', completed_at = CURRENT_TIMESTAMP, result_image_id = ? WHERE id = ?",
            (saved_images[0]["id"] if saved_images else None, job_id)
        )
        await db.commit()

        return saved_images

    except Exception as e:
        await db.execute(
            "UPDATE generation_jobs SET status = 'failed', error = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (str(e), job_id)
        )
        await db.commit()
        raise


async def create_variation(db, user_id: int, image_id: int,
                           provider: str = "openai", model: str = "dall-e-2",
                           num_images: int = 1) -> List[dict]:
    """Create variations of an existing image."""
    import os

    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    original = await cursor.fetchone()
    if not original:
        raise ValueError("Image not found")

    img_path = os.path.join(settings.generated_dir, original["filename"])
    if not os.path.exists(img_path):
        img_path = os.path.join(settings.upload_dir, original["filename"])
    source_img = Image.open(img_path).convert("RGB")

    prov = get_provider(provider)
    variations = await prov.variation(source_img, model=model, num_images=num_images)

    saved = []
    for var_img in variations:
        filename = generate_filename("var")
        save_image(var_img, settings.generated_dir, filename)
        thumb_name = save_thumbnail(var_img, filename)
        file_size = os.path.getsize(os.path.join(settings.generated_dir, filename))

        cur = await db.execute("""
            INSERT INTO images (user_id, title, prompt, negative_prompt, provider, model,
                width, height, filename, thumbnail, file_size, parent_id, edit_type)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id, f"Variation of {original['title'] or 'image'}", original["prompt"],
            original["negative_prompt"], provider, model,
            var_img.width, var_img.height, filename, thumb_name, file_size,
            image_id, "variation"
        ))
        var_id = cur.lastrowid
        await db.commit()

        row = await db.execute("SELECT * FROM images WHERE id = ?", (var_id,))
        saved.append(dict(await row.fetchone()))

    return saved


async def inpaint_image(db, user_id: int, image_id: int, mask_data: bytes,
                        prompt: str, provider: str = "openai",
                        model: str = "dall-e-2") -> dict:
    """Inpaint a region of an image."""
    import os

    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    original = await cursor.fetchone()
    if not original:
        raise ValueError("Image not found")

    img_path = os.path.join(settings.generated_dir, original["filename"])
    if not os.path.exists(img_path):
        img_path = os.path.join(settings.upload_dir, original["filename"])
    source_img = Image.open(img_path).convert("RGBA")

    import io
    mask_img = Image.open(io.BytesIO(mask_data)).convert("RGBA")
    mask_img = mask_img.resize(source_img.size)

    prov = get_provider(provider)
    result = await prov.inpaint(source_img, mask_img, prompt, model=model)

    filename = generate_filename("inpaint")
    save_image(result, settings.generated_dir, filename)
    thumb_name = save_thumbnail(result, filename)
    file_size = os.path.getsize(os.path.join(settings.generated_dir, filename))

    cur = await db.execute("""
        INSERT INTO images (user_id, title, prompt, provider, model,
            width, height, filename, thumbnail, file_size, parent_id, edit_type)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        user_id, f"Inpainted: {prompt[:60]}", prompt, provider, model,
        result.width, result.height, filename, thumb_name, file_size,
        image_id, "inpaint"
    ))
    new_id = cur.lastrowid
    await db.commit()

    # Log edit history
    await db.execute(
        "INSERT INTO edit_history (image_id, edit_type, params, result_image_id) VALUES (?,?,?,?)",
        (image_id, "inpaint", json.dumps({"prompt": prompt}), new_id)
    )
    await db.commit()

    row = await db.execute("SELECT * FROM images WHERE id = ?", (new_id,))
    return dict(await row.fetchone())


async def upscale_image_ai(db, user_id: int, image_id: int,
                           scale: int = 2, provider: str = "stability") -> dict:
    """Upscale an image using AI or Pillow."""
    import os
    from backend.app.utils.image_processing import upscale_image

    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    original = await cursor.fetchone()
    if not original:
        raise ValueError("Image not found")

    img_path = os.path.join(settings.generated_dir, original["filename"])
    if not os.path.exists(img_path):
        img_path = os.path.join(settings.upload_dir, original["filename"])
    source_img = Image.open(img_path).convert("RGB")

    if provider == "pillow":
        result = upscale_image(source_img, scale)
    else:
        prov = get_provider(provider)
        result = await prov.upscale(source_img, scale)

    filename = generate_filename("upscale")
    save_image(result, settings.generated_dir, filename)
    thumb_name = save_thumbnail(result, filename)
    file_size = os.path.getsize(os.path.join(settings.generated_dir, filename))

    cur = await db.execute("""
        INSERT INTO images (user_id, title, prompt, provider, model,
            width, height, filename, thumbnail, file_size, parent_id, edit_type)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        user_id, f"Upscaled {scale}x", original["prompt"], provider, f"upscale-{scale}x",
        result.width, result.height, filename, thumb_name, file_size,
        image_id, "upscale"
    ))
    new_id = cur.lastrowid
    await db.commit()

    await db.execute(
        "INSERT INTO edit_history (image_id, edit_type, params, result_image_id) VALUES (?,?,?,?)",
        (image_id, "upscale", json.dumps({"scale": scale, "provider": provider}), new_id)
    )
    await db.commit()

    row = await db.execute("SELECT * FROM images WHERE id = ?", (new_id,))
    return dict(await row.fetchone())
