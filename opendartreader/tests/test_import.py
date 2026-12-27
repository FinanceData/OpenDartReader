def test_import_styles_are_equivalent():
    '''import OpenDartReader 와 from opendartreader import OpenDartReader 는 같은 클래스'''
    import OpenDartReader as legacy
    from opendartreader import OpenDartReader

    assert legacy is OpenDartReader
