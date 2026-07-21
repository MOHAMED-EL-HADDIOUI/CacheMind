# Tutorial: Cache RAG Responses

Cache responses from your RAG pipeline to reduce costs.

## How RAG Caching Works

```
User Question
     │
     ▼
┌─────────────┐
│ CacheMind   │──── Cache HIT → Return cached
└──────┬──────┘
       │ Cache MISS
       ▼
┌─────────────┐
│ RAG Pipeline│
│ (Retrieval) │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ LLM Call    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Cache Store │
└──────┬──────┘
       │
       ▼
    Response
```

## Step 1: Setup

```bash
pip install cachemind langchain langchain-openai
```

## Step 2: Create RAG Chain

```python
from langchain_community.chat_models import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Point LangChain at CacheMind
llm = ChatOpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_your_key",
    model="gpt-4",
)

prompt = ChatPromptTemplate.from_template("""
Answer based on the context:

Context: {context}

Question: {question}

Answer:""")

chain = prompt | llm | StrOutputParser()
```

## Step 3: Use It

```python
# First call — cache miss
result1 = chain.invoke({
    "context": "CacheMind is an LLM caching gateway.",
    "question": "What is CacheMind?",
})

# Similar question — cache hit
result2 = chain.invoke({
    "context": "CacheMind is an LLM caching gateway.",
    "question": "Tell me about CacheMind",
})
```

## Step 4: Monitor

```python
import httpx

stats = httpx.get("http://localhost:8000/v1/cache/stats").json()
print(f"Hit rate: {stats['hit_rate']}%")
print(f"Tokens saved: {stats['tokens_saved']}")
```

## Tips

1. **Context matters**: Include context in your prompts for better caching
2. **Threshold tuning**: Lower threshold = more hits but more false positives
3. **Namespace by use case**: Use different namespaces for different RAG pipelines
4. **Monitor costs**: Check `/v1/analytics/summary` for savings

## Next Steps

- [Multi-Tenant Tutorial](multi-tenant-saas.md) — Isolated namespaces
- [Cost Optimization](cost-optimization.md) — Maximize savings
