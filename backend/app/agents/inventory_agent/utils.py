import logging
import os

# Setup logging
log_dir = "logs"
os.makedirs(log_dir, exist_ok=True)

logger = logging.getLogger("inventory_agent")
logger.setLevel(logging.INFO)

if not logger.handlers:
    fh = logging.FileHandler(os.path.join(log_dir, "inventory_agent.log"), encoding='utf-8')
    fh.setLevel(logging.INFO)
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s [%(name)s]: %(message)s')
    fh.setFormatter(formatter)
    logger.addHandler(fh)
