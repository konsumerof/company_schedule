from sqlalchemy import Column, Integer, String, Table, MetaData
from app.database import Base, metadata

class TableRegistry(Base):
    __tablename__ = "table_registry"
    
    id = Column(Integer, primary_key=True, index=True)
    table_name = Column(String(100), unique=True, index=True)
