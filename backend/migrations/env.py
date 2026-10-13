import os
from pathlib import Path
from alembic import context
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)
from backend.database import Base

config = context.config


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(url=os.getenv('DATABASE_URL', 'sqlite:///./data/topper.db'), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    provided = config.attributes.get('connection')
    if provided is not None:
        run(provided)
    else:
        engine = create_engine(os.getenv('DATABASE_URL', 'sqlite:///./data/topper.db'))
        with engine.connect() as connection:
            run(connection)
