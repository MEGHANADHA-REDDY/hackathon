from typing import List, Literal, Optional
import base64
import time
import io

import requests
from groq import Groq
from transformers import pipeline

from config import GROQ_API_KEY, GROQ_MODEL, HF_API_KEY, IBM_MODEL, SDXL_MODEL

# Try importing diffusers for local image generation
try:
    from diffusers import StableDiffusionPipeline
    import torch
    from PIL import Image
    DIFFUSERS_AVAILABLE = True
    print("✅ diffusers and torch are available - local image generation enabled")
except ImportError as e:
    DIFFUSERS_AVAILABLE = False
    print(f"⚠️ diffusers/torch not available: {e} - will use API fallback")


class BrandingAI:
    """
    Helper class wrapping all AI calls (Groq, IBM Granite, SDXL stub).

    NOTE: This is written to be production-friendly but you must provide
    valid API keys via environment variables before running in real life.
    """

    def __init__(self) -> None:
        self._groq_client: Optional[Groq] = None
        self._granite_pipeline = None
        self._sd_pipeline = None

    # --- Lazy initializers -------------------------------------------------

    @property
    def groq_client(self) -> Groq:
        if self._groq_client is None:
            if not GROQ_API_KEY:
                raise RuntimeError("GROQ_API_KEY is not configured")
            self._groq_client = Groq(api_key=GROQ_API_KEY)
        return self._groq_client

    @property
    def granite_pipeline(self):
        """
        Lightweight Hugging Face pipeline for IBM Granite.
        Uses text-generation; adjust parameters as needed.
        """
        if self._granite_pipeline is None:
            if not HF_API_KEY:
                raise RuntimeError("HF_API_KEY is not configured")
            self._granite_pipeline = pipeline(
                "text-generation",
                model=IBM_MODEL,
                token=HF_API_KEY,
            )
        return self._granite_pipeline

    # --- Core capabilities -------------------------------------------------

    def generate_brand_names(
        self,
        keywords: str,
        industry: str,
        tone: str,
        count: int = 10,
    ) -> List[str]:
        """
        Uses Groq LLaMA-3.3-70B-Versatile for fast brand name ideation.
        """
        prompt = (
            "You are a professional brand strategist.\n"
            f"Generate {count} short, brandable, unique brand name ideas.\n"
            f"Keywords: {keywords}\n"
            f"Industry: {industry}\n"
            f"Tone: {tone}\n"
            "Return the ideas as a numbered list."
        )
        message = self._groq_chat(prompt)
        # Simple parsing: split lines and keep non-empty ones
        names = []
        for line in message.splitlines():
            line = line.strip()
            if not line:
                continue
            # remove leading numbering like "1.", "2)", "-"
            for sep in [". ", ") ", "- "]:
                if any(line.startswith(f"{i}{sep}") for i in range(1, count + 5)):
                    line = line.split(sep, 1)[1].strip()
                    break
            names.append(line)
        return names[:count]

    def generate_marketing_content(
        self,
        brand_description: str,
        content_type: Literal["description", "social_post", "ad_copy"],
        tone: str,
        length: Literal["short", "medium", "long"],
    ) -> str:
        prompt = (
            "You are an expert marketing copywriter.\n"
            f"Brand description: {brand_description}\n"
            f"Content type: {content_type}\n"
            f"Tone: {tone}\n"
            f"Preferred length: {length}\n"
            "Write polished, engaging copy that is ready to use."
        )
        return self._groq_chat(prompt)

    def analyze_review(self, text: str) -> dict:
        """
        Returns a simple sentiment summary + improved rewrite.
        """
        prompt = (
            "You are an expert marketing analyst.\n"
            f"Analyze the following customer review delimited by triple backticks.\n"
            "Classify overall sentiment as one of: Very Negative, Negative, Neutral, Positive, Very Positive.\n"
            "Then provide:\n"
            "- One-sentence summary of the sentiment.\n"
            "- Key emotions or concerns.\n"
            "- A professionally rewritten version that is clear and polite.\n"
            f"```{text}```"
        )
        raw = self._groq_chat(prompt)
        return {"analysis": raw}

    def branding_chat(self, message: str, history: Optional[List[dict]] = None) -> str:
        """
        Uses IBM Granite (via Hugging Face) as the branding advisor chatbot.
        Falls back to Groq LLaMA if Granite is unavailable.
        History is optional and simplified for this example.
        """
        # Build conversation context
        history_text = ""
        if history:
            for turn in history[-6:]:
                role = turn.get("role", "user")
                content = turn.get("content", "")
                history_text += f"{role.upper()}: {content}\n"

        # Try IBM Granite first (if available)
        if HF_API_KEY:
            try:
                prompt = (
                    "You are BizForge, a friendly, senior-level branding consultant.\n"
                    "Give concise, practical, and actionable branding advice.\n"
                    f"{history_text}"
                    f"USER: {message}\n"
                    "ASSISTANT:"
                )
                outputs = self.granite_pipeline(
                    prompt,
                    max_new_tokens=256,
                    do_sample=True,
                    temperature=0.7,
                )
                return outputs[0]["generated_text"][len(prompt) :].strip()
            except Exception as e:
                # If Granite fails (e.g., PyTorch not installed), fall back to Groq
                pass

        # Fallback to Groq LLaMA (more reliable, faster)
        system_prompt = (
            "You are BizForge, a friendly, senior-level branding consultant. "
            "Give concise, practical, and actionable branding advice about positioning, messaging, "
            "brand strategy, naming, visual identity, and marketing. Be helpful and professional."
        )
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add history
        if history:
            for turn in history[-6:]:
                role = turn.get("role", "user")
                content = turn.get("content", "")
                messages.append({"role": role, "content": content})
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        return self._groq_chat(messages=messages)

    @property
    def sd_pipeline(self):
        """
        Lazy load Stable Diffusion pipeline for local image generation.
        Falls back gracefully if diffusers/torch not available.
        """
        if not DIFFUSERS_AVAILABLE:
            print("⚠️ DIFFUSERS_AVAILABLE is False")
            return None
            
        if self._sd_pipeline is None:
            try:
                print("🔄 Loading Stable Diffusion model (this may take a minute on first run)...")
                # Use a lightweight, fast model
                model_id = "runwayml/stable-diffusion-v1-5"
                # Use CPU if CUDA not available (slower but works)
                device = "cuda" if torch.cuda.is_available() else "cpu"
                print(f"📱 Using device: {device}")
                dtype = torch.float16 if device == "cuda" else torch.float32
                
                self._sd_pipeline = StableDiffusionPipeline.from_pretrained(
                    model_id,
                    torch_dtype=dtype,
                    token=HF_API_KEY if HF_API_KEY else None,
                )
                self._sd_pipeline = self._sd_pipeline.to(device)
                # Optimize for speed
                if device == "cpu":
                    self._sd_pipeline.enable_attention_slicing()
                print("✅ Stable Diffusion pipeline loaded successfully!")
            except Exception as e:
                # If loading fails, return None (will use API fallback)
                print(f"❌ Could not load Stable Diffusion pipeline: {e}")
                import traceback
                traceback.print_exc()
                return None
        return self._sd_pipeline

    def generate_logo_concept(
        self,
        brand_name: str,
        industry: str,
        keywords: str,
        style: str = "modern, minimal, vector, flat",
    ) -> dict:
        """
        Logo generation via local Stable Diffusion, Hugging Face Inference API, or optimized prompt.
        
        Priority:
        1. Try local Stable Diffusion (if diffusers/torch available)
        2. Try HF Inference API with multiple models
        3. Fall back to generating an optimized prompt using Groq AI
        """
        # Build base prompt
        base_prompt = (
            f"professional logo design for {brand_name}, {industry} industry, "
            f"{keywords}, {style}, "
            "minimalist, clean, high contrast, vector style, "
            "no text, icon, symbol, mark, geometric shapes, "
            "simple, elegant, modern, professional branding"
        )
        
        # Try 1: Local Stable Diffusion (fastest, most reliable)
        print(f"🔍 Checking local generation: DIFFUSERS_AVAILABLE={DIFFUSERS_AVAILABLE}, pipeline={self.sd_pipeline is not None}")
        if DIFFUSERS_AVAILABLE and self.sd_pipeline:
            try:
                print("🎨 Generating logo locally with Stable Diffusion...")
                print(f"📝 Prompt: {base_prompt}")
                result = self.sd_pipeline(
                    base_prompt,
                    num_inference_steps=25,  # More steps for better quality
                    guidance_scale=7.5,
                    height=512,
                    width=512,
                )
                image = result.images[0]
                print(f"✅ Image generated! Size: {image.size}")
                
                # Convert PIL Image to base64
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                image_bytes = buffered.getvalue()
                image_b64 = base64.b64encode(image_bytes).decode("utf-8")
                print(f"✅ Image encoded to base64! Length: {len(image_b64)} chars")
                
                return {
                    "prompt": base_prompt,
                    "note": "✅ Logo generated locally with Stable Diffusion",
                    "image_base64": image_b64,
                }
            except Exception as e:
                print(f"❌ Local generation failed: {e}")
                import traceback
                traceback.print_exc()
                # Fall through to API methods
        else:
            print("⚠️ Skipping local generation - not available")

        # Try Hugging Face Inference API (may not work for free tier)
        if HF_API_KEY:
            # Try multiple models, starting with most reliable
            models_to_try = [
                "runwayml/stable-diffusion-v1-5",
                "CompVis/stable-diffusion-v1-4",
                "stabilityai/stable-diffusion-xl-base-1.0",
                "stabilityai/sdxl-turbo",
                SDXL_MODEL,
            ]
            
            api_url_base = "https://api-inference.huggingface.co/models"
            headers = {"Authorization": f"Bearer {HF_API_KEY}"}

            for model in models_to_try:
                api_url = f"{api_url_base}/{model}"
                try:
                    # First attempt
                    response = requests.post(
                        api_url,
                        headers=headers,
                        json={"inputs": base_prompt},
                        timeout=45,  # Longer timeout for image generation
                    )
                    
                    # Handle model loading (503)
                    if response.status_code == 503:
                        try:
                            error_info = response.json() if response.content else {}
                            estimated_time = error_info.get("estimated_time", 20)
                            # Wait for model to load
                            time.sleep(min(estimated_time + 10, 40))
                            # Retry
                            response = requests.post(
                                api_url,
                                headers=headers,
                                json={"inputs": base_prompt},
                                timeout=45,
                            )
                        except:
                            continue
                    
                    # Check for success
                    if response.status_code == 200:
                        content_type = response.headers.get("content-type", "").lower()
                        
                        # Check if response is JSON error
                        if "application/json" in content_type:
                            try:
                                error_data = response.json()
                                error_msg = error_data.get("error", "Unknown error")
                                # Try next model
                                continue
                            except:
                                continue
                        
                        # Check if response is image
                        if "image" in content_type or len(response.content) > 1000:
                            image_bytes = response.content
                            # Validate it's actually an image (PNG/JPEG magic bytes)
                            if image_bytes.startswith(b'\x89PNG') or image_bytes.startswith(b'\xff\xd8'):
                                image_b64 = base64.b64encode(image_bytes).decode("utf-8")
                                return {
                                    "prompt": base_prompt,
                                    "note": f"✅ Logo generated successfully via {model}",
                                    "image_base64": image_b64,
                                }
                    
                    # If 401/403, API key issue - stop trying
                    elif response.status_code in [401, 403]:
                        break
                        
                except requests.exceptions.Timeout:
                    continue
                except Exception as e:
                    # Log error but continue to next model
                    continue

        # Fallback: Use Groq to generate an optimized, detailed prompt
        try:
            optimization_prompt = (
                f"Create an optimized, detailed image generation prompt for a logo design.\n"
                f"Brand: {brand_name}\n"
                f"Industry: {industry}\n"
                f"Keywords: {keywords}\n"
                f"Style: {style}\n\n"
                "Generate a single, highly detailed prompt (2-3 sentences) optimized for "
                "DALL-E, Midjourney, or Stable Diffusion. Include specific visual details, "
                "color suggestions, composition, and style descriptors. Make it professional and ready to use."
            )
            
            optimized_prompt = self._groq_chat(optimization_prompt)
            
            # Clean up the response (remove quotes, extra formatting)
            optimized_prompt = optimized_prompt.strip()
            if optimized_prompt.startswith('"') and optimized_prompt.endswith('"'):
                optimized_prompt = optimized_prompt[1:-1]
            
            instructions = (
                "💡 Use this optimized prompt with:\n"
                "• DALL-E (OpenAI): https://openai.com/dall-e-3\n"
                "• Midjourney: https://midjourney.com\n"
                "• Leonardo.ai: https://leonardo.ai (free tier available)\n"
                "• Hugging Face Spaces: Search for 'stable-diffusion' or 'sdxl'\n"
                "• Local Stable Diffusion: Use Automatic1111 or ComfyUI"
            )
            
            return {
                "prompt": optimized_prompt if optimized_prompt else base_prompt,
                "note": instructions,
                "image_base64": None,
            }
        except Exception as exc:
            # Final fallback: return base prompt with instructions
            return {
                "prompt": base_prompt,
                "note": (
                    "⚠️ Image generation API unavailable. Use this prompt with:\n"
                    "• DALL-E, Midjourney, Leonardo.ai, or Hugging Face Spaces.\n"
                    "The prompt is optimized for logo generation."
                ),
                "image_base64": None,
            }

    # --- Internal helpers --------------------------------------------------

    def _groq_chat(self, prompt: str = None, messages: List[dict] = None) -> str:
        """
        Helper for Groq chat. Can accept either a single prompt string or a list of messages.
        """
        if messages is None:
            messages = [{"role": "user", "content": prompt}]
        
        response = self.groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.7,
        )
        msg = response.choices[0].message
        # Newer Groq SDKs use attributes instead of dict access
        content = getattr(msg, "content", None) or msg.get("content")  # type: ignore[union-attr]
        return content or ""


branding_ai = BrandingAI()

