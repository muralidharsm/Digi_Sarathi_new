"""Convenience launcher: set up data, then start the Streamlit app.

    python run.py
"""
import subprocess
import sys

from digisaarthi.database import db, seed_data
from digisaarthi.knowledge_base import vectorstore


def main():
    db.init_db()
    if not db.list_users():
        seed_data.seed(n_random=12, reset=True)
    vectorstore.build()
    print("Launching DigiSaarthi UI...")
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])


if __name__ == "__main__":
    main()
