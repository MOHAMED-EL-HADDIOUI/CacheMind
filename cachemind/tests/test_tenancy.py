from __future__ import annotations

import pytest

from app.tenancy import tenant_manager


class TestTenancy:
    def test_create_tenant(self):
        tenant = tenant_manager.create_tenant("Acme Corp")
        assert tenant.name == "Acme Corp"
        assert tenant.namespace == "tenant_acme_corp"
        assert tenant.active is True

    def test_get_tenant(self):
        tenant = tenant_manager.create_tenant("TestGet")
        found = tenant_manager.get_tenant(tenant.id)
        assert found is not None
        assert found.name == "TestGet"

    def test_get_by_namespace(self):
        tenant = tenant_manager.create_tenant("ByNamespace")
        found = tenant_manager.get_tenant_by_namespace(tenant.namespace)
        assert found is not None

    def test_list_tenants(self):
        count_before = len(tenant_manager.list_tenants())
        tenant_manager.create_tenant("ListTest")
        assert len(tenant_manager.list_tenants()) > count_before

    def test_deactivate_tenant(self):
        tenant = tenant_manager.create_tenant("Deactivate")
        assert tenant_manager.deactivate_tenant(tenant.id) is True
        found = tenant_manager.get_tenant(tenant.id)
        assert found.active is False

    def test_delete_tenant(self):
        tenant = tenant_manager.create_tenant("DeleteMe")
        assert tenant_manager.delete_tenant(tenant.id) is True
        assert tenant_manager.get_tenant(tenant.id) is None
