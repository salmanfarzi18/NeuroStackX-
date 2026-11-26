"""Exercise the real PostgreSQL driver against a disposable test database."""

import asyncio
import os
import sys
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal, engine
from app.core.security import get_password_hash
from app.main import app
from app.models.models import PublicInquiry, User
from app.warehouse_os.store import WarehouseStore, database_url


@unittest.skipUnless(os.getenv("NEUROSTACK_TEST_POSTGRES") == "1", "Disposable PostgreSQL required")
class ReleaseDatabaseTest(unittest.TestCase):
    def test_application_and_simulator_persist_in_postgres(self):
        self.assertEqual(engine.dialect.name, "postgresql")
        with SessionLocal.begin() as db:
            db.add(User(username="release-audit", email="release-audit@example.com",
                        role="admin", hashed_password=get_password_hash("test-only-database-audit")))

        origin = {"Origin": "http://localhost:3000"}
        with TestClient(app, base_url="http://localhost:3000") as client:
            self.assertEqual(client.get("/api/health").status_code, 200)
            self.assertEqual(client.get("/api/public/inquiries").status_code, 401)
            response = client.post("/api/public/inquiries", json={
                "purpose": "demo", "name": "Release audit", "email": "release-audit@example.com",
                "message": "Checking the configured PostgreSQL connection.", "consent": True,
            })
            self.assertEqual(response.status_code, 201)
            reference = response.json()["reference"]
            response = client.post("/api/auth/session", headers=origin, json={
                "username": "release-audit", "password": "test-only-database-audit",
            })
            self.assertEqual(response.status_code, 200)
            self.assertEqual(client.get("/api/public/inquiries").headers["Cache-Control"], "private, no-store")
        engine.dispose()
        with SessionLocal() as db:
            self.assertEqual(db.scalar(select(PublicInquiry.name).filter_by(reference=reference)), "Release audit")
        loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
        asyncio.run(self.verify_simulator(reference), loop_factory=loop_factory)

    async def verify_simulator(self, reference):
        store = WarehouseStore(database_url(), catalog_loader=lambda: ({}, {}))
        try:
            self.assertEqual(store.engine.dialect.name, "postgresql")
            def add_marker(state, _):
                state["release_audit_marker"] = reference
                return None, True
            await store.update(add_marker)
        finally:
            await store.engine.dispose()
        reopened = WarehouseStore(database_url(), catalog_loader=lambda: ({}, {}))
        try:
            self.assertEqual((await reopened.read())["release_audit_marker"], reference)
        finally:
            await reopened.engine.dispose()
        engine.dispose()
