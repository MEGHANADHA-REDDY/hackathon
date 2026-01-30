## BizForge – GenAI-Powered Branding Suite

BizForge is a FastAPI + HTML/CSS/JS project that follows the architecture described in `Bizforge document.docx.pdf` (`file:///c%3A/codes/hackathon/Bizforge%20document.docx.pdf`).
It integrates:

- Groq LLaMA‑3.3‑70B‑Versatile for fast text generation (names, descriptions, posts)
- IBM Granite 4.0‑H‑350M via Hugging Face for the branding assistant
- An SDXL logo generation stub that produces prompts for an external image service

### 1. Project layout

- `backend/`
  - `main.py` – FastAPI app and endpoints
  - `ai_utils.py` – AI utility functions for Groq, IBM Granite, SDXL prompt stub
  - `config.py` – environment loading and model configuration
  - `requirements.txt` – backend dependencies
- `frontend/`
  - `index.html` – landing page
  - `branding.html` – multi‑tab branding workspace (Brand/Logo/Content/Design/Sentiment/Chat)
  - `styles.css` – shared styling
  - `app.js` – wiring to backend APIs

### 2. Backend setup (Windows / PowerShell)

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in `backend` (do **not** commit real keys):

```env
GROQ_API_KEY="your_groq_cloud_api_key"
GROQ_MODEL="llama-3.3-70b-versatile"
HF_API_KEY="your_huggingface_token"
IBM_MODEL="ibm-granite/granite-4.0-h-350m"
FRONTEND_ORIGINS="*"
```

Run the API:

```powershell
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000` with docs at `http://127.0.0.1:8000/docs`.

### 3. Frontend usage

You can open the frontend HTML directly in a browser:

- Open `frontend/index.html` for the landing page
- Click **Get Started** to go to `branding.html`

`app.js` expects the backend at `http://127.0.0.1:8000` (see `BACKEND_BASE`), and calls:

- `POST /brand/names` – Brand name generator
- `POST /logo/concept` – Logo prompt generator (SDXL stub)
- `POST /content/generate` – Marketing content
- `POST /design/system` – Design system suggestions
- `POST /sentiment/analyze` – Review analyzer
- `POST /chat/branding` – AI branding chat

If you serve `frontend/` through a static server, make sure CORS is configured correctly (see `FRONTEND_ORIGINS` in `config.py`).

