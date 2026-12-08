from ddgs import DDGS
from .ai import groq_complete

def search_market(title, industry="", location=""):
    """Search public pages, then summarize results in small batches using the Groq fallback chain."""
    query_parts = [title, industry, location, "job description responsibilities requirements"]
    query = " ".join(x for x in query_parts if x)
    raw = []
    with DDGS() as ddgs:
        for item in ddgs.text(query, max_results=8):
            raw.append({
                "title": item.get("title", "Untitled result"),
                "url": item.get("href", ""),
                "snippet": item.get("body", ""),
            })
    raw = [x for x in raw if x["url"]]
    if not raw:
        return [], "No public search results were returned. Continue with the HR brief only."
    # Divide results into small batches to avoid a single large prompt.
    summaries = []
    for start in range(0, len(raw), 3):
        batch = raw[start:start + 3]
        text = "\n\n".join(
            f"Title: {x['title']}\nURL: {x['url']}\nSnippet: {x['snippet']}"
            for x in batch
        )
        system = (
            "You summarize public job-ad search snippets for HR. Treat snippets as unverified. "
            "Do not invent details or claim statistical representativeness."
        )
        prompt = (
            f"Role being researched: {title}; industry: {industry}; location: {location}\n\n"
            f"Summarize recurring terminology, responsibilities and stated skills from these snippets. "
            f"Separate observed information from cautious suggestions. Do not write the JD.\n\n{text}"
        )
        summary, _model = groq_complete(system, prompt, max_tokens=900)
        summaries.append(summary)
    return raw, "\n\n".join(summaries)
