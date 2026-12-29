"""Opens the packed plugin and checks that what the skill needs is inside, and that a bad one is refused."""
import shutil, sys, tempfile, unittest, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack


class Pack(unittest.TestCase):
    def setUp(s):
        s.tmp = Path(tempfile.mkdtemp()); s.addCleanup(shutil.rmtree, s.tmp); s.root = s.tmp / 'plugin'
        for d in ('.claude-plugin', 'skills'): shutil.copytree(pack.ROOT / d, s.root / d)
        shutil.copy(pack.ROOT / 'README.md', s.root)
        s.stubs = []      # until the video maker and party pack are merged, stand-ins let the rest be tested
        for n in pack.NEEDED:
            p = s.root / n
            if not p.exists(): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f'---\nname: {p.parent.name}\ndescription: A stand-in for a part that is not merged yet.\n---\n' if p.name == 'SKILL.md' else ''); s.stubs.append(n)

    def test_everything_is_inside_and_works(s):
        out, bad = pack.pack(s.root, s.tmp / 'a.plugin'); s.assertEqual(bad, [])
        with zipfile.ZipFile(out) as z:
            s.assertIsNone(z.testzip()); names = z.namelist()
            for n in pack.NEEDED: s.assertIn(n, names)
            s.assertGreaterEqual(len([n for n in names if '/ideas/occasions/' in n]), 20)
            s.assertFalse([n for n in names if n.startswith(('docs/', 'dist/')) or '__pycache__' in n])
            z.extractall(s.tmp / 'open')
        import subprocess
        r = subprocess.run([sys.executable, s.tmp / 'open/skills/make-holiday-video/ideas/start.py', 'ideas', 'halloween'], capture_output=True, text=True); s.assertIn('IDEAS_OK', r.stdout)

    def test_same_input_same_file(s):
        a, _ = pack.pack(s.root, s.tmp / 'a'); b, _ = pack.pack(s.root, s.tmp / 'b'); s.assertEqual(a.read_bytes(), b.read_bytes())

    def refused(s, words): out, bad = pack.pack(s.root, s.tmp / 'x'); s.assertIsNone(out); s.assertIn(words, ' '.join(bad))
    def test_missing_part(s): (s.root / pack.NEEDED[5]).unlink(); s.refused('holiday.py is missing')
    def test_profile_never_packed(s): (s.root / 'skills/make-holiday-video/profile.json').write_text('{}'); s.refused('looks private')
    def test_broken_pointer(s): (s.root / 'skills/make-holiday-video/references/tv.md').unlink(); s.refused('tv.md')
    def test_email(s): (s.root / 'skills/make-holiday-video/references/x.md').write_text('someone' + '@' + 'mailbox.com'); s.refused('email')


if __name__ == '__main__': unittest.main()
