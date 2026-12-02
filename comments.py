from __future__ import annotations

import random
import re
import requests


def _topic_from_post(title: str, content: str) -> str:
    source = f"{title}. {content[:4000]}"
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{3,}", source)
    ignore = {"this", "that", "with", "from", "your", "have", "will", "when", "what", "which", "their", "about", "there", "these", "those", "into", "using", "used", "more", "than", "also", "some", "each", "such", "they", "them", "then", "very", "just", "like", "blog", "post", "article"}
    candidates = [word for word in words if word.lower() not in ignore]
    if candidates:
        return " ".join(candidates[:3])
    return title.strip() or "this topic"


def generate_comment(title: str, content: str, context: str = "", style: str = "Random") -> str:
    """Generate a conservative, editable comment using only supplied post context."""
    topic = _topic_from_post(title, content)
    context = " ".join((context or "").split()).strip()
    style = style or "Random"
    if style == "Random":
        style = random.choice(["Thoughtful", "Question", "Appreciative", "Practical", "Technical"])

    if style == "Question":
        base = f"The discussion of {topic} caught my attention. Which practical example or implementation approach would you recommend for readers who want to explore it further?"
    elif style == "Appreciative":
        base = f"Thank you for sharing this article about {topic}. The topic is worth exploring, and the structured explanation gives readers a useful starting point."
    elif style == "Practical":
        base = f"A practical walkthrough related to {topic} would be a valuable next step. It would help readers connect the concepts in this article with a real project."
    elif style == "Technical":
        base = f"The technical angle on {topic} is interesting. I would be keen to see a follow-up covering implementation choices, limitations and a small reproducible example."
    else:
        base = f"I found the article on {topic} interesting. It raises useful points and gives readers something to think about. A follow-up with practical examples could make the discussion even more actionable."

    if context:
        base += f" My additional thought: {context.rstrip('. \t\n')}."
    return base


def generate_ollama_comment(title: str, content: str, context: str = "", model: str = "llama3.2", endpoint: str = "http://localhost:11434") -> str:
    prompt = f"""Write one natural, respectful blog comment (2-4 sentences) about the article below.
Do not pretend you personally tested, bought, experienced, or verified anything.
Do not invent facts. Refer only to the article and optional reader notes. Avoid promotional links.
Article title: {title}
Article text excerpt: {content[:5000]}
Reader notes to incorporate: {context[:1500]}
Return only the comment text."""
    response = requests.post(
        endpoint.rstrip("/") + "/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=90,
    )
    response.raise_for_status()
    result = response.json().get("response", "").strip()
    if not result:
        raise RuntimeError("Ollama returned an empty comment.")
    return result
