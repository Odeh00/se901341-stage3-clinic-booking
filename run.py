"""Start the web application:  python run.py   →  http://127.0.0.1:5000"""
import os

from src.data.seed import seed
from src.web.app import create_app

DB_PATH = os.environ.get("CLINIC_DB", "clinic.db")

if not os.path.exists(DB_PATH):
    seed(DB_PATH)
    print(f"Created demo database {DB_PATH}")

app = create_app(DB_PATH)

if __name__ == "__main__":
    app.run(debug=False)
