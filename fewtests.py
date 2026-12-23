#!/usr/bin/env python3
"""fewtests: a short test plan for a program with many options.

    python fewtests.py options.txt                    every mix of 3 options is in at least one test
    python fewtests.py options.txt --mix 2            fewer tests: every mix of 2 options
    python fewtests.py options.txt --out tests.csv    writes the tests in a file
    python fewtests.py options.txt --args             one line per test, ready for a script
    python fewtests.py options.txt --run ./build.sh   runs every test, and finds the few options that break it

The options file has one option per line. The first value is the usual one:

    ssl:      openssl, gnutls, none
    http2:    on, off
    debug:    off, on
    never:    http2=on, ssl=none

Needs Python 3.8 or later, and nothing else. The manual is MANUAL.md.
"""
import argparse, collections, csv, hashlib, io, itertools, json, math, random, subprocess, sys
from pathlib import Path
import check

VERSION = '0.1.1'
LISTS = Path(__file__).resolve().parent / 'lists'
ones = getattr(int, 'bit_count', lambda x: bin(x).count('1'))


class Problem(Exception):
    """Something the user has to correct."""


def read(path):
    """Reads the options file. Returns ({option: [values]}, [{option: value} that must never happen together])."""
    options, rules = {}, []
    try:
        data = Path(path).read_bytes(); lines = data.decode('utf-16' if data[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig').splitlines()
    except OSError as e:
        raise Problem(f'cannot read {path}: {e.strerror}')
    except UnicodeDecodeError:
        raise Problem(f'cannot read {path}: please save this file as UTF-8')
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        name, colon, rest = line.partition(':'); name = name.strip(); parts = [p.strip() for p in rest.split('|' if '|' in rest else ',')]
        if name == 'never':
            rules.append((number, parts))
        elif not name or name in options:
            raise Problem(f'line {number}: ' + (f'the option "{name}" is there twice' if name else 'the option has no name'))
        elif colon and not rest.strip():
            raise Problem(f'line {number}: the option "{name}" has no value')
        elif len(set(parts)) < len(parts):
            raise Problem(f'line {number}: the option "{name}" has the same value twice')
        else:
            options[name] = parts if colon else ['off', 'on']
    if len(options) < 2:
        raise Problem('at least 2 options are needed')
    never = []
    for number, parts in rules:
        rule = {}
        for p in parts:
            o, equal, v = (x.strip() for x in p.partition('=')); other = o.endswith('!'); o = o.rstrip('! ')
            if not equal or o in rule:
                raise Problem(f'line {number}: write "never: option=value, option=value", with each option once')
            if o not in options:
                raise Problem(f'line {number}: there is no option "{o}"')
            if v not in options[o]:
                raise Problem(f'line {number}: "{o}" has no value "{v}", only: {", ".join(options[o])}')
            rule[o] = [x for x in options[o] if (x != v) == other]                  # option!=value stands for all its other values
        never += [dict(zip(rule, values)) for values in itertools.product(*rule.values())]
    return options, never


def mixes(levels, size):
    """How many mixes of `size` options there are, when option number i has levels[i] values."""
    found = [1] + [0] * size
    for v in levels:
        for j in range(size, 0, -1):
            found[j] += found[j - 1] * v
    return found[size]


# ---------------------------------------------------------------- the short lists that are already known

def pairs_list(k):
    """The shortest list for every mix of 2 on/off options, for any number of options (Kleitman and Spencer, Katona, 1973)."""
    n = next(n for n in itertools.count(4) if math.comb(n - 1, (n + 1) // 2) >= k)
    chosen = itertools.islice(itertools.combinations(range(n - 1), (n + 1) // 2), k)
    return [list(r) for r in zip(*([0] + [int(i in c) for i in range(n - 1)] for c in chosen))]


def best_list(size, k):
    """The shortest list we have for mixes of this size and k on/off options, or as many of them as our longest list has.
    Returns (tests, where it comes from), or None."""
    if size == 1:
        return [[0] * k, [1] * k], 'two tests are enough'
    if size == 2:
        return pairs_list(k), 'Kleitman and Spencer, and Katona (1973). No shorter list can exist'
    with open(LISTS / 'CREDITS.csv', encoding='utf8') as f:
        found = [(int(n), int(c), r) for r in csv.DictReader(f) for _, n, t, c, _ in [r['file'][:-4].split('_')] if int(t) == size]
    if not found:
        return None
    k = min(k, max(c for _, c, _ in found)); n, _, r = min((x for x in found if x[1] >= k), key=lambda x: x[:2])
    data = (LISTS / r['file']).read_bytes().replace(b'\r\n', b'\n')      # git can change the line endings on Windows
    if hashlib.sha256(data).hexdigest() != r['sha256']:
        raise Problem(f'the file lists/{r["file"]} was changed. Please take a new copy of fewtests')
    return [[int(x) for x in l.split()][:k] for l in data.decode().splitlines()], f'{r["file"]}, by {r["credit"]}. {r["link"]} ({r["licence"]})'


# ---------------------------------------------------------------- plans built here

def fresh(bits, seen, size):
    """How many groups of `size` bits of `bits` are inside none of the sets in `seen`."""
    if not seen:
        return math.comb(ones(bits), size)
    if size <= 1:
        for s in seen:
            bits &= ~s
        return ones(bits) if size else 0
    total = 0
    while bits:
        low = bits & -bits; bits ^= low
        total += fresh(bits, [s for s in seen if s & low], size - 1)
    return total


class Maker:
    """Builds a plan one option after the other (the IPO method of Lei and Tai, 1998).
    A test is a list with one value number per option, or None as long as the value is free."""

    def __init__(s, levels, rules, size, tell):
        s.levels, s.rules, s.size, s.tell, s.work = levels, rules, size, tell, 0
        s.ruled = sorted({c for r in rules for c, _ in r}); s.memo = {}; n = itertools.count()
        s.bit = [[1 << next(n) for _ in range(v)] for v in levels]                  # one bit for every value of every option

    def shuffled(s, things):
        return sorted(things, key=lambda _: s.random.random())

    def complete(s, key):
        """Values for the options of the rules, so that no rule is broken, or None if that is impossible. `key`: the values already chosen."""
        if key not in s.memo:
            at = dict(zip(s.ruled, key)); live = [r for r in s.rules if all(at[c] in (None, v) for c, v in r)]; out = None
            if not live:
                out = tuple(v or 0 for v in key)
            else:
                rule = min(live, key=lambda r: sum(at[c] is None for c, _ in r))
                tries = ((c, y) for c, v in rule if at[c] is None for y in range(s.levels[c]) if y != v)
                out = next(filter(None, (s.complete(tuple(y if o == c else x for o, x in zip(s.ruled, key))) for c, y in tries)), None)
            s.memo[key] = out
        return s.memo[key]

    def can(s, test):
        return not s.rules or s.complete(tuple(test[c] for c in s.ruled)) is not None

    def mask(s, test):
        return sum(s.bit[c][v] for c, v in enumerate(test) if v is not None)

    @staticmethod
    def put(test, mix):
        test = list(test)
        for c, v in mix:
            test[c] = v
        return test

    def from_list(s, rows, two):
        """Starts from a known list for the on/off options `two`. The other options, and the values that break a rule, are free.
        Any column can go to any option, and 0 and 1 can change places: we take the choice that breaks the rules in the fewest tests."""
        none, tries = [None] * len(s.levels), []
        for n in range(40 if s.rules else 1):
            columns = s.shuffled(range(len(rows[0]))); flip = [s.random.random() < .5 for _ in columns]
            tests = [s.put(none, ((c, r[x] ^ f) for c, x, f in zip(two, columns, flip))) for r in rows]; tries.append((sum(not s.can(t) for t in tests), n, tests))
        tests = min(tries)[2]; left = set(range(len(s.levels))) - set(two[:len(rows[0])])
        for t in tests:
            while not s.can(t):
                live = [r for r in s.rules if all(t[c] in (None, v) for c, v in r)]; broken = [r for r in live if all(t[c] == v for c, v in r)]
                often = collections.Counter(c for r in broken or live for c, _ in r if t[c] is not None)
                c = max(often, key=lambda c: (often[c], c in left, -c)); t[c] = None; left.add(c)
        return s.grow_all(tests, sorted(s.shuffled(sorted(left)), key=lambda c: -s.levels[c]))

    def from_nothing(s):
        """Starts from every mix of the few options that have the most values."""
        order = sorted(s.shuffled(range(len(s.levels))), key=lambda c: -s.levels[c]); first = order[:s.size]
        rows = (s.put([None] * len(s.levels), zip(first, v)) for v in itertools.product(*(range(s.levels[c]) for c in first)))
        return s.grow_all([t for t in rows if s.can(t)], order[s.size:])

    def grow_all(s, tests, order):
        done = [c for c in range(len(s.levels)) if c not in order]
        for n, c in enumerate(order, 1):
            s.tell(f'building a plan, option {n} of {len(order)}'); tests = s.grow(tests, c, done); done.append(c)
        return s.shorten(tests) if math.comb(len(s.levels), s.size - 1) * len(tests) < 200_000 else tests

    def grow(s, tests, c, done):
        """Gives option c a value in the tests, then adds the tests still needed for the mixes of c with the options in `done`."""
        inside = sum(b for d in done for b in s.bit[d]); met = [[] for _ in range(s.levels[c])]; m = min(s.size - 1, len(done))
        for t in tests:
            if t[c] is not None:
                met[t[c]].append(s.mask(t) & inside)
        for t in tests:
            if t[c] is None:
                bits = s.mask(t) & inside; able = [v for v in range(s.levels[c]) if s.can(s.put(t, [(c, v)]))]; s.work += sum(map(len, met)) + 1
                gain, _, _, v = max((fresh(bits, met[v], m) if len(able) > 1 else 1, -len(met[v]), s.random.random(), v) for v in able)
                if gain:                                                            # no gain: the value stays free, for a later mix
                    t[c] = v; met[v].append(bits)
        has = [[sum(1 << i for i, t in enumerate(tests) if t[d] == v) for v in range(s.levels[d])] for d in range(len(s.levels))]
        free = [t for t in tests if None in t]; masks = {id(t): s.mask(t) for t in free}; new = []

        def missing(start, left, rows, chosen):
            if not left:
                for v, b in enumerate(has[c]):
                    if not rows & b:
                        yield chosen + ((c, v),)
                return
            for i in range(start, len(done) - left + 1):
                for v, b in enumerate(has[done[i]]):
                    yield from missing(i + 1, left - 1, rows & b, chosen + ((done[i], v),))

        for mix in missing(0, m, (1 << len(tests)) - 1, ()):
            need = sum(s.bit[d][v] for d, v in mix); best, most = None, -1; s.work += len(free) + 1
            for t in free:
                same = ones(masks[id(t)] & need)
                if same == len(mix):
                    break                                                           # a test changed a moment ago already has it
                if same > most and all(t[d] in (None, v) for d, v in mix) and s.can(s.put(t, mix)):
                    best, most = t, same
            else:
                if best is None:
                    best = [None] * len(s.levels)
                    if not s.can(s.put(best, mix)):
                        continue                                                    # this mix can never happen
                    free.append(best); new.append(best)
                best[:] = s.put(best, mix); masks[id(best)] = s.mask(best)
        return tests + new

    def shorten(s, tests):
        """Frees every value that no mix needs, then puts two tests in one when they do not disagree."""
        changed = True
        while changed:
            changed = False; tests.sort(key=lambda t: t.count(None), reverse=True); masks = [s.mask(t) for t in tests]
            for i, t in enumerate(tests):
                for c in s.shuffled(range(len(t))):
                    if t[c] is not None:
                        b = s.bit[c][t[c]]; s.work += len(tests)
                        if not fresh(masks[i] ^ b, [masks[i] & o for j, o in enumerate(masks) if j != i and o & b], s.size - 1):
                            t[c] = None; masks[i] ^= b
            out = []
            for t in sorted(tests, key=lambda t: t.count(None)):
                for o in out:
                    both = [a if b is None else b for a, b in zip(t, o)]
                    if all(None in (a, b) or a == b for a, b in zip(t, o)) and s.can(both):
                        o[:] = both; changed = True; break
                else:
                    out.append(t)
            tests = out
        return tests

    def fill(s, tests):
        """Gives the values that are still free: the usual one, unless a rule forbids it."""
        tests = [s.put(t, zip(s.ruled, s.complete(tuple(t[c] for c in s.ruled)))) for t in tests]
        return [[v or 0 for v in t] for t in tests]


def in_order(levels, tests):
    """The same tests. The next one is always the one that has the most pairs of values not seen before, so that problems show early."""
    width = sum(levels); start = [sum(levels[:c]) for c in range(len(levels))]; left = []
    for t in tests:
        row = sum(1 << start[c] + v for c, v in enumerate(t)); left.append((t, sum(row << width * (start[c] + v) for c, v in enumerate(t))))
    seen, out = 0, []
    while left:
        i = max(range(len(left)), key=lambda i: (ones(left[i][1] & ~seen), -i)) if out else 0; t, pairs = left.pop(i); seen |= pairs; out.append(t)
    return out


def make(options, never, size, effort=1, tell=lambda s: None):
    """Returns (tests as value numbers, where the list comes from, or '' if the plan was built here). Always the same plan for the same options."""
    names = list(options); levels = [len(options[o]) for o in names]; k = len(names); size = min(size, k)
    rules = [[(names.index(o), options[o].index(v)) for o, v in r.items()] for r in never]; two = [c for c in range(k) if levels[c] == 2]
    m = Maker(levels, rules, size, tell); known = best_list(size, len(two)) if len(two) >= size else None; source = ''
    if not m.can([None] * k):
        raise Problem('the "never" lines forbid every possible test')
    if known and len(known[0][0]) == k and not rules:
        tests, source = known
    else:
        ways = [lambda: m.from_list(known[0], two)] if known else []; plans = []; least = math.prod(sorted(levels)[-size:])
        if least <= 20_000 and not (known and mixes(levels, size) > 3_000_000 * effort):
            ways.append(m.from_nothing)
        if not ways:
            raise Problem('too many values for mixes of this size. Please try a smaller --mix')
        # The search stops after an amount of work, not of time, so that every computer finds the same plan.
        while len(plans) < len(ways) or (m.work < 2_000_000 * effort and len(plans) < 200 * effort and (rules or min(plans)[0] > least)):
            n = len(plans); way = n % len(ways) if n < 2 * len(ways) else min(plans)[2]; m.random = random.Random(n); tests = ways[way]()
            plans.append((len(tests), n, way, tests))
        tests = m.fill(min(plans)[3])
    if not rules:                                                                   # any value can then play the usual one: test 1 becomes the usual settings
        tests = [[0 if v == f else f if v == 0 else v for v, f in zip(t, tests[0])] for t in tests]
    return in_order(levels, tests), source


# ---------------------------------------------------------------- running the tests

def run(command, options, never, tests, say):
    """Runs every test. When one fails, puts options back to their usual value as long as it still fails (ddmin, Zeller 2002)."""
    names = list(options); usual = {o: options[o][0] for o in names}; known = []; runs = unsure = 0

    def line(t):
        return ' '.join([command, *(t[o] for o in names if t[o])])

    def fails(t):
        nonlocal runs
        runs += 1; return subprocess.run(line(t), shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0

    def allowed(t):
        return not any(all(t[o] == v for o, v in r.items()) for r in never)

    def show(cause):
        return ', '.join(f'{o}={v}' for o, v in cause.items())

    if allowed(usual) and fails(usual):
        raise Problem(f'the usual values already fail, so the other tests would teach nothing. Please look at this first: {line(usual)}')
    for i, t in enumerate(tests, 1):
        if t == usual or not fails(t):
            say(f'test {i} of {len(tests)}: ok'); continue
        cause = next((c for c in known if all(t[o] == v for o, v in c.items())), None)
        if cause:
            say(f'test {i} of {len(tests)}: FAILS, again with {show(cause)}'); continue
        if not fails(t):
            say(f'test {i} of {len(tests)}: FAILS, but not every time: {line(t)}'); unsure += 1; continue
        keep, n = [o for o in names if t[o] != usual[o]], 2
        while len(keep) > 1:
            size = max(1, len(keep) // n)
            for j in range(0, len(keep), size):
                less = keep[:j] + keep[j + size:]; new = {**usual, **{o: t[o] for o in less}}
                if less and allowed(new) and fails(new):
                    keep, n = less, max(n - 1, 2); break
            else:
                if size == 1:
                    break
                n = min(2 * n, len(keep))
        cause = {o: t[o] for o in keep}; known.append(cause)
        say(f'test {i} of {len(tests)}: FAILS. It only needs: {show(cause)}\n    to see it again: {line({**usual, **cause})}')
    say(f'{runs} runs. ' + (f'{len(known) + unsure} problem(s) found. One problem can hide another: correct them, then run the plan again.' if known or unsure else 'No problem found.'))
    return bool(known or unsure)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('options', help='the options file'); p.add_argument('--mix', type=int, default=3, metavar='N', help='every mix of N options is tested (default: 3)')
    p.add_argument('--args', action='store_true', help='one line per test, with the values only'); p.add_argument('--json', action='store_true', help='the tests as JSON')
    p.add_argument('--out', metavar='FILE', help='writes the tests in FILE (as UTF-8) instead of showing them')
    p.add_argument('--run', metavar='COMMAND', help='runs COMMAND with the values of each test after it. A test fails when the exit code is not 0')
    p.add_argument('--effort', type=float, default=1, metavar='N', help='when no known list fits: looks N times longer for a shorter plan (default: 1)')
    p.add_argument('--version', action='version', version=f'fewtests {VERSION}')
    a = p.parse_args(argv); live = sys.stderr.isatty(); say = lambda s: print(('\r' + ' ' * 60 + '\r' if live else '') + s, file=sys.stderr, flush=True)
    tell = (lambda s: print(f'\r{s:<60}', end='', file=sys.stderr, flush=True)) if live else (lambda s: None)
    try:
        if a.mix < 1:
            raise Problem('--mix must be 1 or more')
        options, never = read(a.options); names = list(options); levels = [len(v) for v in options.values()]; size = min(a.mix, len(names))
        rows, source = make(options, never, size, a.effort, tell); tests = [{o: options[o][v] for o, v in zip(names, r)} for r in rows]
        every = math.prod(levels); every = f'{every:,}' if every < 10 ** 12 else f'about 10^{round(sum(map(math.log10, levels)))}'
        say(f'{len(tests)} tests instead of {"up to " if never else ""}{every}. Every mix of {size} options is in at least one test.')
        if source and mixes(levels, size - 1) > 10_000_000:                         # a full count would take minutes or hours, and it is already done
            say(f'Checked: this list was counted in full when it was added to fewtests. To count it again: check.py --mix {size}')
        else:
            total, impossible, missing, wrong = check.count(options, never, tests, size, tell)
            if missing or wrong:
                raise Problem(f'this plan is wrong ({len(missing)} mixes missing, {len(wrong)} tests not allowed). The mistake is in fewtests: please report it')
            say(f'Checked: {total:,} mixes, 0 missing' + (f', {impossible:,} that your "never" lines forbid.' if impossible else '.'))
        say(f'List: {source}.' if source else 'No known list fits these options, so this plan was built here.')
        if a.args:
            text = ''.join(' '.join(t[o] for o in names if t[o]) + '\n' for t in tests)
        elif a.json:
            text = json.dumps(tests, ensure_ascii=False) + '\n'
        else:
            table = io.StringIO(); w = csv.DictWriter(table, names, lineterminator='\n'); w.writeheader(); w.writerows(tests); text = table.getvalue()
        if a.out:
            try:
                if Path(a.out).exists() and Path(a.out).samefile(a.options):
                    raise Problem('--out would erase your options file. Please give another name')
                Path(a.out).write_bytes(text.encode('utf8'))
            except OSError as e:
                raise Problem(f'cannot write {a.out}: {e.strerror}')
            say(f'The tests are in {a.out}.')
        if a.run:
            return int(run(a.run, options, never, tests, say))
        if not a.out:
            if not sys.stdout.isatty() and hasattr(sys.stdout, 'reconfigure'):          # the same bytes in a file or a pipe on every computer
                sys.stdout.reconfigure(encoding='utf-8', newline='\n')
            sys.stdout.write(text)
        return 0
    except Problem as e:
        say(f'fewtests: {e}'); return 2
    except KeyboardInterrupt:
        say('fewtests: stopped'); return 130


if __name__ == '__main__':
    sys.exit(main())
