from typing import List, Literal, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai_utils import branding_ai
from config import FRONTEND_ORIGINS


app = FastAPI(
    title="BizForge Branding API",
    description="GenAI-powered branding suite backend (Groq + IBM Granite + SDXL stub).",
    version="0.1.0",
)


# --- CORS -----------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if FRONTEND_ORIGINS == ["*"] else FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic models ------------------------------------------------------


class BrandNameRequest(BaseModel):
    keywords: str = Field(..., description="Comma-separated keywords")
    industry: str = Field(..., description="Industry or domain")
    tone: str = Field(..., description="Tone such as playful, premium, bold")
    count: int = Field(10, ge=1, le=20, description="Number of ideas to generate")


class BrandNameResponse(BaseModel):
    ideas: List[str]


class LogoRequest(BaseModel):
    brand_name: str
    industry: str
    keywords: str = ""
    style: str = "modern, minimal, vector, flat"


class LogoResponse(BaseModel):
    prompt: str
    note: str
    image_base64: Optional[str] = None


class ContentRequest(BaseModel):
    brand_description: str
    content_type: Literal["description", "social_post", "ad_copy"] = "description"
    tone: str = "friendly"
    length: Literal["short", "medium", "long"] = "medium"


class ContentResponse(BaseModel):
    content: str


class ReviewRequest(BaseModel):
    text: str


class ReviewResponse(BaseModel):
    analysis: str


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatTurn]] = None


class ChatResponse(BaseModel):
    reply: str


class DesignRequest(BaseModel):
    tone: str
    industry: str


class DesignResponse(BaseModel):
    """
    Simple design system payload; in real deployments you can enrich this
    using a dedicated model or palette generator.
    """

    palette: List[str]
    primary_font: str
    secondary_font: str
    description: str


# --- Health ----------------------------------------------------------------


@app.get("/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": "bizforge-backend"}


# --- Brand Names -----------------------------------------------------------


@app.post("/brand/names", response_model=BrandNameResponse, tags=["branding"])
def generate_brand_names(payload: BrandNameRequest) -> BrandNameResponse:
    ideas = branding_ai.generate_brand_names(
        keywords=payload.keywords,
        industry=payload.industry,
        tone=payload.tone,
        count=payload.count,
    )
    return BrandNameResponse(ideas=ideas)


# --- Logo concepts ---------------------------------------------------------


@app.post("/logo/concept", response_model=LogoResponse, tags=["branding"])
def generate_logo_concept(payload: LogoRequest) -> LogoResponse:
    data = branding_ai.generate_logo_concept(
        brand_name=payload.brand_name,
        industry=payload.industry,
        keywords=payload.keywords,
        style=payload.style,
    )
    return LogoResponse(**data)


# --- Marketing content -----------------------------------------------------


@app.post("/content/generate", response_model=ContentResponse, tags=["content"])
def generate_marketing_content(payload: ContentRequest) -> ContentResponse:
    content = branding_ai.generate_marketing_content(
        brand_description=payload.brand_description,
        content_type=payload.content_type,
        tone=payload.tone,
        length=payload.length,
    )
    return ContentResponse(content=content)


# --- Design system ---------------------------------------------------------


@app.post("/design/system", response_model=DesignResponse, tags=["design"])
def get_design_system(payload: DesignRequest) -> DesignResponse:
    """
    Lightweight deterministic design-system generator.
    For now this is rule-based; it can later be upgraded to use AI.
    """
    tone = payload.tone.lower()
    if "playful" in tone:
        palette = ["#FF6B6B", "#FFE66D", "#4ECDC4", "#1A535C"]
        primary_font = "Poppins"
        secondary_font = "Nunito"
        description = "Playful, bright, and energetic palette suitable for youth-focused tech or consumer brands."
    elif "premium" in tone or "luxury" in tone:
        palette = ["#0B0C10", "#1F2833", "#C5C6C7", "#66FCF1"]
        primary_font = "Montserrat"
        secondary_font = "Lora"
        description = "Dark, refined palette with accent cyan, ideal for premium technology and consultancy brands."
    else:
        palette = ["#2563EB", "#1D4ED8", "#0EA5E9", "#F3F4F6"]
        primary_font = "Inter"
        secondary_font = "Roboto"
        description = "Clean, trustworthy palette for general-purpose startups and small businesses."

    return DesignResponse(
        palette=palette,
        primary_font=primary_font,
        secondary_font=secondary_font,
        description=description,
    )


# --- Review Analyzer -------------------------------------------------------


@app.post("/sentiment/analyze", response_model=ReviewResponse, tags=["analysis"])
def analyze_review(payload: ReviewRequest) -> ReviewResponse:
    result = branding_ai.analyze_review(payload.text)
    return ReviewResponse(analysis=result["analysis"])


# --- Branding Chatbot ------------------------------------------------------


@app.post("/chat/branding", response_model=ChatResponse, tags=["chat"])
def branding_chat(payload: ChatRequest) -> ChatResponse:
    try:
        history_dicts = (
            [turn.model_dump() for turn in payload.history] if payload.history else None
        )
        reply = branding_ai.branding_chat(payload.message, history=history_dicts)
        return ChatResponse(reply=reply)
    except Exception as e:
        # Return a helpful error message instead of crashing
        error_msg = f"Chat service unavailable: {str(e)}. Please check your API keys and try again."
        return ChatResponse(reply=error_msg)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

