"""Backward-compatible facade for Toast's security library.

New development belongs in :mod:`toasted_traveller.security_core`. This facade keeps
0.3.x imports and Toast module names working while the legacy analyzers are migrated.
"""
from .security_core.legacy import *  # noqa: F401,F403
