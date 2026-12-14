"""Follow the scheduling boundary through to the available musical choices."""

import doctest

from score import home


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(home))
    return suite
