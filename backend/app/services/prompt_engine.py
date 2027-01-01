"""Prompt enhancement engine — improves generation prompts with LLM or rule-based enrichment."""
import re
from typing import Optional
from backend.app.utils.logger import logger


# Rule-based prompt enrichment templates
QUALITY_SUFFIXES = {
    "photorealistic": ", ultra realistic, 8k UHD, DSLR, high quality, film grain, Fujifilm XT3",
    "anime": ", anime style, cel shading, vibrant colors, detailed linework, studio quality",
    "oil_painting": ", oil painting on canvas, visible brushstrokes, rich textures, classical technique",
    "watercolor": ", watercolor painting, soft edges, paper texture, gentle color blending",
    "digital_art": ", digital art, highly detailed, sharp focus, artstation trending, 4k",
    "cyberpunk": ", cyberpunk aesthetic, neon lights, rain reflections, futuristic cityscape, cinematic",
    "fantasy": ", fantasy art, magical atmosphere, ethereal lighting, epic composition, concept art",
    "minimalist": ", minimalist design, clean lines, simple composition, negative space, modern",
    "pixel_art": ", pixel art style, retro gaming aesthetic, 16-bit, crisp pixels, limited palette",
    "3d_render": ", 3D render, octane render, blender, ray tracing, volumetric lighting",
    "sketch": ", pencil sketch, hand drawn, detailed linework, cross hatching, on white paper",
    "pop_art": ", pop art style, bold colors, halftone dots, comic book aesthetic, Andy Warhol inspired",
    "gothic": ", gothic art, dark atmosphere, dramatic lighting, ornate details, moody",
    "steampunk": ", steampunk aesthetic, brass gears, Victorian machinery, clockwork details",
    "isometric": ", isometric view, 3D isometric, clean geometry, architectural precision, diorama",
    "cinematic": ", cinematic shot, dramatic lighting, film still, anamorphic lens, 35mm, bokeh",
}

DEFAULT_NEGATIVE_PROMPT = (
    "low quality, blurry, distorted, deformed, disfigured, bad anatomy, "
    "bad proportions, extra limbs, duplicate, watermark, text, signature, "
    "cropped, out of frame, worst quality, jpeg artifacts, ugly, poorly drawn"
)

COMPOSITION_HINTS = [
    "rule of thirds", "golden ratio", "leading lines", "symmetry",
    "depth of field", "foreground interest", "framing", "negative space",
]

LIGHTING_HINTS = [
    "golden hour", "blue hour", "rim lighting", "backlighting",
    "studio lighting", "natural light", "dramatic shadows", "soft diffused light",
]


def enhance_prompt_rules(prompt: str, style: Optional[str] = None,
                         add_quality: bool = True,
                         add_composition: bool = False,
                         add_lighting: bool = False) -> str:
    """Enhance prompt using rule-based techniques."""
    enhanced = prompt.strip()

    # Add style-specific suffix
    if style and style.lower() in QUALITY_SUFFIXES:
        enhanced += QUALITY_SUFFIXES[style.lower()]
    elif add_quality:
        enhanced += ", high quality, detailed, professional"

    # Optionally add composition hints if none present
    if add_composition:
        has_composition = any(hint in enhanced.lower() for hint in COMPOSITION_HINTS)
        if not has_composition:
            enhanced += ", rule of thirds composition"

    if add_lighting:
        has_lighting = any(hint in enhanced.lower() for hint in LIGHTING_HINTS)
        if not has_lighting:
            enhanced += ", dramatic lighting"

    return enhanced


def generate_negative_prompt(style: Optional[str] = None,
                             user_negative: Optional[str] = None) -> str:
    """Generate a comprehensive negative prompt."""
    parts = [DEFAULT_NEGATIVE_PROMPT]

    style_negatives = {
        "photorealistic": "cartoon, anime, illustration, painting, drawing, art",
        "anime": "photorealistic, photograph, 3d render, blurry",
        "oil_painting": "photograph, digital, 3d, smooth, plastic",
        "watercolor": "photograph, digital, sharp edges, 3d render",
        "pixel_art": "smooth, photograph, high resolution, 3d",
        "sketch": "color, photograph, digital, 3d, painted",
        "minimalist": "cluttered, busy, complex, ornate, detailed background",
    }
    if style and style.lower() in style_negatives:
        parts.append(style_negatives[style.lower()])

    if user_negative:
        parts.append(user_negative.strip())

    return ", ".join(parts)


def expand_shorthand(prompt: str) -> str:
    """Expand common shorthand/abbreviations in prompts."""
    expansions = {
        r"\bbg\b": "background",
        r"\bfg\b": "foreground",
        r"\bchar\b": "character",
        r"\benv\b": "environment",
        r"\blandsc\b": "landscape",
        r"\bportrt\b": "portrait",
        r"\bhq\b": "high quality",
        r"\blq\b": "low quality",
    }
    result = prompt
    for pattern, replacement in expansions.items():
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


async def enhance_prompt_full(prompt: str, style: Optional[str] = None,
                              user_negative: Optional[str] = None) -> dict:
    """Full prompt enhancement pipeline."""
    # Expand shorthand
    expanded = expand_shorthand(prompt)

    # Enhance with rules
    enhanced = enhance_prompt_rules(
        expanded, style=style,
        add_quality=True,
        add_composition=True,
        add_lighting=True,
    )

    # Generate negative prompt
    negative = generate_negative_prompt(style=style, user_negative=user_negative)

    # Generate alternative suggestions
    suggestions = _generate_suggestions(prompt, style)

    return {
        "original": prompt,
        "enhanced": enhanced,
        "negative_prompt": negative,
        "suggestions": suggestions,
    }


def _generate_suggestions(prompt: str, style: Optional[str] = None) -> list:
    """Generate prompt variation suggestions."""
    suggestions = []
    base = prompt.strip()

    # Perspective variations
    perspectives = [
        f"aerial view of {base}",
        f"close-up macro shot of {base}",
        f"wide angle panoramic view of {base}",
    ]
    suggestions.extend(perspectives[:2])

    # Mood variations
    moods = [
        f"{base}, moody and atmospheric",
        f"{base}, bright and cheerful",
        f"{base}, mysterious and surreal",
    ]
    suggestions.append(moods[0])

    # Time of day
    times = [
        f"{base} at golden hour sunset",
        f"{base} at night under moonlight",
    ]
    suggestions.append(times[0])

    return suggestions[:4]
