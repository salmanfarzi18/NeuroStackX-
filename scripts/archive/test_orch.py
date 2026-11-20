from app.core.database import SessionLocal
from app.agents.orchestrator.service import OrchestratorService
db = SessionLocal()
service = OrchestratorService(db)
res = service.run_all()
print(res.get('summary'))
