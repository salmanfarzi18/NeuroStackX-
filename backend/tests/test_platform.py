from datetime import datetime, timedelta
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.main import app
from app.models.models import Inventory, InventoryRegistrationLog, PasswordReset, Product, PublicInquiry, User
from app.services.warehouse_assistant import WarehouseQuery, query_warehouse

ORIGIN = {"Origin": "http://localhost:3000"}
LOGIN = {"username": "audit-staff", "password": "unit-test-only-secret"}


class PlatformTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
        )
        self.sessions = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
        with self.sessions.begin() as db:
            db.add(User(username=LOGIN["username"], email="staff@example.com", role="staff",
                        hashed_password=get_password_hash(LOGIN["password"])))

        def db_override():
            with self.sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_override
        self.client = TestClient(app, base_url="http://localhost:3000")

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def login(self):
        return self.client.post("/api/auth/session", headers=ORIGIN, json=LOGIN)

    def test_private_apis_require_authentication(self):
        for endpoint in ("/api/dashboard/summary", "/api/vision/status", "/api/enterprise/health"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 401)

    def test_browser_session_and_role(self):
        self.assertEqual(self.client.post("/api/auth/session", json=LOGIN).status_code, 403)
        self.assertEqual(self.client.post("/api/auth/session", headers=ORIGIN, json={
            **LOGIN, "password": "incorrect",
        }).status_code, 401)
        login = self.login()
        self.assertEqual(login.status_code, 200)
        self.assertIn("HttpOnly", login.headers["set-cookie"])
        self.assertNotIn("access_token", login.json())
        self.assertEqual(self.client.get("/api/auth/me").json()["role"], "staff")
        self.assertEqual(self.client.get("/api/products", follow_redirects=False).status_code, 200)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)
        self.assertEqual(self.client.post("/api/vision/train", headers=ORIGIN).status_code, 403)
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 403)
        self.assertEqual(self.client.post("/api/auth/logout", headers=ORIGIN).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_inquiry_persists_only_with_valid_form(self):
        body = {
            "purpose": "demo", "name": "Local Audit", "email": "audit@example.com",
            "organization": "Test warehouse", "message": "Request a warehouse platform walkthrough.",
        }
        self.assertEqual(self.client.post("/api/public/inquiries", json={**body, "consent": False}).status_code, 422)
        result = self.client.post("/api/public/inquiries", json={**body, "consent": True})
        self.assertEqual(result.status_code, 201)
        with self.sessions() as db:
            row = db.get(PublicInquiry, result.json()["reference"])
            self.assertEqual(row.purpose, "demo")
            self.assertEqual(db.query(PublicInquiry).count(), 1)

    def test_reset_is_single_use_and_revokes_sessions(self):
        self.assertEqual(self.login().status_code, 200)
        with patch("app.routers.auth.recovery_mail_configured", return_value=True), patch("app.routers.auth.send_password_reset") as send:
            response = self.client.post("/api/auth/recovery", headers=ORIGIN, json={"email": "staff@example.com"})
            self.assertEqual(response.status_code, 202)
            token = send.call_args.args[1]
        with self.sessions() as db:
            self.assertIsNone(db.get(PasswordReset, token))
        changed = {"token": token, "password": "changed-unit-test-secret"}
        self.assertEqual(self.client.post("/api/auth/reset", headers=ORIGIN, json=changed).status_code, 204)
        self.assertEqual(self.client.post("/api/auth/reset", headers=ORIGIN, json=changed).status_code, 400)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/session", headers=ORIGIN, json={
            **LOGIN, "password": changed["password"],
        }).status_code, 200)

    def test_assistant_queries_real_stock_and_reports_unavailable_without_model(self):
        with self.sessions.begin() as db:
            product = Product(name="Test item", sku="AUDIT-TEST", price=4)
            db.add(product)
            db.flush()
            db.add(Inventory(product_id=product.id, quantity_on_hand=2, reorder_point=5))
        with self.sessions() as db:
            row = query_warehouse(db, "low_stock", WarehouseQuery(search="audit-test", days=7))["rows"][0]
            self.assertEqual(row["quantity_on_hand"], 2)
        self.assertEqual(self.login().status_code, 200)
        result = self.client.post("/api/ai/chat", headers=ORIGIN, json={"message": "What inventory is low?"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["provider"], "Unavailable")
        self.assertEqual(result.json()["sources"], [])

    def test_model_tool_receives_database_values_and_reports_its_source(self):
        with self.sessions.begin() as db:
            product = Product(name="Camera batteries", sku="AUDIT-BATTERY", price=4)
            db.add(product)
            db.flush()
            db.add(Inventory(product_id=product.id, quantity_on_hand=2, reorder_point=5))
        self.assertEqual(self.login().status_code, 200)

        arguments = {"search": "battery", "days": 7}
        tool = SimpleNamespace(
            id="tool-audit", type="function",
            function=SimpleNamespace(name="search_products", arguments=json.dumps(arguments)),
            model_dump=lambda **_: {
                "id": "tool-audit", "type": "function",
                "function": {"name": "search_products", "arguments": json.dumps(arguments)},
            },
        )
        first = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(tool_calls=[tool]))])
        summary = SimpleNamespace(content="The battery SKU has 2 recorded units.")
        final = SimpleNamespace(choices=[SimpleNamespace(message=summary)])
        with patch("app.services.warehouse_assistant.LLMService") as service:
            provider = service.return_value
            provider.provider = "OPENAI"
            provider.model = "test-provider"
            completion = provider.client.return_value.chat.completions.create
            completion.side_effect = [first, final]
            result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "message": "How many of those are left?",
                "history": [{"role": "user", "content": "Look up batteries."}],
            })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["sources"], ["Product catalog and stock records"])
        self.assertEqual(result.json()["confidence_score"], None)
        history = completion.call_args_list[-1].kwargs["messages"]
        self.assertEqual(json.loads(history[-1]["content"])["rows"][0]["quantity_on_hand"], 2)

    def test_expired_sessions_are_rejected(self):
        from app.models.models import BrowserSession

        self.assertEqual(self.login().status_code, 200)
        with self.sessions.begin() as db:
            db.query(BrowserSession).update({"expires_at": datetime.now() - timedelta(days=1)})
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_stock_adjustment_is_bounded_and_audited(self):
        with self.sessions.begin() as db:
            product = Product(name="Stock audit", sku="AUDIT-STOCK", price=4)
            db.add(product)
            db.flush()
            product_id = product.id
            db.add(Inventory(product_id=product_id, quantity_on_hand=3, reorder_point=5))
        self.assertEqual(self.login().status_code, 200)
        endpoint = f"/api/inventory/{product_id}/adjust"
        result = self.client.post(endpoint, headers=ORIGIN, json={"quantity_change": -1})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["quantity_on_hand"], 2)
        self.assertEqual(self.client.post(endpoint, headers=ORIGIN, json={"quantity_change": -3}).status_code, 409)
        with self.sessions() as db:
            self.assertEqual(db.query(Inventory).one().quantity_on_hand, 2)
            self.assertEqual(db.query(InventoryRegistrationLog).one().performed_by, LOGIN["username"])
