from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Text, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="staff", nullable=False) # admin, manager, staff
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    decisions = relationship("AgentDecision", back_populates="approved_by")

class BrowserSession(Base):
    __tablename__ = "browser_sessions"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    expires_at = Column(DateTime, index=True, nullable=False)


class PasswordReset(Base):
    __tablename__ = "password_resets"

    token_hash = Column(String(64), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    expires_at = Column(DateTime, index=True, nullable=False)
    used_at = Column(DateTime, nullable=True)


class PublicInquiry(Base):
    __tablename__ = "public_inquiries"

    reference = Column(String(36), primary_key=True)
    purpose = Column(String(12), nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(254), nullable=False)
    organization = Column(String(160), nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    contact_name = Column(String(200))
    email = Column(String(100))
    phone = Column(String(50))
    address = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    products = relationship("Product", back_populates="supplier")

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    sku = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(Text)
    category = Column(String(100), index=True)
    price = Column(Numeric(10, 2), nullable=False)
    rack_location = Column(String(50), default="Rack A") # Phase 12 Digital Twin
    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    supplier = relationship("Supplier", back_populates="products")
    inventory = relationship("Inventory", uselist=False, back_populates="product", cascade="all, delete-orphan")
    sales = relationship("Sale", back_populates="product")
    forecasts = relationship("Forecast", back_populates="product")
    recommendations = relationship("Recommendation", back_populates="product")

class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, default=1)  # Phase 17: multi-warehouse support
    quantity_on_hand = Column(Integer, default=0, nullable=False)
    reserved_quantity = Column(Integer, default=0)  # Phase 17: reserved stock for in-transit transfers
    reorder_point = Column(Integer, default=10, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="inventory")

class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_price = Column(Numeric(10, 2), nullable=False)
    sale_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="sales")

class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, index=True) # rent, utilities, labor, procurement, other
    amount = Column(Numeric(10, 2), nullable=False)
    expense_date = Column(DateTime, default=datetime.utcnow)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

# ==================== AI-READY TABLES ====================

class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    forecast_date = Column(DateTime, nullable=False)
    forecasted_quantity = Column(Integer, nullable=False)
    confidence_score = Column(Float, default=1.0) # 0.0 to 1.0
    agent_id = Column(String(100), default="demand_agent")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="forecasts")

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True) # Can be system-wide
    type = Column(String(100), nullable=False) # low_stock, slow_moving, markdown, procurement, supplier_risk
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    action_status = Column(String(50), default="pending") # pending, approved, dismissed
    impact_score = Column(Float, default=0.5) # calculated financial or risk impact
    agent_id = Column(String(100), nullable=False) # e.g. slow_moving_agent, inventory_agent
    confidence_score = Column(Float, default=1.0)
    priority = Column(String(50), default="Medium") # Critical, High, Medium, Low
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="recommendations")

class AgentDecision(Base):
    __tablename__ = "agent_decisions"

    id = Column(Integer, primary_key=True, index=True)
    decision_type = Column(String(100), nullable=False) # procure, bundle_promo, markdown, supplier_switch
    summary = Column(Text, nullable=False)
    raw_payload = Column(Text) # JSON dump of parameters considered (demand, cost, risk metrics)
    status = Column(String(50), default="pending_review") # pending_review, executed, rejected
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    approved_by = relationship("User", back_populates="decisions")

# ==================== MONTH 4 INTELLIGENCE TABLES ====================

class InventoryRecommendation(Base):
    __tablename__ = "inventory_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    current_stock = Column(Integer, default=0, nullable=False)
    forecast_demand = Column(Integer, default=0, nullable=False)
    safety_stock = Column(Integer, default=0, nullable=False)
    recommended_order_quantity = Column(Integer, default=0, nullable=False)
    inventory_health_score = Column(Float, default=100.0)
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

class CostRecommendation(Base):
    __tablename__ = "cost_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    selected_supplier = Column(String(200), nullable=True)
    procurement_cost = Column(Float, default=0.0)
    estimated_savings = Column(Float, default=0.0)
    budget_status = Column(String(100), default="Within Budget")
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")
    supplier = relationship("Supplier")

class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    risk_type = Column(String(100), nullable=False) # stockout, overstock, supplier_delay, demand_volatility
    risk_level = Column(String(50), nullable=False) # Critical, High, Medium, Low
    risk_score = Column(Float, default=0.0)
    mitigation_plan = Column(Text, nullable=True)
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

class PromotionRecommendation(Base):
    __tablename__ = "promotion_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("product_batches.id"), nullable=True)
    risk_source = Column(String(100), nullable=False)
    risk_level = Column(String(50), nullable=False)
    recommended_campaign = Column(String(100), nullable=False)
    expected_revenue = Column(Float, default=0.0)
    expected_loss_prevented = Column(Float, default=0.0)
    confidence_score = Column(Float, default=1.0)
    status = Column(String(50), default="PENDING")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")
    batch = relationship("ProductBatch")

class PromotionCampaign(Base):
    __tablename__ = "promotion_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("product_batches.id"), nullable=True)
    campaign_name = Column(String(200), nullable=False)
    campaign_type = Column(String(100), nullable=False)
    discount_percentage = Column(Float, nullable=True)
    bundle_product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    buy_quantity = Column(Integer, nullable=True)
    free_quantity = Column(Integer, nullable=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    estimated_revenue_recovery = Column(Float, default=0.0)
    estimated_waste_reduction = Column(Float, default=0.0)
    promotion_score = Column(Float, default=0.0)
    priority_level = Column(String(50), nullable=False)
    status = Column(String(50), default="ACTIVE")
    campaign_effectiveness = Column(Float, nullable=True) # 0-100
    auto_generated = Column(Boolean, default=True)
    approval_status = Column(String(50), default="PENDING")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    product = relationship("Product", foreign_keys=[product_id])
    batch = relationship("ProductBatch")
    bundle_product = relationship("Product", foreign_keys=[bundle_product_id])

class PromotionStatistic(Base):
    __tablename__ = "promotion_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    active_campaigns = Column(Integer, default=0)
    completed_campaigns = Column(Integer, default=0)
    estimated_recovery = Column(Float, default=0.0)
    estimated_loss_prevented = Column(Float, default=0.0)
    total_promotions_generated = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class PromotionPerformance(Base):
    __tablename__ = "promotion_performance"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("promotion_campaigns.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    sales_before = Column(Integer, default=0)
    sales_after = Column(Integer, default=0)
    inventory_before = Column(Integer, default=0)
    inventory_after = Column(Integer, default=0)
    revenue_before = Column(Float, default=0.0)
    revenue_after = Column(Float, default=0.0)
    waste_before = Column(Float, default=0.0)
    waste_after = Column(Float, default=0.0)
    effectiveness_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    campaign = relationship("PromotionCampaign")
    product = relationship("Product")

class AgentStatus(Base):
    __tablename__ = "agent_status"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), unique=True, index=True, nullable=False)
    status = Column(String(50), default="Idle") # Running, Idle, Success, Failed
    last_run = Column(DateTime, default=datetime.utcnow)
    execution_time = Column(Float, default=0.0)
    records_processed = Column(Integer, default=0)

class AgentCollaborationLog(Base):
    __tablename__ = "agent_collaboration_logs"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    source_agent = Column(String(100), nullable=False)
    target_agent = Column(String(100), nullable=False)
    shared_data = Column(Text, nullable=True) # JSON representation of shared variables/outflow metrics
    collaboration_reason = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

# ==================== MONTH 5 EXECUTIVE TABLES ====================

class ExecutiveConflict(Base):
    __tablename__ = "executive_conflicts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    conflict_type = Column(String(100), nullable=False) # e.g. Budget Constraint, Safety Stock Contradiction
    agents_involved = Column(String(200), nullable=False) # e.g. "inventory_agent, cost_agent"
    conflict_description = Column(Text, nullable=False)
    resolution = Column(Text, nullable=False)
    resolution_confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

class ExecutiveDecision(Base):
    __tablename__ = "executive_decisions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    decision_type = Column(String(100), nullable=False) # procure, price_change, markdown
    final_decision = Column(Text, nullable=False)
    decision_reason = Column(Text, nullable=False)
    executive_score = Column(Float, default=0.0) # 0 to 100
    confidence_score = Column(Float, default=1.0)
    priority = Column(String(50), default="Medium") # Critical, High, Medium, Low
    status = Column(String(50), default="Pending") # Pending, Approved, Rejected, Executed, Completed
    agent_findings = Column(Text, nullable=True) # JSON of AgentFinding schemas
    conflicts_detected = Column(Text, nullable=True) # JSON array of conflicts
    risk_level = Column(String(50), nullable=True)
    requires_approval = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

class ExecutiveKnowledgeBase(Base):
    __tablename__ = "executive_knowledge_base"

    id = Column(Integer, primary_key=True, index=True)
    decision_id = Column(Integer, ForeignKey("executive_decisions.id"), nullable=False)
    outcome = Column(Text, nullable=True) # E.g., "Stockout avoided, saved $500"
    success_score = Column(Float, default=0.0) # 0 to 100 (Decision Effectiveness Score)
    business_impact = Column(Text, nullable=True) # Summary of impact
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    decision = relationship("ExecutiveDecision")

class ExecutiveSimulation(Base):
    __tablename__ = "executive_simulations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    scenario_name = Column(String(100), nullable=False)
    expected_revenue = Column(Float, default=0.0)
    expected_cost = Column(Float, default=0.0)
    risk_level = Column(String(50), nullable=False)
    inventory_health = Column(Float, default=100.0)
    recommendation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

# ==================== MONTH 6 FINAL AUTONOMOUS INTELLIGENCE ====================

class PlatformSetting(Base):
    __tablename__ = "platform_settings"

    id = Column(Integer, primary_key=True, index=True)
    setting_key = Column(String(100), unique=True, index=True, nullable=False)
    setting_value = Column(String(255), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProcurementPlan(Base):
    __tablename__ = "procurement_plans"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    quantity = Column(Integer, nullable=False)
    expected_cost = Column(Float, default=0.0)
    expected_delivery_date = Column(DateTime, nullable=True)
    priority = Column(String(50), default="Medium")
    procurement_risk = Column(String(50), default="Low")
    executive_decision_id = Column(Integer, ForeignKey("executive_decisions.id"), nullable=True)
    status = Column(String(50), default="Pending") # Pending, Approved, Generated
    explanation = Column(Text, nullable=True)
    confidence_score = Column(Float, default=1.0)
    expected_savings = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")
    supplier = relationship("Supplier")
    decision = relationship("ExecutiveDecision")

class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_type = Column(String(100), nullable=False) # e.g., Inventory, Forecast, Procurement
    report_name = Column(String(200), nullable=False)
    generated_by = Column(String(100), nullable=False) # e.g., System, Manager User
    generated_at = Column(DateTime, default=datetime.utcnow)
    file_path = Column(String(500), nullable=False)
    status = Column(String(50), default="Completed")

class WarehouseIntelligenceHistory(Base):
    __tablename__ = "warehouse_intelligence_history"

    id = Column(Integer, primary_key=True, index=True)
    score = Column(Float, nullable=False) # 0 to 100
    inventory_score = Column(Float, nullable=False)
    forecast_score = Column(Float, nullable=False)
    risk_score = Column(Float, nullable=False)
    cost_score = Column(Float, nullable=False)
    procurement_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class InsightOfTheDay(Base):
    __tablename__ = "insights_of_the_day"

    id = Column(Integer, primary_key=True, index=True)
    insight_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# ==================== PHASE 8 PRODUCT REGISTRATION TABLES ====================

class ProductBatch(Base):
    __tablename__ = "product_batches"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    barcode = Column(String(100), nullable=False, index=True)
    batch_number = Column(String(100), unique=True, nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    remaining_quantity = Column(Integer, nullable=False)
    manufacturing_date = Column(DateTime, nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    received_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default="ACTIVE") # ACTIVE, EXPIRING_SOON, CRITICAL, EXPIRED
    is_promoted = Column(Boolean, default=False)
    promotion_id = Column(Integer, nullable=True)
    expiry_alert_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    product = relationship("Product")
    supplier = relationship("Supplier")

class InventoryRegistrationLog(Base):
    __tablename__ = "inventory_registration_logs"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("product_batches.id"), nullable=True)
    action = Column(String(100), nullable=False) # CREATE_BATCH, UPDATE_BATCH, DELETE_BATCH, INVENTORY_INCREASE, INVENTORY_DECREASE, FEFO_CONSUMPTION
    quantity = Column(Integer, nullable=False)
    performed_by = Column(String(100), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")
    batch = relationship("ProductBatch")

# ==================== PHASE 9 EXPIRY INTELLIGENCE TABLES ====================

class ExpiryAssessment(Base):
    __tablename__ = "expiry_assessments"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("product_batches.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    batch_number = Column(String(100), nullable=False)
    expiry_date = Column(DateTime, nullable=False)
    remaining_quantity = Column(Integer, nullable=False)
    days_remaining = Column(Integer, nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(50), nullable=False)
    priority_level = Column(String(50), nullable=False)
    estimated_loss = Column(Float, default=0.0)
    estimated_recovery_value = Column(Float, default=0.0)
    recommendation = Column(Text, nullable=True)
    action_required = Column(String(50), nullable=False)
    status = Column(String(50), default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    batch = relationship("ProductBatch")
    product = relationship("Product")

class ExpiryAlert(Base):
    __tablename__ = "expiry_alerts"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("expiry_assessments.id"), nullable=False)
    alert_type = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    assessment = relationship("ExpiryAssessment")

class ExpiryStatistic(Base):
    __tablename__ = "expiry_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    total_batches = Column(Integer, default=0)
    active_batches = Column(Integer, default=0)
    expiring_batches = Column(Integer, default=0)
    critical_batches = Column(Integer, default=0)
    emergency_batches = Column(Integer, default=0)
    expired_batches = Column(Integer, default=0)
    estimated_loss = Column(Float, default=0.0)
    estimated_recovery = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

# ==================== PHASE 11 FAST MOVING INTELLIGENCE TABLES ====================

class FastMovingAssessment(Base):
    __tablename__ = "fast_moving_assessments"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    product_name = Column(String(200), nullable=False)
    current_stock = Column(Integer, default=0)
    sales_last_period = Column(Integer, default=0)
    sales_current_period = Column(Integer, default=0)
    growth_percentage = Column(Float, default=0.0)
    sales_velocity = Column(Float, default=0.0)
    forecasted_demand = Column(Integer, default=0)
    days_until_stockout = Column(Integer, nullable=True)
    fast_moving_score = Column(Float, default=0.0)
    priority_level = Column(String(50), nullable=False)
    recommended_order_quantity = Column(Integer, default=0)
    recommended_safety_stock = Column(Integer, default=0)
    estimated_lost_revenue = Column(Float, default=0.0)
    recommended_procurement_priority = Column(String(50), nullable=True) # Phase 12 Readiness
    demand_momentum_score = Column(Float, nullable=True) # Phase 12 Readiness
    status = Column(String(50), default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    product = relationship("Product")

class StockoutPrediction(Base):
    __tablename__ = "stockout_predictions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    current_stock = Column(Integer, default=0)
    forecasted_daily_sales = Column(Float, default=0.0)
    predicted_stockout_date = Column(DateTime, nullable=True)
    days_remaining = Column(Integer, nullable=True)
    risk_level = Column(String(50), nullable=False)
    estimated_revenue_loss = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")

class FastMovingStatistic(Base):
    __tablename__ = "fast_moving_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    fast_moving_products = Column(Integer, default=0)
    critical_products = Column(Integer, default=0)
    predicted_stockouts = Column(Integer, default=0)
    estimated_revenue_protected = Column(Float, default=0.0)
    average_growth_rate = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

# ==================== PHASE 12 VISION INTELLIGENCE TABLES ====================

class VisionProductMapping(Base):
    __tablename__ = "vision_product_mappings"

    id = Column(Integer, primary_key=True, index=True)
    yolo_label = Column(String(100), unique=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    confidence_threshold = Column(Float, default=0.50)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")

class VisionDetection(Base):
    __tablename__ = "vision_detections"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    product_name = Column(String(200), nullable=False)
    detected_count = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=False)
    barcode = Column(String(100), nullable=True)
    batch_number = Column(String(100), nullable=True)
    expiry_date = Column(String(100), nullable=True)
    mfg_date = Column(String(100), nullable=True) # Phase 12D
    mrp = Column(String(50), nullable=True) # Phase 12D
    weight = Column(String(50), nullable=True) # Phase 12D
    source = Column(String(100), default="webcam")
    image_path = Column(String(500), nullable=True)
    status = Column(String(50), nullable=True) # MATCH, MISMATCH
    risk_level = Column(String(50), nullable=True) # Phase 12E: LOW, MEDIUM, HIGH, CRITICAL, EMERGENCY, EXPIRED
    detected_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

class VisionAnalytics(Base):
    __tablename__ = "vision_analytics"

    id = Column(Integer, primary_key=True, index=True)
    total_detections = Column(Integer, default=0)
    total_mismatches = Column(Integer, default=0)
    total_missing_products = Column(Integer, default=0)
    total_expired_detected = Column(Integer, default=0)
    snapshot_date = Column(DateTime, default=datetime.utcnow)

class VisionAudit(Base):
    __tablename__ = "vision_audits"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    product_name = Column(String(200), nullable=False)
    database_quantity = Column(Integer, default=0)
    detected_quantity = Column(Integer, default=0)
    difference = Column(Integer, default=0)
    status = Column(String(50), nullable=False) # MATCH, MISMATCH, LOW_DETECTION
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")


class WarehouseDecision(Base):
    __tablename__ = "warehouse_decisions"

    id = Column(Integer, primary_key=True, index=True)
    decision_type = Column(String(100), nullable=False)
    priority = Column(String(50), nullable=False)
    source_agent = Column(String(100), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(String(1000), nullable=False)
    recommended_action = Column(String(1000), nullable=False)
    status = Column(String(50), default="Pending")
    confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class WarehouseIncident(Base):
    __tablename__ = "warehouse_incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_type = Column(String(100), nullable=False)
    severity = Column(String(50), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    description = Column(String(1000), nullable=False)
    recommended_action = Column(String(1000), nullable=False)
    status = Column(String(50), default="Active")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")


class WarehouseAgentRun(Base):
    __tablename__ = "warehouse_agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False)
    execution_status = Column(String(50), nullable=False)
    execution_time = Column(Float, nullable=False)
    records_processed = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class WarehouseHealthHistory(Base):
    __tablename__ = "warehouse_health_history"

    id = Column(Integer, primary_key=True, index=True)
    overall_score = Column(Float, nullable=False)
    inventory_score = Column(Float, nullable=False)
    expiry_score = Column(Float, nullable=False)
    promotion_score = Column(Float, nullable=False)
    vision_score = Column(Float, nullable=False)
    demand_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class WarehouseRack(Base):
    __tablename__ = "warehouse_racks"

    id = Column(Integer, primary_key=True, index=True)
    rack_code = Column(String(100), unique=True, index=True, nullable=False)
    rack_name = Column(String(100), nullable=False)
    zone = Column(String(100), nullable=False) # e.g. FAST_MOVING, SLOW_MOVING
    warehouse_id = Column(Integer, default=1)  # Phase 17: multi-warehouse support
    capacity = Column(Integer, default=100, nullable=False)
    current_utilization = Column(Integer, default=0, nullable=False)
    utilization_percentage = Column(Float, default=0.0, nullable=False)
    health_score = Column(Float, default=100.0, nullable=False)
    status = Column(String(100), default="HEALTHY", nullable=False) # LOW_UTILIZATION, HEALTHY, WARNING, CRITICAL, OVERLOADED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    products = relationship("RackProduct", back_populates="rack", cascade="all, delete-orphan")


class RackProduct(Base):
    __tablename__ = "rack_products"

    id = Column(Integer, primary_key=True, index=True)
    rack_id = Column(Integer, ForeignKey("warehouse_racks.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("product_batches.id"), nullable=True)
    quantity = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    rack = relationship("WarehouseRack", back_populates="products")
    product = relationship("Product")
    batch = relationship("ProductBatch")


class WarehouseZone(Base):
    __tablename__ = "warehouse_zones"

    id = Column(Integer, primary_key=True, index=True)
    zone_name = Column(String(100), unique=True, index=True, nullable=False)
    zone_type = Column(String(100), nullable=False) # e.g. FAST_MOVING, SLOW_MOVING, EXPIRY, PROMOTION, RECEIVING, DISPATCH
    warehouse_id = Column(Integer, default=1)  # Phase 17: multi-warehouse support
    capacity = Column(Integer, default=1000, nullable=False)
    utilization = Column(Integer, default=0, nullable=False)
    utilization_percentage = Column(Float, default=0.0, nullable=False)
    health_score = Column(Float, default=100.0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DigitalTwinEvent(Base):
    __tablename__ = "digital_twin_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False) # e.g. RACK_OVERLOAD, ZONE_CONGESTION, etc.
    description = Column(String(1000), nullable=False)
    severity = Column(String(50), nullable=False) # INFO, WARNING, CRITICAL, EMERGENCY
    rack_id = Column(Integer, ForeignKey("warehouse_racks.id"), nullable=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    zone_id = Column(Integer, ForeignKey("warehouse_zones.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    rack = relationship("WarehouseRack")
    product = relationship("Product")
    zone = relationship("WarehouseZone")


class WarehouseHealthStatistics(Base):
    __tablename__ = "warehouse_health_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow, nullable=False)
    warehouse_health_score = Column(Float, default=100.0, nullable=False)
    inventory_accuracy = Column(Float, default=100.0, nullable=False)
    rack_utilization = Column(Float, default=0.0, nullable=False)
    zone_utilization = Column(Float, default=0.0, nullable=False)
    space_efficiency = Column(Float, default=100.0, nullable=False)
    picking_efficiency = Column(Float, default=100.0, nullable=False)
    cost_impact = Column(Float, default=0.0, nullable=False)
    optimization_savings = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class AgentRegistry(Base):
    __tablename__ = "orchestrator_agent_registry"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), unique=True, index=True, nullable=False)
    status = Column(String(50), default="Idle") # Running, Idle, Failed, Offline
    health = Column(Float, default=100.0) # 0 to 100
    last_run = Column(DateTime, nullable=True)
    average_execution_time = Column(Float, default=0.0) # in seconds
    success_rate = Column(Float, default=100.0) # percentage
    current_task = Column(String(200), nullable=True)
    queue_size = Column(Integer, default=0)
    total_runs = Column(Integer, default=0)
    successful_runs = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WorkflowExecution(Base):
    __tablename__ = "orchestrator_workflows"

    id = Column(String(100), primary_key=True, index=True) # Unique Workflow ID
    template_name = Column(String(100), nullable=False) # e.g. Vision Detection, Low Stock, Expiry
    trigger_event = Column(String(100), nullable=False) # Event that triggered this
    status = Column(String(50), default="Pending") # Pending, Running, Completed, Failed, Suspended
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    execution_steps = Column(Text) # JSON representation of steps execution
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    tasks = relationship("TaskQueue", back_populates="workflow", cascade="all, delete-orphan")


class TaskQueue(Base):
    __tablename__ = "orchestrator_task_queue"

    id = Column(String(100), primary_key=True, index=True) # Task ID
    workflow_id = Column(String(100), ForeignKey("orchestrator_workflows.id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    priority = Column(String(50), default="Medium")
    status = Column(String(50), default="queued") # queued, running, completed, failed, cancelled
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    payload = Column(Text, nullable=True) # JSON payload of task inputs
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    workflow = relationship("WorkflowExecution", back_populates="tasks")


class OrchestratorApproval(Base):
    __tablename__ = "orchestrator_approvals"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String(100), ForeignKey("orchestrator_workflows.id"), nullable=True)
    task_id = Column(String(100), ForeignKey("orchestrator_task_queue.id"), nullable=True)
    action_type = Column(String(100), nullable=False) # PURCHASE_ORDER, PROMOTION, PRODUCT_DISPOSAL, INVENTORY_ADJUSTMENT
    entity_id = Column(Integer, nullable=True) # e.g. Purchase Order ID, Recommendation ID, etc.
    summary = Column(Text, nullable=False)
    payload = Column(Text, nullable=True) # JSON data
    status = Column(String(50), default="Pending") # Pending, Approved, Rejected, Executed
    created_by = Column(String(100), default="orchestrator")
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class OrchestratorMemory(Base):
    __tablename__ = "orchestrator_memory"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False, index=True)
    action_type = Column(String(100), nullable=False) # e.g. decision, execution, failure
    summary = Column(Text, nullable=False)
    outcome = Column(String(100), nullable=True) # e.g. Success, Failed, High Impact
    impact_score = Column(Float, default=0.0)
    duration = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class IoTDevice(Base):
    __tablename__ = "iot_devices"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), unique=True, index=True, nullable=False)
    device_name = Column(String(100), nullable=False)
    device_type = Column(String(50), nullable=False) # ESP32, RFID_READER, DHT22, LOAD_CELL, ESP32_CAM, RASPI
    mode = Column(String(50), default="SIMULATION") # SIMULATION or HARDWARE
    status = Column(String(50), default="Offline") # Online or Offline
    firmware_version = Column(String(50), default="1.0.0")
    signal_strength = Column(Float, default=-50.0)
    battery_level = Column(Float, default=100.0)
    warehouse_zone = Column(String(100), nullable=True)
    rack_code = Column(String(50), nullable=True)
    warehouse_id = Column(Integer, default=1)  # Phase 17: multi-warehouse support
    mac_address = Column(String(50), unique=True, nullable=False)
    ip_address = Column(String(50), default="127.0.0.1")
    last_heartbeat = Column(DateTime, nullable=True)
    last_communication = Column(DateTime, nullable=True)
    error_count = Column(Integer, default=0)
    uptime = Column(Float, default=0.0)
    config_json = Column(Text, nullable=True) # Explicit configuration JSON for hardware devices
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RFIDTag(Base):
    __tablename__ = "rfid_tags"

    id = Column(Integer, primary_key=True, index=True)
    rfid_uid = Column(String(100), unique=True, index=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")


class RFIDEvent(Base):
    __tablename__ = "rfid_events"

    id = Column(Integer, primary_key=True, index=True)
    rfid_uid = Column(String(100), index=True, nullable=False)
    device_id = Column(String(100), nullable=False)
    event_type = Column(String(50), nullable=False) # ENTRY, EXIT, TAG_DETECTED, TAG_MOVED, TAG_LOST, TAG_REAPPEARED
    rack_code = Column(String(50), nullable=True)
    product_id = Column(Integer, nullable=True)
    warehouse_id = Column(Integer, default=1)
    zone_id = Column(String(50), nullable=True)
    source = Column(String(50), default="SIMULATED")
    signal_strength = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), index=True, nullable=False)
    sensor_type = Column(String(50), nullable=False) # TEMPERATURE, HUMIDITY, WEIGHT, AIR_QUALITY, MOTION, VIBRATION, DISTANCE, LIGHT
    value = Column(Float, nullable=False)
    unit = Column(String(50), nullable=False)
    warehouse_id = Column(Integer, default=1)
    zone_id = Column(String(50), nullable=True)
    rack_id = Column(String(50), nullable=True)
    source = Column(String(50), default="SIMULATED")
    quality = Column(String(50), default="GOOD")
    status = Column(String(50), default="PROCESSED")
    created_at = Column(DateTime, default=datetime.utcnow)

class SensorAnomaly(Base):
    __tablename__ = "sensor_anomalies"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(100), nullable=False) # e.g. TEMPERATURE_ANOMALY, INVENTORY_ANOMALY
    severity = Column(String(50), default="MEDIUM") # INFO, LOW, MEDIUM, HIGH, CRITICAL
    device_id = Column(String(100), nullable=True)
    product_id = Column(Integer, nullable=True)
    zone_id = Column(String(50), nullable=True)
    observed_value = Column(Float, nullable=True)
    expected_range = Column(String(100), nullable=True)
    explanation = Column(Text, nullable=True)
    status = Column(String(50), default="OPEN") # OPEN, ACKNOWLEDGED, RESOLVED
    created_at = Column(DateTime, default=datetime.utcnow)


class IoTDeviceHealthLog(Base):
    __tablename__ = "device_health"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), index=True, nullable=False)
    cpu_temperature = Column(Float, default=35.0)
    packet_count = Column(Integer, default=0)
    packets_lost = Column(Integer, default=0)
    latency = Column(Float, default=5.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class EnvironmentLog(Base):
    __tablename__ = "environment_logs"

    id = Column(Integer, primary_key=True, index=True)
    zone_name = Column(String(100), index=True, nullable=False)
    average_temperature = Column(Float, nullable=False)
    average_humidity = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class HardwareAlert(Base):
    __tablename__ = "hardware_alerts"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100), index=True, nullable=False)
    alert_type = Column(String(100), nullable=False) # THRESHOLD_BREACH, OFFLINE, BATTERY_LOW, HARDWARE_FAULT
    severity = Column(String(50), default="Warning") # Info, Warning, Critical
    description = Column(Text, nullable=False)
    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SimulationSession(Base):
    __tablename__ = "simulation_sessions"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String(50), default="Stopped") # Running, Paused, Stopped
    frequency_multiplier = Column(Float, default=1.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SimulationEventLog(Base):
    __tablename__ = "simulation_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class IoTStatistic(Base):
    __tablename__ = "iot_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    scans_per_hour = Column(Integer, default=0)
    avg_device_uptime = Column(Float, default=0.0)
    avg_network_latency = Column(Float, default=0.0)
    total_packets_count = Column(Integer, default=0)
    total_events_count = Column(Integer, default=0)
    active_alerts_count = Column(Integer, default=0)


class EventReplayLog(Base):
    __tablename__ = "event_replay_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, nullable=True)
    timestamp_offset = Column(Float, nullable=False)
    event_type = Column(String(100), nullable=False)
    payload = Column(Text, nullable=False) # JSON
    created_at = Column(DateTime, default=datetime.utcnow)


# ==================== PHASE 16: PREDICTIVE SUPPLY CHAIN INTELLIGENCE MODELS ====================

class PredictionResult(Base):
    __tablename__ = "prediction_results"

    id = Column(Integer, primary_key=True, index=True)
    prediction_type = Column(String(50), nullable=False, index=True) # DEMAND, INVENTORY, SUPPLIER, EXPIRY, PROMOTION, FINANCIAL, WAREHOUSE
    target_entity_id = Column(String(100), nullable=False, index=True) # e.g. Product SKU, Supplier ID, Zone Name, etc.
    prediction_date = Column(DateTime, nullable=False, index=True)
    predicted_value = Column(Float, nullable=False)
    confidence_score = Column(Float, default=100.0) # 0.0 to 100.0
    risk_level = Column(String(50), default="Low") # Low, Medium, High, Critical
    explainability = Column(Text, nullable=False) # JSON text
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), nullable=False, unique=True, index=True)
    engine_name = Column(String(100), nullable=False)
    predictions_generated = Column(Integer, default=0)
    execution_time_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class SupplierPrediction(Base):
    __tablename__ = "supplier_predictions"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False, index=True)
    delay_probability = Column(Float, default=0.0) # 0.0 to 100.0
    reliability_score = Column(Float, default=100.0) # 0.0 to 100.0
    avg_lead_time_days = Column(Float, default=3.0)
    late_delivery_risk = Column(String(50), default="Low") # Low, Medium, High
    performance_score = Column(Float, default=100.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    supplier = relationship("Supplier")


class InventoryPrediction(Base):
    __tablename__ = "inventory_predictions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    predicted_stockout_date = Column(DateTime, nullable=True)
    predicted_reorder_date = Column(DateTime, nullable=True)
    future_inventory_qty = Column(Integer, default=0)
    future_inventory_value = Column(Float, default=0.0)
    recommended_order_qty = Column(Integer, default=0)
    recommended_safety_stock = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")


class FinancialPrediction(Base):
    __tablename__ = "financial_predictions"

    id = Column(Integer, primary_key=True, index=True)
    target_date = Column(DateTime, nullable=False, index=True)
    predicted_revenue = Column(Float, default=0.0)
    predicted_expenses = Column(Float, default=0.0)
    predicted_gross_profit = Column(Float, default=0.0)
    predicted_net_profit = Column(Float, default=0.0)
    predicted_inventory_value = Column(Float, default=0.0)
    predicted_cash_flow = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class PromotionPrediction(Base):
    __tablename__ = "promotion_predictions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    predicted_success_rate = Column(Float, default=0.0) # 0.0 to 100.0
    predicted_sales_increase_pct = Column(Float, default=0.0)
    predicted_revenue_impact = Column(Float, default=0.0)
    predicted_roi = Column(Float, default=0.0)
    predicted_inventory_reduction_qty = Column(Integer, default=0)
    confidence_score = Column(Float, default=100.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")


class ExpiryPrediction(Base):
    __tablename__ = "expiry_predictions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    predicted_expired_qty = Column(Integer, default=0)
    predicted_expired_value = Column(Float, default=0.0)
    waste_probability = Column(Float, default=0.0) # 0.0 to 100.0
    recommended_clearance_date = Column(DateTime, nullable=True)
    recommended_discount_pct = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product")


class WarehousePrediction(Base):
    __tablename__ = "warehouse_predictions"

    id = Column(Integer, primary_key=True, index=True)
    target_date = Column(DateTime, nullable=False, index=True)
    predicted_rack_utilization_pct = Column(Float, default=0.0)
    predicted_warehouse_capacity_pct = Column(Float, default=0.0)
    predicted_zone_congestion = Column(Text, nullable=False) # JSON zone level congestion details
    predicted_space_needed_units = Column(Integer, default=0)
    predicted_future_storage_needs = Column(Text, nullable=False) # text description
    predicted_worker_load = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionStatistic(Base):
    __tablename__ = "prediction_statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    avg_accuracy_pct = Column(Float, default=100.0)
    mape = Column(Float, default=0.0)
    rmse = Column(Float, default=0.0)
    active_alerts_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class WhatIfScenario(Base):
    __tablename__ = "what_if_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    scenario_name = Column(String(200), nullable=False)
    input_parameters = Column(Text, nullable=False) # JSON inputs
    predicted_revenue_impact = Column(Float, default=0.0)
    predicted_cash_flow_impact = Column(Float, default=0.0)
    predicted_stockout_risk_products = Column(Text, nullable=False) # JSON product details
    recommendations = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionFeedback(Base):
    __tablename__ = "prediction_feedback"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, nullable=False, index=True)
    is_accurate = Column(Boolean, default=True)
    actual_value = Column(Float, nullable=False)
    user_comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionAccuracy(Base):
    __tablename__ = "prediction_accuracy"

    id = Column(Integer, primary_key=True, index=True)
    prediction_type = Column(String(50), nullable=False, unique=True, index=True) # DEMAND, INVENTORY, SUPPLIER, etc.
    accuracy_score = Column(Float, default=100.0)
    sample_count = Column(Integer, default=0)
    last_calculated = Column(DateTime, default=datetime.utcnow)


# ==================== PHASE 16.5: ENTERPRISE PLATFORM STABILIZATION MODELS ====================

class SharedMemory(Base):
    __tablename__ = "shared_memory"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False, index=True)
    decision = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    confidence = Column(Float, default=100.0)
    context = Column(Text, nullable=True) # JSON
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    workflow_id = Column(String(100), nullable=True)
    result = Column(String(100), default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")


class EnterpriseTimeline(Base):
    __tablename__ = "enterprise_timeline"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    source_agent = Column(String(100), nullable=False)
    target_agent = Column(String(100), nullable=True)
    event = Column(Text, nullable=False)
    priority = Column(String(50), default="Medium")
    status = Column(String(50), default="Completed")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    workflow_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")


class EnterpriseNotification(Base):
    __tablename__ = "enterprise_notifications"

    id = Column(Integer, primary_key=True, index=True)
    message = Column(Text, nullable=False)
    severity = Column(String(50), default="Info") # Info, Warning, Critical, Emergency
    status = Column(String(50), default="Unread") # Unread, Read, Pinned, Resolved, Archived
    source = Column(String(100), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    workflow_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship
    product = relationship("Product")


class AgentHealth(Base):
    __tablename__ = "agent_health"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), unique=True, index=True, nullable=False)
    status = Column(String(50), default="Idle") # Running, Idle, Failed, Offline
    health = Column(Float, default=100.0)
    execution_time = Column(Float, default=0.0)
    average_response = Column(Float, default=0.0)
    tasks_completed = Column(Integer, default=0)
    tasks_failed = Column(Integer, default=0)
    confidence = Column(Float, default=100.0)
    last_execution = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemHealth(Base):
    __tablename__ = "system_health"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    overall_health_score = Column(Float, default=100.0)
    cpu_utilization = Column(Float, default=0.0)
    memory_utilization = Column(Float, default=0.0)
    disk_utilization = Column(Float, default=0.0)
    database_status = Column(String(50), default="Healthy")
    api_response_time_ms = Column(Integer, default=0)
    websocket_status = Column(String(50), default="Online")
    scheduler_status = Column(String(50), default="Running")
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    performed_by = Column(String(100), nullable=False, index=True)
    action = Column(String(200), nullable=False)
    reason = Column(Text, nullable=False)
    input_data = Column(Text, nullable=True) # JSON
    output_data = Column(Text, nullable=True) # JSON
    confidence = Column(Float, default=100.0)
    execution_time = Column(Float, default=0.0)
    result = Column(String(100), default="Success")
    approval_status = Column(String(50), default="Approved")
    rollback_status = Column(String(50), default="None")
    created_at = Column(DateTime, default=datetime.utcnow)


class EnterpriseSearchIndex(Base):
    __tablename__ = "enterprise_search_index"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(100), nullable=False, index=True)
    entity_id = Column(String(100), nullable=False, index=True)
    search_text = Column(Text, nullable=False)
    metadata_json = Column(Text, nullable=True) # JSON
    created_at = Column(DateTime, default=datetime.utcnow)


class PlatformReadiness(Base):
    __tablename__ = "platform_readiness"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    overall_score = Column(Float, default=100.0)
    backend_score = Column(Float, default=100.0)
    frontend_score = Column(Float, default=100.0)
    database_score = Column(Float, default=100.0)
    ai_score = Column(Float, default=100.0)
    security_score = Column(Float, default=100.0)
    performance_score = Column(Float, default=100.0)
    documentation_score = Column(Float, default=100.0)
    testing_score = Column(Float, default=100.0)
    deployment_score = Column(Float, default=100.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeGraphNode(Base):
    __tablename__ = "knowledge_graph_nodes"

    id = Column(Integer, primary_key=True, index=True)
    node_key = Column(String(200), unique=True, index=True, nullable=False)
    node_type = Column(String(100), nullable=False, index=True)
    label = Column(String(200), nullable=False)
    properties_json = Column(Text, nullable=True) # JSON
    created_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeGraphEdge(Base):
    __tablename__ = "knowledge_graph_edges"

    id = Column(Integer, primary_key=True, index=True)
    source_node_key = Column(String(200), ForeignKey("knowledge_graph_nodes.node_key"), nullable=False, index=True)
    target_node_key = Column(String(200), ForeignKey("knowledge_graph_nodes.node_key"), nullable=False, index=True)
    edge_type = Column(String(100), nullable=False, index=True)
    weight = Column(Float, default=1.0)
    properties_json = Column(Text, nullable=True) # JSON
    created_at = Column(DateTime, default=datetime.utcnow)


class ActivityFeed(Base):
    __tablename__ = "activity_feed"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    priority = Column(String(50), default="Medium")
    source = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class DataQualityReport(Base):
    __tablename__ = "data_quality_reports"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    integrity_score = Column(Float, default=100.0)
    duplicate_products = Column(Integer, default=0)
    missing_suppliers = Column(Integer, default=0)
    broken_foreign_keys = Column(Integer, default=0)
    invalid_batches = Column(Integer, default=0)
    incorrect_inventory = Column(Integer, default=0)
    orphan_records = Column(Integer, default=0)
    expired_sessions = Column(Integer, default=0)
    db_issues = Column(Text, nullable=True) # JSON list
    repair_recommendations = Column(Text, nullable=True) # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)


# ==================== PHASE 17 MULTI-WAREHOUSE NETWORK MODELS ====================

class WarehouseNetwork(Base):
    __tablename__ = "warehouse_networks"

    id = Column(Integer, primary_key=True, index=True)
    network_name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    network_id = Column(Integer, ForeignKey("warehouse_networks.id"), nullable=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    location = Column(String(200), nullable=False)
    status = Column(String(50), default="Active") # Active, Maintenance, Offline
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WarehouseTransferRequest(Base):
    __tablename__ = "warehouse_transfer_requests"

    id = Column(Integer, primary_key=True, index=True)
    source_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    destination_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    status = Column(String(50), default="Pending_Approval") # Pending_Approval, Approved, Transit, Completed, Cancelled
    requested_by = Column(String(100), nullable=False)
    approved_by = Column(String(100), nullable=True)
    urgency = Column(String(50), default="Medium") # Low, Medium, High, Critical
    shipping_cost = Column(Float, default=0.0)
    estimated_hours = Column(Float, default=0.0)
    distance_km = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    source_warehouse = relationship("Warehouse", foreign_keys=[source_warehouse_id])
    destination_warehouse = relationship("Warehouse", foreign_keys=[destination_warehouse_id])
    items = relationship("WarehouseTransferItem", back_populates="transfer", cascade="all, delete-orphan")


class WarehouseTransferItem(Base):
    __tablename__ = "warehouse_transfer_items"

    id = Column(Integer, primary_key=True, index=True)
    transfer_id = Column(Integer, ForeignKey("warehouse_transfer_requests.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String(50), default="Pending") # Pending, Shipped, Received, Damaged

    # Relationships
    transfer = relationship("WarehouseTransferRequest", back_populates="items")
    product = relationship("Product")


class WarehouseRoute(Base):
    __tablename__ = "warehouse_routes"

    id = Column(Integer, primary_key=True, index=True)
    source_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    destination_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    distance_km = Column(Float, nullable=False)
    estimated_hours = Column(Float, nullable=False)
    transit_cost = Column(Float, nullable=False)

    source_warehouse = relationship("Warehouse", foreign_keys=[source_warehouse_id])
    destination_warehouse = relationship("Warehouse", foreign_keys=[destination_warehouse_id])


class WarehouseCapacity(Base):
    __tablename__ = "warehouse_capacity"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    rack_capacity = Column(Integer, default=1000)
    rack_utilization = Column(Integer, default=0)
    volume_capacity = Column(Integer, default=5000)
    volume_utilization = Column(Integer, default=0)

    warehouse = relationship("Warehouse")


class WarehouseStatistic(Base):
    __tablename__ = "warehouse_statistics"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    revenue = Column(Float, default=0.0)
    expenses = Column(Float, default=0.0)
    efficiency_score = Column(Float, default=100.0)
    worker_productivity = Column(Float, default=100.0)

    warehouse = relationship("Warehouse")


class WarehouseForecast(Base):
    __tablename__ = "warehouse_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    prediction_date = Column(DateTime, default=datetime.utcnow, index=True)
    horizon = Column(String(50), nullable=False) # Tomorrow, 7D, 30D
    predicted_demand = Column(Float, nullable=False)

    warehouse = relationship("Warehouse")
    product = relationship("Product")


class WarehouseHealth(Base):
    __tablename__ = "warehouse_health"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    overall_health_score = Column(Float, default=100.0)
    inventory_score = Column(Float, default=100.0)
    expiry_score = Column(Float, default=100.0)
    promotion_score = Column(Float, default=100.0)
    vision_score = Column(Float, default=100.0)
    iot_score = Column(Float, default=100.0)

    warehouse = relationship("Warehouse")


class WarehousePerformance(Base):
    __tablename__ = "warehouse_performance"

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow, index=True)
    kpi_score = Column(Float, default=100.0)
    accuracy_rate = Column(Float, default=100.0)
    delivery_rate = Column(Float, default=100.0)

    warehouse = relationship("Warehouse")


class WarehouseNetworkEvent(Base):
    __tablename__ = "warehouse_network_events"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    source_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    target_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)

    source_warehouse = relationship("Warehouse", foreign_keys=[source_warehouse_id])
    target_warehouse = relationship("Warehouse", foreign_keys=[target_warehouse_id])


class WarehouseNetworkAlert(Base):
    __tablename__ = "warehouse_network_alerts"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    severity = Column(String(50), default="Info") # Info, Warning, Critical, Emergency
    message = Column(Text, nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    resolved = Column(Boolean, default=False)

    warehouse = relationship("Warehouse")


class WarehouseSyncLog(Base):
    __tablename__ = "warehouse_sync_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    sync_type = Column(String(100), nullable=False) # Database, IoT, Vision
    status = Column(String(50), default="Success") # Success, Failed

    warehouse = relationship("Warehouse")


class WarehouseOptimizationResult(Base):
    __tablename__ = "warehouse_optimization_results"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    optimization_type = Column(String(100), nullable=False) # Transportation, Utilization, Expiry
    recommendation = Column(Text, nullable=False)
    savings_impact = Column(Float, default=0.0)

    warehouse = relationship("Warehouse")


# ==================== PHASE 18: ENTERPRISE BUSINESS INTELLIGENCE ====================

class ExecutiveReport(Base):
    __tablename__ = "executive_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_type = Column(String(50), nullable=False, index=True)  # daily, weekly, monthly, quarterly, annual
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text)
    kpi_snapshot = Column(Text)  # JSON string
    ai_insights = Column(Text)   # JSON string
    recommendations = Column(Text)  # JSON string
    risk_summary = Column(Text)  # JSON string
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    generated_by = Column(String(100), default="AI")


class BusinessKPI(Base):
    __tablename__ = "business_kpis"

    id = Column(Integer, primary_key=True, index=True)
    kpi_name = Column(String(200), nullable=False, index=True)
    kpi_value = Column(Float, nullable=False)
    kpi_unit = Column(String(50))  # %, days, ratio, $
    kpi_category = Column(String(100), index=True)  # financial, operational, inventory, supply_chain
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    period = Column(String(50))  # daily, weekly, monthly
    calculated_at = Column(DateTime, default=datetime.utcnow, index=True)
    trend = Column(String(20), default="stable")  # up, down, stable
    change_pct = Column(Float, default=0.0)

    warehouse = relationship("Warehouse")


class FinancialMetric(Base):
    __tablename__ = "financial_metrics"

    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(200), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    metric_currency = Column(String(10), default="USD")
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    calculated_at = Column(DateTime, default=datetime.utcnow)
    category = Column(String(100))  # revenue, expense, profit, cost

    warehouse = relationship("Warehouse")


class EnterpriseScorecard(Base):
    __tablename__ = "enterprise_scorecards"

    id = Column(Integer, primary_key=True, index=True)
    financial_score = Column(Float, default=0.0)
    operational_score = Column(Float, default=0.0)
    ai_score = Column(Float, default=0.0)
    inventory_score = Column(Float, default=0.0)
    supply_chain_score = Column(Float, default=0.0)
    fulfillment_score = Column(Float, default=0.0)
    warehouse_score = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    calculated_at = Column(DateTime, default=datetime.utcnow, index=True)
    notes = Column(Text)


class ExecutiveInsight(Base):
    __tablename__ = "executive_insights"

    id = Column(Integer, primary_key=True, index=True)
    insight_type = Column(String(100), nullable=False, index=True)  # revenue, cost, inventory, supplier, risk
    title = Column(String(500), nullable=False)
    observation = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)
    evidence = Column(Text)  # JSON string with supporting data
    impact = Column(String(50), default="medium")  # high, medium, low
    confidence = Column(Float, default=0.8)
    generated_at = Column(DateTime, default=datetime.utcnow, index=True)
    is_active = Column(Boolean, default=True)


class CostAnalysis(Base):
    __tablename__ = "cost_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_type = Column(String(100), nullable=False, index=True)  # excess_inventory, dead_stock, procurement, transfer
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    current_cost = Column(Float, default=0.0)
    potential_savings = Column(Float, default=0.0)
    recommendation = Column(Text)
    priority = Column(String(20), default="medium")  # high, medium, low
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    identified_at = Column(DateTime, default=datetime.utcnow, index=True)
    is_resolved = Column(Boolean, default=False)

    warehouse = relationship("Warehouse")
    product = relationship("Product")


class RevenueAnalysis(Base):
    __tablename__ = "revenue_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_type = Column(String(100), nullable=False, index=True)  # promotion, cross_sell, transfer, pricing
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    current_revenue = Column(Float, default=0.0)
    potential_revenue = Column(Float, default=0.0)
    recommendation = Column(Text)
    priority = Column(String(20), default="medium")
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    identified_at = Column(DateTime, default=datetime.utcnow, index=True)

    warehouse = relationship("Warehouse")
    product = relationship("Product")


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"

    id = Column(Integer, primary_key=True, index=True)
    benchmark_type = Column(String(100), nullable=False, index=True)  # warehouse, supplier, period, promotion
    entity_a_id = Column(Integer)
    entity_a_name = Column(String(200))
    entity_b_id = Column(Integer)
    entity_b_name = Column(String(200))
    metric_name = Column(String(200), nullable=False)
    entity_a_value = Column(Float, default=0.0)
    entity_b_value = Column(Float, default=0.0)
    winner = Column(String(200))
    delta = Column(Float, default=0.0)
    delta_pct = Column(Float, default=0.0)
    period = Column(String(100))
    calculated_at = Column(DateTime, default=datetime.utcnow, index=True)


class BoardMeetingReport(Base):
    __tablename__ = "board_meeting_reports"

    id = Column(Integer, primary_key=True, index=True)
    meeting_type = Column(String(50), nullable=False, index=True)  # daily, weekly, monthly
    title = Column(String(500), nullable=False)
    executive_summary = Column(Text, nullable=False)
    revenue_summary = Column(Text)
    profit_summary = Column(Text)
    warehouse_performance = Column(Text)
    top_risks = Column(Text)  # JSON
    top_opportunities = Column(Text)  # JSON
    supplier_issues = Column(Text)  # JSON
    demand_forecast = Column(Text)
    promotion_results = Column(Text)
    strategic_recommendations = Column(Text)  # JSON
    prepared_at = Column(DateTime, default=datetime.utcnow, index=True)
    period_start = Column(DateTime)
    period_end = Column(DateTime)


class SustainabilityMetric(Base):
    __tablename__ = "sustainability_metrics"

    id = Column(Integer, primary_key=True, index=True)
    carbon_footprint = Column(Float, default=0.0)  # kg CO2
    energy_consumption = Column(Float, default=0.0)  # kWh
    expired_products_count = Column(Integer, default=0)
    waste_reduction_pct = Column(Float, default=0.0)
    packaging_efficiency = Column(Float, default=0.0)
    green_warehouse_score = Column(Float, default=0.0)  # 0-100
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    calculated_at = Column(DateTime, default=datetime.utcnow, index=True)

    warehouse = relationship("Warehouse")


class FinancialForecast(Base):
    __tablename__ = "financial_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    forecast_type = Column(String(100), nullable=False, index=True)  # revenue, profit, cost, inventory_value
    forecast_period = Column(String(50), nullable=False)  # Q1-2026, monthly-2026-07, etc.
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    forecasted_value = Column(Float, nullable=False)
    confidence_score = Column(Float, default=0.8)
    lower_bound = Column(Float)
    upper_bound = Column(Float)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    methodology = Column(String(200), default="trend_extrapolation")
    created_at = Column(DateTime, default=datetime.utcnow)

    warehouse = relationship("Warehouse")


class BusinessAlert(Base):
    __tablename__ = "business_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(100), nullable=False, index=True)  # revenue_decline, inventory_shortage, etc.
    severity = Column(String(20), nullable=False, index=True)  # Info, Warning, Critical, Emergency
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    recommendation = Column(Text)
    entity_type = Column(String(50))  # warehouse, supplier, product
    entity_id = Column(Integer)
    entity_name = Column(String(200))
    is_acknowledged = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)


