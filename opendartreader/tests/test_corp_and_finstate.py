"""동명 회사 선택(#53)과 연결→별도 재무제표 자동 조회(#50) 테스트 (네트워크 없음)."""

import pandas as pd
import pytest

from opendartreader import dart_finstate
from opendartreader.dart import OpenDartReader


@pytest.fixture
def dart():
    '''고유번호 파일을 내려받지 않도록 __init__을 건너뛴 객체 (실제 고유번호 목록에서 발췌)'''
    d = OpenDartReader.__new__(OpenDartReader)
    d.api_key = 'test_key'
    d.corp_codes = pd.DataFrame([
        ('01371871', '파인텍', ' ', '20230220'),
        ('01304727', '파인텍', ' ', '20240226'),
        ('00820352', '파인텍', '131760', '20260206'),
        ('00144155', 'SK', '003600', '20170630'),
        ('00181712', 'SK', '034730', '20240328'),
        ('00126380', '삼성전자', '005930', '20240101'),
        ('00999999', '비상장', ' ', '20200101'),
        ('00999998', '비상장', ' ', '20230101'),
    ], columns=['corp_code', 'corp_name', 'stock_code', 'modify_date']).astype('string')
    return d


@pytest.mark.parametrize('corp, expected', [
    ('파인텍', '00820352'),   # 비상장 동명 회사보다 상장사 우선 (#53)
    ('SK', '00181712'),       # 상장사가 여럿이면 최근 수정된 회사
    ('비상장', '00999998'),   # 모두 비상장이면 최근 수정된 회사
    ('삼성전자', '00126380'),
    ('131760', '00820352'),   # 종목코드 조회는 그대로
    ('01371871', '01371871'), # 고유번호 조회는 그대로
    ('없는회사', None),
])
def test_find_corp_code(dart, corp, expected):
    assert dart.find_corp_code(corp) == expected


@pytest.fixture
def fake_finstate_all(monkeypatch):
    calls = []
    data = {'CFS': pd.DataFrame(), 'OFS': pd.DataFrame([{'account_nm': '자산총계'}])}

    def finstate_all(api_key, corp_code, bsns_year, reprt_code='11011', fs_div='CFS'):
        calls.append(fs_div)
        return data[fs_div].copy()

    monkeypatch.setattr(dart_finstate, 'finstate_all', finstate_all)
    return calls, data


def test_cfs_falls_back_to_ofs(dart, fake_finstate_all, capsys):
    calls, _ = fake_finstate_all
    df = dart.finstate_all('삼성전자', 2022)
    assert calls == ['CFS', 'OFS']
    assert df['fs_div'].tolist() == ['OFS']
    assert '별도재무제표를 조회합니다' in capsys.readouterr().out


def test_cfs_found_no_fallback(dart, fake_finstate_all):
    calls, data = fake_finstate_all
    data['CFS'] = pd.DataFrame([{'account_nm': '자산총계'}])
    df = dart.finstate_all('삼성전자', 2022)
    assert calls == ['CFS']
    assert df['fs_div'].tolist() == ['CFS']


def test_fallback_disabled(dart, fake_finstate_all):
    calls, _ = fake_finstate_all
    df = dart.finstate_all('삼성전자', 2022, fallback=False)
    assert calls == ['CFS']
    assert df.empty


def test_ofs_requested_directly(dart, fake_finstate_all):
    calls, data = fake_finstate_all
    data['OFS'] = pd.DataFrame()
    df = dart.finstate_all('삼성전자', 2022, fs_div='OFS')
    assert calls == ['OFS']
    assert df.empty
