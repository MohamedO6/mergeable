#!/usr/bin/env python3
"""Compatibility entry point for the former Mergeable CLI."""
import sys
import pullflight

if __name__ == "__main__":
    sys.exit(pullflight.main())

# Preserve the original Python import for existing integrations.
sys.modules[__name__] = pullflight
