"""The tests of fewtests:  python test_fewtests.py   (about half a minute)"""
import collections, contextlib, csv, hashlib, io, itertools, json, math, os, random, re, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent; SKILL = HERE / 'skills/test-option-combinations'; TOOL = SKILL / 'scripts'
sys.path.insert(0, str(TOOL))
import check, fewtests


def credits():
    with open(TOOL / 'lists/CREDITS.csv', encoding='utf8') as f:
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
        rows = credits(); self.assertEqual({r['file'] for r in rows}, {p.name for p in (TOOL / 'lists').glob('CA_*.txt')})
        for r in rows:
            data = (TOOL / 'lists' / r['file']).read_bytes().replace(b'\r\n', b'\n'); n, t, k = map(int, r['file'].split('_')[1:4]); tests = [l.split() for l in data.decode().splitlines()]
            self.assertEqual(hashlib.sha256(data).hexdigest(), r['sha256']); self.assertEqual((len(tests), {len(x) for x in tests}, {v for x in tests for v in x}), (n, {k}, {'0', '1'}))
            self.assertTrue(r['credit'] and r['how'] and r['licence'])

    def test_a_list_that_was_changed_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copy(TOOL / 'lists/CREDITS.csv', folder); good = fewtests.best_list(3, 11); name = good[1].split(',')[0]; copy = Path(folder) / name
            data = (TOOL / 'lists' / name).read_bytes().replace(b'\r\n', b'\n'); wrong = (b'1' if data[:1] == b'0' else b'0') + data[1:]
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

    def test_with_rules_too(self):
        """The usual settings are the first test, unless the rules forbid them."""
        rng = random.Random(2)
        for case in range(25):
            options = {f'o{i}': [str(v) for v in range(rng.choice((2, 2, 3, 4)))] for i in range(rng.randint(4, 14))}; some = [rng.sample(sorted(options), 2) for _ in range(rng.randint(1, 4))]
            never = [{o: rng.choice(options[o]) for o in pair} for pair in some]; tests, _ = plan(options, never, rng.randint(2, 3), effort=.02); usual = {o: '0' for o in options}
            self.assertEqual(tests[0] == usual, not any(all(usual[o] == v for o, v in r.items()) for r in never), (options, never))

    def test_how_many_cases_there_are(self):
        options = {'a': list('xyz'), 'b': list('xy'), 'c': list('xy'), 'd': list('xyzt')}; self.assertEqual(fewtests.cases(options, []), 48)
        for never in ([{'a': 'x', 'b': 'y'}], [{'a': 'x', 'b': 'y'}, {'b': 'y', 'c': 'x'}, {'c': 'y'}]):
            self.assertEqual(fewtests.cases(options, never), sum(not any(all(t[o] == v for o, v in r.items()) for r in never) for t in (dict(zip(options, v)) for v in itertools.product(*options.values()))))
        self.assertIsNone(fewtests.cases(on_off(16), [{f'o{i}': 'on', f'o{i + 1}': 'on'} for i in range(15)]))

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

    def program(self, text):
        p = Path(self.dir.name) / 'program.py'; p.write_text('import os, subprocess, sys, time\na, b, c, d = (sys.argv[1:] + ["", ""])[:4]\n' + text); return f'"{sys.executable}" "{p}"'

    def test_the_report_for_agents(self):
        start = self.program('if a == b == "on": print("line 1"); sys.exit("no memory")\n'); options = self.file('a\nb\nc\nd\n')
        code, out, err = self.command(options, '--mix', 2, '--json', '--run', start); r = json.loads(out); [f] = r['failures']; f['tests'].sort()
        self.assertEqual((code, r['mix'], r['tests'], r['sometimes']), (1, 2, 5, [])); self.assertGreater(r['runs'], 5); self.assertIn('it says: no memory', err); self.assertNotIn('line 1', err)
        self.assertEqual({**f, 'tests': 0}, {'needs': {'a': 'on', 'b': 'on'}, 'tests': 0, 'command': f'{start} on on off off', 'exit_code': 1, 'output': 'line 1\nno memory'})
        tests = json.loads(self.command(options, '--mix', 2, '--json')[1]); self.assertEqual(f['tests'], [i for i, t in enumerate(tests, 1) if t['a'] == t['b'] == 'on'])
        report = Path(self.dir.name) / 'report.json'; report.write_text('old'); code, out, err = self.command(options, '--mix', 2, '--json', '--out', report, '--run', self.program(f'print(open({str(report)!r}).read())'))
        self.assertEqual((code, out, json.loads(report.read_text('utf8'))), (0, '', {'mix': 2, 'tests': 5, 'runs': 5, 'failures': [], 'sometimes': []})); self.assertIn('usual values: ok, in ', err); self.assertIn('The report is in ', err)
        code, _, err = self.command(options, '--json', '--out', report, '--run', self.program('sys.exit("old" if open(' + repr(str(report)) + ').read() else "empty")')); self.assertEqual(code, 2); self.assertIn('it says: empty', err)
        self.assertEqual(self.command(options, '--mix', 2, '--out', report, '--run', self.program(''))[0], 0); self.assertTrue(report.read_text('utf8').startswith('a,b,c,d\n'))

    def test_a_failure_that_comes_and_goes(self):
        """It must never be taken for the cause of another failure."""
        seen = (Path(self.dir.name) / 'seen').as_posix(); once = f'and not os.path.exists("{seen}"): open("{seen}", "w").close(); sys.exit(7)\n'; tests = [dict(zip('abcd', t.split())) for t in ('on on on off', 'on on off on', 'off off off on')]
        r = fewtests.run(self.program('if a == b == "on": sys.exit(1)\nif b == c == "on" ' + once), {o: ['off', 'on'] for o in 'abcd'}, [], tests, lambda s: None)
        self.assertEqual(([f['needs'] for f in r['failures']], [(s['test'], s['exit_code']) for s in r['sometimes']]), ([{'a': 'on', 'b': 'on'}], [(1, 1)])); os.remove(seen)
        r = fewtests.run(self.program('if d == "on" ' + once), {o: ['off', 'on'] for o in 'abcd'}, [], tests, lambda s: None); self.assertEqual((r['failures'], [(s['test'], s['exit_code']) for s in r['sometimes']]), ([], [(2, 7)]))

    def test_a_test_that_never_ends_is_stopped(self):
        """With everything it started: here, a second program that would write a file later."""
        late = Path(self.dir.name) / 'late.txt'; t = time.time()
        start = self.program(f'if a == "on":\n    print("waiting", flush=True)\n    subprocess.run([sys.executable, "-c", "import time; time.sleep(3); open(\'{late.as_posix()}\', \'w\')"])\n')
        code, out, err = self.command(self.file('a\nb\n'), '--mix', 1, '--json', '--timeout', 2, '--run', start); [f] = json.loads(out)['failures']
        self.assertEqual((code, f['needs'], f['exit_code'], f['output']), (1, {'a': 'on'}, None, 'waiting\n(stopped after 2 seconds)')); time.sleep(max(0, t + 8 - time.time())); self.assertFalse(late.exists())

    def test_your_own_list_of_tests(self):
        options = self.file('os: linux, windows\npython: "3.8", "3.15"\ndebug\n'); mine = Path(self.dir.name) / 'mine.csv'
        self.assertEqual(self.command(options, '--mix', 2, '--out', mine)[0], 0); code, out, _ = self.command(options, '--mix', 2, '--check', mine); self.assertEqual(code, 0); self.assertIn('4 tests, 3 options, 12 mixes of 2: 0 can never happen, 0 missing.', out)
        mine.write_text('name,debug,os,python\nfirst,off,linux,"3.8"\n'.replace('"3.8"', '"""3.8"""')); code, out, _ = self.command(options, '--mix', 2, '--check', mine); self.assertEqual(code, 1); self.assertIn('1 tests', out); self.assertIn('9 missing', out)
        mine.write_text('os,debug\nlinux,on\n'); code, _, err = self.command(options, '--check', mine); self.assertEqual(code, 2); self.assertIn('says nothing about: python', err)
        self.assertEqual(self.command(options, '--mix', 2, '--json', '--out', mine)[0], 0); tests = json.loads(mine.read_text('utf8')); self.assertEqual((len(mine.read_text('utf8').splitlines()), self.command(options, '--mix', 2, '--check', mine)[0]), (len(tests) + 2, 0))
        mine.write_text(json.dumps(tests[:-1])); self.assertEqual(self.command(options, '--mix', 2, '--check', mine)[0], 1); mine.write_text('[1, 2]'); self.assertEqual(self.command(options, '--check', mine)[0], 2)
        mine.write_text('[{"n": 1, "ok": true}, {"n": 1, "ok": false}, {"n": 2, "ok": true}, {"n": 2, "ok": false}]'); self.assertEqual(self.command(self.file('n: 1, 2\nok: true, false\n'), '--check', mine)[0], 0)
        self.assertEqual(self.command(options, '--check', 'no such file')[0], 2)

    def test_what_is_printed(self):
        options = self.file('ssl: --with-ssl | --without-ssl\ndebug: | --enable-debug\nfast: | --fast\n'); code, out, err = self.command(options, '--mix', 2, '--args')
        self.assertEqual((code, out.splitlines()[0], len(out.splitlines())), (0, '--with-ssl', 4)); self.assertIn('4 tests instead of 8', err); self.assertIn('0 missing', err)
        code, out, err = self.command(options, '--mix', 2); self.assertEqual(out.splitlines()[:2], ['ssl,debug,fast', '--with-ssl,,'])
        self.assertIn('"debug": "--enable-debug"', self.command(options, '--json')[1])
        self.assertIn('10 tests instead of about 10^20.', self.command(self.file(''.join(f'o{i}\n' for i in range(66))), '--mix', 2)[2])
        self.assertIn('tests instead of 6.', self.command(self.file('a\nb\nc\nnever: a=on, b=on\n'), '--mix', 2)[2])

    def test_every_letter_can_be_written(self):
        """Windows often gives programs an output that knows few letters. The files must be right all the same, and the same on every computer."""
        options = self.file('langue: français, 中文\ntaille: "très grand", petit\ndebug\nnever: langue=中文, debug=on\n'); plan = Path(self.dir.name) / 'tests.csv'
        def start(program, *args):
            return subprocess.run([sys.executable, str(TOOL / program), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'ascii'})
        shown = start('fewtests.py', options, '--mix', 2); self.assertEqual(shown.returncode, 0, shown.stderr); self.assertIn('中文,', shown.stdout.decode('utf8')); self.assertNotIn(b'\r', shown.stdout)
        self.assertEqual(start('fewtests.py', options, '--mix', 2, '--out', plan).returncode, 0); self.assertEqual(plan.read_bytes(), shown.stdout)
        self.assertEqual(start('check.py', options, plan, '--mix', 2).returncode, 0)
        piped = subprocess.run([sys.executable, str(HERE / 'fewtests.py'), '-', '--mix', '2'], input=options.read_bytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE); self.assertEqual(piped.stdout, shown.stdout, piped.stderr)
        plan.write_bytes(b''.join(plan.read_bytes().splitlines(True)[:2])); short = start('check.py', options, plan, '--mix', 2); self.assertEqual(short.returncode, 1, short.stderr); self.assertIn(b'missing: langue=', short.stdout)

    def test_the_options_file_is_never_erased(self):
        options = self.file('a\nb\n'); code, _, err = self.command(options, '--out', options); self.assertEqual(code, 2); self.assertIn('would erase', err); self.assertEqual(options.read_bytes(), b'a\nb\n')
        code, _, err = self.command(options, '--out', Path(self.dir.name) / 'no such folder' / 'x.csv'); self.assertEqual(code, 2); self.assertIn('cannot write', err)


class Skill(Files):
    """What Claude, Codex and the other agents read."""

    def test_the_files_agree(self):
        version = fewtests.VERSION; claude, codex = (json.loads((HERE / p).read_text('utf8')) for p in ('.claude-plugin/plugin.json', 'plugin.json'))
        for key in ('name', 'version', 'description', 'license', 'repository'):
            self.assertEqual(claude[key], codex[key])
        self.assertEqual((claude['name'], claude['version']), ('fewtests', version))
        for p in ('.claude-plugin/marketplace.json', '.agents/plugins/marketplace.json'):
            shop = json.loads((HERE / p).read_text('utf8')); self.assertEqual((shop['name'], [x['name'] for x in shop['plugins']]), ('fewtests', ['fewtests']))

    def test_the_skill_says_what_the_tool_does(self):
        text = (SKILL / 'SKILL.md').read_text('utf8'); _, head, body = text.split('---\n', 2); head = dict(l.split(': ', 1) for l in head.splitlines())
        self.assertEqual(head['name'], SKILL.name); self.assertLessEqual(len(head['description']), 1024); self.assertNotRegex(head['description'], '[<>]'); self.assertLess(len(body.split()), 1200)
        _, help_text, _ = self.command_help(); known = set(re.findall(r'--[a-z]+', help_text)); example = re.search(r'```\n(.*?never:.*?)```', body, re.S)[1]
        self.assertLessEqual(set(re.findall(r'(?<![\w-])--[a-z]+(?![\w-])', body.replace(example, ''))) - {'--help'}, known); self.assertEqual(self.command(self.file(example), '--mix', 2)[0], 0)

    def command_help(self):
        r = subprocess.run([sys.executable, str(HERE / 'fewtests.py'), '--help'], stdout=subprocess.PIPE, stderr=subprocess.PIPE); return r.returncode, r.stdout.decode('utf8', 'replace'), r.stderr


if __name__ == '__main__':
    unittest.main()
