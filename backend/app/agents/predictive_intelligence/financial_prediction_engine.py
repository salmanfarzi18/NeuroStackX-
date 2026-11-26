import logging
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import Sale, Expense, Inventory, Product, FinancialPrediction, PredictionResult
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("financial_prediction_engine")

class FinancialPredictionEngine:
    """Predicts future revenue, expenses, profit margins, inventory values, and cash flows."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        predictions_created = 0
        now = datetime.utcnow()

        try:
            # 1. Calculate sales metrics
            sales = db.query(Sale).all()
            sales_count = len(sales)
            if sales_count > 0:
                total_sales_val = sum(float(s.total_price) for s in sales)
                first_sale = sales[0].sale_date
                last_sale = sales[-1].sale_date
                days_span = max(1, (last_sale - first_sale).days)
                daily_revenue = total_sales_val / days_span
            else:
                daily_revenue = 1500.0  # fallback daily revenue (INR 1500)
                days_span = 30

            # 2. Calculate expense metrics
            expenses = db.query(Expense).all()
            expenses_count = len(expenses)
            if expenses_count > 0:
                total_expenses_val = sum(float(e.amount) for e in expenses)
                first_expense = expenses[0].expense_date
                last_expense = expenses[-1].expense_date
                exp_days_span = max(1, (last_expense - first_expense).days)
                daily_expenses = total_expenses_val / exp_days_span
            else:
                daily_expenses = 1000.0  # fallback daily expenses (INR 1000)
                exp_days_span = 30

            # 3. Calculate current inventory value
            inventory_items = db.query(Inventory).all()
            current_inv_value = 0.0
            for item in inventory_items:
                product = db.query(Product).filter(Product.id == item.product_id).first()
                if product:
                    current_inv_value += item.quantity_on_hand * float(product.price)

            # Predict for 3 horizons: 30 days, 60 days, 90 days
            horizons = [30, 60, 90]
            for days in horizons:
                target_date = now + timedelta(days=days)

                # Heuristic predictions
                pred_revenue = daily_revenue * days
                pred_expenses = daily_expenses * days
                
                # Assume COGS is 65% of revenue
                cogs = pred_revenue * 0.65
                pred_gross_profit = pred_revenue - cogs
                pred_net_profit = pred_revenue - pred_expenses
                pred_cash_flow = pred_revenue - pred_expenses

                # Estimated future inventory value (simulated slight increase/decrease based on sales)
                pred_inv_value = current_inv_value * (1.0 + (days / 365.0) * 0.05)

                # Confidence and risk
                data_points = sales_count + expenses_count
                variance = abs(daily_revenue - daily_expenses) / (daily_expenses or 1.0)
                confidence, risk_level, reliability_desc = ConfidenceEngine.calculate_confidence(data_points, variance)

                factors = {
                    "daily_revenue": daily_revenue,
                    "daily_expenses": daily_expenses,
                    "horizon_days": days,
                    "estimated_cogs": cogs,
                    "current_inventory_value": current_inv_value
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="FINANCIAL",
                    target_entity=f"FORECAST_{days}D",
                    predicted_value=pred_gross_profit,
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Cost Agent", "Executive Agent"]
                )

                # Clear old predictions for this target date
                # We identify unique records by target date (normalized to date)
                target_date_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
                target_date_end = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
                
                db.query(FinancialPrediction).filter(
                    FinancialPrediction.target_date >= target_date_start,
                    FinancialPrediction.target_date <= target_date_end
                ).delete()
                
                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == f"FINANCIAL_{days}D",
                ).delete()

                # Add new predictions
                fin_pred = FinancialPrediction(
                    target_date=target_date,
                    predicted_revenue=round(pred_revenue, 2),
                    predicted_expenses=round(pred_expenses, 2),
                    predicted_gross_profit=round(pred_gross_profit, 2),
                    predicted_net_profit=round(pred_net_profit, 2),
                    predicted_inventory_value=round(pred_inv_value, 2),
                    predicted_cash_flow=round(pred_cash_flow, 2)
                )
                db.add(fin_pred)

                pred_res = PredictionResult(
                    prediction_type=f"FINANCIAL_{days}D",
                    target_entity_id=f"COMPANY_FORECAST",
                    prediction_date=target_date,
                    predicted_value=round(pred_gross_profit, 2),
                    confidence_score=confidence,
                    risk_level=risk_level,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error predicting financials: {e}", exc_info=True)

        return predictions_created
