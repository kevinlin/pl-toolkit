from datetime import date

from timesheet_gaps import last_week_days


def test_last_week_days_from_tuesday():
    assert last_week_days(date(2026, 11, 10)) == [
        "Nov-02",
        "Nov-03",
        "Nov-04",
        "Nov-05",
        "Nov-06",
    ]


def test_last_week_days_from_monday_crosses_month():
    assert last_week_days(date(2026, 12, 7)) == [
        "Nov-30",
        "Dec-01",
        "Dec-02",
        "Dec-03",
        "Dec-04",
    ]
