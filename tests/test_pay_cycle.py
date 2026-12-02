from datetime import date

from app.services.pay_cycle import adjust_payday, current_pay_period, next_paydays, paydays_for_month


def test_weekday_payday_unchanged():
    assert adjust_payday(date(2026, 12, 1)) == date(2026, 12, 1)       # Tuesday


def test_sunday_payday_moves_to_friday():
    assert adjust_payday(date(2026, 11, 15)) == date(2026, 11, 13)


def test_new_years_day_moves_to_dec_31():
    assert paydays_for_month(2027, 1)[0] == date(2026, 12, 31)          # Jan 1 2027 is a holiday


def test_holiday_on_the_15th():
    assert paydays_for_month(2027, 2)[1] == date(2027, 2, 12)           # Presidents Day, Feb 15 2027


def test_next_paydays_in_order():
    days = [d for d, _ in next_paydays(date(2026, 11, 4), count=4)]
    assert days == [date(2026, 11, 13), date(2026, 12, 1), date(2026, 12, 15), date(2026, 12, 31)]


def test_current_pay_period():
    assert current_pay_period(date(2026, 11, 4)) == "end"
    assert current_pay_period(date(2026, 11, 13)) == "mid"
