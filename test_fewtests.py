"""The tests of fewtests:  python test_fewtests.py   (about half a minute)"""
import collections, contextlib, csv, hashlib, io, itertools, math, os, random, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import check, fewtests

HERE = Path(__file__).resolve().parent


def credits():
    with open(HERE / 'lists/CREDITS.csv', encoding='utf8') as f:
        return list(csv.DictReader(f))


def slow_count(options, never, tests, size):
    """The most simple way to count, for small cases only: looks at every mix, and at every possible test. Returns (total, impossible, missing)."""
    names = list(options); allowed = [t for t in (dict(zip(names, v)) for v in itertools.product(*options.values())) if not any(all(t[o] == v for o, v in r.items()) for r in never)]
    total = impossible = missing = 0
    for some in itertools.combinations(names, size):
        possible = {tuple(t[o] for o in some) for t in allowed}; met = {tuple(t[o] for o in some) for t in tests}
        for mix in itertools.product(*(options[o] for o in some)):
            total += 1; impossible += mix not in possible; missing += mix in possible and mix not in met
    return total, impossible, missing


def plan(options, never, size, **more):
    rows, source = fewtests.make(options, never, size, **more)
    return [{o: options[o][v] for o, v in zip(options, r)} for r in rows], source


def on_off(k):
    return {f'o{i}': ['off', 'on'] for i in range(k)}


class Files(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def file(self, text, encoding='utf8'):
        p = Path(self.dir.name) / 'options.txt'; p.write_bytes(text.encode(encoding)); return p

    def command(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fewtests.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()


class Reading(Files):
    TEXT = '# comment\n\nssl: openssl, gnutls , none\nhttp2:on,off\ndebug\nflags: -O2 | -O2, -g | \nnever: http2=on, ssl!=openssl\nnever: flags=-O2, -g | debug=on\n'

    def test_both_readers_agree(self):
        want = {'ssl': ['openssl', 'gnutls', 'none'], 'http2': ['on', 'off'], 'debug': ['off', 'on'], 'flags': ['-O2', '-O2, -g', '']}
        never = [{'http2': 'on', 'ssl': 'gnutls'}, {'http2': 'on', 'ssl': 'none'}, {'flags': '-O2, -g', 'debug': 'on'}]
        for encoding in ('utf8', 'utf-8-sig', 'utf-16'):
            f = self.file(self.TEXT, encoding)
            self.assertEqual(fewtests.read(f), (want, never)); self.assertEqual(check.read_options(f), (want, never))

    def test_mistakes_are_explained(self):
        for text, words in (('a: x, y\na: z, t\n', 'twice'), ('a: x, x\nb\n', 'same value twice'), ('a\n', 'at least 2'), ('a:\nb\n', 'no value'), (': x\nb\n', 'no name'),
                            ('a\nb\nnever: a=on, c=on\n', 'no option "c"'), ('a\nb\nnever: a=yes\n', 'only: off, on'), ('a\nb\nnever: a\n', 'option=value'),
                            ('a\nb\nnever: a=on, a=off\n', 'each option once'), ('a\nb\nnever: a=on\nnever: a=off\n', 'every possible test')):
            code, out, err = self.command(self.file(text)); self.assertEqual((code, out), (2, ''), text); self.assertIn(words, err)
        self.assertEqual(self.command('no such file')[0], 2)
        code, _, err = self.command(self.file('é: a, b\nc\n', 'cp1252')); self.assertEqual(code, 2); self.assertIn('save this file as UTF-8', err)


class Plans(unittest.TestCase):
    def test_lists_are_the_ones_that_were_checked(self):
        rows = credits(); self.assertEqual({r['file'] for r in rows}, {p.name for p in (HERE / 'lists').glob('CA_*.txt')})
        for r in rows:
            data = (HERE / 'lists' / r['file']).read_bytes().replace(b'\r\n', b'\n'); n, t, k = map(int, r['file'].split('_')[1:4]); tests = [l.split() for l in data.decode().splitlines()]
            self.assertEqual(hashlib.sha256(data).hexdigest(), r['sha256']); self.assertEqual((len(tests), {len(x) for x in tests}, {v for x in tests for v in x}), (n, {k}, {'0', '1'}))
            self.assertTrue(r['credit'] and r['how'] and r['licence'])

    def test_a_list_that_was_changed_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copy(HERE / 'lists/CREDITS.csv', folder); good = fewtests.best_list(3, 11); name = good[1].split(',')[0]; copy = Path(folder) / name
            data = (HERE / 'lists' / name).read_bytes().replace(b'\r\n', b'\n'); wrong = (b'1' if data[:1] == b'0' else b'0') + data[1:]
            with mock.patch.object(fewtests, 'LISTS', Path(folder)):
                copy.write_bytes(data.replace(b'\n', b'\r\n')); self.assertEqual(fewtests.best_list(3, 11), good)      # as git does on Windows
                copy.write_bytes(wrong); self.assertRaisesRegex(fewtests.Problem, 'was changed', fewtests.best_list, 3, 11)

    def test_lists_hold_every_mix(self):
        for r in credits():
            n, t, k = map(int, r['file'].split('_')[1:4])
            if fewtests.mixes([2] * k, t - 1) < 400_000:                            # the others take minutes: they were counted when they were added
                tests, _ = plan(on_off(k), [], t); total, impossible, missing, wrong = check.count(on_off(k), [], tests, t)
                self.assertEqual((len(tests), total, impossible, missing, wrong), (n, math.comb(k, t) * 2 ** t, 0, [], []), r['file'])

    def test_pairs_of_on_off_options(self):
        for k, n in ((2, 4), (3, 4), (4, 5), (10, 6), (11, 7), (15, 7), (35, 8), (56, 9), (126, 10), (127, 11), (210, 11), (462, 12)):
            tests, _ = plan(on_off(k), [], 2); self.assertEqual(len(tests), n, k); self.assertEqual(check.count(on_off(k), [], tests, 2)[2:], ([], []))

    def test_the_first_test_is_the_usual_one(self):
        for levels, size in (([2] * 30, 3), ([3, 3, 4, 2, 2, 2], 2), ([2] * 50, 2)):
            options = {f'o{i}': [str(v) for v in range(n)] for i, n in enumerate(levels)}; self.assertEqual(set(plan(options, [], size)[0][0].values()), {'0'})

    def test_the_same_options_always_give_the_same_plan(self):
        options = {'a': list('xyz'), 'b': list('xyz'), **on_off(8)}; never = [{'a': 'x', 'o1': 'on'}]
        self.assertEqual(plan(options, never, 2), plan(options, never, 2))

    def test_random_options_against_the_slow_count(self):
        rng = random.Random(1); seen = collections.Counter()
        for case in range(60):
            options = {f'o{i}': [f'v{v}' for v in range(rng.choice((1, 2, 2, 2, 3, 4)))] for i in range(rng.randint(2, 7))}; size = rng.randint(1, 4); never = []
            for _ in range(rng.randint(0, 4)):
                some = rng.sample(sorted(options), min(len(options), rng.randint(1, 3))); never.append({o: rng.choice(options[o]) for o in some})
            try:
                tests, _ = plan(options, never, size, effort=.02)
            except fewtests.Problem:
                self.assertFalse(any(not any(all(t[o] == v for o, v in r.items()) for r in never) for t in (dict(zip(options, v)) for v in itertools.product(*options.values()))))
                seen['no test possible'] += 1; continue
            size = min(size, len(options)); total, impossible, missing, wrong = check.count(options, never, tests, size)
            self.assertEqual((missing, wrong), ([], []), (options, never)); self.assertEqual((total, impossible, 0), slow_count(options, never, tests, size), (options, never))
            self.assertEqual(total, fewtests.mixes([len(v) for v in options.values()], size)); seen['with rules' if never else 'without'] += 1
            holes = [t for t in tests if rng.random() < .6]; total, impossible, missing, _ = check.count(options, never, holes, size)      # the checker must see what is missing
            self.assertEqual((total, impossible, len(missing)), slow_count(options, never, holes, size))
        self.assertGreater(min(seen['with rules'], seen['without']), 5)

    def test_a_test_that_is_not_allowed_is_seen(self):
        options = on_off(4); tests, _ = plan(options, [], 2); self.assertTrue(check.count(options, [{'o0': 'on', 'o1': 'on'}], tests, 2)[3])
        self.assertEqual(check.count(options, [], [{**tests[0], 'o2': 'maybe'}], 2)[3], [1])

    def test_not_longer_than_before(self):
        for levels, size, most in (([3] * 4, 2, 9), ([3] * 13, 2, 18), ([4] * 15 + [3] * 17 + [2] * 29, 2, 36), ([4] + [3] * 39 + [2] * 35, 2, 27), ([3] * 3 + [2] * 20, 3, 40)):
            options = {f'o{i}': [str(v) for v in range(n)] for i, n in enumerate(levels)}; self.assertLessEqual(len(plan(options, [], size)[0]), most, (levels, size))


class Running(Files):
    PROGRAM = '''import sys
a = dict(zip("abcdefghij", sys.argv[1:]))
sys.exit(3 if a["b"] == "on" and a["g"] == "on" else 1 if a["c"] == "off" and a["d"] == "on" and a["j"] == "z" else 0)
'''

    def test_finds_the_options_that_break_a_program(self):
        program = Path(self.dir.name) / 'program.py'; program.write_text(self.PROGRAM); options = self.file(''.join(f'{o}\n' for o in 'ab') + 'c: on, off\n' + ''.join(f'{o}\n' for o in 'defghi') + 'j: x, y, z\nnever: a=on, i=on\n')
        code, out, err = self.command(options, '--run', f'"{sys.executable}" "{program}"')
        self.assertEqual((code, out), (1, '')); self.assertIn('It only needs: b=on, g=on\n', err); self.assertIn('It only needs: c=off, d=on, j=z\n', err); self.assertEqual(err.count('It only needs'), 2)

    def test_what_is_printed(self):
        options = self.file('ssl: --with-ssl | --without-ssl\ndebug: | --enable-debug\nfast: | --fast\n'); code, out, err = self.command(options, '--mix', 2, '--args')
        self.assertEqual((code, out.splitlines()[0], len(out.splitlines())), (0, '--with-ssl', 4)); self.assertIn('4 tests instead of 8', err); self.assertIn('0 missing', err)
        code, out, err = self.command(options, '--mix', 2); self.assertEqual(out.splitlines()[:2], ['ssl,debug,fast', '--with-ssl,,'])
        self.assertIn('"debug": "--enable-debug"', self.command(options, '--json')[1])
        self.assertIn('10 tests instead of about 10^20.', self.command(self.file(''.join(f'o{i}\n' for i in range(66))), '--mix', 2)[2])
        self.assertIn('tests instead of up to 8.', self.command(self.file('a\nb\nc\nnever: a=on, b=on\n'), '--mix', 2)[2])

    def test_every_letter_can_be_written(self):
        """Windows often gives programs an output that knows few letters. The files must be right all the same, and the same on every computer."""
        options = self.file('langue: français, 中文\ntaille: "très grand", petit\ndebug\nnever: langue=中文, debug=on\n'); plan = Path(self.dir.name) / 'tests.csv'
        def start(program, *args):
            return subprocess.run([sys.executable, str(HERE / program), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'ascii'})
        shown = start('fewtests.py', options, '--mix', 2); self.assertEqual(shown.returncode, 0, shown.stderr); self.assertIn('中文,', shown.stdout.decode('utf8')); self.assertNotIn(b'\r', shown.stdout)
        self.assertEqual(start('fewtests.py', options, '--mix', 2, '--out', plan).returncode, 0); self.assertEqual(plan.read_bytes(), shown.stdout)
        self.assertEqual(start('check.py', options, plan, '--mix', 2).returncode, 0)
        plan.write_bytes(b''.join(plan.read_bytes().splitlines(True)[:2])); short = start('check.py', options, plan, '--mix', 2); self.assertEqual(short.returncode, 1, short.stderr); self.assertIn(b'missing: langue=', short.stdout)

    def test_the_options_file_is_never_erased(self):
        options = self.file('a\nb\n'); code, _, err = self.command(options, '--out', options); self.assertEqual(code, 2); self.assertIn('would erase', err); self.assertEqual(options.read_bytes(), b'a\nb\n')
        code, _, err = self.command(options, '--out', Path(self.dir.name) / 'no such folder' / 'x.csv'); self.assertEqual(code, 2); self.assertIn('cannot write', err)


if __name__ == '__main__':
    unittest.main()
