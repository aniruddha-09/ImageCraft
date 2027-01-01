import aiosqlite
import os

DB_PATH = os.environ.get("IMAGECRAFT_DB_PATH", "imagecraft.db")


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        # Users
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Generated images
        await db.execute("""
            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT,
                prompt TEXT NOT NULL,
                negative_prompt TEXT DEFAULT '',
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                width INTEGER DEFAULT 512,
                height INTEGER DEFAULT 512,
                steps INTEGER DEFAULT 30,
                guidance_scale REAL DEFAULT 7.5,
                seed INTEGER,
                style_preset TEXT,
                filename TEXT NOT NULL,
                thumbnail TEXT,
                file_size INTEGER DEFAULT 0,
                generation_time REAL DEFAULT 0,
                is_favorite INTEGER DEFAULT 0,
                is_public INTEGER DEFAULT 0,
                parent_id INTEGER,
                edit_type TEXT,
                tags TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (parent_id) REFERENCES images(id) ON DELETE SET NULL
            )
        """)

        # Image collections / albums
        await db.execute("""
            CREATE TABLE IF NOT EXISTS collections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                cover_image_id INTEGER,
                is_public INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (cover_image_id) REFERENCES images(id) ON DELETE SET NULL
            )
        """)

        # Collection-image mapping
        await db.execute("""
            CREATE TABLE IF NOT EXISTS collection_images (
                collection_id INTEGER NOT NULL,
                image_id INTEGER NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (collection_id, image_id),
                FOREIGN KEY (collection_id) REFERENCES collections(id) ON DELETE CASCADE,
                FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE CASCADE
            )
        """)

        # Prompt history / templates
        await db.execute("""
            CREATE TABLE IF NOT EXISTS prompt_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                prompt TEXT NOT NULL,
                negative_prompt TEXT DEFAULT '',
                style_preset TEXT,
                width INTEGER DEFAULT 512,
                height INTEGER DEFAULT 512,
                steps INTEGER DEFAULT 30,
                guidance_scale REAL DEFAULT 7.5,
                provider TEXT,
                model TEXT,
                use_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Style presets (system + user-created)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS style_presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'custom',
                prompt_prefix TEXT DEFAULT '',
                prompt_suffix TEXT DEFAULT '',
                negative_prompt TEXT DEFAULT '',
                default_steps INTEGER DEFAULT 30,
                default_guidance REAL DEFAULT 7.5,
                preview_url TEXT,
                is_system INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Generation queue / job tracking
        await db.execute("""
            CREATE TABLE IF NOT EXISTS generation_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                job_type TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                prompt TEXT,
                params TEXT DEFAULT '{}',
                result_image_id INTEGER,
                error TEXT,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (result_image_id) REFERENCES images(id) ON DELETE SET NULL
            )
        """)

        # Image edit history (non-destructive)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS edit_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_id INTEGER NOT NULL,
                edit_type TEXT NOT NULL,
                params TEXT DEFAULT '{}',
                result_image_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE CASCADE,
                FOREIGN KEY (result_image_id) REFERENCES images(id) ON DELETE SET NULL
            )
        """)

        # Indexes
        await db.execute("CREATE INDEX IF NOT EXISTS idx_images_user ON images(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_images_created ON images(created_at DESC)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_images_favorite ON images(user_id, is_favorite)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_images_public ON images(is_public)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_collections_user ON collections(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_templates_user ON prompt_templates(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user ON generation_jobs(user_id, status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_edit_history ON edit_history(image_id)")

        # Seed system style presets
        existing = await db.execute("SELECT COUNT(*) FROM style_presets WHERE is_system = 1")
        count = (await existing.fetchone())[0]
        if count == 0:
            system_presets = [
                ("Photorealistic", "photography", "ultra realistic, 8k, photo, detailed", ", DSLR quality, natural lighting", "cartoon, painting, illustration, drawing, anime", 40, 8.0),
                ("Anime", "illustration", "anime style, cel shading", ", vibrant colors, manga inspired", "photorealistic, 3d render, photograph", 30, 7.0),
                ("Oil Painting", "art", "oil painting, classical art", ", rich textures, brushstrokes, fine art", "photograph, digital, 3d, cartoon", 35, 7.5),
                ("Watercolor", "art", "watercolor painting, soft colors", ", fluid brushwork, paper texture", "digital art, photograph, 3d render", 30, 7.0),
                ("Digital Art", "illustration", "digital art, concept art", ", highly detailed, trending on artstation", "photograph, blurry, low quality", 30, 7.5),
                ("Cyberpunk", "theme", "cyberpunk aesthetic, neon lights", ", futuristic, dystopian, glowing", "medieval, nature, rural, pastoral", 35, 7.5),
                ("Fantasy", "theme", "fantasy art, magical", ", epic, ethereal, mystical atmosphere", "modern, urban, photograph, mundane", 35, 7.5),
                ("Minimalist", "art", "minimalist design, clean lines", ", simple composition, negative space", "cluttered, busy, complex, detailed", 25, 6.0),
                ("Pixel Art", "illustration", "pixel art, 8-bit style", ", retro gaming, sprite art", "realistic, photograph, 3d, smooth", 25, 7.0),
                ("3D Render", "digital", "3d render, octane render", ", ray tracing, volumetric lighting, cinema 4d", "2d, flat, drawing, sketch", 40, 8.0),
                ("Sketch", "art", "pencil sketch, line drawing", ", graphite, hand-drawn, crosshatch", "color, photograph, digital, painted", 25, 6.5),
                ("Pop Art", "art", "pop art style, bold colors", ", comic book dots, Andy Warhol inspired", "realistic, muted colors, photograph", 30, 7.0),
                ("Gothic", "theme", "gothic art, dark atmosphere", ", dramatic lighting, ornate, macabre beauty", "bright, cheerful, sunny, cartoon", 35, 7.5),
                ("Steampunk", "theme", "steampunk aesthetic, Victorian", ", brass gears, clockwork, industrial", "modern, digital, minimalist", 35, 7.5),
                ("Isometric", "digital", "isometric view, isometric art", ", clean geometry, flat shading", "perspective, realistic, photograph", 30, 7.0),
                ("Cinematic", "photography", "cinematic shot, film grain", ", dramatic lighting, anamorphic lens", "cartoon, flat, illustration", 40, 8.0),
            ]
            for name, cat, prefix, suffix, neg, steps, guidance in system_presets:
                await db.execute(
                    "INSERT INTO style_presets (name, category, prompt_prefix, prompt_suffix, negative_prompt, default_steps, default_guidance, is_system) VALUES (?,?,?,?,?,?,?,1)",
                    (name, cat, prefix, suffix, neg, steps, guidance)
                )

        await db.commit()
