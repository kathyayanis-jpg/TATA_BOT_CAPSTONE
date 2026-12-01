import time
import mock_llm

HEADERS = {
    "Authorization": "Bearer local-mock-key",
    "Content-Type": "application/json",
}


def call_llm(system_prompt: str, messages: list[dict], max_tokens: int = 300, retries: int = 3) -> str:
    payload = {
        "model": "mock-tataplay-v1",
        "messages": [{"role": "system", "content": system_prompt}] + messages,
        "temperature": 0.0,
        "max_tokens": max_tokens,
    }

    for _ in range(retries):
        resp = mock_llm.post(mock_llm.URL, headers=HEADERS, json=payload)
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"]
        if resp.status_code == 429:
            time.sleep(0.05)
            continue
        raise RuntimeError(f"LLM Error {resp.status_code}: {resp.text}")

    raise RuntimeError("Rate limit retry failed.")