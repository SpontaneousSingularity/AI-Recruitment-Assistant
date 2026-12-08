import os
import time
from typing import Callable, Optional

from groq import Groq

DEFAULT_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

def _secret(name, default=None):
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return os.getenv(name, default)

def get_model_order():
    configured = _secret("GROQ_MODELS", None)
    if configured:
        if isinstance(configured, str):
            models = [x.strip() for x in configured.split(",") if x.strip()]
        else:
            models = list(configured)
        return models or DEFAULT_MODELS
    return DEFAULT_MODELS

def _client():
    key = _secret("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to Streamlit Secrets.")
    return Groq(api_key=key, timeout=90.0, max_retries=0)

def _is_retryable(exc):
    text = str(exc).lower()
    retry_terms = [
        "429", "rate limit", "too many requests", "503", "502", "500",
        "timeout", "timed out", "temporarily", "unavailable", "connection",
        "overloaded", "server error", "model_decommissioned", "not found"
    ]
    return any(term in text for term in retry_terms)

def groq_complete(system_prompt, user_prompt, max_tokens=2200, temperature=0.25):
    """Try configured Groq models in order; switch models on transient/provider/model failures."""
    client = _client()
    errors = []
    for model in get_model_order():
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_completion_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            if not content or not content.strip():
                raise RuntimeError(f"{model} returned an empty response.")
            return content.strip(), model
        except Exception as exc:
            errors.append(f"{model}: {exc}")
            # A model-specific failure should not block the rest of the chain.
            if _is_retryable(exc) or True:
                continue
    details = "\n".join(f"- {item}" for item in errors)
    raise RuntimeError("All configured Groq models failed. Details:\n" + details)

def _compact_req(req):
    fields = [
        ("Job title", "title"), ("Department", "department"), ("Location", "location"),
        ("Industry", "industry"), ("Experience", "experience"), ("Education", "education"),
        ("Employment type", "employment"), ("Salary range", "salary"),
        ("Essential requirements", "must_have"), ("Preferred skills", "preferred"),
        ("Known responsibilities", "responsibilities"), ("Company context", "company_context"),
    ]
    return "\n".join(f"{label}: {req.get(key) or 'Not specified'}" for label, key in fields)

def _call_section(req_text, research_notes, section, max_tokens=1500):
    system = (
        "You are a senior HR recruitment strategist and professional job-description writer. "
        "Write accurate, inclusive, clear content. Never invent company facts, salary, benefits, "
        "certifications, legal obligations or mandatory requirements. Clearly distinguish essential "
        "from preferred criteria. Do not add restrictive requirements unless supplied by HR."
    )
    user = f"""Hiring brief:
{req_text}

Relevant public research notes (may be empty; do not treat as verified facts):
{research_notes[:9000]}

Write only this JD section: {section}
Use practical, specific language. If information is missing, do not fabricate it."""
    return groq_complete(system, user, max_tokens=max_tokens)

def generate_jd_package(req, research_notes="", versions=3, progress_callback: Optional[Callable] = None):
    """Split JD generation into compact section calls; generate up to 3 positioning variants."""
    req_text = _compact_req(req)
    version_specs = [
        ("Balanced / standard", "balanced, professional and broad enough to attract qualified candidates"),
        ("Candidate-reach focused", "clear, accessible wording with essential criteria separated from trainable or preferred skills"),
        ("Detailed / technical", "more detailed role scope and technical responsibilities, without inventing requirements"),
    ][:max(1, min(int(versions), 3))]
    outputs = []
    model_used = []
    total = len(version_specs) * 3
    done = 0
    for idx, (label, positioning) in enumerate(version_specs, 1):
        sections = []
        for section in [
            f"Role overview and purpose. Positioning: {positioning}. Include title, department, location and role context.",
            "Key responsibilities. Organize duties into clear action-oriented bullet points. Do not invent duties beyond reasonable elaboration of the brief.",
            "Candidate profile: essential qualifications and skills, preferred skills, experience and a short equal-opportunity/inclusive closing statement. Do not add legal claims.",
        ]:
            text, model = _call_section(req_text, research_notes, section)
            sections.append(text)
            model_used.append(model)
            done += 1
            if progress_callback:
                progress_callback(min(0.95, done / total), f"Building {label}: section {done % 3 or 3} of 3")
        content = (
            f"# {req.get('title', 'Job Description')}\n\n"
            + "\n\n".join(sections)
            + ("\n\n**Compensation:** " + req["salary"] if req.get("salary") else "")
        )
        outputs.append({"label": label, "content": content})
    if progress_callback:
        progress_callback(1.0, "JD versions ready")
    # Most frequent/last successful model is useful for diagnostics.
    return {"versions": outputs, "model_used": ", ".join(dict.fromkeys(model_used))}

def optimize_reach(req, jd_text):
    system = (
        "You are an evidence-conscious recruitment sourcing strategist. Do not make hiring decisions. "
        "Never recommend removing a genuinely essential safety, statutory, licensing or job-critical requirement. "
        "Flag uncertainty and require HR approval for changes."
    )
    prompt = f"""Role: {req.get('title', 'Not specified')}

Job description:
{jd_text[:14000]}

Prepare a practical candidate-reach analysis with these headings:
1. Alternative job titles (group by close equivalents and adjacent titles)
2. Candidate search keywords and Boolean search strings
3. Essential vs preferred requirements (flag any criteria that may unnecessarily narrow the pool)
4. Transferable backgrounds / adjacent industries
5. Suggested wording changes to widen reach without lowering genuine job requirements
6. HR review checklist

For every proposed broadening, explain the trade-off and mark it as a suggestion requiring HR approval. Do not invent labour-market statistics."""
    result, model = groq_complete(system, prompt, max_tokens=3000)
    return result + f"\n\n---\n*Analysis model: `{model}`*"

def compare_jds(jd_a, jd_b):
    system = "You are an objective HR documentation analyst. Compare only the supplied text; do not assume missing facts."
    prompt = f"""Compare these two job descriptions.

JD A:
{jd_a[:12000]}

JD B:
{jd_b[:12000]}

Return:
- Executive summary
- Side-by-side differences in role scope, responsibilities, experience, education, skills and wording
- Requirements present in one but missing in the other
- Contradictions or ambiguities
- Which version is broader/narrower and why
- Suggested merged improvements, clearly marked for HR approval
Do not decide which candidate should be hired."""
    result, model = groq_complete(system, prompt, max_tokens=3000)
    return result + f"\n\n---\n*Comparison model: `{model}`*"

def test_groq_connection():
    result, model = groq_complete(
        "You are a connection test. Follow the user's exact instruction.",
        "Reply with exactly: Groq connection successful",
        max_tokens=40,
        temperature=0,
    )
    return {"model": model, "message": result}
