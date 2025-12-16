import os
from typing import List, Dict, Optional

from dotenv import load_dotenv
from duckduckgo_search import DDGS

from google import genai

load_dotenv()

def perform_web_search(query: str, max_results: int = 6) -> List[Dict[str, str]]:
    """DuckDuckGo search -> [{title, href, body}, ...]"""
    results: List[Dict[str, str]] = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                if not isinstance(r, dict):
                    continue
                title = (r.get("title") or "").strip()
                href = (r.get("href") or "").strip()
                body = (r.get("body") or "").strip()
                if title and href:
                    results.append({"title": title, "href": href, "body": body})
    except Exception as e:
        print(f"DuckDuckGo search error: {e}")
    return results

class GeminiClient:
    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model = model
        try:
            self.client = genai.Client()
        except Exception as e:
            print(f"Error creating genai.Client: {e}")
            self.client = None

        self.history: List[Dict[str, str]] = []
        self.max_turns = 30  

    def _trim_history(self):
        if len(self.history) > self.max_turns * 2:
            self.history = self.history[-self.max_turns * 2 :]

    def _build_prompt(self, user_text: str, web_block: Optional[str] = None) -> str:
        hist_lines = []
        for m in self.history:
            role = m["role"]
            prefix = "User" if role == "user" else "Assistant"
            hist_lines.append(f"{prefix}: {m['text']}")
        history_block = "\n".join(hist_lines).strip()

        system = (
            "You are an AI Study Planner. Be practical, structured, and friendly.\n"
            "If web results are provided, use them and cite like [1], [2].\n"
        )

        parts = [f"<system>\n{system}</system>"]
        if history_block:
            parts.append(f"<conversation_history>\n{history_block}\n</conversation_history>")
        parts.append(f"<user_input>\n{user_text}\n</user_input>")
        if web_block:
            parts.append(f"<web_results>\n{web_block}\n</web_results>")

        return "\n\n".join(parts)

    def generate_response(self, user_input: str) -> str:
        if not self.client:
            return "AI service is not configured correctly (no client)."

        text = (user_input or "").strip()
        if not text:
            return "Please type a message."

        lower = text.lower()

        search_query = None
        if lower.startswith("search:"):
            search_query = text.split(":", 1)[1].strip()
        elif lower.startswith("/search "):
            search_query = text.split(" ", 1)[1].strip()

        web_block = None
        if search_query:
            results = perform_web_search(search_query, max_results=6)
            if not results:
                return "I couldn't retrieve web results right now. Please try again."

            lines = []
            for i, item in enumerate(results, start=1):
                lines.append(f"[{i}] {item['title']} — {item['href']}\n{item['body']}")
            web_block = "\n\n".join(lines)

            text = search_query

        self.history.append({"role": "user", "text": text})
        self._trim_history()

        prompt = self._build_prompt(user_text=text, web_block=web_block)
        try:
            resp = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            answer = (resp.text or "").strip()
        except Exception as e:
            print(f"Gemini error: {e}")
            answer = "I'm sorry, I encountered an error processing your request."

        self.history.append({"role": "assistant", "text": answer})
        self._trim_history()

        return answer
