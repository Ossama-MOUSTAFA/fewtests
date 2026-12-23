# fewtests

**Test all your options with very few tests.**

Programs have options: on or off, English or French, fast or slow. Some bugs appear only when 2 or 3 options are used together.
But you cannot try everything: with 20 on/off options, there are already more than a million ways to set your program.

fewtests gives you a short list of tests. In this list, **every mix of 2 options is tested** (or every mix of 3, if you want more).
When a test fails, fewtests finds the options that cause the bug.

| On/off options | All the ways to set them | Tests for every mix of 2 | Tests for every mix of 3 |
|---|---|---|---|
| 10 | 1,024 | **6** | **12** |
| 20 | more than 1 million | **8** | **18** |
| 40 | more than 1 trillion | **9** | **24** |
| 100 | a number with 31 digits | **10** | **33** |

## Try it in one minute

You need [Python](https://www.python.org/downloads/) 3.8 or later, and nothing else.

1. [Download fewtests.zip](https://github.com/Ossama-MOUSTAFA/fewtests/releases/latest/download/fewtests.zip) and unzip it.
2. In its folder, type this line. On Mac and Linux, write `python3`, both times.

```
python fewtests.py examples/demo.txt --mix 2 --run "python examples/demo.py"
```

The demo is a small program with 10 options and two bugs. With 9 tests, fewtests finds both bugs, and names the options that cause them:

```
test 2 of 9: FAILS. It only needs: cache=off, threads=on
test 5 of 9: FAILS. It only needs: database=postgres, https=on, compress=on
```

## Use it for your program

**1. Write your options in a file**, for example `options.txt`. One option per line, with the usual value first.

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

Take any two values, for example `safari` and `french`: at least one test has them together.

**3. Or let fewtests do the tests**, with your own command. On Windows, write `.\test.bat`.

```
python fewtests.py options.txt --mix 2 --run ./test.sh
```

It runs `./test.sh chrome english off yes`, then the next test, and so on. When your command ends with an error, the test fails.

## Good to know

- **More safety:** `--mix 3` tests every mix of 3 options.
- **Two values cannot go together?** Add a line to your file: `never: browser=safari, dark_mode=on`
- **Nothing is forgotten:** fewtests counts all the mixes before it gives you the tests.
- **Private and free:** it works without Internet, sends nothing, and is open source.

Want to know more? Read [the manual](MANUAL.md).

## About

I am Ossama Moustafa, and fewtests is my project. Its shortest lists come from a [public table](https://coveringarraytools.org/), where people
compete to find shorter ones. 23 of the 131 lists are mine, and [this file](lists/CREDITS.csv) names all the authors.

A question or a problem? [Write to me here](https://github.com/Ossama-MOUSTAFA/fewtests/issues).
