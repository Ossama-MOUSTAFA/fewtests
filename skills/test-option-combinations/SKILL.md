---
name: test-option-combinations
description: Tests many options of a program together with very few runs, and finds the exact options that cause a failure. Use it for combinations of build flags, feature flags, config settings, command-line options or environments (OS, version, browser, database), for a bug that appears only with some settings, or to make a CI matrix shorter without missing a pair. Not for one option alone, and not for random input data.
license: MIT, and CC BY 4.0 for the files in scripts/lists
compatibility: Needs Python 3.8 or later. No other package, and no network.
---

# Test option combinations

The tool is `scripts/fewtests.py`, next to this file.

It makes a short list of tests, with every mix of 2 options (or 3, or more) in it.

It can run them, and shrink each failure to the few options that cause it.

| On/off options | All the cases | Every mix of 2 | Every mix of 3 |
|---|---|---|---|
| 10 | 1,024 | 6 tests | 12 tests |
| 40 | over 1 trillion | 9 tests | 24 tests |

## 1. Find the options

Look in the build files, `--help`, the config files, the feature flags, the environment variables and the CI files.

- Keep what changes the behaviour of the program.
- For a number or a free text, choose 2 or 3 typical values.
- Leave out what only gives a name or a place.
- When the input matters too, make it an option: `data: small, empty, accents`.

## 2. Write the options file

One option per line, with the usual value first:

```
database: sqlite, postgres, mysql
cache:    on, off
https:    off, on
workers:  1, 8
never:    database=sqlite, https=on
```

- The program must work when every option has its first value.
- `never:` names values that the program refuses on purpose, not values that fail.
- `never: https=on, database!=postgres` means that https only works with postgres.
- If the values are words of a command, put `|` between them. One can be empty: `debug: | --enable-debug`

## 3. Write one test command

Write a small script, in a language that the project already uses.

- It gets the values as arguments, in the order of the file: `sqlite on off 1`. An empty value is left out.
- It starts from a clean state, in its own temporary folder.
- It builds or starts the program with these values.
- It checks that the result is right, not only that the program starts.
- It prints what is wrong, and ends with an exit code other than 0. When all is well, the exit code is 0.
- It runs many times: it must not touch real data or a real service.

## 4. Run the tests

From the project's folder, with the full path of the tool. On Mac and Linux, write `python3`.

First, look at the list of tests:

```
python "<this folder>/scripts/fewtests.py" options.txt --mix 2
```

Then run them all, with your own test command after `--run`:

```
python "<this folder>/scripts/fewtests.py" options.txt --mix 2 --timeout 60 --json --out report.json --run "python one_test.py"
```

- `--timeout` is for one test, in seconds.
- The first line of the run says how long the whole list takes. Each new failure adds 10 to 20 runs, to find its cause.
- If it takes minutes, run it in the background. The progress goes to the error output, with every failure.
- If a test is quick, go on with `--mix 3`, even when `--mix 2` found a bug: it can find more.

## 5. Read the report

The exit code is 0 when all is well, 1 when a test fails, and 2 when the options file or the command is wrong.

```
{"mix": 2, "tests": 6, "runs": 9, "sometimes": [],
 "failures": [{"needs": {"cache": "off", "workers": "8"}, "tests": [4],
               "command": "python one_test.py sqlite off off 8",
               "exit_code": 1, "output": "wrong total: 41, not 42"}]}
```

- `needs` holds the values that are enough to make it fail, when all the others are usual.
- `command` shows the failure again, and `output` holds its last lines.
- `exit_code` is null when the test took too long.
- `sometimes` holds tests that fail, but not every time. Look for a race, or for something that two tests share.
- If the usual values already fail, nothing else is tested. Correct the program or your script first.

## 6. Finish

- Start from `needs` to find the cause in the code. Correct it if the user wants it.
- Run the same line again: one bug can hide another.
- If a bug must stay for now, put its `needs` in a `never:` line, only to look for the others. Tell the user.
- Tell the user how many tests ran, the size of the mixes, and the options of each bug.
- Be exact: a bug that needs more options than `--mix` can be missed.
- Offer to keep the options file and the script in the project, so that the tests can run again.

## A shorter CI matrix

Here no program runs: only the list matters.

- Put each list of the matrix in the options file, for example `python: 3.10, 3.12, 3.15`.
- Turn each `exclude` into a `never:` line.
- Ask for the list with `--mix 2 --json`, without `--run`. It gives one test per line.
- In GitHub Actions, put these tests under `include:`, in place of the lists and of `exclude`:

```
      matrix:
        include:
          - {"os": "ubuntu-24.04", "python": "3.10", "database": "sqlite"}
          - {"os": "macos-15", "python": "3.12", "database": "postgres"}
```

- Keep the quotes: without them, YAML reads `3.10` as `3.1`.
- Tell the user the number of jobs before and after. The first line that the tool prints gives both.
- The names of the jobs change. If a merge waits for some of them, the user must update that setting.

## More uses

**A list of tests that exists already.** `--check tests.csv --mix 2` names the mixes that it misses.

It reads a table whose first line names the options (CSV), or a list of objects (JSON).

**Only the list.** `--args` gives one line of values per test, and `--out tests.csv` writes a table.

The first test is always the usual settings, unless a `never:` line forbids them.
