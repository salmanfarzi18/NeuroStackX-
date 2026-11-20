import logging
from sqlalchemy.orm import Session
from app.models.models import SensorReading, RFIDEvent, SensorAnomaly, Inventory, Product
from app.iot.configuration import TEMP_MAX, TEMP_MIN, HUMID_MAX, RACK_WEIGHT_MAX
from datetime import datetime

logger = logging.getLogger("iot_intelligence")

class IoTIntelligence:
    def __init__(self, db: Session):
        self.db = db

    def analyze_sensor_reading(self, reading: SensorReading):
        """Deterministically checks for sensor anomalies based on hard limits."""
        anomaly_type = None
        severity = "MEDIUM"
        expected = ""
        explanation = ""

        if reading.sensor_type == "TEMPERATURE":
            if reading.value > TEMP_MAX:
                anomaly_type = "TEMPERATURE_HIGH"
                severity = "HIGH"
                expected = f"<= {TEMP_MAX}"
                explanation = f"Temperature exceeded maximum threshold: {reading.value}{reading.unit}"
            elif reading.value < TEMP_MIN:
                anomaly_type = "TEMPERATURE_LOW"
                severity = "CRITICAL"
                expected = f">= {TEMP_MIN}"
                explanation = f"Temperature dropped below minimum threshold: {reading.value}{reading.unit}"

        elif reading.sensor_type == "HUMIDITY":
            if reading.value > HUMID_MAX:
                anomaly_type = "HUMIDITY_HIGH"
                severity = "MEDIUM"
                expected = f"<= {HUMID_MAX}"
                explanation = f"Humidity exceeded maximum threshold: {reading.value}{reading.unit}"

        elif reading.sensor_type == "WEIGHT":
            if reading.value > RACK_WEIGHT_MAX:
                anomaly_type = "WEIGHT_OVERLOAD"
                severity = "HIGH"
                expected = f"<= {RACK_WEIGHT_MAX}"
                explanation = f"Rack overloaded: {reading.value}{reading.unit}"
        
        if anomaly_type:
            anomaly = SensorAnomaly(
                type=anomaly_type,
                severity=severity,
                device_id=reading.device_id,
                zone_id=reading.zone_id,
                observed_value=reading.value,
                expected_range=expected,
                explanation=explanation,
                status="OPEN"
            )
            self.db.add(anomaly)
            self.db.commit()
            logger.warning(f"Sensor Anomaly Detected: {anomaly_type} from {reading.device_id}")
            self.trigger_ai_agents(anomaly)

    def analyze_rfid_event(self, event: RFIDEvent):
        """Processes RFID events, handles inventory synchronization and digital twin state."""
        # Synchronize Inventory/Twin if confident
        if event.confidence is None or event.confidence > 0.7:
            product = self.db.query(Product).filter(Product.id == event.product_id).first()
            if product:
                previous_location = product.rack_location
                new_location = event.rack_code
                
                if previous_location and new_location and previous_location != new_location:
                    from app.models.models import ProcurementPlan, Sale, WarehouseTransferItem, DigitalTwinEvent
                    
                    is_authorized = False
                    
                    proc = self.db.query(ProcurementPlan).filter(
                        ProcurementPlan.product_id == product.id,
                        ProcurementPlan.status.in_(["Pending", "Approved", "Generated"])
                    ).first()
                    if proc: is_authorized = True
                    
                    if not is_authorized:
                        transfer = self.db.query(WarehouseTransferItem).filter(
                            WarehouseTransferItem.product_id == product.id,
                            WarehouseTransferItem.status.in_(["Pending", "Shipped"])
                        ).first()
                        if transfer: is_authorized = True
                        
                    if is_authorized:
                        product.rack_location = new_location
                        self.db.commit()
                        logger.info(f"Digital Twin Synced: Product {product.id} moved to {new_location} (AUTHORIZED)")
                    else:
                        anomaly = SensorAnomaly(
                            type="UNAUTHORIZED_RFID_MOVEMENT",
                            severity="HIGH",
                            device_id=event.device_id,
                            product_id=product.id,
                            zone_id=event.zone_id,
                            expected_range=previous_location,
                            observed_value=0.0,
                            explanation=f"Product {product.id} moved from {previous_location} to {new_location} without active operation.",
                            status="OPEN"
                        )
                        self.db.add(anomaly)
                        self.db.commit()
                        logger.warning(f"UNAUTHORIZED_RFID_MOVEMENT: Product {product.id} to {new_location}")
                        
                        dt_event = DigitalTwinEvent(
                            event_type="UNAUTHORIZED_MOVEMENT",
                            description=f"Unauthorized move from {previous_location} to {new_location}",
                            severity="HIGH",
                            product_id=product.id,
                            zone_id=event.zone_id
                        )
                        self.db.add(dt_event)
                        self.db.commit()
                        
                        self.trigger_ai_agents(anomaly)
                else:
                    # Same location or initial setup
                    product.rack_location = new_location
                    self.db.commit()
                    logger.info(f"Digital Twin Synced: Product {product.id} at {new_location}")

    def trigger_ai_agents(self, anomaly: SensorAnomaly):
        """Routes high-severity anomalies to the AI Agent logic."""
        import json
        import uuid
        from app.models.models import WorkflowExecution, TaskQueue, ExecutiveDecision
        from app.agents.executive_agent.decision_engine import ExecutiveDecisionEngine
        
        agent_findings = []
        now_str = datetime.utcnow().isoformat()
        
        if anomaly.type in ["TEMPERATURE_HIGH", "TEMPERATURE_LOW"]:
            agent_findings.append({
                "agent_name": "risk_agent",
                "decision_type": "ENVIRONMENTAL_ANOMALY",
                "decision": "Mitigate Temperature Risk",
                "priority": anomaly.severity,
                "confidence": 0.9,
                "reason": anomaly.explanation,
                "evidence": {"observed": anomaly.observed_value, "expected": anomaly.expected_range},
                "affected_products": [anomaly.product_id] if anomaly.product_id else [],
                "estimated_cost": 0.0,
                "estimated_benefit": 0.0,
                "risk_level": anomaly.severity,
                "recommended_action": "Inspect Zone",
                "requires_approval": True,
                "timestamp": now_str
            })
            
        elif anomaly.type == "WEIGHT_OVERLOAD":
            agent_findings.append({
                "agent_name": "inventory_agent",
                "decision_type": "RACK_OVERLOAD",
                "decision": "Rebalance Rack",
                "priority": anomaly.severity,
                "confidence": 0.95,
                "reason": anomaly.explanation,
                "evidence": {"observed": anomaly.observed_value, "expected": anomaly.expected_range},
                "affected_products": [],
                "estimated_cost": 0.0,
                "estimated_benefit": 0.0,
                "risk_level": anomaly.severity,
                "recommended_action": "Relocate Items",
                "requires_approval": True,
                "timestamp": now_str
            })
            
        elif anomaly.type == "UNAUTHORIZED_RFID_MOVEMENT":
            agent_findings.append({
                "agent_name": "risk_agent",
                "decision_type": "UNAUTHORIZED_MOVEMENT",
                "decision": "Investigate Movement",
                "priority": anomaly.severity,
                "confidence": 0.99,
                "reason": anomaly.explanation,
                "evidence": {"product_id": anomaly.product_id, "device": anomaly.device_id},
                "affected_products": [anomaly.product_id] if anomaly.product_id else [],
                "estimated_cost": 0.0,
                "estimated_benefit": 0.0,
                "risk_level": anomaly.severity,
                "recommended_action": "VERIFY PRODUCT LOCATION",
                "requires_approval": True,
                "timestamp": now_str
            })
            
        if not agent_findings:
            return
            
        for f in agent_findings:
            logger.info(f"CORRELATION_ID: EVT-{anomaly.id} | AgentFinding created for {f['agent_name']}")
            
        if anomaly.severity in ["HIGH", "CRITICAL"]:
            engine = ExecutiveDecisionEngine()
            
            price = 0.0
            product_id = anomaly.product_id or 0
            if anomaly.product_id:
                p = self.db.query(Product).filter(Product.id == anomaly.product_id).first()
                if p: price = float(p.price)
                
            decision = engine.process_product(
                product_id=product_id,
                product_price=price,
                agent_findings=agent_findings
            )
            
            db_decision = ExecutiveDecision(**decision["decision"])
            self.db.add(db_decision)
            self.db.commit()
            logger.info(f"CORRELATION_ID: EVT-{anomaly.id} | Executive Decision created: {db_decision.id}")
            
            if anomaly.severity == "CRITICAL":
                wf_id = str(uuid.uuid4())
                wf = WorkflowExecution(
                    id=wf_id,
                    template_name="CRITICAL_IOT_INCIDENT",
                    trigger_event=anomaly.type,
                    status="Pending"
                )
                self.db.add(wf)
                
                t_id = str(uuid.uuid4())
                task = TaskQueue(
                    id=t_id,
                    workflow_id=wf_id,
                    agent_name="orchestrator",
                    priority="Critical",
                    payload=json.dumps({"anomaly_id": anomaly.id, "decision_id": db_decision.id})
                )
                self.db.add(task)
                self.db.commit()
                logger.info(f"CORRELATION_ID: EVT-{anomaly.id} | Orchestrator Task created: {t_id}")
