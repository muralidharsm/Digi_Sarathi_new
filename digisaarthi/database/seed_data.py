"""Seed the database with synthetic SBI customers.

Uses Faker if installed; otherwise a small built-in name pool (so it always
runs). NO real customer data is ever used - everything here is fabricated.
"""
from __future__ import annotations
import random

from .. import config
from . import db

try:
    from faker import Faker  # optional
    _fake = Faker("en_IN")
    _HAS_FAKER = True
except Exception:
    _fake = None
    _HAS_FAKER = False

_NAMES = [
    "Lakshmi Iyer", "Ravi Kumar", "Sita Devi", "Arun Pillai", "Meena Rao",
    "Suresh Nair", "Anjali Gupta", "Vijay Reddy", "Kavita Sharma", "Mohan Das",
]
_CITIES = ["Madurai", "Coimbatore", "Salem", "Tiruchirappalli", "Erode",
           "Vellore", "Thanjavur", "Dindigul"]
_SEGMENTS = ["rural", "semi_urban", "urban", "senior"]
_LANGS = ["ta", "en", "hi", "te"]

# Three hand-crafted "hero" customers that make the demo tell a clear story.
HEROES = [
    {  # never used any digital service -> strongest adoption gap
        "user_id": "SBI1001", "name": "Lakshmi Iyer", "age": 58, "city": "Madurai",
        "language": "ta", "segment": "senior", "monthly_income": 18000,
        "usage": {s: 0 for s in config.DIGITAL_SERVICES},
    },
    {  # uses payments, never invests -> cross-sell story
        "user_id": "SBI1002", "name": "Ravi Kumar", "age": 32, "city": "Coimbatore",
        "language": "en", "segment": "urban", "monthly_income": 45000,
        "usage": {"upi_payment": 40, "bill_payment": 12, "mobile_recharge": 8,
                  "micro_sip": 0, "fixed_deposit": 0, "micro_insurance": 0},
    },
    {  # partial adopter who keeps dropping off bill payments
        "user_id": "SBI1003", "name": "Sita Devi", "age": 45, "city": "Salem",
        "language": "ta", "segment": "semi_urban", "monthly_income": 22000,
        "usage": {"upi_payment": 6, "bill_payment": 0, "mobile_recharge": 3,
                  "micro_sip": 0, "fixed_deposit": 0, "micro_insurance": 0},
    },
]


def _random_user(i: int) -> dict:
    name = _fake.name() if _HAS_FAKER else random.choice(_NAMES)
    return {
        "user_id": f"SBI2{i:03d}",
        "name": name,
        "age": random.randint(24, 70),
        "city": random.choice(_CITIES),
        "language": random.choice(_LANGS),
        "segment": random.choice(_SEGMENTS),
        "monthly_income": random.choice([12000, 18000, 25000, 35000, 50000]),
        "usage": {s: random.choice([0, 0, 0, 2, 5, 15]) for s in config.DIGITAL_SERVICES},
    }


def seed(n_random: int = 12, reset: bool = True) -> None:
    db.init_db()
    if reset:
        with db.connect() as conn:
            for t in ("chat_logs", "adoption_events", "usage_history", "users"):
                conn.execute(f"DELETE FROM {t}")

    users = HEROES + [_random_user(i) for i in range(1, n_random + 1)]
    with db.connect() as conn:
        for u in users:
            conn.execute(
                """INSERT OR REPLACE INTO users
                   (user_id, name, age, city, language, segment, monthly_income)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (u["user_id"], u["name"], u["age"], u["city"],
                 u["language"], u["segment"], u["monthly_income"]),
            )
            for service, count in u["usage"].items():
                conn.execute(
                    """INSERT OR REPLACE INTO usage_history
                       (user_id, service, usage_count, last_used)
                       VALUES (?, ?, ?, datetime('now'))""",
                    (u["user_id"], service, count),
                )
    print(f"Seeded {len(users)} customers "
          f"({'Faker' if _HAS_FAKER else 'built-in names'}).")


if __name__ == "__main__":
    seed()
