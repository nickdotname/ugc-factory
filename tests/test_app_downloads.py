import datetime as dt

from scripts.app_downloads import APPS, LATE, first_downloads, update

ID = next(iter(APPS))
HEAD = "Title\tUnits\tProduct Type Identifier\tApple Identifier\tDeveloper Proceeds\n"
TODAY = dt.date(2027, 1, 10)


def row(units, kind, app=ID):
    return f"x\t{units}\t{kind}\t{app}\t9.99\n"


def test_only_first_downloads_of_our_game():
    assert first_downloads(HEAD + row(3, "1F") + row(2, "1") + row(50, "7F") + row(4, "3F") + row(9, "1F", "1")) == {ID: 5}


def test_a_day_not_ready_is_not_a_zero_and_old_days_are_read_once():
    asked = []

    def read(day):
        asked.append(day)
        return None if day >= "2027-01-09" else HEAD + row(2, "1F")

    data = update({}, TODAY, read, {"2027-01-08": {"sent clean-up": 4, "dm sent": 9}}, "now")
    got = data["apps"][ID]
    assert "2027-01-09" not in got["days"] and got["days"]["2027-01-08"] == 2 and got["dms"] == {"2027-01-08": 4}
    asked.clear()
    update(data, TODAY, read, None, "later")
    assert len(asked) == LATE and got["dms"] == {"2027-01-08": 4}


def test_an_old_day_without_a_report_is_a_zero():
    assert update({}, TODAY, lambda day: None, None, "now")["apps"][ID]["days"]["2027-01-01"] == 0


def test_without_keys_it_says_not_connected():
    data = update({}, TODAY, None, None, "now")
    assert data["connected"] is False and data["apps"][ID]["days"] == {}
