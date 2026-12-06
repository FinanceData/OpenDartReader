"""dart.fss.or.kr 공시 뷰어 페이지 파싱 테스트 (네트워크 없이, 실제 페이지에서 잘라 낸 HTML 사용)."""

from types import SimpleNamespace

import pytest

from opendartreader import dart_utils

# 하위 문서가 하나뿐인 공시: 목차(node1) 없이 viewDoc("...") 호출만 있음 (2026-12 기준 실제 형식)
# https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20220215800605
SINGLE_DOC_HTML = (
    "<html><head><title>삼성전자/대표이사(대표집행임원)변경(안내공시)/2022.02.15</title></head><body>\r\n"
    "<script>\r\n"
    "\t\t\t\t\tviewDoc(original.rcpNo, original.dcmNo, original.eleId, original.offset, original.length, original.dtd, original.tocNo);\r\n"
    "\t\t\t\t\tviewDoc(\"20220215800605\", \"8387413\", \"0\", \"0\", \"0\", \"HTML\", \"\");\r\n"
    "</script>\r\n"
    "\t\t\t\t\t\t<button class=\"btnDown\" onclick=\"openPdfDownload('20220215800605', '8387413');\">다운로드</button>\r\n"
    "</body></html>"
)

# 목차가 있는 공시 (사업보고서) https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20240312000736
MULTI_DOC_HTML = (
    "<html><head><title>삼성전자/사업보고서/2024.03.12</title></head><body><script>\r\n"
    "\t\tvar node1 = {};\r\n"
    "\t\tnode1['text'] = \"사 업 보 고 서\";\r\n"
    "\t\tnode1['id'] = \"1\";\r\n"
    "\t\tnode1['rcpNo'] = \"20240312000736\";\r\n"
    "\t\tnode1['dcmNo'] = \"9702846\";\r\n"
    "\t\tnode1['eleId'] = \"1\";\r\n"
    "\t\tnode1['offset'] = \"957\";\r\n"
    "\t\tnode1['length'] = \"4063\";\r\n"
    "\t\tnode1['dtd'] = \"dart4.xsd\";\r\n"
    "\t\tnode1['tocNo'] =  \"1\";  //eleId 가 toc 순번하고 동일 하지 않은 문서가 존재함.\r\n"
    "</script></body></html>"
)

# 첨부파일이 zip 하나뿐인 다운로드 페이지 (https://github.com/FinanceData/OpenDartReader/issues/55)
ZIP_ONLY_DOWNLOAD_HTML = (
    "<table class=\"popTbList\"><thead><tr><th>파일명</th><th>다운로드</th></tr></thead><tbody><tr>\r\n"
    "<td class=\"tL\">[일성건설][정정]단일판매ㆍ공급계약체결(2024.01.02).zip</td>\r\n"
    "<td><a class=\"btnFile\" href=\"/pdf/download/zip.do?rcp_no=20240102800001&dcm_no=9560847\"></a></td>\r\n"
    "</tr></tbody></table>"
)
ZIP_ONLY_MAIN_HTML = SINGLE_DOC_HTML.replace("20220215800605", "20240102800001").replace("8387413", "9560847")


@pytest.fixture
def fake_get(monkeypatch):
    pages = {}
    calls = []

    def get(url, *args, **kwargs):
        calls.append(url)
        for key, text in pages.items():
            if key in url:
                return SimpleNamespace(text=text, url=url, status_code=200)
        raise AssertionError(f"unexpected request: {url}")

    monkeypatch.setattr(dart_utils.requests, "get", get)
    return pages, calls


def test_sub_docs_single_document_double_quotes(fake_get):
    pages, _ = fake_get
    pages["rcpNo=20220215800605"] = SINGLE_DOC_HTML
    df = dart_utils.sub_docs("20220215800605")
    assert list(df["title"]) == ["삼성전자/대표이사(대표집행임원)변경(안내공시)/2022.02.15"]
    assert df["url"][0] == (
        "http://dart.fss.or.kr/report/viewer.do?"
        "rcpNo=20220215800605&dcmNo=8387413&eleId=0&offset=0&length=0&dtd=HTML"
    )


def test_sub_docs_single_document_old_single_quotes(fake_get):
    pages, _ = fake_get
    pages["rcpNo=1"] = "<html><head><title>t</title></head>\t\tviewDoc('1', '2', '0', '0', '0', 'HTML','');</html>"
    df = dart_utils.sub_docs("1")
    assert df["url"][0].endswith("rcpNo=1&dcmNo=2&eleId=0&offset=0&length=0&dtd=HTML")


def test_sub_docs_multi_document_unchanged(fake_get):
    pages, _ = fake_get
    pages["rcpNo=20240312000736"] = MULTI_DOC_HTML
    df = dart_utils.sub_docs("20240312000736")
    assert list(df["title"]) == ["사 업 보 고 서"]
    assert "dcmNo=9702846&eleId=1&offset=957&length=4063&dtd=dart4.xsd" in df["url"][0]


def test_sub_docs_no_document_raises_clear_error(fake_get):
    pages, _ = fake_get
    pages["rcpNo=999"] = "<html><head><title>없음</title></head></html>"
    with pytest.raises(Exception, match="하위 페이지를 포함하고 있지 않습니다"):
        dart_utils.sub_docs("999")


@pytest.mark.parametrize("html, expected", [
    (MULTI_DOC_HTML, ("20240312000736", "9702846")),
    (SINGLE_DOC_HTML, ("20220215800605", "8387413")),
    (SINGLE_DOC_HTML.replace("openPdfDownload", "x"), ("20220215800605", "8387413")),  # viewDoc 만 있을 때
    ("<html></html>", (None, None)),
])
def test_find_rcp_dcm_no(html, expected):
    assert dart_utils._find_rcp_dcm_no(html) == expected


def test_attach_files_single_document_zip_only(fake_get):
    pages, calls = fake_get
    pages["pdf/download/main.do"] = ZIP_ONLY_DOWNLOAD_HTML
    pages["rcpNo=20240102800001"] = ZIP_ONLY_MAIN_HTML
    files = dart_utils.attach_files("20240102800001")
    assert files == {
        "[일성건설][정정]단일판매ㆍ공급계약체결(2024.01.02).zip":
            "http://dart.fss.or.kr/pdf/download/zip.do?rcp_no=20240102800001&dcm_no=9560847",
    }
    assert "rcp_no=20240102800001&dcm_no=9560847" in calls[-1]


def test_attach_files_without_document_does_not_request_download_page(fake_get):
    pages, calls = fake_get
    pages["rcpNo=999"] = "<html></html>"
    assert dart_utils.attach_files("999") == {}
    assert len(calls) == 1
