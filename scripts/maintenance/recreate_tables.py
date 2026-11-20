import sqlite3
import os
import sys

sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

db_path = "warehouse.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("DROP TABLE IF EXISTS promotion_performance;")
cursor.execute("DROP TABLE IF EXISTS promotion_recommendations;")
cursor.execute("DROP TABLE IF EXISTS promotion_campaigns;")
cursor.execute("DROP TABLE IF EXISTS promotion_statistics;")
conn.commit()
conn.close()

from app.core.database import engine, Base
from app.models.models import PromotionRecommendation, PromotionCampaign, PromotionStatistic, PromotionPerformance

Base.metadata.create_all(bind=engine)
print("Tables dropped and recreated successfully with the new schema!")
