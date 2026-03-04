import sys
from pathlib import Path

# Add backend to path
BACKEND_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

import config

def init_db():
    print("Initializing Database Schema in Neon PostgreSQL...")
    schema_path = Path(__file__).parent / "schema.sql"
    
    if not schema_path.exists():
        msg = f"Error: schema.sql not found at {schema_path}"
        print(msg)
        return False, msg

    try:
        with open(schema_path, "r", encoding="utf-8") as f:
            sql = f.read()

        print("Executing schema.sql...")
        # config.execute handles connection management
        config.execute(sql)
        msg = "Success! Database schema initialized."
        print(msg)
        return True, msg
        
    except Exception as e:
        msg = f"Failed to initialize database: {e}"
        print(msg)
        return False, msg

if __name__ == "__main__":
    init_db()
