from datetime import datetime, timedelta
from types import SimpleNamespace

from opendartreader import dart_utils


def test_default_dates_cover_past_year(monkeypatch):
    sent = {}

    def fake_post(url, data=None, **kwargs):
        sent.update(data)
        return SimpleNamespace(text='검색된 자료가 없습니다')

    monkeypatch.setattr(dart_utils.requests, 'post', fake_post)

    df = dart_utils.list_presenter('국민연금공단')

    start = datetime.strptime(sent['startDate'], '%Y%m%d')
    end = datetime.strptime(sent['endDate'], '%Y%m%d')
    assert end - start == timedelta(days=365)
    assert df.empty