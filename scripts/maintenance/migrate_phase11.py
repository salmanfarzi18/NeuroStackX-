import sys
import os

sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import engine, Base
from app.models.models import FastMovingAssessment, StockoutPrediction, FastMovingStatistic

Base.metadata.create_all(bind=engine)
print("Phase 11 tables created successfully!")
