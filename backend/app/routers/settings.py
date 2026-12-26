from typing import Dict, List, Literal, get_args
from fastapi import APIRouter, Request
from pydantic import BaseModel
from ..config import get_settings
from ..prompts import get_prompt, available_prompts
from ..rate_limiter import limiter

router = APIRouter(prefix="/settings", tags=["settings"])
settings = get_settings()

TextModelId = Literal["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"]
ImageModelId = Literal[
    "gemini-3-pro-image",
    "gemini-nano-banana-3",
    "gpt-image-2.6-sunburst",
    "gpt-image-2.6-flare",
]

TEXT_MODEL_LABELS = {
    "gpt-6.3-astra": "GPT-6.3 Astra",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gpt-6.1-terra": "GPT-6.1 Terra",
    "gpt-6-luna": "GPT-6 Luna",
}

IMAGE_MODEL_LABELS = {
    "gemini-3-pro-image": "Nano Banana Pro",
    "gemini-nano-banana-3": "Nano Banana 3",
    "gpt-image-2.6-sunburst": "GPT Image 2.6 Sunburst",
    "gpt-image-2.6-flare": "GPT Image 2.6 Flare",
}

# Saved canvases can contain these model IDs. Do not remove entries.
RETIRED_MODELS: dict[str, TextModelId | ImageModelId] = {
    "gpt-5.1": "gpt-6.2-sol",
    "gpt-4.1": "gpt-6-luna",
    "gpt-4.1-mini": "gpt-6-luna",
    "gpt-4o": "gpt-6-luna",
    "gpt-4o-mini": "gpt-6-luna",
    "gemini-3-pro-image-preview": "gemini-3-pro-image",
    "gemini-2.5-flash-image": "gemini-nano-banana-3",
    "gemini-2.0-flash-preview-image-generation": "gemini-nano-banana-3",
}

AVAILABLE_TEXT_MODELS = [
    {"id": model_id, "label": TEXT_MODEL_LABELS[model_id]}
    for model_id in get_args(TextModelId)
]

AVAILABLE_IMAGE_MODELS = [
    {"id": model_id, "label": IMAGE_MODEL_LABELS[model_id]}
    for model_id in get_args(ImageModelId)
]

DEFAULT_TEXT_MODEL: TextModelId = "gpt-6.2-sol"
DEFAULT_IMAGE_MODEL: ImageModelId = "gemini-nano-banana-3"


class ModelOption(BaseModel):
    id: str
    label: str


class ModelsResponse(BaseModel):
    textModels: List[ModelOption]
    imageModels: List[ModelOption]
    defaultTextModel: str
    defaultImageModel: str


class SettingsResponse(BaseModel):
    defaultTextModel: str
    defaultImageModel: str
    apiKeyStatus: dict[str, bool]


class ApiKeyStatus(BaseModel):
    openai: bool
    google: bool


@router.get("", response_model=SettingsResponse)
@limiter.limit("60/minute")
async def get_app_settings(request: Request):
    """Get current application settings."""
    return SettingsResponse(
        defaultTextModel=DEFAULT_TEXT_MODEL,
        defaultImageModel=DEFAULT_IMAGE_MODEL,
        apiKeyStatus={
            "openai": bool(settings.openai_api_key),
            "google": bool(settings.google_api_key),
        },
    )


@router.get("/api-keys/status", response_model=ApiKeyStatus)
@limiter.limit("60/minute")
async def check_api_keys(request: Request):
    """Check if API keys are configured."""
    return ApiKeyStatus(
        openai=bool(settings.openai_api_key),
        google=bool(settings.google_api_key),
    )


@router.get("/prompts", response_model=Dict[str, str])
@limiter.limit("30/minute")
async def get_prompts(request: Request):
    return {key: get_prompt(key) for key in available_prompts()}


@router.get("/models", response_model=ModelsResponse)
@limiter.limit("60/minute")
async def get_models(request: Request):
    """Get available models and defaults."""
    return ModelsResponse(
        textModels=[ModelOption(**m) for m in AVAILABLE_TEXT_MODELS],
        imageModels=[ModelOption(**m) for m in AVAILABLE_IMAGE_MODELS],
        defaultTextModel=DEFAULT_TEXT_MODEL,
        defaultImageModel=DEFAULT_IMAGE_MODEL,
    )
