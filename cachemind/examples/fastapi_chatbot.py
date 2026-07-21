"""
Example 1: FastAPI Chatbot with CacheMind

A simple chatbot that uses CacheMind as a caching layer.
All semantically similar questions return cached responses.
"""
import openai
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Cached Chatbot")

# Point OpenAI client at CacheMind
client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_your_api_key",
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    cached: bool = False


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": req.message},
        ],
    )
    return ChatResponse(response=response.choices[0].message.content)


@app.get("/health")
async def health():
    import httpx
    stats = httpx.get("http://localhost:8000/v1/cache/stats").json()
    return {"status": "ok", "cache_hit_rate": stats.get("hit_rate", 0)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
