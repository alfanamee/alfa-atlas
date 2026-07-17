"""Plugin discovery root.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 18, each
immediate child package of this package represents one plugin, e.g.:

    plugins/
        paper_trading/
        research/
        exchange/
        analytics/

This package currently contains no plugins. Business capabilities are
added here in later, separately-approved milestones without modifying
the Platform Core.
"""

from __future__ import annotations
