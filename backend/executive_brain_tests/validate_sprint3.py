"""
Validation Script for Sprint 3
Ensures that the Executive Brain successfully transitions from planning to safe execution.
"""
import asyncio
import httpx
import logging
from pprint import pprint

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

API_URL = "http://localhost:8000/api/v1/executive-brain"

async def main():
    async with httpx.AsyncClient() as client:
        # Step 1: Submit a Goal to get a Plan
        logging.info("1. Submitting goal to Executive Brain...")
        plan_res = await client.post(f"{API_URL}/plan", json={
            "goal_text": "Reduce expiry of perishables and optimize stock locations."
        }, timeout=30.0)
        
        plan_dict = plan_res.json()
        assert "plan_id" in plan_dict, "Plan generation failed"
        plan_id = plan_dict["plan_id"]
        logging.info(f"   => Goal classified, Plan created: {plan_id}")
        assert plan_dict["total_tasks"] > 0, "Plan has no tasks"

        # Step 3: Trigger Execution
        logging.info("2. Triggering Execution Engine...")
        exec_start_res = await client.post(f"{API_URL}/execute", json=plan_dict)
        exec_data = exec_start_res.json()
        
        assert "execution_id" in exec_data, "Execution start failed"
        assert exec_data["safe_mode"] is True, "Safe mode must be enforced"
        
        execution_id = exec_data["execution_id"]
        logging.info(f"   => Execution started with ID: {execution_id}")

        # Step 4: Poll for completion
        logging.info("3. Polling for execution completion (mock agents take a few seconds)...")
        status = "running"
        while status == "running":
            await asyncio.sleep(1)
            status_res = await client.get(f"{API_URL}/execution/{execution_id}")
            if status_res.status_code == 200:
                s_data = status_res.json()
                status = s_data.get("status", "running")
                logging.info(f"   => Status: {status}")
            else:
                logging.error(f"Status check failed: {status_res.status_code}")
                break
                
        # Step 5: Assert Results
        if status != "completed":
            logging.error(f"Execution failed! Data: {s_data}")
            
        assert status == "completed", f"Execution did not complete successfully. Status: {status}"
        logging.info("4. Validation Passed! Execution Output:")
        pprint(s_data.get("aggregated_results", {}))


if __name__ == "__main__":
    asyncio.run(main())
