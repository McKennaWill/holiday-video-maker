import copy, json, os, sys
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE, os.path.join(HERE, 'examples')]


@pytest.fixture(scope='session')
def rooms(tmp_path_factory):
    """The three example folders, drawn once."""
    from engine import cli; d = tmp_path_factory.mktemp('rooms')
    for n in ('halloween', 'winter', 'new-year'): assert cli.main(['example', n, str(d / n)]) == 0
    return d


@pytest.fixture
def scene(rooms):
    """scene(name, changes...) gives a checked scene, small, with some of its words replaced."""
    from engine import scene as S
    def f(name='halloween', **k):
        d = S.load(str(rooms / name)); d['size'] = [960, 540]; d.update(copy.deepcopy(k)); s, r = S.check(d, str(rooms / name)); assert not r.problems, r.problems; return s
    return f
