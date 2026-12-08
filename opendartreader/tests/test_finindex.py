"""주요 재무지표(finindex) 테스트 (네트워크 없이, 실제 응답 형식을 흉내 낸 JSON 사용)."""

from types import SimpleNamespace

import pandas as pd
import pytest

from opendartreader import dart_finstate
from opendartreader.dart import OpenDartReader

# 실제 fnlttSinglIndx.json 응답 일부 (삼성전자 2024 사업보고서, 수익성지표)
ROWS = [
    {'reprt_code': '11011', 'bsns_year': '2024', 'corp_code': '00126380', 'stock_code': '005930',
     'stlm_dt': '2024-12-31', 'idx_cl_code': 'M210000', 'idx_cl_nm': '수익성지표',
     'idx_code': 'M211100', 'idx_nm': '세전계속사업이익률', 'idx_val': None},
    {'reprt_code': '11011', 'bsns_year': '2024', 'corp_code': '00126380', 'stock_code': '005930',
     'stlm_dt': '2024-12-31', 'idx_cl_code': 'M210000', 'idx_cl_nm': '수익성지표',
     'idx_code': 'M211200', 'idx_nm': '순이익률', 'idx_val': '11.451'},
]


@pytest.fixture
def fake_get(monkeypatch):
    calls = []
    response = {'json': {'status': '000', 'message': '정상', 'list': ROWS}}

    def get(url, params=None, **kwargs):
        calls.append((url, params))
        return SimpleNamespace(json=lambda: response['json'])

    monkeypatch.setattr(dart_finstate.requests, 'get', get)
    return calls, response


@pytest.fixture
def dart():
    '''고유번호 파일을 내려받지 않도록 __init__을 건너뛴 객체'''
    d = OpenDartReader.__new__(OpenDartReader)
    d.api_key = 'test_key'
    d.corp_codes = pd.DataFrame([
        {'corp_code': '00126380', 'corp_name': '삼성전자', 'stock_code': '005930'},
        {'corp_code': '00164779', 'corp_name': 'SK하이닉스', 'stock_code': '000660'},
    ])
    return d


def test_single_company_returns_raw_values(fake_get):
    calls, _ = fake_get
    df = dart_finstate.finindex('k', '00126380', 2024, idx_cl_code='M210000')
    assert calls[0][0].endswith('/fnlttSinglIndx.json')
    assert calls[0][1]['idx_cl_code'] == 'M210000'
    # 값이 없는 지표도 남기고, 값은 반올림하지 않는다
    assert len(df) == 2
    assert pd.isna(df['idx_val'][0])
    assert df['idx_val'][1] == '11.451'


def test_multi_company_uses_multi_api(fake_get):
    calls, _ = fake_get
    dart_finstate.finindex('k', '00126380,00164779', 2024)
    assert calls[0][0].endswith('/fnlttCmpnyIndx.json')


def test_no_data_returns_empty_dataframe(fake_get, capsys):
    _, response = fake_get
    response['json'] = {'status': '013', 'message': '조회된 데이타가 없습니다.'}
    df = dart_finstate.finindex('k', '00126380', 2022)
    assert df.empty
    assert '2023 사업연도 이후' in capsys.readouterr().out


@pytest.mark.parametrize('corp, expected', [
    ('삼성전자', '00126380'),
    ('005930', '00126380'),
    ('삼성전자, SK하이닉스', '00126380,00164779'),
])
def test_method_resolves_corp(dart, fake_get, corp, expected):
    calls, _ = fake_get
    dart.finindex(corp, 2024)
    assert calls[0][1]['corp_code'] == expected


@pytest.mark.parametrize('cl_code, expected', [
    ('M21', 'M210000'), ('m22', 'M220000'), ('M230000', 'M230000'), ('M24', 'M240000'),
])
def test_method_cl_code(dart, fake_get, cl_code, expected):
    calls, _ = fake_get
    dart.finindex('삼성전자', 2024, cl_code=cl_code)
    assert calls[0][1]['idx_cl_code'] == expected


@pytest.mark.parametrize('kwargs', [
    {'cl_code': 'M25'}, {'cl_code': 'M2100'}, {'reprt_code': '11015'},
])
def test_method_rejects_invalid_codes(dart, fake_get, kwargs):
    calls, _ = fake_get
    with pytest.raises(ValueError):
        dart.finindex('삼성전자', 2024, **kwargs)
    assert calls == []


def test_method_rejects_unknown_corp(dart, fake_get):
    with pytest.raises(ValueError, match='없는회사'):
        dart.finindex('삼성전자, 없는회사', 2024)
