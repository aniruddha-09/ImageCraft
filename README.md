# ImageCraft — AI Image Generator & Editor

Full-stack platform for AI-powered image generation, editing, and management. Generate images with multiple AI providers, apply non-destructive edits, organize into collections, and track your creative workflow.

## Features

### Image Generation
- **Multi-provider support** — OpenAI (DALL-E 2/3), Stability AI (SDXL), Replicate (any model)
- **16 built-in style presets** — Photorealistic, Anime, Oil Painting, Watercolor, Cyberpunk, Fantasy, and more
- **Prompt enhancement engine** — Rule-based enrichment with style-specific quality suffixes
- **Negative prompt support** — Exclude unwanted elements from generations
- **Batch generation** — Generate up to 4 variations in a single request
- **Generation job tracking** — Async job lifecycle with status monitoring

### Image Editing
- **11 filter operations** — Blur, Sharpen, Brightness, Contrast, Saturation, Grayscale, Sepia, Invert, Edge Detect, Emboss, Vignette
- **Geometric transforms** — Resize, Crop, Rotate, Flip, Upscale
- **AI-powered upscaling** — Stability AI ESRGAN for super-resolution
- **AI inpainting** — Mask-based region editing with AI fill
- **Image variations** — Generate similar images from an existing one
- **Non-destructive editing** — Full edit history with parent-child lineage chain
- **Edit history viewer** — Trace any image back to its original

### Organization
- **Gallery** with search, filtering, sorting, and masonry layout
- **Collections** — Group images into named collections
- **Prompt templates** — Save and reuse favorite generation configs with use-count tracking
- **Custom style presets** — Create personal styles on top of 16 system presets
- **Favorites & public visibility** toggle per image
- **Tag system** — Add, update, and filter by tags
- **Batch operations** — Bulk delete, favorite, and tag images

### Platform
- **JWT authentication** with bcrypt password hashing
- **Redis caching** with graceful fallback
- **Rate limiting** — 30 requests/minute via slowapi
- **File upload** — Drag-and-drop image upload with validation
- **Thumbnail generation** — Auto-generated 256px thumbnails
- **User statistics dashboard** — Provider breakdown, top styles, storage usage

## Tech Stack

### Backend
- **FastAPI** — Async Python web framework
- **SQLite + aiosqlite** — Async database with 8 tables and 8 performance indexes
- **Pydantic** — Request/response validation
- **Pillow** — Image processing pipeline
- **python-jose + passlib** — JWT auth with bcrypt
- **Redis** — Caching layer
- **slowapi** — Rate limiting
- **httpx** — Async HTTP for provider APIs

### Frontend
- **React 18** + Vite
- **TailwindCSS** — Utility-first styling with dark theme
- **Zustand** — Lightweight state management
- **react-masonry-css** — Gallery masonry layout
- **react-hot-toast** — Notifications
- **react-icons** — Icon library
- **Axios** — HTTP client with JWT interceptor

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Redis (optional, falls back gracefully)

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker
```bash
docker-compose up --build
```

## API Keys

Set provider API keys in `.env` (copy from `.env.example`):

```
IMAGECRAFT_OPENAI_API_KEY=sk-...
IMAGECRAFT_STABILITY_API_KEY=sk-...
IMAGECRAFT_REPLICATE_API_TOKEN=r8_...
```

The app works with any combination of providers — configure only what you need.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Current user |
| POST | `/api/generate` | Generate images |
| POST | `/api/generate/variation` | Create variations |
| POST | `/api/generate/inpaint` | Inpaint region |
| POST | `/api/generate/upscale` | AI upscale |
| POST | `/api/images/{id}/edit` | Apply edit |
| GET | `/api/images/{id}/history` | Edit history |
| GET | `/api/images/{id}/lineage` | Edit lineage |
| POST | `/api/upload` | Upload image |
| GET | `/api/gallery` | Gallery (paginated) |
| GET | `/api/images/{id}` | Image detail |
| POST | `/api/images/{id}/favorite` | Toggle favorite |
| POST | `/api/images/{id}/public` | Toggle public |
| DELETE | `/api/images/{id}` | Delete image |
| POST | `/api/images/batch/delete` | Batch delete |
| POST | `/api/images/batch/favorite` | Batch favorite |
| POST | `/api/images/batch/tag` | Batch tag |
| POST | `/api/collections` | Create collection |
| GET | `/api/collections` | List collections |
| GET | `/api/collections/{id}` | Collection detail |
| POST | `/api/collections/{id}/images` | Add to collection |
| DELETE | `/api/collections/{id}` | Delete collection |
| POST | `/api/templates` | Save template |
| GET | `/api/templates` | List templates |
| POST | `/api/templates/{id}/use` | Use template |
| GET | `/api/styles` | List style presets |
| POST | `/api/styles` | Create custom style |
| POST | `/api/prompt/enhance` | Enhance prompt |
| GET | `/api/stats` | User statistics |
| GET | `/api/jobs` | List generation jobs |
| GET | `/api/health` | Health check |

## Architecture

```
imagecraft/
├── backend/
│   ├── app/
│   │   ├── api/routes.py        # All API endpoints
│   │   ├── core/
│   │   │   ├── auth.py          # JWT authentication
│   │   │   ├── cache.py         # Redis caching
│   │   │   ├── config.py        # Pydantic settings
│   │   │   └── database.py      # SQLite + schema
│   │   ├── models/schemas.py    # Pydantic models
│   │   ├── services/
│   │   │   ├── editor.py        # Edit operations
│   │   │   ├── gallery.py       # Gallery/collections
│   │   │   ├── generator.py     # Generation orchestration
│   │   │   ├── prompt_engine.py # Prompt enhancement
│   │   │   └── providers.py     # Multi-provider abstraction
│   │   ├── utils/
│   │   │   ├── image_processing.py  # Pillow operations
│   │   │   └── logger.py
│   │   └── main.py              # FastAPI entry point
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/          # Navbar, Sidebar, ImageCard
│       ├── pages/               # Generate, Gallery, Editor, etc.
│       ├── store/useStore.js    # Zustand state
│       └── api.js               # Axios client
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## License

MIT
