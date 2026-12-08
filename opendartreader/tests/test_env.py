import os

import pytest

from opendartreader.dart_utils import load_env


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    '''작업 폴더(project/sub)와 홈 폴더(home)를 분리한 임시 환경'''
    home = tmp_path / 'home'
    project = tmp_path / 'project'
    sub = project / 'sub'
    home.mkdir()
    sub.mkdir(parents=True)
    monkeypatch.setenv('HOME', str(home))
    monkeypatch.chdir(sub)
    monkeypatch.delenv('DART_API_KEY', raising=False)
    yield home, project
    os.environ.pop('DART_API_KEY', None)


def test_home_env_is_used(dirs):
    home, _ = dirs
    (home / '.env').write_text('DART_API_KEY=home_key\n')
    load_env()
    assert os.environ['DART_API_KEY'] == 'home_key'


def test_project_env_found_from_subfolder(dirs):
    _, project = dirs
    (project / '.env').write_text('DART_API_KEY=project_key\n')
    load_env()
    assert os.environ['DART_API_KEY'] == 'project_key'


def test_project_env_wins_over_home(dirs):
    home, project = dirs
    (home / '.env').write_text('DART_API_KEY=home_key\n')
    (project / '.env').write_text('DART_API_KEY=project_key\n')
    load_env()
    assert os.environ['DART_API_KEY'] == 'project_key'


def test_existing_env_var_not_overridden(dirs, monkeypatch):
    home, project = dirs
    (home / '.env').write_text('DART_API_KEY=home_key\n')
    (project / '.env').write_text('DART_API_KEY=project_key\n')
    monkeypatch.setenv('DART_API_KEY', 'shell_key')
    load_env()
    assert os.environ['DART_API_KEY'] == 'shell_key'


def test_no_env_file(dirs):
    load_env()
    assert 'DART_API_KEY' not in os.environ
