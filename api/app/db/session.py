import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://essentialguard:essentialguard@127.0.0.1:55432/essentialguard",
)
# Render supplies a standard PostgreSQL URI. Use the installed psycopg 3 driver.
for scheme in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(scheme):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL.removeprefix(scheme)
        break
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with Session() as db:
        yield db
