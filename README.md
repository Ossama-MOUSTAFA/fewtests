# fewtests

**Find the options that break your program, with very few tests.**

![20 options, on or off: 1,048,576 cases to try everything, or 8 tests with fewtests](images/few-tests.svg)

Some bugs appear only when 2 options are used together.

fewtests tries **every mix of 2 options**, with very few tests.

When a test fails, it names the options that cause the bug.

## Made for AI agents

You ask, and your agent does the rest:

![You: find the options that break my program. Your agent: 10 tests instead of 896, 2 bugs found](images/agent.svg)

These are the real numbers of the [demo program](examples/demo.py).

## Give it to your agent

**Claude Code:** type this line in Claude.

```
/plugin install fewtests --marketplace Ossama-MOUSTAFA/fewtests
```

**Codex:** type these two lines in a terminal.

```
codex plugin marketplace add Ossama-MOUSTAFA/fewtests
codex plugin add fewtests@fewtests
```

**Cursor, Copilot, Gemini and others:** type this line in a terminal.

```
npx skills add Ossama-MOUSTAFA/fewtests
```

Then start a new chat, and ask with your own words. For example:

- "Find the options that break this program when they are used together."
- "Make our CI matrix shorter, with every pair still tested."

## How it works

![1. Your options. 2. Few tests: 6 instead of 24, and test 4 fails. 3. The cause: Safari and French together](images/how-it-works.svg)

**Why are 6 tests enough?** Because one test tries many pairs at the same time.

Take any two values: a test has them together. Here are three examples:

![The 6 tests, with three pairs marked: English and dark, Safari and French, Firefox and no login](images/pairs.svg)

## Good to know

- **Nothing is forgotten:** fewtests counts all the mixes before it starts.
- **More safety:** it can also try every mix of 3 options, or more.
- **Easy to install:** it only needs [Python](https://www.python.org/downloads/), 3.8 or later.
- **Private:** it works without Internet, and sends nothing.
- **Free:** it is open source.

## Without an agent

You can also use it by hand: [the manual](MANUAL.md) shows how, in one minute.

## About

I am Ossama Moustafa, and fewtests is my project.

Its shortest lists come from a [public table](https://coveringarraytools.org/).

People compete there to find shorter ones: 23 of the 131 lists are mine.

[This file](skills/test-option-combinations/scripts/lists/CREDITS.csv) names all the authors.

A question or a problem? [Write to me here](https://github.com/Ossama-MOUSTAFA/fewtests/issues).
