#!/usr/bin/env python3
"""Minimal reproduction template — adapt, then run BEFORE and AFTER the fix.

Rules:
- Smallest input that shows the reported behaviour, nothing else.
- It must fail on current main for the reported reason.
- After the fix, the same script must pass unchanged.
- Paste both outputs into the PR description as evidence.
"""

import sys


def reproduce() -> bool:
    """Return True if the bug is present, False if behaviour is correct."""
    # TODO: replace with the smallest call that triggers the issue.
    # from your_package import the_function
    # result = the_function(minimal_input)
    # print(f"result: {result!r}")
    # return result != expected_value
    raise NotImplementedError("fill in the reproduction")


if __name__ == "__main__":
    try:
        bug_present = reproduce()
    except Exception as exc:  # the crash IS the reproduction
        print(f"BUG REPRODUCED: {type(exc).__name__}: {exc}")
        sys.exit(1)
    if bug_present:
        print("BUG REPRODUCED: wrong result (see above)")
        sys.exit(1)
    print("OK: behaviour is correct")
    sys.exit(0)
