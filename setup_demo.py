"""One-command setup: seed synthetic data + build the knowledge base.

    python setup_demo.py
"""
from digisaarthi.database import seed_data
from digisaarthi.knowledge_base import vectorstore


def main():
    print("Setting up DigiSaarthi demo...\n")
    seed_data.seed(n_random=12, reset=True)
    vectorstore.build()
    print("\nDone. Now run:  streamlit run app.py")


if __name__ == "__main__":
    main()
