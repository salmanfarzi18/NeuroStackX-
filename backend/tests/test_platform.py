from datetime import datetime, timedelta
import json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.main import app
from app.models.models import Expense, Forecast, Inventory, InventoryRegistrationLog, PasswordReset, Product, ProductBatch, PublicInquiry, RackProduct, Sale, Supplier, User, WarehouseIncident, WarehouseRack
from app.routers.auth import TELEMETRY_PROTOCOL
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
        self.client = TestClient(app, base_url="http://localhost:3000", client=(f"test-{self._testMethodName}", 50000))

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def login(self):
        return self.client.post("/api/auth/session", headers=ORIGIN, json=LOGIN)

    def test_executive_brain_reviews_a_completed_simulation(self):
        root = "/api/v1/executive-brain"
        with self.sessions.begin() as db:
            db.query(User).filter_by(username=LOGIN["username"]).one().role = "manager"
        with patch("app.main.settings.ENABLE_BACKGROUND_JOBS", False), self.client:
            self.assertEqual(self.login().status_code, 200)
            created = self.client.post(root + "/plan", headers=ORIGIN, json={"goal_text": "Reduce expiry"})
            self.assertEqual(created.status_code, 201, created.text)
            plan = created.json()
            self.assertTrue(plan["validation"]["passed"])

            run = self.client.post(root + "/execute/" + plan["goal_id"], headers=ORIGIN)
            self.assertEqual(run.status_code, 200, run.text)
            execution_id = run.json()["execution_id"]
            for _ in range(10):
                execution = self.client.get(root + "/execution/" + execution_id).json()
                if execution["status"] != "running":
                    break
            self.assertEqual(execution["status"], "completed")
            self.assertEqual(execution["aggregated_results"]["total_tasks_executed"], plan["total_tasks"])

            reflection = self.client.post(root + "/reflection", headers=ORIGIN, json={"execution_id": execution_id})
            self.assertEqual(reflection.status_code, 201, reflection.text)
            saved = self.client.get(root + "/reflection/" + execution_id)
            self.assertEqual(saved.status_code, 200)
            self.assertEqual(saved.json()["reflection_id"], reflection.json()["reflection_id"])

    def test_private_apis_require_authentication(self):
        for endpoint in ("/api/dashboard/summary", "/api/vision/status", "/api/enterprise/health"):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 401)

    def test_telemetry_ticket_is_origin_checked_and_revoked_with_session(self):
        self.assertEqual(self.client.post("/api/auth/socket-ticket", headers=ORIGIN).status_code, 401)
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.client.post("/api/auth/socket-ticket").status_code, 403)
        result = self.client.post("/api/auth/socket-ticket", headers=ORIGIN)
        self.assertEqual(result.status_code, 200)
        ticket = result.json()["ticket"]
        session_cookie = f"neurostack_session={self.client.cookies['neurostack_session']}"
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {ticket}"}).status_code, 401)
        with self.client.websocket_connect("/api/iot/ws", headers=ORIGIN, subprotocols=[TELEMETRY_PROTOCOL, ticket]) as socket:
            self.assertEqual(socket.accepted_subprotocol, TELEMETRY_PROTOCOL)
            socket.send_text("ping")
            self.assertEqual(socket.receive_text(), "pong")
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect("/api/iot/ws", subprotocols=[TELEMETRY_PROTOCOL, ticket]):
                self.fail("The socket accepted a request without an allowed origin.")
        self.assertEqual(self.client.post("/api/auth/logout", headers={**ORIGIN, "Cookie": session_cookie}).status_code, 204)
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect("/api/iot/ws", headers=ORIGIN, subprotocols=[TELEMETRY_PROTOCOL, ticket]):
                self.fail("The socket accepted a revoked session.")

    def test_agent_statistics_are_empty_before_the_first_run(self):
        self.assertEqual(self.login().status_code, 200)
        for endpoint in (
            "/api/expiry-agent/statistics",
            "/api/agents/fast-moving/statistics",
            "/api/promotion-agent/statistics",
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 200)
                self.assertIsNone(response.json())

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

    def test_assistant_queries_real_stock_without_model(self):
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
        self.assertEqual(result.json()["provider"], "Warehouse records")
        self.assertEqual(result.json()["sources"], ["Inventory records"])
        self.assertIn("2 on hand", result.json()["text"])

    def test_assistant_combines_stock_expiry_and_forecast_for_follow_up(self):
        from datetime import timezone

        today = datetime.now(timezone.utc).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
        with self.sessions.begin() as db:
            supplier = Supplier(name="Audit supplier")
            product = Product(name="Jim Jam biscuits", sku="JIM-001", price=4)
            db.add_all([supplier, product])
            db.flush()
            db.add(Inventory(product_id=product.id, quantity_on_hand=48))
            db.add(ProductBatch(product_id=product.id, supplier_id=supplier.id, barcode="audit",
                                batch_number="AUDIT-JIM-1", quantity=12, remaining_quantity=12,
                                manufacturing_date=today - timedelta(days=5), expiry_date=today + timedelta(days=2)))
            db.add(Forecast(product_id=product.id, forecast_date=today, forecasted_quantity=90,
                            created_at=today - timedelta(days=1)))
            for offset in range(7):
                db.add(Forecast(product_id=product.id, forecast_date=today + timedelta(days=offset), forecasted_quantity=5,
                                created_at=today))

        self.assertEqual(self.login().status_code, 200)
        question = "How many jimjam packs do we have, when does it expire, and what's the demand for the next 7 days?"
        result = self.client.post("/api/ai/chat", headers=ORIGIN, json={"message": question}).json()
        self.assertEqual(result["sources"], ["Product catalog", "Inventory records", "Batch expiry records", "Stored demand forecasts"])
        self.assertIn("48 units on hand", result["text"])
        self.assertIn("12 units · batch AUDIT-JIM-1", result["text"])
        self.assertIn("35 units over 7 days", result["text"])
        inline_window = "How many Jim Jam biscuits are in stock, when do they expire, and what's the 5-day demand?"
        inline_result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "message": inline_window, "mode": "warehouse",
        }).json()
        self.assertEqual(inline_result["sources"], result["sources"])
        self.assertIn("25 units over 5 days", inline_result["text"])
        detail = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "message": "Explain it in detail", "mode": "warehouse",
            "history": [{"role": "user", "content": inline_window}, {"role": "assistant", "content": inline_result["text"]}],
        }).json()
        self.assertIn("Jim Jam biscuits", detail["text"])
        follow_up = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "message": "Will the first batch sell before it expires?",
            "history": [{"role": "user", "content": question}, {"role": "assistant", "content": result["text"]}],
        }).json()
        self.assertIn("10 units over 2 days", follow_up["text"])
        self.assertIn("falls short of the 12 units", follow_up["text"])
        missing = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "message": "What is the demand for Jim Jam for the next 14 days?",
        }).json()
        self.assertIn("7 of 14 days", missing["text"])
        self.assertIn("remaining days have no forecast", missing["text"])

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

    def test_warehouse_demand_and_clarification_after_inventory_summary(self):
        from datetime import timezone

        today = datetime.now(timezone.utc).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
        with self.sessions.begin() as db:
            first = Product(name="Demo first", sku="AUDIT-FIRST", price=4)
            second = Product(name="Demo second", sku="AUDIT-SECOND", price=8)
            db.add_all([first, second])
            db.flush()
            db.add_all([
                Forecast(product_id=first.id, forecast_date=today, forecasted_quantity=90, created_at=today - timedelta(days=1)),
                Forecast(product_id=first.id, forecast_date=today, forecasted_quantity=4, created_at=today),
                Forecast(product_id=second.id, forecast_date=today, forecasted_quantity=6, created_at=today),
            ])
        self.assertEqual(self.login().status_code, 200)
        history = [{"role": "user", "content": "Give me an executive summary of warehouse stock."}]
        question = "i need to know my demand"
        result = self.client.post("/api/ai/chat", headers=ORIGIN, json={"message": question, "history": history}).json()
        self.assertIn("10 units.", result["text"])
        self.assertIn("partial forecast", result["text"])
        history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": result["text"]}])
        followup = self.client.post("/api/ai/chat", headers=ORIGIN, json={"message": "i didn't get", "history": history}).json()
        self.assertIn("10 units may sell", followup["text"])
        self.assertEqual(followup["sources"], ["Stored demand forecasts"])

    def test_general_question_reaches_configured_local_model(self):
        self.assertEqual(self.login().status_code, 200)
        with patch("app.services.warehouse_assistant.LLMService") as service:
            provider = service.return_value
            provider.provider = "LOCAL"
            provider.model = "test-model"
            provider.local_chat.return_value = "Plants use sunlight to make sugars."
            result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "message": "How does photosynthesis work?",
            }).json()
        self.assertEqual(result["text"], "Plants use sunlight to make sugars.")
        self.assertEqual(result["provider"], "Local AI · test-model")
        self.assertEqual(provider.local_chat.call_args.args[0][-1]["content"], "How does photosynthesis work?")

    def test_warehouse_product_follow_up_uses_records(self):
        with self.sessions.begin() as db:
            rice = Product(name="Rice (10kg Bag)", sku="RICE-1", price=4)
            db.add(rice)
            db.flush()
            db.add(Inventory(product_id=rice.id, quantity_on_hand=2, reorder_point=20))
        self.assertEqual(self.login().status_code, 200)
        with patch("app.services.warehouse_assistant.LLMService") as provider:
            result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "warehouse", "message": "rice",
                "history": [{"role": "user", "content": "Which stock is low?"}],
            }).json()
        self.assertIn("Rice (10kg Bag)", result["text"])
        self.assertIn("2 units on hand", result["text"])
        provider.assert_not_called()

    def test_gemini_sends_only_general_chat(self):
        self.assertEqual(self.login().status_code, 200)
        with patch.dict("os.environ", {"GEMINI_API_KEY": "unit-test-placeholder",
                                       "NEUROSTACK_GEMINI_ENABLED": "true",
                                       "GEMINI_MODEL": "gemini-3.1-flash-lite"}), patch("app.services.gemini_chat.requests.post") as send:
            client = send.return_value
            client.ok = True
            client.is_redirect = False
            client.status_code = 200
            client.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Plants use sunlight."}]}}]}
            result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "general", "message": "How does photosynthesis work?",
                "history": [{"role": "user", "content": "Show our sales"}, {"role": "user", "content": "I have a science question."}],
            }).json()
            self.assertEqual(result["provider"], "Gemini · gemini-3.1-flash-lite")
            self.assertNotIn("our sales", json.dumps(send.call_args.kwargs["json"]))
            self.assertIn("photosynthesis", json.dumps(send.call_args.kwargs["json"]))
            self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "general", "message": "i need to finacial document last 2 months",
            })
            redirected = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "general", "message": "Give me an executive summary of warehouse stock.",
            }).json()
            self.assertEqual(redirected["route"], "warehouse")
            self.assertEqual(redirected["sources"], [])
            for question in ("How many bags of Rice are left?", "When does Rice expire?", "What if I add 20 units of Rice?", "Order Rice"):
                with self.subTest(question=question):
                    routed = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                        "mode": "general", "message": question,
                    }).json()
                    self.assertEqual(routed["route"], "warehouse")
            send.assert_called_once()
            ordinary = self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "general", "message": "What if I add 20 words to my email?",
            }).json()
            self.assertIsNone(ordinary["route"])
            self.assertEqual(ordinary["provider"], "Gemini · gemini-3.1-flash-lite")

    def test_warehouse_diagnosis_prioritizes_records_and_preserves_context(self):
        from datetime import timezone

        today = datetime.now(timezone.utc).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
        with self.sessions.begin() as db:
            supplier = Supplier(name="Audit supplier")
            rice = Product(name="Rice", sku="AUDIT-RICE", price=5)
            oil = Product(name="Oil", sku="AUDIT-OIL", price=5)
            db.add_all([supplier, rice, oil])
            db.flush()
            db.add(Inventory(product_id=rice.id, quantity_on_hand=2, reorder_point=20))
            db.add(ProductBatch(product_id=oil.id, supplier_id=supplier.id, barcode="audit",
                                batch_number="OLD-OIL", quantity=3, remaining_quantity=3,
                                manufacturing_date=today - timedelta(days=5), expiry_date=today - timedelta(days=1)))
            db.add(WarehouseIncident(product_id=oil.id, incident_type="Damaged pallet", severity="Critical",
                                     description="Operator reported damage.", recommended_action="Inspect the pallet."))
            for offset in range(7):
                db.add(Forecast(product_id=rice.id, forecast_date=today + timedelta(days=offset), forecasted_quantity=1))

        self.assertEqual(self.login().status_code, 200)
        question = "Give me an executive summary of warehouse stock."
        history = [{"role": "user", "content": question}]
        result = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "mode": "warehouse", "message": "i need in detailed", "history": history,
        }).json()
        self.assertIn("18 below threshold", result["text"])
        self.assertIn("OLD-OIL", result["text"])
        self.assertIn("7 forecast units vs 2 unreserved on hand", result["text"])
        self.assertIn("Complete 7-day forecast and stock records for 1 of 2.", result["text"])
        self.assertLess(result["text"].index("Active incidents"), result["text"].index("Expiry risk"))
        self.assertEqual(set(result["actions"]), {"inventory", "recommendations", "expiry", "forecasts", "incidents"})

        product = self.client.post("/api/ai/chat", headers=ORIGIN, json={
            "mode": "warehouse", "message": "what should i do next?",
            "history": [{"role": "user", "content": "How much rice is in stock?"}],
        }).json()
        self.assertIn("Rice (AUDIT-RICE) diagnosis", product["text"])
        self.assertNotIn("OLD-OIL", product["text"])
        with self.sessions() as db:
            self.assertEqual(db.query(Inventory).one().quantity_on_hand, 2)

    def test_operator_scenarios_and_action_guidance_are_read_only(self):
        with self.sessions.begin() as db:
            rice = Product(name="Rice (10kg Bag)", sku="AUDIT-RICE", price=5)
            db.add(rice)
            db.flush()
            db.add(Inventory(product_id=rice.id, warehouse_id=1, quantity_on_hand=2, reorder_point=20,
                             reserved_quantity=1))
        self.assertEqual(self.login().status_code, 200)

        def ask(message, history=None):
            return self.client.post("/api/ai/chat", headers=ORIGIN, json={
                "mode": "warehouse", "message": message, "history": history or [],
            }).json()

        self.assertIn("2 units on hand", ask("How many bags of Rice are left?")["text"])
        explanation = ask("Why?", [{"role": "user", "content": "Which stock is low?"},
                                   {"role": "user", "content": "Rice"}])
        self.assertIn("Rice (10kg Bag) (AUDIT-RICE) diagnosis", explanation["text"])
        self.assertIn("18 below threshold", explanation["text"])
        review = ask("Order Rice")
        self.assertIn("Replenishment review", review["text"])
        self.assertIn("recommendations", review["actions"])
        self.assertIn("outside the allowed stock range", ask("What if I remove 3 units of Rice?")["text"])

        preview = ask("What if I add 20 units of Rice?")
        self.assertIn("2 → 22 units", preview["text"])
        self.assertIn("Projected unreserved stock: 21", preview["text"])
        self.assertIn("2 units above the reorder point", preview["text"])
        with self.sessions.begin() as db:
            first = db.query(Inventory).one()
            self.assertEqual(first.quantity_on_hand, 2)
            self.assertEqual(db.query(InventoryRegistrationLog).count(), 0)
            db.add(Inventory(product_id=first.product_id, warehouse_id=2, quantity_on_hand=7, reorder_point=15))
        self.assertIn("multiple stock records", ask("What if I receive 20 units of Rice?")["text"])
        self.assertIn("7 → 27 units", ask("What if I receive 20 units of Rice at warehouse 2?")["text"])

    def test_financial_report_range_and_role(self):
        body = {"report_type": "Financial", "file_format": "CSV", "start_date": "2025-09-01", "end_date": "2025-10-31"}
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.client.post("/api/ai/generate-report", headers=ORIGIN, json=body).status_code, 403)
        with self.sessions.begin() as db:
            db.query(User).update({"role": "admin"})
            product = Product(name="Report product", sku="FIN-1", price=10)
            db.add(product)
            db.flush()
            db.add(Sale(product_id=product.id, quantity=10, unit_price=10, total_price=100,
                        sale_date=datetime(2025, 10, 31, 23, 59)))
            db.add(Expense(category="Test", amount=40, expense_date=datetime(2025, 9, 1)))
            db.add(Expense(category="Outside range", amount=100, expense_date=datetime(2025, 11, 1)))
        self.assertEqual(self.client.post("/api/ai/generate-report", headers=ORIGIN, json={
            **body, "end_date": "2025-08-01",
        }).status_code, 422)
        from app.services.reporting_engine import ReportingEngine

        def use_test_directory(engine, db):
            engine.db = db
            engine.reports_dir = directory

        with TemporaryDirectory() as directory, patch.object(ReportingEngine, "__init__", use_test_directory):
            report = self.client.post("/api/ai/generate-report", headers=ORIGIN, json=body)
            self.assertEqual(report.status_code, 200)
            export = self.client.get(f"/api/ai/reports/download/{report.json()['id']}")
            self.assertIn("Recorded sales (INR),100.00", export.text)
            self.assertIn("Recorded expenses (INR),40.00", export.text)
            self.assertIn("Sales less recorded expenses (INR),60.00", export.text)
            pdf = self.client.post("/api/ai/generate-report", headers=ORIGIN, json={**body, "file_format": "PDF"})
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(self.client.get(f"/api/ai/reports/download/{pdf.json()['id']}").content.startswith(b"%PDF"))

    def test_expired_sessions_are_rejected(self):
        from app.models.models import BrowserSession

        self.assertEqual(self.login().status_code, 200)
        with self.sessions.begin() as db:
            db.query(BrowserSession).update({"expires_at": datetime.now() - timedelta(days=1)})
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_sale_picks_eligible_batches_and_rolls_back_insufficient_stock(self):
        from datetime import timezone

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.sessions.begin() as db:
            db.query(User).filter_by(username=LOGIN["username"]).one().role = "manager"
            supplier = Supplier(name="Batch test supplier")
            product = Product(name="Test curd", sku="CURD-TEST", price=52)
            rack = WarehouseRack(rack_code="B3", rack_name="Chilled", zone="CHILLED", current_utilization=10)
            db.add_all([supplier, product, rack])
            db.flush()
            product_id = product.id
            db.add(Inventory(product_id=product_id, quantity_on_hand=10, reserved_quantity=1))
            for batch_number, days, units in (("expired", -2, 4), ("earliest", 1, 2), ("later", 4, 4)):
                batch = ProductBatch(product_id=product_id, supplier_id=supplier.id, barcode="fixture",
                                     batch_number=batch_number, quantity=units, remaining_quantity=units,
                                     manufacturing_date=now - timedelta(days=8), expiry_date=now + timedelta(days=days))
                db.add(RackProduct(rack=rack, product=product, batch=batch, quantity=units))
        self.assertEqual(self.login().status_code, 200)
        body = {"product_id": product_id, "quantity": 3}
        self.assertEqual(self.client.post("/api/sales", headers=ORIGIN, json={**body, "quantity": -1}).status_code, 422)
        self.assertEqual(self.client.post("/api/sales", headers=ORIGIN, json={**body, "quantity": 8}).status_code, 409)
        self.assertEqual(self.client.post("/api/sales", headers=ORIGIN, json={**body, "quantity": 10}).status_code, 400)
        self.assertEqual(self.client.post("/api/sales", headers=ORIGIN, json=body).status_code, 200)
        with self.sessions() as db:
            self.assertEqual(db.query(Inventory).one().quantity_on_hand, 7)
            self.assertEqual({row.batch_number: row.remaining_quantity for row in db.query(ProductBatch)},
                             {"expired": 4, "earliest": 0, "later": 3})
            self.assertEqual({row.batch.batch_number: row.quantity for row in db.query(RackProduct)},
                             {"expired": 4, "earliest": 0, "later": 3})
            self.assertEqual(db.query(WarehouseRack).one().current_utilization, 7)
            self.assertEqual(db.query(Sale).count(), 1)
            self.assertEqual(db.query(InventoryRegistrationLog).count(), 2)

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
