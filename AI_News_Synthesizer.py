# crypto_news_deepseek.py
import requests
import json
from datetime import datetime
import os

# --- CONFIG: Your DeepSeek setup ---
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
DEEPSEEK_TEXT_API = "https://api.deepseek.com/v1/chat/completions"
MODEL_NAME = "deepseek-coder"  # or "deepseek-rerank", whatever you're running

# --- 4 Free Crypto News APIs ---
APIs = [
    "https://api.coingecko.com/api/v3/news",
    "https://cryptopanic.com/api/v1/posts/?public=true&currencies=BTC,ETH&kind=news",
    "https://min-api.cryptocompare.com/data/v2/news/?lang=EN",
    "https://financialmodelingprep.com/api/v3/crypto-news?limit=5"
]

def ask_deepseek(prompt: str) -> str:
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY.startswith("sk-") == False:
        return "[ERROR: Invalid or missing API key]"

    # Block key leak
    if "sk-" in prompt:
        return "[BLOCKED: API key detected in prompt]"

    try:
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 100
        }
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        resp = requests.post(DEEPSEEK_TEXT_API, json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"[DeepSeek Error: {e}]"

def summarize_with_deepseek(text: str) -> str:
    # Remove any API keys, URLs, or garbage from input
    clean_text = text[:3000]
    if "sk-" in clean_text:
        clean_text = clean_text.split("sk-")[0]  # Cut off at key
    if "https://" in clean_text or "http://" in clean_text:
        clean_text = " ".join([part for part in clean_text.split() if not part.startswith(("http://", "https://"))])

    prompt = f"""
Summarize this crypto news in 1-2 short, clear sentences. Keep only key facts.

TEXT: {clean_text.strip()}

SUMMARY:
"""
    return ask_deepseek(prompt)

# --- Fetch & Summarize ---
all_news = []

for url in APIs:
    try:
        data = requests.get(url, timeout=15).json()
        items = (
            data.get("data", []) if "coingecko" in url else
            data.get("results", []) if "cryptopanic" in url else
            data.get("Data", []) if "cryptocompare" in url else
            data
        )
        for item in items[:10]:
            title = item.get("title", "No title")
            body = item.get("description") or item.get("body") or item.get("text") or ""
            url_link = item.get("url", "")

            if body.strip():
                summary = summarize_with_deepseek(body)
                all_news.append({
                    "title": title,
                    "summary": summary,
                    "source": url.split("/")[2].split(".")[-2],  # clean name
                    "url": url_link
                })
    except: pass

# --- Save clean JSON ---
result = {
    "generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "total": len(all_news),
    "articles": all_news[:10]
}

with open("crypto_news_deepseek.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print(f"Done. {len(all_news)} articles summarized with DeepSeek.")
print("Output: crypto_news_deepseek.json")