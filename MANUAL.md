# The manual of fewtests

New here? Start with [the short page](README.md).

- [Your options file](#your-options-file)
- [The commands](#the-commands)
- [Run the tests](#run-the-tests)
- [Mixes of 2, 3 or more?](#mixes-of-2-3-or-more)
- [Is every mix really there?](#is-every-mix-really-there)
- [Limits](#limits)
- [Where the lists come from](#where-the-lists-come-from)
- [Licence](#licence)

## Your options file

```
# A line that starts with # is a comment
ssl:      openssl, gnutls, none
http2:    on, off
debug
never:    http2=on, ssl=none
```

- One option per line, then its values. **The first value is the usual one.**
- A name alone, like `debug`, means `off, on`.
- `never:` names values that cannot go together. Write as many of these lines as you need.
- `never: http2=on, ssl!=openssl` means that http2 only works with openssl.

**Your options are words of a command?** Write these words as values, with `|` between them. A value can be empty. There is a full example in
`examples/configure.txt`.

```
ssl:      --with-openssl | --with-gnutls | --without-ssl
debug:    | --enable-debug
folder:   --prefix=/tmp/try
```

## The commands

```
python fewtests.py options.txt                     every mix of 3 options, as a table (CSV)
python fewtests.py options.txt --mix 2             every mix of 2 options. 4, 5 and more work too
python fewtests.py options.txt --out tests.csv     writes the tests in a file
python fewtests.py options.txt --args              only the values, ready for a command line
python fewtests.py options.txt --json              for another program
python fewtests.py options.txt --run ./test.sh     runs the tests
```

The same options always give the same tests. The first tests hold as many pairs of values as possible, so that bugs show early.

## Run the tests

For each test, fewtests runs your command with the values after it, in the order of your file. Your command must:

- end with the exit code 0 when all is well, and another one when something is wrong;
- start from a clean folder each time, so that one test does not change the next one.

On Windows, it can be a `.bat` file: `--run .\test.bat`.

An empty value is left out. A value with a space becomes several words: to keep it in one piece, write it with quotes in your file, like
`"light blue"`.

When a test fails, fewtests puts options back to their usual value, as long as the test still fails. In the end, only the options that matter are
left. The line `to see it again` gives you the command to type. One bug can hide another: correct them, then run the tests again.

## Mixes of 2, 3 or more?

Start with 2: it is quick. Use 3 when your program must be solid, and 4 or more when a test takes only seconds. According to
[NIST](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software), the American institute of standards, software failures come
from 1 to 6 variables together.

| On/off options | Every mix of 2 | Every mix of 3 | Every mix of 4 | Every mix of 5 |
|---|---|---|---|---|
| 10 | 6 tests | 12 tests | 24 tests | 56 tests |
| 20 | 8 | 18 | 39 | 126 |
| 40 | 9 | 24 | 67 | 136 |
| 66 | 10 | 30 | 67 | 136 |
| 100 | 10 | 33 | 98 | 202 |

A real case: in December 2026, a list of this kind met a problem in the development version of curl that needs 3 build options together. It was
[reported](https://github.com/curl/curl/issues/24580), and the curl team changed the build the next day.

## Is every mix really there?

Yes: fewtests counts all of them before it gives you the tests. The count is made by `check.py`, a separate program that shares no code with the
rest. You can use it on any list of tests, even one that you changed by hand:

```
python check.py options.txt tests.csv --mix 3
```

A known list for many options and big mixes can take minutes or hours to count. fewtests then says so, and relies on the full count that was made
when the list was added.

`python test_fewtests.py` tests fewtests itself, in about half a minute. GitHub does it on Windows, Linux and macOS, with Python 3.8, 3.11 and 3.15.

## Limits

- A bug that needs more options than the size of your mixes can be missed.
- On/off options without `never` lines get the shortest lists, because they come from a public table of the best known ones. They are ready up to
  484 options for mixes of 3, 200 for 4, 128 for 5 and 6, and 32 for 7. With more options, fewtests completes the list itself, which can take
  minutes (5 minutes for 600 options and mixes of 3). For mixes of 2 there is no limit.
- With 3 values or more, or with `never` lines, fewtests builds the list itself. No mix is missing, but the list is not always the shortest one. If
  most of your options have many values, also look at [PICT](https://github.com/microsoft/pict) and
  [CoverTable](https://github.com/walkframe/covertable). [This page](https://www.pairwise.org/efficiency.html) compares such tools.
- Big mixes with many `never` lines take time: about 20 seconds for 66 options, 8 such lines and every mix of 4. `--effort 10` looks longer for
  a shorter list.

For on/off options and mixes of 2 to 6, the ready-made lists of fewtests are shorter than
[those of NIST](https://math.nist.gov/coveringarrays/), or as short. The only exception is mixes of 6 with 62 to 64 options.

## Where the lists come from

Mathematicians call them covering arrays, and people compete to find shorter ones. Those in the folder `lists` come from the
[public table](https://coveringarraytools.org/) kept by Christopher Smolen (doi:10.5281/zenodo.24168008). Many people found them: Christopher
Smolen, Charles Colbourn, Gerzson Kéri, Pengfei Lian, Tianqi Tang, Bai XunDi and others. 23 of the 131 are mine, all for mixes of
6 and 7. `lists/CREDITS.csv` names the authors of each list, and fewtests prints them with your tests.

For mixes of 2, fewtests uses a formula of Kleitman and Spencer, and of Katona (1973): no shorter list can exist. The lists that fewtests builds
itself use the method of Lei and Tai (1998). To find the options that cause a bug, it uses the method of Zeller and Hildebrandt (2002).

## Licence

The program is under the [MIT licence](LICENSE). The lists are under [CC BY 4.0](lists/LICENSE.txt): if you use one elsewhere, name its authors.
