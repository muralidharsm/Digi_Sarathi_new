"""Simulated banking sandbox.

IMPORTANT: This NEVER touches real SBI systems or real money. It returns fake
success/failure responses so the Guided Action Agent can demonstrate completing
a transaction safely. In production this module would be replaced by calls to a
real SBI/YONO sandbox API.
"""
from __future__ import annotations
import random
import uuid


def _ref() -> str:
    return "TXN" + uuid.uuid4().hex[:10].upper()


def make_upi_payment(amount: float, payee: str) -> dict:
    return {
        "ok": True,
        "reference": _ref(),
        "message": f"Paid ₹{amount:.0f} to {payee}.",
        "balance_after": round(random.uniform(2000, 25000), 2),
    }


def pay_bill(biller: str, amount: float) -> dict:
    return {
        "ok": True,
        "reference": _ref(),
        "message": f"{biller} bill of ₹{amount:.0f} paid.",
    }


def start_sip(amount: float, fund: str = "SBI Balanced Advantage Fund") -> dict:
    return {
        "ok": True,
        "reference": _ref(),
        "message": f"Monthly SIP of ₹{amount:.0f} started in {fund}.",
    }


def recharge(number: str, amount: float) -> dict:
    return {
        "ok": True,
        "reference": _ref(),
        "message": f"₹{amount:.0f} recharge successful for {number}.",
    }


def verify_otp(code: str) -> bool:
    """Mock OTP check. Any 4-6 digit code is accepted in the demo."""
    return bool(code) and code.isdigit() and 4 <= len(code) <= 6
