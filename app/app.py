import os
import sys
import logging
from flask import Flask, jsonify
from psycopg2 import pool

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Fetch database credentials from environment variables
DB_HOST = os.environ.get("DB_HOST", "db-service")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "products_db")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASSWORD = os.environ.get("DB_PASSWORD")

if not DB_PASSWORD:
    logger.error("DB_PASSWORD environment variable not set!")
    sys.exit(1)

import threading

# Thread lock for pool initialization
pool_lock = threading.Lock()
db_pool = None

def init_db_pool():
    global db_pool
    if db_pool is not None:
        return
    
    with pool_lock:
        if db_pool is not None:
            return
        
        try:
            logger.info(f"Connecting to database at {DB_HOST}:{DB_PORT}/{DB_NAME} as user {DB_USER}")
            db_pool = pool.SimpleConnectionPool(
                1,
                10,
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                port=DB_PORT
            )
            logger.info("Database connection pool initialized successfully.")
        except Exception as e:
            logger.error(f"Error initializing connection pool: {e}")
            raise e

def get_db_connection():
    if db_pool is None:
        init_db_pool()
    return db_pool.getconn()

def release_db_connection(conn):
    if db_pool and conn:
        db_pool.putconn(conn)

@app.route('/')
@app.route('/api/records')
def get_records():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, description, price, stock, created_at FROM products ORDER BY id;")
        rows = cursor.fetchall()
        
        products = []
        for row in rows:
            products.append({
                "id": row[0],
                "name": row[1],
                "description": row[2],
                "price": float(row[3]),
                "stock": row[4],
                "created_at": row[5].isoformat() if row[5] else None
            })
        
        return jsonify({
            "status": "success",
            "pod_name": os.environ.get("HOSTNAME", "unknown-pod"),
            "data": products
        })
    except Exception as e:
        logger.error(f"Error fetching records from DB: {e}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)

@app.route('/healthz')
def health_check():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1;")
        cursor.fetchone()
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "pod_name": os.environ.get("HOSTNAME", "unknown-pod")
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            "status": "unhealthy",
            "reason": str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
