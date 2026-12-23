#!/usr/bin/env python3
"""Counts every mix of a test plan, to be sure that none is missing.

    python check.py options.txt plan.csv --mix 3

It shares no code with fewtests.py, on purpose: a mistake in one is not repeated in the other.
Exit code: 0 if the plan is complete, 1 if a mix is missing or a test is not allowed, 2 if a file cannot be read.
"""
import argparse, csv, json, re, sys


def data(path):
    """What a file holds. The name - is the standard input."""
    if str(path) == '-':
        return sys.stdin.buffer.read()
    with open(path, 'rb') as f:
        return f.read()


def text(path):
    """The text of a file. Some versions of PowerShell write UTF-16."""
    d = data(path)
    return d.decode('utf-16') if d.startswith((b'\xff\xfe', b'\xfe\xff')) else d.decode('utf-8-sig')


def read_options(path):
    """Returns ({option: [values]}, [{option: value} that must never happen together])."""
    lines = [l.strip() for l in text(path).splitlines()]; lines = [l for l in lines if l and l[0] != '#']; options, never = {}, []
    split = lambda s: [x.strip() for x in (s.split('|') if '|' in s else s.split(','))]
    for l in lines:
        if not re.match(r'never\s*:', l):
            m = re.match(r'([^:]*?)\s*(?::(.*))?$', l); options[m[1]] = split(m[2]) if m[2] is not None else ['off', 'on']
    for l in lines:
        if re.match(r'never\s*:', l):
            rules = [{}]
            for part in split(l.split(':', 1)[1]):
                o, no, v = re.match(r'(.*?)\s*(!?)=\s*(.*)$', part).groups()
                rules = [{**r, o: x} for r in rules for x in ([x for x in options[o] if x != v] if no else [v])]      # o!=v stands for all the other values
            never += rules
    return options, never


def can_exist(fixed, options, never):
    """Tries to complete these values into a test that breaks no `never` line."""
    live = [r for r in never if all(fixed.get(o, v) == v for o, v in r.items())]
    if any(all(o in fixed for o in r) for r in live):
        return False
    if not live:
        return True
    o = next(o for o in live[0] if o not in fixed)
    return any(can_exist({**fixed, o: v}, options, never) for v in options[o])


def count(options, never, tests, size, tell=lambda s: None):
    """Looks at every mix of `size` options. Returns (how many exist, how many can never happen, the missing ones, the tests that are not allowed)."""
    names = list(options); k = len(names); size = min(size, k); bit, places = {}, []
    for o in names:
        for v in options[o]:
            bit[o, v] = 1 << len(places); places.append((o, v))
    wrong = [i for i, t in enumerate(tests, 1) if any(t.get(o) not in options[o] for o in names) or any(all(t[o] == v for o, v in r.items()) for r in never)]
    good = [t for i, t in enumerate(tests, 1) if i not in wrong]; mask = [sum(bit[o, t[o]] for o in names) for t in good]
    after = [sum(bit[o, v] for o in names[i:] for v in options[o]) for i in range(k + 1)]; ruled = {o for r in never for o in r}; known = {}
    total = impossible = 0; missing = []

    def look(start, left, groups):
        """Groups of tests that agree on the options chosen so far. The last option of the mix is looked at for all options at once."""
        nonlocal total, impossible
        if not left:
            for chosen, rows in groups:
                met = 0
                for r in rows:
                    met |= mask[r]
                total += after_count[start]; lack = after[start] & ~met
                while lack:
                    low = lack & -lack; lack ^= low; mix = dict(chosen + (places[low.bit_length() - 1],)); key = tuple(sorted(x for x in mix.items() if x[0] in ruled))
                    if key not in known:
                        known[key] = can_exist(dict(key), options, never)
                    if known[key]:
                        missing.append(mix)
                    else:
                        impossible += 1
            return
        for i in range(start, k - left):
            o = names[i]
            if left == size - 1:
                tell(f'checking, {100 * i // k} %')
            look(i + 1, left - 1, [(chosen + ((o, v),), [r for r in rows if good[r][o] == v]) for chosen, rows in groups for v in options[o]])

    after_count = [bin(a).count('1') for a in after]
    look(0, size - 1, [((), range(len(good)))])
    return total, impossible, missing, wrong


def report(options, never, plan, size):
    """Counts the mixes in a file of tests and prints the result. Returns the exit code. The file is a table (CSV), or a list of objects (JSON)."""
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')                       # some Windows consoles cannot show every letter
    try:
        body = text(plan)
        if body.lstrip()[:1] == '[':
            rows = [{o: v if isinstance(v, str) else json.dumps(v) for o, v in r.items()} for r in json.loads(body)]; names = {o for r in rows for o in r}
        else:
            table = csv.DictReader(body.splitlines()); rows = list(table); names = table.fieldnames or ()
        lack = [o for o in options if o not in names]; tests = [{o: v for o, v in r.items() if o in options} for r in rows]
    except (OSError, ValueError, AttributeError) as e:
        print(f'check: cannot read {plan}: {e}', file=sys.stderr); return 2
    if lack:
        print(f'check: {plan} says nothing about: {", ".join(lack)}. In a table (CSV), the first line must name the options', file=sys.stderr); return 2
    total, impossible, missing, wrong = count(options, never, tests, size); size = min(size, len(options))
    print(f'{len(tests)} tests, {len(options)} options, {total:,} mixes of {size}: {impossible:,} can never happen, {len(missing):,} missing.')
    for m in missing[:10]:
        print('  missing:', ', '.join(f'{o}={v}' for o, v in m.items()))
    if len(missing) > 10:
        print('  ...')
    if wrong:
        print('  tests that are not allowed:', ', '.join(map(str, wrong[:20])))
    return int(bool(missing or wrong))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('options'); p.add_argument('plan', help='the tests, as a CSV or a JSON file'); p.add_argument('--mix', type=int, default=3, help='size of the mixes (default: 3)')
    a = p.parse_args()
    try:
        options, never = read_options(a.options)
    except (OSError, ValueError, KeyError, AttributeError) as e:
        print(f'check: cannot read {a.options}: {type(e).__name__} {e}', file=sys.stderr); sys.exit(2)
    sys.exit(report(options, never, a.plan, a.mix))
