
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)

connection_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME"),
)

connect_args = {}

use_ssl = os.getenv("DB_SSL", "false").lower() in (
    "1", "true", "yes"
)

if use_ssl:
    ca_cert = BASE_DIR / "backend" / "ca.pem"
    connect_args["ssl"] = {"ca": str(ca_cert)}

engine = create_engine(
    connection_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)
