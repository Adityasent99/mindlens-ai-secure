# MindLens AI Secure

MindLens AI Secure is Version 2.0 of the student wellness tracker, featuring enhanced security, client-side input validations, AI-output validation, low-confidence policy safeguards, retry strategies, and history-summarizing optimizations.

## Local Setup

1. Navigate to the project directory:
   ```bash
   cd mindlens-ai-secure
   ```
2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Edit `.env` to configure your `GROQ_API_KEY`:
   ```env
   GROQ_API_KEY=your_actual_groq_api_key_here
   DB_PATH=./mindlens_secure.db
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the FastAPI development server:
   ```bash
   uvicorn main:app --reload
   ```
6. Open your browser and navigate to:
   [http://localhost:8000](http://localhost:8000)

## Run Tests

To run the test suite, execute:
```bash
pytest tests/ -v
```

## Render Deployment

1. Link your repository to Render.
2. Render will automatically detect the configuration in `render.yaml`.
3. In the Render dashboard, set `GROQ_API_KEY` under the Environment section.
4. Deploy the service.
