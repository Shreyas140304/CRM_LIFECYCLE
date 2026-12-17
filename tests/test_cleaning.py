
from src.cleaned import clean_email, clean_phone, clean_amount, clean_date
import pandas as pd

def test_clean_email():
    assert clean_email(" TEST@GMAIL.COM ") == "test@gmail.com"
    assert clean_email("invalid-email") is None


def test_clean_phone():
    assert clean_phone("9876543210") == "9876543210"
    assert clean_phone("12345") is None


def test_clean_amount():
    assert clean_amount("$1,500").item() == 1500.0
    assert pd.isna(clean_amount("invalid").item())


def test_clean_date():
    assert pd.notna(clean_date("16/11/2026"))
    assert pd.isna(clean_date("invalid-date"))