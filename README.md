# AI Recruitment & Job Description Assistant (Groq)

A Streamlit HR workspace for drafting JDs, optional public market research, candidate-reach optimization, JD comparison, and Word/PDF export.

## Features
- Quick JD generation and research-assisted generation
- Up to three JD positioning versions: balanced, candidate-reach focused, detailed/technical
- Public job-market search with source links
- Candidate-reach review: alternate job titles, keywords, Boolean strings, adjacent backgrounds, potentially restrictive requirements
- Compare two JDs
- Edit output before download
- Word (.docx) and PDF export
- Groq model fallback chain
- Smaller sequential AI calls to reduce oversized prompts
- No database, no persistent JD history

## 1. Create a Groq API key
Create a key in the Groq console: https://console.groq.com/keys

## 2. Deploy to Streamlit Community Cloud
1. Create a GitHub repository. Make it private if your organization permits.
2. Upload the contents of this project ZIP to the repository root (not the ZIP file itself).
3. In Streamlit Community Cloud, create an app from that repository.
4. Main file path: `app.py`.
5. Open the app's Settings / Secrets and add the following:

```toml
GROQ_API_KEY = "your_actual_groq_api_key"
GROQ_MODELS = [
  "openai/gpt-oss-120b",
  "openai/gpt-oss-20b",
  "qwen/qwen3.8-27b",
  "llama-3.3-70b-versatile",
  "llama-3.1-8b-instant"
]
```

6. Deploy or reboot the app.

## 3. Restrict access to HR
In Streamlit Community Cloud, set app sharing to **Only specific people** (wording may vary) and invite only authorized HR users. Do not rely on an unlisted URL as access control. If your workspace plan does not offer private app access, do not publish confidential company information in this app.

## 4. Local run (optional)
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
Set `GROQ_API_KEY` in your environment, or create `.streamlit/secrets.toml` using `secrets_example.toml`.

## Fallback behavior
The app tries models in this order:
1. `openai/gpt-oss-120b`
2. `openai/gpt-oss-20b`
3. `qwen/qwen3.8-27b`
4. `llama-3.3-70b-versatile`
5. `llama-3.1-8b-instant`

Change the order in Streamlit Secrets using `GROQ_MODELS`. If a model is unavailable, rate-limited, times out, or returns an error, the next model is tried. The app reports all model failures if none succeeds. Model availability and limits are controlled by Groq and may change; check https://console.groq.com/docs/models.

## How processing is divided
- Market research retrieves up to eight public snippets.
- Research snippets are summarized in groups of three.
- JD generation makes separate calls for the overview, responsibilities, and candidate profile for each version.
- Candidate-reach analysis and JD comparison are separate tasks.
This reduces request size and isolates failures. It does not guarantee success if the Groq service/account is unavailable or all model limits are exhausted.

## Privacy and data handling
- No SQL/database, user account store, or permanent JD library is included.
- Streamlit session state holds the current generated JD during the active session.
- Streamlit hosting still processes application inputs; do not enter sensitive personal data or confidential information unless your organization's policies approve the hosting arrangement.
- Restrict access to authorized HR users and rotate API keys if exposed.

## HR governance
AI output is a draft. HR must review legal language, qualifications, compensation, essential criteria and final selection standards. The assistant must not silently remove essential requirements. Candidate-reach recommendations are suggestions for HR approval.
