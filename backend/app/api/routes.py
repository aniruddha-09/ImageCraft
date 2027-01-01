"""API routes — all endpoints for ImageCraft."""
import os
import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse
from typing import Optional, List

from backend.app.core.auth import get_current_user
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.schemas import (
    UserRegister, UserLogin, UserResponse,
    GenerateRequest, ImageResponse, ImageProvider,
    EditRequest, InpaintRequest, VariationRequest, UpscaleRequest, StyleTransferRequest,
    CollectionCreate, CollectionResponse, AddToCollection,
    TemplateCreate, TemplateResponse,
    StylePresetResponse, StylePresetCreate,
    GalleryFilter, BatchDelete, BatchTag, BatchFavorite,
    EnhancePromptRequest, EnhancePromptResponse,
)
from backend.app.services import generator, editor, gallery, prompt_engine
from backend.app.utils.image_processing import save_image, save_thumbnail, generate_filename
from backend.app.utils.logger import logger
from backend.app.core.cache import cache_get, cache_set, cache_delete

router = APIRouter()


# ─── Auth ───────────────────────────────────────────────────────

@router.post("/auth/register", response_model=UserResponse, tags=["auth"])
async def register(payload: UserRegister, db=Depends(get_db)):
    from passlib.context import CryptContext
    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    existing = await db.execute("SELECT id FROM users WHERE email = ? OR username = ?",
                                (payload.email, payload.username))
    if await existing.fetchone():
        raise HTTPException(400, "Username or email already exists")

    hashed = pwd_ctx.hash(payload.password)
    cur = await db.execute(
        "INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
        (payload.username, payload.email, hashed)
    )
    await db.commit()
    row = await db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,))
    user = await row.fetchone()
    return UserResponse(id=user["id"], username=user["username"],
                        email=user["email"], created_at=user["created_at"])


@router.post("/auth/login", tags=["auth"])
async def login(payload: UserLogin, db=Depends(get_db)):
    from passlib.context import CryptContext
    from backend.app.core.auth import create_access_token
    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    row = await db.execute("SELECT * FROM users WHERE email = ?", (payload.email,))
    user = await row.fetchone()
    if not user or not pwd_ctx.verify(payload.password, user["password_hash"]):
        raise HTTPException(401, "Invalid credentials")

    token = create_access_token({"sub": str(user["id"])})
    return {"access_token": token, "token_type": "bearer",
            "user": UserResponse(id=user["id"], username=user["username"],
                                 email=user["email"], created_at=user["created_at"])}


@router.get("/auth/me", response_model=UserResponse, tags=["auth"])
async def me(user_id: int = Depends(get_current_user), db=Depends(get_db)):
    row = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = await row.fetchone()
    if not user:
        raise HTTPException(404, "User not found")
    return UserResponse(id=user["id"], username=user["username"],
                        email=user["email"], created_at=user["created_at"])


# ─── Image Generation ──────────────────────────────────────────

@router.post("/generate", tags=["generation"])
async def generate_image(payload: GenerateRequest,
                         user_id: int = Depends(get_current_user),
                         db=Depends(get_db)):
    try:
        results = await generator.generate_images(db, user_id, payload)
        return {"images": results, "count": len(results)}
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        raise HTTPException(500, f"Generation failed: {str(e)}")


@router.post("/generate/variation", tags=["generation"])
async def create_variation(payload: VariationRequest,
                           user_id: int = Depends(get_current_user),
                           db=Depends(get_db)):
    try:
        results = await generator.create_variation(db, user_id, payload)
        return {"images": results, "count": len(results)}
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        logger.error(f"Variation failed: {e}")
        raise HTTPException(500, f"Variation failed: {str(e)}")


@router.post("/generate/inpaint", tags=["generation"])
async def inpaint(payload: InpaintRequest,
                  user_id: int = Depends(get_current_user),
                  db=Depends(get_db)):
    try:
        result = await generator.inpaint_image(db, user_id, payload)
        return result
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        logger.error(f"Inpainting failed: {e}")
        raise HTTPException(500, f"Inpainting failed: {str(e)}")


@router.post("/generate/upscale", tags=["generation"])
async def upscale(payload: UpscaleRequest,
                  user_id: int = Depends(get_current_user),
                  db=Depends(get_db)):
    try:
        result = await generator.upscale_image_ai(db, user_id, payload)
        return result
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        logger.error(f"Upscaling failed: {e}")
        raise HTTPException(500, f"Upscaling failed: {str(e)}")


# ─── Image Editing ──────────────────────────────────────────────

@router.post("/images/{image_id}/edit", tags=["editing"])
async def edit_image(image_id: int, payload: EditRequest,
                     user_id: int = Depends(get_current_user),
                     db=Depends(get_db)):
    try:
        result = await editor.apply_edit(db, user_id, image_id, payload.operation, payload.params)
        return result
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        logger.error(f"Edit failed: {e}")
        raise HTTPException(500, f"Edit failed: {str(e)}")


@router.get("/images/{image_id}/history", tags=["editing"])
async def get_history(image_id: int,
                      user_id: int = Depends(get_current_user),
                      db=Depends(get_db)):
    try:
        history = await editor.get_edit_history(db, user_id, image_id)
        return {"history": history}
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/images/{image_id}/lineage", tags=["editing"])
async def get_lineage(image_id: int,
                      user_id: int = Depends(get_current_user),
                      db=Depends(get_db)):
    try:
        lineage = await editor.get_image_lineage(db, user_id, image_id)
        return {"lineage": lineage}
    except ValueError as e:
        raise HTTPException(404, str(e))


# ─── Upload ─────────────────────────────────────────────────────

@router.post("/upload", tags=["upload"])
async def upload_image(file: UploadFile = File(...),
                       title: Optional[str] = None,
                       tags: Optional[str] = None,
                       user_id: int = Depends(get_current_user),
                       db=Depends(get_db)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image")

    contents = await file.read()
    if len(contents) > settings.max_file_size:
        raise HTTPException(400, f"File too large. Max size: {settings.max_file_size // (1024*1024)}MB")

    from PIL import Image as PILImage
    import io
    img = PILImage.open(io.BytesIO(contents)).convert("RGB")

    filename = generate_filename("upload")
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.thumbnail_dir, exist_ok=True)
    save_image(img, settings.upload_dir, filename)
    thumb_name = save_thumbnail(img, filename)
    file_size = len(contents)

    cur = await db.execute("""
        INSERT INTO images (user_id, title, width, height, filename, thumbnail,
            file_size, provider, model, tags)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, (user_id, title or file.filename, img.width, img.height, filename,
          thumb_name, file_size, "upload", "user", tags or ""))
    await db.commit()

    row = await db.execute("SELECT * FROM images WHERE id = ?", (cur.lastrowid,))
    return dict(await row.fetchone())


# ─── Gallery ────────────────────────────────────────────────────

@router.get("/gallery", tags=["gallery"])
async def get_gallery_images(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    provider: Optional[str] = None,
    style_preset: Optional[str] = None,
    favorites_only: bool = False,
    search: Optional[str] = None,
    tag: Optional[str] = None,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    return await gallery.get_gallery(
        db, user_id, page=page, per_page=per_page,
        sort_by=sort_by, sort_order=sort_order,
        provider=provider, style_preset=style_preset,
        favorites_only=favorites_only, search=search, tag=tag
    )


@router.get("/images/{image_id}", tags=["gallery"])
async def get_image(image_id: int,
                    user_id: int = Depends(get_current_user),
                    db=Depends(get_db)):
    try:
        return await gallery.get_image(db, user_id, image_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/images/{image_id}/favorite", tags=["gallery"])
async def toggle_fav(image_id: int,
                     user_id: int = Depends(get_current_user),
                     db=Depends(get_db)):
    try:
        return await gallery.toggle_favorite(db, user_id, image_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/images/{image_id}/public", tags=["gallery"])
async def toggle_pub(image_id: int,
                     user_id: int = Depends(get_current_user),
                     db=Depends(get_db)):
    try:
        return await gallery.toggle_public(db, user_id, image_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.put("/images/{image_id}/tags", tags=["gallery"])
async def update_image_tags(image_id: int, tags: List[str],
                            user_id: int = Depends(get_current_user),
                            db=Depends(get_db)):
    try:
        return await gallery.update_tags(db, user_id, image_id, tags)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/images/{image_id}", tags=["gallery"])
async def delete_image_route(image_id: int,
                             user_id: int = Depends(get_current_user),
                             db=Depends(get_db)):
    try:
        await gallery.delete_image(db, user_id, image_id)
        return {"success": True}
    except ValueError as e:
        raise HTTPException(404, str(e))


# ─── Batch Operations ──────────────────────────────────────────

@router.post("/images/batch/delete", tags=["batch"])
async def batch_delete_route(payload: BatchDelete,
                             user_id: int = Depends(get_current_user),
                             db=Depends(get_db)):
    deleted = await gallery.batch_delete(db, user_id, payload.image_ids)
    return {"deleted": deleted}


@router.post("/images/batch/favorite", tags=["batch"])
async def batch_fav_route(payload: BatchFavorite,
                          user_id: int = Depends(get_current_user),
                          db=Depends(get_db)):
    count = await gallery.batch_favorite(db, user_id, payload.image_ids, payload.is_favorite)
    return {"updated": count}


@router.post("/images/batch/tag", tags=["batch"])
async def batch_tag_route(payload: BatchTag,
                          user_id: int = Depends(get_current_user),
                          db=Depends(get_db)):
    count = await gallery.batch_tag(db, user_id, payload.image_ids, payload.tags)
    return {"updated": count}


# ─── Collections ────────────────────────────────────────────────

@router.post("/collections", tags=["collections"])
async def create_collection_route(payload: CollectionCreate,
                                  user_id: int = Depends(get_current_user),
                                  db=Depends(get_db)):
    return await gallery.create_collection(db, user_id, payload.name, payload.description or "")


@router.get("/collections", tags=["collections"])
async def list_collections(user_id: int = Depends(get_current_user),
                           db=Depends(get_db)):
    return await gallery.get_collections(db, user_id)


@router.get("/collections/{collection_id}", tags=["collections"])
async def get_collection_route(collection_id: int,
                               user_id: int = Depends(get_current_user),
                               db=Depends(get_db)):
    try:
        return await gallery.get_collection(db, user_id, collection_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/collections/{collection_id}/images", tags=["collections"])
async def add_to_collection_route(collection_id: int, payload: AddToCollection,
                                  user_id: int = Depends(get_current_user),
                                  db=Depends(get_db)):
    try:
        return await gallery.add_to_collection(db, user_id, collection_id, payload.image_ids)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/collections/{collection_id}/images", tags=["collections"])
async def remove_from_collection_route(collection_id: int, payload: AddToCollection,
                                       user_id: int = Depends(get_current_user),
                                       db=Depends(get_db)):
    try:
        return await gallery.remove_from_collection(db, user_id, collection_id, payload.image_ids)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/collections/{collection_id}", tags=["collections"])
async def delete_collection_route(collection_id: int,
                                  user_id: int = Depends(get_current_user),
                                  db=Depends(get_db)):
    try:
        await gallery.delete_collection(db, user_id, collection_id)
        return {"success": True}
    except ValueError as e:
        raise HTTPException(404, str(e))


# ─── Templates ──────────────────────────────────────────────────

@router.post("/templates", tags=["templates"])
async def save_template_route(payload: TemplateCreate,
                              user_id: int = Depends(get_current_user),
                              db=Depends(get_db)):
    return await gallery.save_template(
        db, user_id, payload.name, payload.prompt, payload.negative_prompt or "",
        payload.style_preset, payload.width, payload.height,
        payload.steps, payload.guidance_scale, payload.provider, payload.model
    )


@router.get("/templates", tags=["templates"])
async def list_templates(user_id: int = Depends(get_current_user),
                         db=Depends(get_db)):
    return await gallery.get_templates(db, user_id)


@router.post("/templates/{template_id}/use", tags=["templates"])
async def use_template_route(template_id: int,
                             user_id: int = Depends(get_current_user),
                             db=Depends(get_db)):
    try:
        return await gallery.use_template(db, user_id, template_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/templates/{template_id}", tags=["templates"])
async def delete_template_route(template_id: int,
                                user_id: int = Depends(get_current_user),
                                db=Depends(get_db)):
    try:
        await gallery.delete_template(db, user_id, template_id)
        return {"success": True}
    except ValueError as e:
        raise HTTPException(404, str(e))


# ─── Style Presets ──────────────────────────────────────────────

@router.get("/styles", tags=["styles"])
async def list_styles(user_id: int = Depends(get_current_user),
                      db=Depends(get_db)):
    cached = await cache_get("styles")
    if cached:
        return json.loads(cached)
    presets = await gallery.get_style_presets(db, user_id)
    await cache_set("styles", json.dumps(presets), ttl=300)
    return presets


@router.post("/styles", tags=["styles"])
async def create_style(payload: StylePresetCreate,
                       user_id: int = Depends(get_current_user),
                       db=Depends(get_db)):
    await cache_delete("styles")
    return await gallery.create_style_preset(
        db, user_id, payload.name, payload.category or "custom",
        payload.prompt_prefix or "", payload.prompt_suffix or "",
        payload.negative_prompt or "", payload.default_steps or 30,
        payload.default_guidance or 7.5
    )


@router.delete("/styles/{preset_id}", tags=["styles"])
async def delete_style(preset_id: int,
                       user_id: int = Depends(get_current_user),
                       db=Depends(get_db)):
    try:
        await cache_delete("styles")
        await gallery.delete_style_preset(db, user_id, preset_id)
        return {"success": True}
    except ValueError as e:
        raise HTTPException(404, str(e))


# ─── Prompt Enhancement ────────────────────────────────────────

@router.post("/prompt/enhance", response_model=EnhancePromptResponse, tags=["prompt"])
async def enhance_prompt_route(payload: EnhancePromptRequest,
                               user_id: int = Depends(get_current_user)):
    result = await prompt_engine.enhance_prompt_full(
        payload.prompt, style=payload.style, user_negative=payload.negative_prompt
    )
    return EnhancePromptResponse(**result)


# ─── Stats ──────────────────────────────────────────────────────

@router.get("/stats", tags=["stats"])
async def get_stats(user_id: int = Depends(get_current_user),
                    db=Depends(get_db)):
    return await gallery.get_user_stats(db, user_id)


# ─── Jobs ───────────────────────────────────────────────────────

@router.get("/jobs", tags=["jobs"])
async def list_jobs(status: Optional[str] = None,
                    limit: int = Query(20, ge=1, le=100),
                    user_id: int = Depends(get_current_user),
                    db=Depends(get_db)):
    conditions = ["user_id = ?"]
    params = [user_id]
    if status:
        conditions.append("status = ?")
        params.append(status)
    where = " AND ".join(conditions)
    cursor = await db.execute(
        f"SELECT * FROM generation_jobs WHERE {where} ORDER BY created_at DESC LIMIT ?",
        params + [limit]
    )
    return [dict(r) for r in await cursor.fetchall()]


@router.get("/jobs/{job_id}", tags=["jobs"])
async def get_job(job_id: int,
                  user_id: int = Depends(get_current_user),
                  db=Depends(get_db)):
    cursor = await db.execute("SELECT * FROM generation_jobs WHERE id = ? AND user_id = ?",
                              (job_id, user_id))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Job not found")
    return dict(row)


# ─── File Serving ───────────────────────────────────────────────

@router.get("/files/generated/{filename}", tags=["files"])
async def serve_generated(filename: str):
    path = os.path.join(settings.generated_dir, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "File not found")
    return FileResponse(path)


@router.get("/files/uploads/{filename}", tags=["files"])
async def serve_upload(filename: str):
    path = os.path.join(settings.upload_dir, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "File not found")
    return FileResponse(path)


@router.get("/files/thumbnails/{filename}", tags=["files"])
async def serve_thumbnail(filename: str):
    path = os.path.join(settings.thumbnail_dir, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "File not found")
    return FileResponse(path)


# ─── Health ─────────────────────────────────────────────────────

@router.get("/health", tags=["health"])
async def health():
    return {"status": "healthy", "service": "imagecraft"}
