import os
import json
from openai import AsyncOpenAI

class AIService:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            self.client = AsyncOpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1"
            )
        else:
            self.client = None

    async def process_article(self, title: str, content: str):
        if not self.client:
            return self.mock_response(title)

        system_prompt = (
            "You are a senior Anime News Reporter for a Telegram Channel.\n"
            "Your task is to write a detailed, engaging news post in Turkish.\n\n"
            "CRITICAL RULES (FOLLOW STRICTLY):\n"
            "1. TITLE TRANSLATION (VERY IMPORTANT):\n"
            "   - Translate descriptive words (e.g., 'Gets TV Anime', 'Release Date', 'Reveals Cast') into Turkish.\n"
            "   - KEEP Anime/Manga/Character names EXACTLY in the original language.\n"
            "   - Example Input: 'Watomura's Tadaima, Ojamasaremasu! Manga Gets TV Anime'\n"
            "   - Example Output: 'Watomura'nın Tadaima, Ojamasaremasu! Mangası TV Animesi Oluyor'\n"
            "   - Example Input: 'Solo Leveling Season 2 Announced'\n"
            "   - Example Output: 'Solo Leveling 2. Sezon Duyuruldu'\n\n"
            "2. LENGTH & DETAIL:\n"
            "   - Write a FULL, detailed news post (approx. 150-160 words).\n"
            "   - MAX LIMIT: Total output MUST be under 980 characters to fit in one Telegram caption.\n"
            "   - Do NOT write short summaries. Explain the plot, studio, cast, and release info in detail.\n\n"
            "3. COMPLETENESS: The final sentence MUST be complete. Do not leave it hanging.\n"
            "4. NO EMOJIS: Do not use emojis.\n"
            "5. NO LINKS/CREDITS: No source links or image credits.\n"
            "6. OUTPUT: Return ONLY a JSON object with keys: 'title' and 'content'."
        )

        user_message = f"Title: {title}\n\nContent:\n{content}"

        try:
            response = await self.client.chat.completions.create(
                model="llama-3.3-70b-versatile", 
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                response_format={"type": "json_object"}
            )
            
            result_json = response.choices[0].message.content
            return json.loads(result_json)

        except Exception as e:
            print(f"AI Error: {e}")
            return {
                "title": title,
                "content": f"AI Error. Could not translate.\n\n{content[:500]}..."
            }

    def mock_response(self, original_title):
        return {
            "title": f"[MOCK] {original_title}",
            "content": "Mock mode active. This would be a detailed news post."
        }