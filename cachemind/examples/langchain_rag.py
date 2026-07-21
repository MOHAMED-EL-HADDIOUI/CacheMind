"""
Example 2: LangChain RAG with CacheMind

Build a RAG pipeline where repeated questions are cached.
"""
from langchain_community.chat_models import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough


def create_rag_chain():
    # Use CacheMind as the LLM backend
    llm = ChatOpenAI(
        base_url="http://localhost:8000/v1",
        api_key="cm_your_api_key",
        model="gpt-4",
        temperature=0.7,
    )

    prompt = ChatPromptTemplate.from_template(
        """Answer the question based on the context below.

Context: {context}

Question: {question}

Answer:"""
    )

    chain = prompt | llm | StrOutputParser()
    return chain


def main():
    chain = create_rag_chain()

    # First call — cache miss
    result1 = chain.invoke({
        "context": "CacheMind is an LLM gateway with semantic caching.",
        "question": "What is CacheMind?",
    })
    print(f"Response 1: {result1}")

    # Similar question — should hit cache
    result2 = chain.invoke({
        "context": "CacheMind is an LLM gateway with semantic caching.",
        "question": "Tell me about CacheMind",
    })
    print(f"Response 2: {result2}")

    # Check stats
    import httpx
    stats = httpx.get("http://localhost:8000/v1/cache/stats").json()
    print(f"\nCache Stats: {stats}")


if __name__ == "__main__":
    main()
