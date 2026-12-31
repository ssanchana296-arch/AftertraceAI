from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings

def build_engine(url):
    engine=create_engine(url,connect_args={'check_same_thread':False} if url.startswith('sqlite') else {},pool_pre_ping=True)
    if url.startswith('sqlite'):
        @event.listens_for(engine,'connect')
        def configure(conn, _):
            conn.execute('PRAGMA foreign_keys=ON')
            conn.execute('PRAGMA busy_timeout=30000')
            conn.execute('PRAGMA journal_mode=WAL')
    return engine
engine=build_engine(get_settings().database_url)
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False,autoflush=False)
def get_db():
    with SessionLocal() as session:
        try: yield session
        except Exception:
            session.rollback(); raise
