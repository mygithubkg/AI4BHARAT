from datetime import date, timedelta
from typing import Tuple

def calculate_appeal_windows(order_date: date) -> Tuple[date, str, date, str]:
    lpa_deadline = order_date + timedelta(days=30)
    lpa_source = "Order XIV Rule 1, Letters Patent / Section 4 High Court Act"
    slp_deadline = order_date + timedelta(days=90)
    slp_source = "Article 116, Schedule I, Limitation Act 1963"
    return lpa_deadline, lpa_source, slp_deadline, slp_source

def calculate_directive_deadline(order_date: date, timeline_days: int) -> date:
    return order_date + timedelta(days=timeline_days)

def parse_timeline_text(text: str):
    return None

def get_days_remaining(deadline: date) -> int:
    return (deadline - date.today()).days
