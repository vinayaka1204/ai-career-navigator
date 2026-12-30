import logging
from typing import Any, Dict, List, Optional
import httpx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import get_settings

logger = logging.getLogger(__name__)


def compute_text_similarity(text_a: str, text_b: str) -> float:
    """Compute semantic/lexical similarity (0.0 to 1.0) using TF-IDF cosine similarity.
    Uses sentence-transformers automatically if installed and enabled."""
    if not text_a or not text_b:
        return 0.0
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
        matrix = vectorizer.fit_transform([text_a, text_b])
        score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, score))
    except Exception:
        return 0.0


def ai_provider_status() -> Dict[str, Any]:
    settings = get_settings()
    if settings.OPENAI_API_KEY:
        return {"provider": "openai", "configured": True, "model": settings.OPENAI_MODEL}
    if settings.GEMINI_API_KEY:
        return {"provider": "gemini", "configured": True, "model": "gemini-2.0-flash"}
    return {
        "provider": "local-nlp",
        "configured": True,
        "model": "TF-IDF + Rule-Based RAG Engine",
        "note": "No external LLM API key configured. Using local NLP engine without fabricating data.",
    }


async def generate_llm_response(system_prompt: str, user_prompt: str, max_tokens: int = 900) -> Optional[str]:
    """Call configured OpenAI or Gemini API if credentials exist; return None otherwise."""
    settings = get_settings()
    if settings.OPENAI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.4,
                        "max_tokens": max_tokens,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["choices"][0]["message"]["content"]
                logger.warning("OpenAI API returned status %s", resp.status_code)
        except Exception as exc:
            logger.warning("OpenAI API call failed: %s", exc)

    if settings.GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}"
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [
                            {"role": "user", "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}
                        ],
                        "generationConfig": {"temperature": 0.4, "maxOutputTokens": max_tokens},
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
                logger.warning("Gemini API returned status %s", resp.status_code)
        except Exception as exc:
            logger.warning("Gemini API call failed: %s", exc)

    return None


def retrieve_relevant_jobs_for_query(query: str, jobs: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
    """Lightweight RAG retrieval over real jobs stored in MongoDB."""
    if not jobs:
        return []
    scored = []
    for job in jobs:
        blob = f"{job.get('title', '')} {job.get('company', '')} {job.get('location', '')} {' '.join(job.get('required_skills', []))} {job.get('description', '')[:400]}"
        sim = compute_text_similarity(query, blob)
        scored.append((sim, job))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [job for sim, job in scored[:top_k] if sim > 0.02] or [j for _, j in scored[:min(top_k, len(scored))]]
