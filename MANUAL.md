# The manual of fewtests

New here? Start with [the short page](README.md).

- [Try it in one minute](#try-it-in-one-minute)
- [Use it for your program](#use-it-for-your-program)
- [Your options file](#your-options-file)
- [The commands](#the-commands)
- [Run the tests](#run-the-tests)
- [Mixes of 2, 3 or more?](#mixes-of-2-3-or-more)
- [Is every mix really there?](#is-every-mix-really-there)
- [For AI agents](#for-ai-agents)
- [Limits](#limits)
- [Where the lists come from](#where-the-lists-come-from)
- [Licence](#licence)

## Try it in one minute

1. Install [Python](https://www.python.org/downloads/) if you do not have it.
2. [Download fewtests.zip](https://github.com/Ossama-MOUSTAFA/fewtests/releases/latest/download/fewtests.zip) and unzip it.
3. In its folder, type this line:

```
python fewtests.py examples/demo.txt --mix 2 --run "python examples/demo.py"
```

On Mac and Linux, write `python3`, both times.

The demo is a small program with 10 options and two bugs.

With 10 tests, fewtests finds both bugs, and the options that cause them:

```
test 2 of 10: FAILS. It only needs: cache=off, threads=on
test 4 of 10: FAILS. It only needs: database=postgres, https=on, compress=on
```

## Use it for your program

**1. Write your options in a file**, for example `options.txt`.

One option per line, with the usual value first:

```
browser:   chrome, firefox, safari
language:  english, french
dark_mode: off, on
login:     yes, no
```

**2. Ask for your tests.** Each line of the answer is one test to do.

```
python fewtests.py options.txt --mix 2
```

**3. Or let fewtests do the tests**, with your own command.

```
python fewtests.py options.txt --mix 2 --run ./test.sh
```

It runs `./test.sh chrome english off yes`, then the next test, and so on.

When your command ends with an error, the test fails.

On Windows, write `.\test.bat`.

## Your options file

```
# A line that starts with # is a comment
ssl:      openssl, gnutls, none
http2:    on, off
debug
never:    http2=on, ssl=none
```

- Write one option per line, then its values.
- **The first value is the usual one.**
- A name alone, like `debug`, means `off, on`.
- `never:` names values that cannot go together.
- Write as many `never:` lines as you need.
- `never: http2=on, ssl!=openssl` means that http2 only works with openssl.

**Your options are words of a command?**

Write these words as values, with `|` between them. A value can be empty.

```
ssl:      --with-openssl | --with-gnutls | --without-ssl
debug:    | --enable-debug
folder:   --prefix=/tmp/try
```

There is a full example in `examples/configure.txt`.

## The commands

```
python fewtests.py options.txt                     every mix of 3 options
python fewtests.py options.txt --mix 2             every mix of 2 options
python fewtests.py options.txt --out tests.csv     writes the tests in a file
python fewtests.py options.txt --args              only the values
python fewtests.py options.txt --json              for another program
python fewtests.py options.txt --run ./test.sh     runs the tests
python fewtests.py options.txt --check tests.csv   checks your own list
```

- Bigger mixes work too, for example `--mix 4`.
- The same options always give the same tests.
- The first test is your usual settings, unless a `never:` line forbids them.
- The next ones hold the most pairs of values, so bugs show early.

## Run the tests

For each test, fewtests runs your command with the values after it.

The values come in the order of your file.

**Your command must:**

- end with the exit code 0 when all is well, and another one if not;
- start from a clean folder, so that one test does not change the next one.

**Good to know:**

- `--timeout 60` stops a test after 60 seconds, and counts it as a failure.
- On Windows, your command can be a `.bat` file: `--run .\test.bat`.
- An empty value is left out.
- A value with a space becomes several words.
- To keep it in one piece, write it with quotes, like `"light blue"`.

**When a test fails**, fewtests looks for the options that matter.

It puts the others back to their usual value, as long as the test still fails.

The line `to see it again` gives you the command to type.

One bug can hide another: correct them, then run the tests again.

## Mixes of 2, 3 or more?

A mix of 2 is two values together. Here are three of them, in a list of 6 tests:

![The 6 tests, with three pairs marked: English and dark, Safari and French, Firefox and no login](images/pairs.svg)

- **Start with 2:** it is quick.
- **Use 3** when your program must be solid.
- **Use 4 or more** when a test takes only seconds.

The number of tests, for on/off options:

| Options | Mixes of 2 | Mixes of 3 | Mixes of 4 | Mixes of 5 |
|---|---|---|---|---|
| 10 | 6 | 12 | 24 | 56 |
| 20 | 8 | 18 | 39 | 126 |
| 40 | 9 | 24 | 67 | 136 |
| 66 | 10 | 30 | 67 | 136 |
| 100 | 10 | 33 | 98 | 202 |

**Why it works:** software failures come from 1 to 6 variables together.

[NIST](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software), the American institute of standards, says so.

**A real case:** in December 2026, a list of this kind met a problem in curl.

It was in the development version, and it needs 3 build options together.

I [reported it](https://github.com/curl/curl/issues/24580), and the curl team changed the build the next day.

## Is every mix really there?

Yes: fewtests counts all of them before it gives you the tests.

The count is made by `check.py`, which shares no code with the rest.

Use it on any list of tests, even one that you wrote by hand:

```
python fewtests.py options.txt --check tests.csv --mix 3
```

It names the mixes that are missing.

Your list is a table whose first line names the options (CSV), or a list in JSON.

A big list that is already known can take minutes or hours to count.

fewtests then says so: the full count was made when the list was added.

**And fewtests itself?** `python test_fewtests.py` tests it in about a minute.

GitHub does it on Windows, Linux and macOS, with Python 3.8, 3.11 and 3.15.

## For AI agents

fewtests is a skill: a folder that tells an agent when and how to use the tool.

It is in [this folder](skills/test-option-combinations/SKILL.md), and any agent that reads skills can use it.

- Put this folder where your agent keeps its skills.
- Or install it with one of the lines of [the short page](README.md#give-it-to-your-agent).
- Your agent needs a terminal, and Python.
- The line with `npx` uses an installer made by [Vercel](https://github.com/vercel-labs/skills), and it needs Node.

`--json` with `--run` gives a report that an agent reads easily.

For each failure, it holds the options that matter, the command and the last lines.

The exit code is 0 when all is well, 1 when a test fails, and 2 for a mistake.

## Limits

**A bug can be missed** if it needs more options than the size of your mixes.

**On/off options without `never` lines** get the shortest lists.

They come from a public table of the best known ones, up to these sizes:

| Mixes of | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| Options | no limit | 484 | 200 | 128 | 128 | 32 |

- With more options, fewtests completes the list itself.
- This can take minutes: 5 minutes for 600 options and mixes of 3.

**With 3 values or more, or with `never` lines**, fewtests builds the list.

- No mix is missing, but the list is not always the shortest one.
- `--effort 10` looks longer for a shorter list.
- Big mixes with many `never` lines take time.
- For example, 66 options, 8 such lines and mixes of 4 take 20 seconds.

**Most of your options have many values?** Look at these tools too:

- [PICT](https://github.com/microsoft/pict)
- [CoverTable](https://github.com/walkframe/covertable)
- [a page that compares such tools](https://www.pairwise.org/efficiency.html)

**And the [lists of NIST](https://math.nist.gov/coveringarrays/)?** For on/off options and mixes of 2 to 6:

- the ready-made lists of fewtests are shorter, or as short;
- the only exception is mixes of 6 with 62 to 64 options.

## Where the lists come from

Mathematicians call them covering arrays.

People compete to find shorter ones, in a [public table](https://coveringarraytools.org/).

Christopher Smolen keeps this table (doi:10.5281/zenodo.24168008).

- 23 of the 131 lists are mine, all for mixes of 6 and 7.
- Others come from Christopher Smolen, Charles Colbourn and Gerzson Kéri.
- Others come from Pengfei Lian, Tianqi Tang, Bai XunDi and more people.
- [CREDITS.csv](skills/test-option-combinations/scripts/lists/CREDITS.csv) names the authors of each list.
- fewtests prints their names with your tests.

**The methods:**

- Mixes of 2: Kleitman and Spencer, and Katona (1973). No shorter list can exist.
- Lists built by fewtests: Lei and Tai (1998).
- Options that cause a bug: Zeller and Hildebrandt (2002).

## Licence

- The program is under the [MIT licence](LICENSE).
- The lists are under [CC BY 4.0](skills/test-option-combinations/scripts/lists/LICENSE.txt).
- If you use a list elsewhere, name its authors.
