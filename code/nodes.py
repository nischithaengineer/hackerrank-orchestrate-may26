import os
import json
import re
import time
from groq import Groq
from config import LLM_MODEL
from dotenv import load_dotenv
load_dotenv()


# ---- GROQ SETUP ----
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is not set")

client = Groq(api_key=api_key)


# ---- SAFE CALL (handles rate limit) ----
def safe_groq_call(func, max_retries=3):
    for i in range(max_retries):
        try:
            return func()
        except Exception as e:
            if "rate_limit" in str(e).lower():
                wait = 2 + i * 2
                print(f"Rate limit hit, retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise e
    raise Exception("Max retries exceeded")


# ---- JSON PARSER ----
def extract_json(text):
    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return {}


# ---- 1. PREPROCESS ----
def preprocess_node(state):
    state["text"] = (state.get("text", "") or "").strip().lower()
    return state


# ---- 2. CLASSIFICATION ----
def classify_node(state):
    text = state["text"]

    prompt = f"""
You are a strict classifier.

Return ONLY JSON.

Ticket:
{text}

JSON:
{{
  "request_type": "product_issue | feature_request | bug | invalid",
  "product_area": "HackerRank | Claude | Visa | General",
  "risk_level": "low | medium | high"
}}
"""

    res = safe_groq_call(lambda: client.chat.completions.create(
        model=LLM_MODEL,
        temperature=0,
        messages=[{"role": "user", "content": prompt}]
    ))

    parsed = extract_json(res.choices[0].message.content)

    # ---- RULE-BASED FALLBACK (CRITICAL FIX) ----
    if not parsed or "request_type" not in parsed:
        if any(k in text for k in ["card", "payment", "transaction"]):
            parsed = {
                "request_type": "product_issue",
                "product_area": "Visa",
                "risk_level": "high"
            }

        elif any(k in text for k in ["test", "coding", "hackerrank"]):
            parsed = {
                "request_type": "product_issue",
                "product_area": "HackerRank",
                "risk_level": "medium"
            }

        elif any(k in text for k in ["api", "claude", "model"]):
            parsed = {
                "request_type": "product_issue",
                "product_area": "Claude",
                "risk_level": "medium"
            }

        else:
            parsed = {
                "request_type": "product_issue",
                "product_area": "General",
                "risk_level": "low"
            }

    state["request_type"] = parsed.get("request_type", "product_issue")
    state["product_area"] = parsed.get("product_area", "General")
    state["risk_level"] = parsed.get("risk_level", "low")

    return state


# ---- 3. RETRIEVAL ----
def retrieve_node(state, retriever):
    docs, scores = retriever.search(state["text"])
    state["retrieved_docs"] = docs
    state["scores"] = scores.tolist()
    return state


# ---- 4. DECISION ----
def decision_node(state):
    text = state["text"]

    # High-risk → escalate
    if any(k in text for k in [
        "fraud", "unauthorized", "stolen",
        "charged twice", "double charge"
    ]):
        state["decision"] = "escalated"
        return state

    # Login/account issues → escalate
    if any(k in text for k in [
        "cannot login", "account locked", "reset password"
    ]):
        state["decision"] = "escalated"
        return state

    # Invalid → escalate (IMPORTANT FIX)
    if state["request_type"] == "invalid":
        state["decision"] = "escalated"
        return state

    # Low similarity → escalate
    if state.get("scores") and min(state["scores"]) > 1.5:
        state["decision"] = "escalated"
        return state

    state["decision"] = "replied"
    return state


# ---- 5. GENERATION ----
def generate_node(state):

    if state["decision"] == "escalated":
        state["response"] = "This issue requires human support. Please contact official support."
        return state

    context = "\n\n".join(state["retrieved_docs"])

    prompt = f"""
You are a support assistant.

Use ONLY the context below.

If answer not found, say:
"I do not have enough information to assist with this request."

Do NOT hallucinate.

Context:
{context}

Query:
{state['text']}
"""

    res = safe_groq_call(lambda: client.chat.completions.create(
        model=LLM_MODEL,
        temperature=0,
        messages=[{"role": "user", "content": prompt}]
    ))

    response = res.choices[0].message.content.strip()

    # ---- SAFETY FILTER ----
    if "contest name" in response.lower():
        response = "I do not have enough information to assist with this request."

    state["response"] = response
    return state


# ---- 6. FINALIZE ----
def finalize_node(state):
    state["justification"] = (
        f"Type={state['request_type']}, "
        f"Risk={state['risk_level']}, "
        f"Decision={state['decision']}"
    )
    return state