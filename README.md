# fewtests

**Test all your options with very few tests.**

Some bugs appear only when 2 or 3 options are used together.

You cannot try everything: 20 on/off options make over a million cases.

fewtests gives you a short list of tests, with **every mix of 2 options** in it.

When a test fails, it finds the options that cause the bug.

| On/off options | All the cases | Every mix of 2 | Every mix of 3 |
|---|---|---|---|
| 10 | 1,024 | **6** tests | **12** tests |
| 20 | over 1 million | **8** tests | **18** tests |
| 40 | over 1 trillion | **9** tests | **24** tests |
| 100 | a 31-digit number | **10** tests | **33** tests |

## Try it in one minute

1. Install [Python](https://www.python.org/downloads/) if you do not have it.
2. [Download fewtests.zip](https://github.com/Ossama-MOUSTAFA/fewtests/releases/latest/download/fewtests.zip) and unzip it.
3. In its folder, type this line:

```
python fewtests.py examples/demo.txt --mix 2 --run "python examples/demo.py"
```

On Mac and Linux, write `python3`, both times.

The demo is a small program with 10 options and two bugs.

With 9 tests, fewtests finds both bugs, and the options that cause them:

```
test 2 of 9: FAILS. It only needs: cache=off, threads=on
test 5 of 9: FAILS. It only needs: database=postgres, https=on, compress=on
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

**2. Ask for your tests.**

```
python fewtests.py options.txt --mix 2
```

You get 6 tests instead of 24. Each line is one test to do:

```
browser,language,dark_mode,login
chrome,english,off,yes
safari,english,on,no
firefox,french,on,yes
safari,french,off,yes
chrome,french,on,no
firefox,english,off,no
```

Take any two values, like `safari` and `french`: a test has them together.

**3. Or let fewtests do the tests**, with your own command.

```
python fewtests.py options.txt --mix 2 --run ./test.sh
```

It runs `./test.sh chrome english off yes`, then the next test, and so on.

When your command ends with an error, the test fails.

On Windows, write `.\test.bat`.

## Good to know

- **More safety:** `--mix 3` tests every mix of 3 options.
- **Two values cannot go together?** Add `never: browser=safari, dark_mode=on`
- **Nothing is forgotten:** fewtests counts all the mixes before it answers.
- **Private:** it works without Internet, and sends nothing.
- **Free:** it is open source.

To know more, read [the manual](MANUAL.md).

## About

I am Ossama Moustafa, and fewtests is my project.

Its shortest lists come from a [public table](https://coveringarraytools.org/).

People compete there to find shorter ones: 23 of the 131 lists are mine.

[This file](lists/CREDITS.csv) names all the authors.

A question or a problem? [Write to me here](https://github.com/Ossama-MOUSTAFA/fewtests/issues).
