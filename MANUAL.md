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
python fewtests.py options.txt                    every mix of 3 options
python fewtests.py options.txt --mix 2            every mix of 2 options
python fewtests.py options.txt --out tests.csv    writes the tests in a file
python fewtests.py options.txt --args             only the values
python fewtests.py options.txt --json             for another program
python fewtests.py options.txt --run ./test.sh    runs the tests
```

- Bigger mixes work too, for example `--mix 4`.
- The same options always give the same tests.
- The first tests hold the most pairs of values, so bugs show early.

## Run the tests

For each test, fewtests runs your command with the values after it.

The values come in the order of your file.

**Your command must:**

- end with the exit code 0 when all is well, and another one if not;
- start from a clean folder, so that one test does not change the next one.

**Good to know:**

- On Windows, it can be a `.bat` file: `--run .\test.bat`.
- An empty value is left out.
- A value with a space becomes several words.
- To keep it in one piece, write it with quotes, like `"light blue"`.

**When a test fails**, fewtests looks for the options that matter.

It puts the others back to their usual value, as long as the test still fails.

The line `to see it again` gives you the command to type.

One bug can hide another: correct them, then run the tests again.

## Mixes of 2, 3 or more?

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

Use it on any list of tests, even one that you changed by hand:

```
python check.py options.txt tests.csv --mix 3
```

A big list that is already known can take minutes or hours to count.

fewtests then says so: the full count was made when the list was added.

**And fewtests itself?** `python test_fewtests.py` tests it in half a minute.

GitHub does it on Windows, Linux and macOS, with Python 3.8, 3.11 and 3.15.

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
- `lists/CREDITS.csv` names the authors of each list.
- fewtests prints their names with your tests.

**The methods:**

- Mixes of 2: Kleitman and Spencer, and Katona (1973). No shorter list can exist.
- Lists built by fewtests: Lei and Tai (1998).
- Options that cause a bug: Zeller and Hildebrandt (2002).

## Licence

- The program is under the [MIT licence](LICENSE).
- The lists are under [CC BY 4.0](lists/LICENSE.txt).
- If you use a list elsewhere, name its authors.
