"""Image editing service — non-destructive editing with history."""
import os
import json
from PIL import Image
from backend.app.utils.image_processing import (
    EDIT_OPERATIONS, resize_image, crop_image, rotate_image, flip_image,
    upscale_image, save_image, save_thumbnail, generate_filename
)
from backend.app.core.config import settings
from backend.app.utils.logger import logger


async def apply_edit(db, user_id: int, image_id: int, operation: str,
                     params: dict = None) -> dict:
    """Apply an edit operation to an image, creating a new version."""
    params = params or {}

    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    original = await cursor.fetchone()
    if not original:
        raise ValueError("Image not found")

    # Load source image
    img_path = os.path.join(settings.generated_dir, original["filename"])
    if not os.path.exists(img_path):
        img_path = os.path.join(settings.upload_dir, original["filename"])
    if not os.path.exists(img_path):
        raise ValueError("Image file not found on disk")

    source = Image.open(img_path).convert("RGB")

    # Apply the operation
    if operation in EDIT_OPERATIONS:
        # Filter ops that take a factor/intensity param
        func = EDIT_OPERATIONS[operation]
        if operation in ("blur", "sharpen", "brightness", "contrast", "saturation", "vignette"):
            factor = params.get("factor", params.get("radius", params.get("intensity", 2.0)))
            result = func(source, float(factor))
        else:
            result = func(source)
    elif operation == "resize":
        w = params.get("width", source.width)
        h = params.get("height", source.height)
        result = resize_image(source, int(w), int(h))
    elif operation == "crop":
        result = crop_image(source, int(params.get("left", 0)), int(params.get("top", 0)),
                            int(params.get("right", source.width)), int(params.get("bottom", source.height)))
    elif operation == "rotate":
        result = rotate_image(source, float(params.get("degrees", 90)))
    elif operation == "flip":
        result = flip_image(source, params.get("direction", "horizontal"))
    elif operation == "upscale":
        scale = int(params.get("scale", 2))
        result = upscale_image(source, scale)
    else:
        raise ValueError(f"Unknown operation: {operation}")

    # Save result
    filename = generate_filename("edit")
    os.makedirs(settings.generated_dir, exist_ok=True)
    os.makedirs(settings.thumbnail_dir, exist_ok=True)
    save_image(result, settings.generated_dir, filename)
    thumb_name = save_thumbnail(result, filename)
    file_size = os.path.getsize(os.path.join(settings.generated_dir, filename))

    # Save to DB
    cur = await db.execute("""
        INSERT INTO images (user_id, title, prompt, negative_prompt, provider, model,
            width, height, filename, thumbnail, file_size, parent_id, edit_type, tags)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        user_id, f"{operation.title()} — {original['title'] or 'image'}",
        original["prompt"], original["negative_prompt"], original["provider"], original["model"],
        result.width, result.height, filename, thumb_name, file_size,
        image_id, operation, original["tags"]
    ))
    new_id = cur.lastrowid
    await db.commit()

    # Log edit history
    await db.execute(
        "INSERT INTO edit_history (image_id, edit_type, params, result_image_id) VALUES (?,?,?,?)",
        (image_id, operation, json.dumps(params), new_id)
    )
    await db.commit()

    row = await db.execute("SELECT * FROM images WHERE id = ?", (new_id,))
    return dict(await row.fetchone())


async def get_edit_history(db, user_id: int, image_id: int) -> list:
    """Get the edit history chain for an image."""
    # Verify ownership
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Image not found")

    rows = await db.execute("""
        SELECT eh.*, i.filename as result_filename, i.thumbnail as result_thumbnail
        FROM edit_history eh
        LEFT JOIN images i ON eh.result_image_id = i.id
        WHERE eh.image_id = ?
        ORDER BY eh.created_at ASC
    """, (image_id,))
    return [dict(r) for r in await rows.fetchall()]


async def get_image_lineage(db, user_id: int, image_id: int) -> list:
    """Trace an image back to its original through parent_id chain."""
    lineage = []
    current_id = image_id

    for _ in range(50):  # safety limit
        cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (current_id, user_id))
        row = await cursor.fetchone()
        if not row:
            break
        lineage.append(dict(row))
        if row["parent_id"] is None:
            break
        current_id = row["parent_id"]

    lineage.reverse()
    return lineage
