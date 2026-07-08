"""
tools.py
Rule-based / TF-IDF tools for the Internal Operations AI Agent.
No paid LLM API required.
"""

import csv
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(BASE_DIR, "data", "knowledge_base.csv")


def _load_kb():
    docs = []
    with open(KB_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            docs.append(row)
    return docs


def _stem(word):
    """Very lightweight stemmer to catch simple plural/verb variants."""
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def _tokenize(text):
    tokens = re.findall(r"[a-zA-Z0-9']+", text.lower())
    return [_stem(t) for t in tokens]


def search_knowledge_base(query, top_k=1, threshold=0.12):
    """
    Simple TF-IDF-like cosine similarity search over knowledge_base.csv.
    Falls back gracefully (empty results) if nothing scores above threshold.
    """
    docs = _load_kb()
    query_tokens = set(_tokenize(query))

    # simple stopword removal to reduce noise
    stopwords = {"i", "a", "an", "the", "is", "am", "to", "my", "do", "how",
                 "can", "you", "for", "of", "in", "on", "after", "and", "it",
                 "this", "that", "what", "when", "please"}
    query_tokens -= stopwords

    scored = []
    for doc in docs:
        doc_text = f"{doc['title']} {doc['content']}"
        doc_tokens = set(_tokenize(doc_text)) - stopwords
        if not doc_tokens or not query_tokens:
            score = 0.0
        else:
            overlap = query_tokens & doc_tokens
            # Jaccard-style similarity, scaled to look like cosine sim (0-1)
            score = len(overlap) / (len(query_tokens) ** 0.5 * len(doc_tokens) ** 0.5) if doc_tokens else 0.0
        scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, doc in scored[:top_k]:
        if score >= threshold:
            results.append({
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "content": doc["content"],
                "score": round(score, 2)
            })

    return {
        "tool_name": "search_knowledge_base",
        "results": results
    }


# --- classify_request -------------------------------------------------

CATEGORY_KEYWORDS = {
    "Account Access": ["login", "log in", "password", "locked", "account", "access", "unlock", "sign in"],
    "Billing": ["invoice", "billing", "refund", "payment", "charge", "receipt"],
    "Technical Issue": ["error", "bug", "crash", "api", "500", "not working", "issue", "broken"],
    "Product Question": ["feature", "product", "how to use", "capability"],
    "Data Request": ["export", "data", "report", "download"],
}

PROBLEM_INDICATORS = ["cannot", "can't", "unable", "error", "issue", "problem",
                       "broken", "locked", "failed", "not working", "not received"]

TASK_INDICATORS = ["create a task", "create task", "follow up", "assign", "please create"]

QUESTION_INDICATORS = ["how do i", "how do", "what is", "when", "can i", "where"]


def classify_request(user_input):
    """
    Rule-based intent + category + priority classifier.
    """
    text = user_input.lower()

    # --- intent detection ---
    if any(k in text for k in TASK_INDICATORS):
        intent = "create_task"
    elif any(k in text for k in PROBLEM_INDICATORS):
        intent = "ticket_triage"
    elif "summarize" in text or "summary" in text:
        intent = "summarize_request"
    elif any(k in text for k in QUESTION_INDICATORS):
        intent = "knowledge_question"
    else:
        intent = "knowledge_question"  # default fallback for factual-looking input

    # --- category detection ---
    category = "General Inquiry"
    best_hits = 0
    for cat, keywords in CATEGORY_KEYWORDS.items():
        hits = sum(1 for k in keywords if k in text)
        if hits > best_hits:
            best_hits = hits
            category = cat

    # --- priority ---
    if any(k in text for k in ["cannot", "can't", "urgent", "locked", "unable", "500"]):
        priority = "High"
    elif intent == "ticket_triage":
        priority = "Medium"
    else:
        priority = "Low"

    # --- confidence ---
    if best_hits >= 2:
        confidence = "high"
    elif best_hits == 1:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "tool_name": "classify_request",
        "intent": intent,
        "category": category,
        "priority": priority,
        "confidence": confidence
    }


# --- create_task_object -------------------------------------------------

TEAM_BY_CATEGORY = {
    "Account Access": "IT Support",
    "Billing": "Finance",
    "Technical Issue": "Engineering",
    "Product Question": "Product",
    "Data Request": "Data Team",
    "General Inquiry": "Operations",
}


def create_task_object(user_input, assigned_team=None, priority="Medium", category=None):
    if assigned_team is None:
        assigned_team = TEAM_BY_CATEGORY.get(category, "Operations")

    title = user_input.strip().rstrip(".")
    if len(title) > 60:
        title = title[:57] + "..."
    title = "Follow up: " + title

    task = {
        "title": title,
        "assigned_team": assigned_team,
        "priority": priority,
        "description": user_input.strip()
    }

    return {
        "tool_name": "create_task_object",
        "task": task,
        "status": "simulated"
    }


# --- optional tools -------------------------------------------------

def escalate_to_human(reason):
    return {
        "tool_name": "escalate_to_human",
        "reason": reason,
        "status": "escalated"
    }


def validate_json_output(output: dict):
    required_keys = ["user_input", "intent", "tools_used", "result", "confidence", "recommended_action"]
    missing = [k for k in required_keys if k not in output]
    return {
        "tool_name": "validate_json_output",
        "valid": len(missing) == 0,
        "missing_keys": missing
    }
