"""Gallery service — image management, collections, search, favorites."""
import os
import json
from typing import Optional, List
from backend.app.core.config import settings


async def get_gallery(db, user_id: int, page: int = 1, per_page: int = 20,
                      sort_by: str = "created_at", sort_order: str = "desc",
                      provider: Optional[str] = None, style_preset: Optional[str] = None,
                      favorites_only: bool = False, search: Optional[str] = None,
                      tag: Optional[str] = None) -> dict:
    """Get paginated gallery with filters."""
    conditions = ["user_id = ?"]
    params = [user_id]

    if provider:
        conditions.append("provider = ?")
        params.append(provider)
    if style_preset:
        conditions.append("style_preset = ?")
        params.append(style_preset)
    if favorites_only:
        conditions.append("is_favorite = 1")
    if search:
        conditions.append("(prompt LIKE ? OR title LIKE ? OR tags LIKE ?)")
        params.extend([f"%{search}%"] * 3)
    if tag:
        conditions.append("tags LIKE ?")
        params.append(f"%{tag}%")

    where = " AND ".join(conditions)
    allowed_sort = {"created_at", "generation_time", "file_size", "width", "title"}
    sort_col = sort_by if sort_by in allowed_sort else "created_at"
    order = "DESC" if sort_order.lower() == "desc" else "ASC"

    # Count total
    count_cursor = await db.execute(f"SELECT COUNT(*) FROM images WHERE {where}", params)
    total = (await count_cursor.fetchone())[0]

    # Fetch page
    offset = (page - 1) * per_page
    cursor = await db.execute(
        f"SELECT * FROM images WHERE {where} ORDER BY {sort_col} {order} LIMIT ? OFFSET ?",
        params + [per_page, offset]
    )
    images = [dict(r) for r in await cursor.fetchall()]

    return {
        "images": images,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
    }


async def get_image(db, user_id: int, image_id: int) -> dict:
    """Get a single image by ID."""
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Image not found")
    return dict(row)


async def toggle_favorite(db, user_id: int, image_id: int) -> dict:
    """Toggle favorite status."""
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Image not found")

    new_fav = 0 if row["is_favorite"] else 1
    await db.execute("UPDATE images SET is_favorite = ? WHERE id = ?", (new_fav, image_id))
    await db.commit()

    cursor = await db.execute("SELECT * FROM images WHERE id = ?", (image_id,))
    return dict(await cursor.fetchone())


async def toggle_public(db, user_id: int, image_id: int) -> dict:
    """Toggle public visibility."""
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Image not found")

    new_pub = 0 if row["is_public"] else 1
    await db.execute("UPDATE images SET is_public = ? WHERE id = ?", (new_pub, image_id))
    await db.commit()

    cursor = await db.execute("SELECT * FROM images WHERE id = ?", (image_id,))
    return dict(await cursor.fetchone())


async def update_tags(db, user_id: int, image_id: int, tags: List[str]) -> dict:
    """Update tags on an image."""
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Image not found")

    tag_str = ",".join(t.strip() for t in tags if t.strip())
    await db.execute("UPDATE images SET tags = ? WHERE id = ?", (tag_str, image_id))
    await db.commit()

    cursor = await db.execute("SELECT * FROM images WHERE id = ?", (image_id,))
    return dict(await cursor.fetchone())


async def delete_image(db, user_id: int, image_id: int) -> bool:
    """Delete an image and its files."""
    cursor = await db.execute("SELECT * FROM images WHERE id = ? AND user_id = ?", (image_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Image not found")

    # Remove files
    for directory in [settings.generated_dir, settings.upload_dir]:
        path = os.path.join(directory, row["filename"])
        if os.path.exists(path):
            os.remove(path)
    if row["thumbnail"]:
        thumb_path = os.path.join(settings.thumbnail_dir, row["thumbnail"])
        if os.path.exists(thumb_path):
            os.remove(thumb_path)

    await db.execute("DELETE FROM images WHERE id = ?", (image_id,))
    await db.commit()
    return True


async def batch_delete(db, user_id: int, image_ids: List[int]) -> int:
    """Delete multiple images."""
    deleted = 0
    for img_id in image_ids:
        try:
            await delete_image(db, user_id, img_id)
            deleted += 1
        except ValueError:
            pass
    return deleted


async def batch_favorite(db, user_id: int, image_ids: List[int], is_favorite: bool) -> int:
    """Set favorite status on multiple images."""
    fav_val = 1 if is_favorite else 0
    placeholders = ",".join("?" * len(image_ids))
    await db.execute(
        f"UPDATE images SET is_favorite = ? WHERE id IN ({placeholders}) AND user_id = ?",
        [fav_val] + image_ids + [user_id]
    )
    await db.commit()
    return len(image_ids)


async def batch_tag(db, user_id: int, image_ids: List[int], tags: List[str]) -> int:
    """Add tags to multiple images."""
    tag_str = ",".join(t.strip() for t in tags if t.strip())
    for img_id in image_ids:
        cursor = await db.execute("SELECT tags FROM images WHERE id = ? AND user_id = ?", (img_id, user_id))
        row = await cursor.fetchone()
        if row:
            existing = set(row["tags"].split(",")) if row["tags"] else set()
            existing.update(tags)
            merged = ",".join(t for t in existing if t)
            await db.execute("UPDATE images SET tags = ? WHERE id = ?", (merged, img_id))
    await db.commit()
    return len(image_ids)


# --- Collections ---

async def create_collection(db, user_id: int, name: str, description: str = "") -> dict:
    cursor = await db.execute(
        "INSERT INTO collections (user_id, name, description) VALUES (?,?,?)",
        (user_id, name, description)
    )
    col_id = cursor.lastrowid
    await db.commit()
    row = await db.execute("SELECT * FROM collections WHERE id = ?", (col_id,))
    col = dict(await row.fetchone())
    col["image_count"] = 0
    return col


async def get_collections(db, user_id: int) -> List[dict]:
    cursor = await db.execute("""
        SELECT c.*, COUNT(ci.image_id) as image_count
        FROM collections c
        LEFT JOIN collection_images ci ON c.id = ci.collection_id
        WHERE c.user_id = ?
        GROUP BY c.id
        ORDER BY c.created_at DESC
    """, (user_id,))
    return [dict(r) for r in await cursor.fetchall()]


async def get_collection(db, user_id: int, collection_id: int) -> dict:
    cursor = await db.execute("""
        SELECT c.*, COUNT(ci.image_id) as image_count
        FROM collections c
        LEFT JOIN collection_images ci ON c.id = ci.collection_id
        WHERE c.id = ? AND c.user_id = ?
        GROUP BY c.id
    """, (collection_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Collection not found")
    result = dict(row)

    # Get images in collection
    imgs = await db.execute("""
        SELECT i.* FROM images i
        JOIN collection_images ci ON i.id = ci.image_id
        WHERE ci.collection_id = ?
        ORDER BY ci.added_at DESC
    """, (collection_id,))
    result["images"] = [dict(r) for r in await imgs.fetchall()]
    return result


async def add_to_collection(db, user_id: int, collection_id: int, image_ids: List[int]) -> dict:
    cursor = await db.execute("SELECT * FROM collections WHERE id = ? AND user_id = ?",
                              (collection_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Collection not found")

    for img_id in image_ids:
        try:
            await db.execute(
                "INSERT OR IGNORE INTO collection_images (collection_id, image_id) VALUES (?,?)",
                (collection_id, img_id)
            )
        except Exception:
            pass
    await db.commit()
    return await get_collection(db, user_id, collection_id)


async def remove_from_collection(db, user_id: int, collection_id: int, image_ids: List[int]) -> dict:
    cursor = await db.execute("SELECT * FROM collections WHERE id = ? AND user_id = ?",
                              (collection_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Collection not found")

    placeholders = ",".join("?" * len(image_ids))
    await db.execute(
        f"DELETE FROM collection_images WHERE collection_id = ? AND image_id IN ({placeholders})",
        [collection_id] + image_ids
    )
    await db.commit()
    return await get_collection(db, user_id, collection_id)


async def delete_collection(db, user_id: int, collection_id: int) -> bool:
    cursor = await db.execute("SELECT * FROM collections WHERE id = ? AND user_id = ?",
                              (collection_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Collection not found")

    await db.execute("DELETE FROM collections WHERE id = ?", (collection_id,))
    await db.commit()
    return True


# --- Prompt Templates ---

async def save_template(db, user_id: int, name: str, prompt: str, negative_prompt: str = "",
                        style_preset: Optional[str] = None, width: int = 1024, height: int = 1024,
                        steps: int = 30, guidance_scale: float = 7.5,
                        provider: Optional[str] = None, model: Optional[str] = None) -> dict:
    cursor = await db.execute("""
        INSERT INTO prompt_templates (user_id, name, prompt, negative_prompt, style_preset,
            width, height, steps, guidance_scale, provider, model)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (user_id, name, prompt, negative_prompt, style_preset, width, height, steps,
          guidance_scale, provider, model))
    tmpl_id = cursor.lastrowid
    await db.commit()
    row = await db.execute("SELECT * FROM prompt_templates WHERE id = ?", (tmpl_id,))
    return dict(await row.fetchone())


async def get_templates(db, user_id: int) -> List[dict]:
    cursor = await db.execute(
        "SELECT * FROM prompt_templates WHERE user_id = ? ORDER BY use_count DESC, created_at DESC",
        (user_id,)
    )
    return [dict(r) for r in await cursor.fetchall()]


async def use_template(db, user_id: int, template_id: int) -> dict:
    cursor = await db.execute("SELECT * FROM prompt_templates WHERE id = ? AND user_id = ?",
                              (template_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Template not found")
    await db.execute("UPDATE prompt_templates SET use_count = use_count + 1 WHERE id = ?", (template_id,))
    await db.commit()
    cursor = await db.execute("SELECT * FROM prompt_templates WHERE id = ?", (template_id,))
    return dict(await cursor.fetchone())


async def delete_template(db, user_id: int, template_id: int) -> bool:
    cursor = await db.execute("SELECT * FROM prompt_templates WHERE id = ? AND user_id = ?",
                              (template_id, user_id))
    if not await cursor.fetchone():
        raise ValueError("Template not found")
    await db.execute("DELETE FROM prompt_templates WHERE id = ?", (template_id,))
    await db.commit()
    return True


# --- Style Presets ---

async def get_style_presets(db, user_id: Optional[int] = None) -> List[dict]:
    """Get system presets + user custom presets."""
    if user_id:
        cursor = await db.execute(
            "SELECT * FROM style_presets WHERE is_system = 1 OR user_id = ? ORDER BY category, name",
            (user_id,)
        )
    else:
        cursor = await db.execute(
            "SELECT * FROM style_presets WHERE is_system = 1 ORDER BY category, name"
        )
    return [dict(r) for r in await cursor.fetchall()]


async def create_style_preset(db, user_id: int, name: str, category: str = "custom",
                              prompt_prefix: str = "", prompt_suffix: str = "",
                              negative_prompt: str = "", default_steps: int = 30,
                              default_guidance: float = 7.5) -> dict:
    cursor = await db.execute("""
        INSERT INTO style_presets (user_id, name, category, prompt_prefix, prompt_suffix,
            negative_prompt, default_steps, default_guidance)
        VALUES (?,?,?,?,?,?,?,?)
    """, (user_id, name, category, prompt_prefix, prompt_suffix, negative_prompt,
          default_steps, default_guidance))
    preset_id = cursor.lastrowid
    await db.commit()
    row = await db.execute("SELECT * FROM style_presets WHERE id = ?", (preset_id,))
    return dict(await row.fetchone())


async def delete_style_preset(db, user_id: int, preset_id: int) -> bool:
    cursor = await db.execute(
        "SELECT * FROM style_presets WHERE id = ? AND user_id = ? AND is_system = 0",
        (preset_id, user_id)
    )
    if not await cursor.fetchone():
        raise ValueError("Preset not found or is a system preset")
    await db.execute("DELETE FROM style_presets WHERE id = ?", (preset_id,))
    await db.commit()
    return True


# --- Stats ---

async def get_user_stats(db, user_id: int) -> dict:
    """Get generation statistics for a user."""
    total = await db.execute("SELECT COUNT(*) FROM images WHERE user_id = ?", (user_id,))
    total_count = (await total.fetchone())[0]

    favs = await db.execute("SELECT COUNT(*) FROM images WHERE user_id = ? AND is_favorite = 1", (user_id,))
    fav_count = (await favs.fetchone())[0]

    providers = await db.execute(
        "SELECT provider, COUNT(*) as count FROM images WHERE user_id = ? GROUP BY provider",
        (user_id,)
    )
    provider_stats = {r["provider"]: r["count"] for r in await providers.fetchall()}

    styles = await db.execute(
        "SELECT style_preset, COUNT(*) as count FROM images WHERE user_id = ? AND style_preset IS NOT NULL GROUP BY style_preset ORDER BY count DESC LIMIT 5",
        (user_id,)
    )
    top_styles = {r["style_preset"]: r["count"] for r in await styles.fetchall()}

    avg_time = await db.execute(
        "SELECT AVG(generation_time) FROM images WHERE user_id = ? AND generation_time > 0",
        (user_id,)
    )
    avg_gen_time = (await avg_time.fetchone())[0] or 0

    total_size = await db.execute(
        "SELECT SUM(file_size) FROM images WHERE user_id = ?", (user_id,)
    )
    total_bytes = (await total_size.fetchone())[0] or 0

    collections = await db.execute("SELECT COUNT(*) FROM collections WHERE user_id = ?", (user_id,))
    col_count = (await collections.fetchone())[0]

    return {
        "total_images": total_count,
        "favorites": fav_count,
        "collections": col_count,
        "providers": provider_stats,
        "top_styles": top_styles,
        "avg_generation_time": round(avg_gen_time, 2),
        "total_storage_bytes": total_bytes,
        "total_storage_mb": round(total_bytes / (1024 * 1024), 2),
    }
