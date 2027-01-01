from scripts.app_downloads import APPS, update

ID = next(iter(APPS))


def test_downloads_and_links_are_kept_when_the_worker_forgets():
    data = update({}, {"downloads": {"2027-01-01": 3}, "days": {"2027-01-01": {"sent clean-up": 4, "dm sent": 9}, "2027-01-02": {"dm sent": 1}}}, "now")
    got = data["apps"][ID]
    assert data["connected"] and got["days"] == {"2027-01-01": 3} and got["dms"] == {"2027-01-01": 4}
    update(data, {"downloads": {"2027-01-01": 5, "2027-01-02": 1}, "days": {}}, "later")
    assert got["days"] == {"2027-01-01": 5, "2027-01-02": 1} and got["dms"] == {"2027-01-01": 4}


def test_an_old_worker_reads_as_not_connected():
    data = update({}, {"days": {}}, "now")
    assert data["connected"] is False and data["apps"][ID]["days"] == {}
