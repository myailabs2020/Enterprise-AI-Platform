import os
import psycopg2
from genesis_core.config.settings import settings

MIGRATION_DIR = os.path.join(os.path.dirname(__file__), "migrations")

def get_db_connection():
    return psycopg2.connect(settings.supabase_db_connection_string)

def init_migration_table(cursor):
    """Creates a table to track which migrations have run."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS _migrations (
            id SERIAL PRIMARY KEY,
            filename TEXT NOT NULL UNIQUE,
            applied_at TIMESTAMP DEFAULT NOW()
        );
    """)

def run_migrations():
    print(f"🚀 Starting Database Migrations for [{settings.env}]...")
    
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        init_migration_table(cur)
        conn.commit()

        # Get list of SQL files
        files = sorted([f for f in os.listdir(MIGRATION_DIR) if f.endswith(".sql")])
        
        for filename in files:
            # Check if applied
            cur.execute("SELECT filename FROM _migrations WHERE filename = %s", (filename,))
            if cur.fetchone():
                continue # Skip if already run

            print(f"   ⚡ Applying: {filename}")
            filepath = os.path.join(MIGRATION_DIR, filename)
            
            with open(filepath, "r") as f:
                sql_content = f.read()
                
            try:
                cur.execute(sql_content)
                cur.execute("INSERT INTO _migrations (filename) VALUES (%s)", (filename,))
                conn.commit()
                print(f"   ✅ Success: {filename}")
            except Exception as e:
                conn.rollback()
                print(f"   ❌ Failed: {filename} - {e}")
                raise e

    finally:
        conn.close()
    print("🏁 Migrations Up to Date.")

if __name__ == "__main__":
    run_migrations()