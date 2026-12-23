import requests

from enkaz_ai import config

ZAMAN_ASIMI = 60


class SaglayiciHatasi(Exception):
    pass


class LLMSaglayici:
    ad = "temel"

    def uret(self, sistem: str, kullanici: str) -> str:
        raise NotImplementedError


class GeminiSaglayici(LLMSaglayici):
    ad = "gemini"

    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or config.GEMINI_API_KEY
        self.model = model or config.GEMINI_MODEL
        if not self.api_key:
            raise SaglayiciHatasi("GEMINI_API_KEY tanımlı değil (.env dosyasını kontrol edin).")

    def uret(self, sistem: str, kullanici: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        govde = {
            "systemInstruction": {"parts": [{"text": sistem}]},
            "contents": [{"role": "user", "parts": [{"text": kullanici}]}],
            "generationConfig": {"temperature": config.SICAKLIK, "responseMimeType": "application/json"},
        }
        yanit = requests.post(url, params={"key": self.api_key}, json=govde, timeout=ZAMAN_ASIMI)
        if yanit.status_code != 200:
            raise SaglayiciHatasi(f"Gemini hatası {yanit.status_code}: {yanit.text[:300]}")
        veri = yanit.json()
        try:
            return veri["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            raise SaglayiciHatasi(f"Gemini beklenmeyen yanıt: {str(veri)[:300]}")


class OpenAISaglayici(LLMSaglayici):
    ad = "openai"

    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or config.OPENAI_API_KEY
        self.model = model or config.OPENAI_MODEL
        if not self.api_key:
            raise SaglayiciHatasi("OPENAI_API_KEY tanımlı değil (.env dosyasını kontrol edin).")

    def uret(self, sistem: str, kullanici: str) -> str:
        yanit = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "temperature": config.SICAKLIK,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": sistem},
                    {"role": "user", "content": kullanici},
                ],
            },
            timeout=ZAMAN_ASIMI,
        )
        if yanit.status_code != 200:
            raise SaglayiciHatasi(f"OpenAI hatası {yanit.status_code}: {yanit.text[:300]}")
        return yanit.json()["choices"][0]["message"]["content"]


class AnthropicSaglayici(LLMSaglayici):
    ad = "claude"

    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or config.ANTHROPIC_API_KEY
        self.model = model or config.ANTHROPIC_MODEL
        if not self.api_key:
            raise SaglayiciHatasi("ANTHROPIC_API_KEY tanımlı değil (.env dosyasını kontrol edin).")

    def uret(self, sistem: str, kullanici: str) -> str:
        yanit = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 400,
                "temperature": config.SICAKLIK,
                "system": sistem,
                "messages": [{"role": "user", "content": kullanici}],
            },
            timeout=ZAMAN_ASIMI,
        )
        if yanit.status_code != 200:
            raise SaglayiciHatasi(f"Claude hatası {yanit.status_code}: {yanit.text[:300]}")
        return "".join(p.get("text", "") for p in yanit.json()["content"])


SAGLAYICILAR = {
    "gemini": GeminiSaglayici,
    "openai": OpenAISaglayici,
    "claude": AnthropicSaglayici,
}


def saglayici_olustur(ad: str) -> LLMSaglayici:
    ad = ad.lower()
    if ad not in SAGLAYICILAR:
        raise SaglayiciHatasi(f"Bilinmeyen sağlayıcı: {ad}. Seçenekler: {list(SAGLAYICILAR)} veya 'kural'.")
    return SAGLAYICILAR[ad]()
