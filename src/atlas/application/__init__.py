"""Application composition layer: bootstrap, lifecycle, and orchestration.

This layer wires infrastructure concerns (configuration, logging) together
into a running application. It must stay free of exchange, strategy, or
trading-specific logic — those belong to future subsystems described in
the project manifesto.
"""
