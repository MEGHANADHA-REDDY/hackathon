import os
from dotenv import load_dotenv


load_dotenv()


HF_API_KEY = os.getenv("HF_API_KEY", "")
IBM_MODEL = os.getenv("IBM_MODEL", "ibm-granite/granite-4.0-h-350m")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# SDXL image generation via Hugging Face Inference API
# Try SDXL Turbo first (faster, more reliable), fallback to base SDXL
SDXL_MODEL = os.getenv(
    "SDXL_MODEL", "stabilityai/sdxl-turbo"
)

# CORS / frontend settings
FRONTEND_ORIGINS = os.getenv("FRONTEND_ORIGINS", "*").split(",")

