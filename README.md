# fewtests

A program with 30 on/off options can be set in more than a billion ways. Nobody can try them all. But most failures need only a few options
together. fewtests gives you a short list of tests that holds **every mix of 2, 3 or more options**. It can also run them, and tell you which
options cause each failure.

| On/off options | Every mix of 2 | Every mix of 3 | Every mix of 4 | Every mix of 5 |
|---|---|---|---|---|
| 10 | 6 tests | 12 tests | 24 tests | 56 tests |
| 20 | 8 | 18 | 39 | 126 |
| 40 | 9 | 24 | 67 | 136 |
| 66 | 10 | 30 | 67 | 136 |
| 100 | 10 | 33 | 98 | 202 |

Options can also have 3 values or more, and you can name the values that cannot go together.

## Try it now

You need Python 3.8 or later, and nothing else. It works without Internet and sends nothing. It is tested on Windows, Linux and macOS, with
Python 3.8, 3.11 and 3.15.

Download [fewtests.zip](https://github.com/Ossama-MOUSTAFA/fewtests/releases/latest/download/fewtests.zip) and unzip it, or use git:

```
git clone https://github.com/Ossama-MOUSTAFA/fewtests
```

`examples/demo.py` is a small program with 10 options, so up to 1,536 settings, and two bugs. In the folder of fewtests, type:

```
python fewtests.py examples/demo.txt --mix 2 --run "python examples/demo.py"
```

On Linux and macOS, write `python3` instead of `python`, both times. You will see:

```
9 tests instead of up to 1,536. Every mix of 2 options is in at least one test.
Checked: 198 mixes, 0 missing, 3 that your "never" lines forbid.
No known list fits these options, so this plan was built here.
test 1 of 9: ok
test 2 of 9: FAILS. It only needs: cache=off, threads=on
    to see it again: python examples/demo.py sqlite off off off on short on en light off
test 3 of 9: ok
test 4 of 9: FAILS, again with cache=off, threads=on
test 5 of 9: FAILS. It only needs: database=postgres, https=on, compress=on
    to see it again: python examples/demo.py postgres on on on off short on en light off
...
36 runs. 2 problem(s) found. One problem can hide another: correct them, then run the plan again.
```

The second bug needs 3 options together. A plan for every mix of 2 can meet it by luck, as here. A plan for every mix of 3 always meets it.

## Use it on your program

### 1. Write your options in a text file

```
# A line that starts with # is a comment
ssl:      openssl, gnutls, none
http2:    on, off
debug
never:    http2=on, ssl=none
```

- One option per line, then its values. **The first value is the usual one.**
- A name alone, like `debug`, means `off, on`.
- `never:` names values that cannot go together. You can write as many of these lines as you need.
- `never: http2=on, ssl!=openssl` means that http2 only works with openssl.

If your program is set with a command line, write the words of the command as values, with `|` between them. A value can be empty. There is a full
example in `examples/configure.txt`.

```
ssl:      --with-openssl | --with-gnutls | --without-ssl
debug:    | --enable-debug
folder:   --prefix=/tmp/try
```

### 2. Get your tests

```
python fewtests.py options.txt                     a table (CSV): one line per test, one column per option
python fewtests.py options.txt --args              the values only, ready for a command line
python fewtests.py options.txt --json              for another program
python fewtests.py options.txt --mix 2             every mix of 2 options (without it: 3)
python fewtests.py options.txt --out tests.csv     writes the tests in a file
```

The same options always give the same tests. The first tests hold as many pairs of options as possible, so that problems show early.

### 3. Run them

```
python fewtests.py options.txt --run ./build.sh
```

For each test, fewtests runs your command with the values after it, in the order of your file. Your command must:

- end with the exit code 0 when all is well, and another one when something is wrong;
- start from a clean folder each time, so that one test does not change the next one.

On Windows, it can be a `.bat` file: `--run .\build.bat`.

An empty value is left out, and a value with a space becomes several words. To keep it in one piece, write it with quotes in your options file:
`"light blue"`.

When a test fails, fewtests puts options back to their usual value, as long as the test still fails. In the end only the options that matter are
left. The line `to see it again` gives you the command to type.

## Which size of mix?

Start with `--mix 2`: it is quick. Use 3 when your program must be solid, and 4 or more when a test takes only seconds. According to
[NIST](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software), the American institute of standards, software failures come
from 1 to 6 variables together.

A real case: in December 2026, a plan of this kind met a problem in the development version of curl that needs 3 build options together. It was
[reported](https://github.com/curl/curl/issues/24580), and the curl team changed the build the next day.

## Is every mix really there?

Yes: fewtests counts all of them before it gives you the tests. The count is made by `check.py`, a separate program that shares no code with the
rest. You can use it on any list of tests, even one that you changed by hand:

```
python check.py options.txt tests.csv --mix 3
```

A known list for many options and big mixes can take minutes or hours to count. fewtests then says so, and relies on the full count that was made
when the list was added.

`python test_fewtests.py` runs the tests of fewtests itself, in about half a minute.

## Limits

- A failure that needs more options than the size of your mixes can be missed.
- On/off options without `never` lines get the best results: their lists come from a public table of the shortest known ones. They are ready up to
  484 options for mixes of 3, 200 for 4, 128 for 5 and 6, and 32 for 7. With more options than that, the plan is completed on the spot, which can
  take minutes (5 minutes for 600 options and mixes of 3). For mixes of 2 there is no limit.
- With 3 values or more, or with `never` lines, the plan is built on the spot. It is complete, but it is not always the shortest one. If most of
  your options have many values, also look at [PICT](https://github.com/microsoft/pict) and
  [CoverTable](https://github.com/walkframe/covertable). [This page](https://www.pairwise.org/efficiency.html) compares such tools.
- Big mixes with many `never` lines take time: about 20 seconds for 66 options, 8 such lines and every mix of 4. `--effort 10` looks longer for
  a shorter plan.

For on/off options and mixes of 2 to 6, the ready-made lists of fewtests are shorter than
[those of NIST](https://math.nist.gov/coveringarrays/), or as short. The only exception is mixes of 6 with 62 to 64 options.

## Where the lists come from

Mathematicians call them covering arrays, and people compete to find shorter ones. Those in the folder `lists` come from the
[public table](https://coveringarraytools.org/) kept by Christopher Smolen (doi:10.5281/zenodo.24168008). Many people found them: Christopher
Smolen, Charles Colbourn, Gerzson Kéri, Pengfei Lian, Tianqi Tang, Bai XunDi and others. 23 of the 131, all for mixes of 6 and 7, are by
Ossama Moustafa, who maintains fewtests. `lists/CREDITS.csv` names the authors of each list, and fewtests prints them with your plan.

For mixes of 2, fewtests uses a formula of Kleitman and Spencer, and of Katona (1973): no shorter list can exist. The plans built on the spot use the
method of Lei and Tai (1998), and failures are reduced with the method of Zeller and Hildebrandt (2002).

## Licence

The program is under the [MIT licence](LICENSE). The lists are under [CC BY 4.0](lists/LICENSE.txt): if you use one elsewhere, name its authors.

fewtests is a project of Ossama Moustafa. If something goes wrong, please open an issue with your options file.
