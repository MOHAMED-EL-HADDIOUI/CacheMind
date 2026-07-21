from __future__ import annotations

import asyncio
import random


class MockProvider:
    """Mock LLM provider for testing."""

    async def generate(self, messages, model: str = "") -> str:
        await asyncio.sleep(random.uniform(0.02, 0.08))
        last_user = ""
        for msg in reversed(messages):
            if hasattr(msg, "role") and msg.role == "user":
                last_user = msg.content
                break
            elif isinstance(msg, dict) and msg.get("role") == "user":
                last_user = msg.get("content", "")
                break
        return f"This is a mock response for: \"{last_user}\""
