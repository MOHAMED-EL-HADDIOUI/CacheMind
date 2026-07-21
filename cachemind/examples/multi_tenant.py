"""
Example 3: Multi-Tenant SaaS with CacheMind

Each tenant gets isolated cache namespaces.
"""
import openai

TENANTS = {
    "acme": {"api_key": "cm_acme_key", "model": "gpt-4"},
    "globex": {"api_key": "cm_globex_key", "model": "gpt-4o-mini"},
}


class TenantLLM:
    def __init__(self, tenant_id: str):
        config = TENANTS[tenant_id]
        self.client = openai.OpenAI(
            base_url="http://localhost:8000/v1",
            api_key=config["api_key"],
        )
        self.model = config["model"]
        self.tenant_id = tenant_id

    def chat(self, message: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are assistant for {self.tenant_id}."},
                {"role": "user", "content": message},
            ],
        )
        return response.choices[0].message.content


def main():
    # Acme Corp
    acme = TenantLLM("acme")
    print("Acme:", acme.chat("What is our return policy?"))

    # Globex Inc
    globex = TenantLLM("globex")
    print("Globex:", globex.chat("What is our return policy?"))

    # Check per-tenant stats
    import httpx
    for tenant_id in TENANTS:
        stats = httpx.get(
            f"http://localhost:8000/v1/cache/stats",
            params={"namespace": f"tenant_{tenant_id}"},
        ).json()
        print(f"\n{tenant_id} stats: {stats}")


if __name__ == "__main__":
    main()
