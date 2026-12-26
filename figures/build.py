"""Redraw every README figure from the repository's own result files:  python figures/build.py"""
import one_loan, pairs, scoreboard, timeline
from svg import both

for module, name in [(one_loan, 'one-loan'), (pairs, 'pairs'), (scoreboard, 'scoreboard'), (timeline, 'timeline')]:
    both(module.draw, name); print('drawn', name)
