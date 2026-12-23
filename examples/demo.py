"""A small program that pretends to start with the options it receives. It has two bugs, for the example."""
import sys

names = 'database cache https compress threads log login language theme offline'.split()
o = dict(zip(names, sys.argv[1:]))

if o['cache'] == 'off' and o['threads'] == 'on':                                        # needs 2 options
    sys.exit('crash: two threads write at the same place')
if o['https'] == 'on' and o['compress'] == 'on' and o['database'] == 'postgres':        # needs 3 options
    sys.exit('crash: the answer is cut')
print('started with', o)
