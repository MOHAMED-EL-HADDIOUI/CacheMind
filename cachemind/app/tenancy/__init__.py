from __future__ import annotations

import uuid

from app.models.schemas import Tenant


class TenantManager:
    """Multi-tenant namespace isolation manager."""

    def __init__(self) -> None:
        self._tenants: dict[str, Tenant] = {}

    def create_tenant(self, name: str) -> Tenant:
        tenant_id = str(uuid.uuid4())[:8]
        namespace = f"tenant_{name.lower().replace(' ', '_')}"
        tenant = Tenant(id=tenant_id, name=name, namespace=namespace)
        self._tenants[tenant_id] = tenant
        return tenant

    def get_tenant(self, tenant_id: str) -> Tenant | None:
        return self._tenants.get(tenant_id)

    def get_tenant_by_namespace(self, namespace: str) -> Tenant | None:
        for t in self._tenants.values():
            if t.namespace == namespace:
                return t
        return None

    def list_tenants(self) -> list[Tenant]:
        return list(self._tenants.values())

    def deactivate_tenant(self, tenant_id: str) -> bool:
        tenant = self._tenants.get(tenant_id)
        if tenant:
            tenant.active = False
            return True
        return False

    def delete_tenant(self, tenant_id: str) -> bool:
        return self._tenants.pop(tenant_id, None) is not None


tenant_manager = TenantManager()
