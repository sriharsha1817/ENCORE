"""Start the local demo from the project root."""
from getpass import getpass
import os
import webbrowser
from threading import Timer

import uvicorn
from api import app, initialize
from storage import database

if __name__ == "__main__":
    initialize(sample=os.getenv("SAMPLE", "1") == "1")
    with database() as db:
        admin = db.execute("SELECT 1 FROM users WHERE admin=1").fetchone()
    if not admin:
        password = os.getenv("ADMIN_PASSWORD", "")
        while not 8 <= len(password) <= 128:
            password = getpass("Choose local admin password (8-128 characters): ")
        initialize(password, sample=False)
    print("Admin email: admin@encore.test")
    Timer(1, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
