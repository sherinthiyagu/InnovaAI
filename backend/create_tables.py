from database import engine, Base
from models import User, Project, ProjectAnalysis

print("Creating PostgreSQL tables...")

Base.metadata.create_all(bind=engine)

print("PostgreSQL tables created successfully!")