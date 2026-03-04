"""
SMAP-FYP Central Configuration — PostgreSQL-Only Architecture
Reads settings from .env and provides PostgreSQL connection utilities.
"""
import os
from pathlib import Path

# ── Load .env ─────────────────────────────────────────────────────
ENV_PATH = Path(__file__).parent / ".env"

def _load_env():
    if not ENV_PATH.exists():
        # On cloud platforms (Render, Heroku, etc.) env vars are injected by the
        # platform — a missing .env file is normal and not an error.
        return
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())

_load_env()

# ── Paths ─────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent

# ── PostgreSQL (Neon) (REQUIRED) ──────────────────────────────
_raw_url = os.environ.get("DATABASE_URL", "")
DATABASE_URL = _raw_url.strip() if _raw_url else None

def get_db():
    """
    Return (connection, cursor) or raise RuntimeError if PostgreSQL unavailable.
    Callers are responsible for calling cnx.close() when done.
    """
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. If you are on Hugging Face Spaces, "
            "add it in Settings > Variables and secrets."
        )
    
    # Clean the URL one more time and ensure SSL if it's Neon
    clean_url = DATABASE_URL
    if "neon.tech" in clean_url and "sslmode=" not in clean_url:
        separator = "&" if "?" in clean_url else "?"
        clean_url += f"{separator}sslmode=require"
    
    try:
        print("[Config] Importing psycopg...")
        import psycopg
        from psycopg.rows import dict_row
        
        # Strip potential pooled suffix for cleaner connection if needed
        unpooled_url = DATABASE_URL.replace("-pooler", "")
        
        print(f"[Config] Connecting to database (sslmode=require)...")
        try:
            # First attempt: Original URL
            cnx = psycopg.connect(DATABASE_URL, sslmode="require", row_factory=dict_row, connect_timeout=10)
        except Exception as e1:
            print(f"[Config] Initial connection failed: {e1}. Trying unpooled URL...")
            # Second attempt: Unpooled URL (bypasses pgbouncer if that's the issue)
            cnx = psycopg.connect(unpooled_url, sslmode="require", row_factory=dict_row, connect_timeout=10)

        print("[Config] Connection established.")
        cursor = cnx.cursor()
        return cnx, cursor
    except ImportError:
        raise RuntimeError(
            "psycopg is not installed.\n"
            "Run: pip install psycopg"
        )
    except Exception as e:
        raise RuntimeError(
            f"Cannot connect to PostgreSQL.\n"
            f"Error: {e}\n"
            f"Make sure DATABASE_URL is correct."
        )


def execute(sql, params=None, fetch=False, many=False):
    """
    Convenience wrapper — runs SQL, commits, and returns rows if fetch=True.
    Raises RuntimeError on connection failure.
    """
    cnx, cursor = get_db()
    try:
        if many:
            cursor.executemany(sql, params or [])
        else:
            cursor.execute(sql, params or ())
        
        # Fetch results BEFORE committing if needed
        result = None
        if fetch:
            result = cursor.fetchall()
        
        cnx.commit()
        return result if fetch else cursor.lastrowid
    finally:
        cursor.close()
        cnx.close()


def fetchall(sql, params=None):
    """Run a SELECT and return all rows as list of dicts."""
    return execute(sql, params, fetch=True)


def fetchone(sql, params=None):
    """Run a SELECT and return the first row as dict, or None."""
    rows = fetchall(sql, params)
    return rows[0] if rows else None


# ── Optional: Spark ───────────────────────────────────────────────
SPARK_HOME     = os.environ.get("SPARK_HOME", r"C:\spark")
PYSPARK_PYTHON = os.environ.get("PYSPARK_PYTHON", "python")

def get_spark_context():
    try:
        from pyspark import SparkContext
        from pyspark.sql import SQLContext
        sc = SparkContext.getOrCreate()
        return sc, SQLContext(sc)
    except ImportError:
        print("[config] WARNING: pyspark not installed. Spark features disabled.")
        return None, None
    except Exception as e:
        print(f"[config] WARNING: Spark unavailable: {e}")
        return None, None


# ── Optional: Hadoop ─────────────────────────────────────────────
def get_hdfs():
    try:
        import pydoop.hdfs as hdfs
        return hdfs
    except ImportError:
        print("[config] WARNING: pydoop not installed. Hadoop features disabled.")
        return None
    except Exception as e:
        print(f"[config] WARNING: Hadoop unavailable: {e}")
        return None


# ── Optional: Memcached ───────────────────────────────────────────
MEMCACHED_HOST = os.environ.get("MEMCACHED_HOST", "127.0.0.1")
MEMCACHED_PORT = int(os.environ.get("MEMCACHED_PORT", "11211"))

def get_memcache_client():
    try:
        import memcache
        return memcache.Client([f"{MEMCACHED_HOST}:{MEMCACHED_PORT}"], debug=0)
    except ImportError:
        print("[config] WARNING: python-memcached not installed.")
        return None
    except Exception as e:
        print(f"[config] WARNING: Memcached unavailable: {e}")
        return None
