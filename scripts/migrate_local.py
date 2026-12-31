from alembic.config import Config
from alembic import command
from app.db.session import SessionLocal
from app.services.bootstrap import bootstrap
import getpass
if __name__=='__main__':
    command.upgrade(Config('alembic.ini'),'head')
    with SessionLocal() as db:
        bootstrap(db,input('Admin username: '),getpass.getpass('Admin password: '));db.commit()
