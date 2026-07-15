# 020 — Domain Model

**Version:** 1.0

**Status:** Active

**Owner:** Domain Architecture

**Last Updated:** 2026-07-15

---

# Purpose

This document defines the business language of ALFA ATLAS.

It establishes the concepts, terminology, ownership, and relationships that describe the trading domain.

Unlike implementation documents, this document is independent of programming languages, frameworks, databases, exchanges, and infrastructure.

Every contributor—including AI assistants—must understand this document before implementing business logic.

If implementation conflicts with the definitions in this document, the implementation should be reconsidered.

---

# Domain Philosophy

ALFA ATLAS models the business of algorithmic trading.

It does **not** model Binance.

It does **not** model CCXT.

It does **not** model any particular exchange.

The purpose of the domain is to describe **what the business means**, not **how technology implements it**.

Technology changes.

Business language should remain stable.

---

# Ubiquitous Language

ALFA ATLAS adopts a single ubiquitous language.

Every component of the platform—including documentation, code, tests, architecture, pull requests, and AI assistants—must use these terms consistently.

The domain language is considered part of the architecture.

Changing terminology is an architectural decision.

---

# Domain Context

The platform is organized around several conceptual contexts.

```
Market
   │
   ▼
Strategy
   │
   ▼
Decision
   │
   ▼
Execution
   │
   ▼
Portfolio
   │
   ▼
Analytics
```

Each context owns its own responsibility.

Contexts cooperate.

Contexts never overlap ownership.

---

# Trading Lifecycle

Every trading action follows the same conceptual lifecycle.

```
Market

↓

Signal

↓

Decision

↓

Order

↓

Execution

↓

Position

↓

Portfolio

↓

Analytics
```

Each step represents a different business responsibility.

No step may assume ownership of another step.

---

# Core Business Concepts

## Market

Market represents observable information.

Examples include

- Price
- Volume
- Funding Rate
- Order Book
- Candlesticks
- Open Interest

Market never makes decisions.

Market never owns trading logic.

Its responsibility is to describe reality.

---

## Strategy

Strategy analyzes market information.

A strategy transforms observations into ideas.

The output of every strategy is a Signal.

Strategies do not

- manage portfolios
- submit orders
- calculate account balances
- communicate with exchanges

Strategy answers one question.

> What opportunity exists?

---

## Signal

A Signal represents an investment idea.

Examples

BUY BTC

SELL ETH

EXIT LONG

HEDGE POSITION

A Signal expresses intent.

It is **not** permission to trade.

Signals contain no exchange-specific information.

A Signal may be rejected.

A Signal may never reach an exchange.

---

## Decision

Decision evaluates a Signal.

Decision combines

- Signal
- Portfolio State
- Risk Policies
- Exposure
- Capital Availability
- Trading Rules

Possible outcomes include

- Approved
- Rejected
- Modified
- Delayed

Decision answers one question.

> Should this Signal become an Order?

---

## Order

An Order represents business intent to execute.

Examples

Market Order

Limit Order

Stop Order

Take Profit Order

Orders are independent from exchanges.

An Order does not belong to Binance.

An Order belongs to the business.

---

## Execution

Execution represents the actual result of an Order.

Possible outcomes include

- Filled
- Partially Filled
- Cancelled
- Rejected
- Expired

Execution describes reality.

Execution never changes business intent.

---

## Position

A Position represents current market exposure.

Examples

Long BTC

Short ETH

A Position owns

- Quantity
- Average Entry Price
- Unrealized Profit
- Realized Profit
- Leverage
- Margin

A Position never owns strategy logic.

---

## Portfolio

Portfolio represents the financial state of an account.

Portfolio owns

- Cash
- Equity
- Buying Power
- Positions
- Exposure
- Margin Usage

Portfolio answers

> What do we currently own?

Portfolio never decides what to buy.

---

## Risk

Risk protects capital.

Risk evaluates

- Maximum Position Size
- Daily Loss Limits
- Exposure Limits
- Concentration
- Leverage
- Margin

Risk never creates opportunities.

Risk validates opportunities.

---

## Analytics

Analytics transforms historical activity into knowledge.

Examples include

Performance

Win Rate

Drawdown

Sharpe Ratio

Expectancy

Analytics never affects current trading decisions directly.

Its purpose is continuous improvement.

---

# Separation of Responsibilities

Every concept owns exactly one responsibility.

| Domain Concept | Owns | Does Not Own |
|----------------|------|--------------|
| Market | Information | Decisions |
| Strategy | Opportunity Discovery | Orders |
| Signal | Trading Intent | Execution |
| Decision | Authorization | Market Data |
| Order | Execution Request | Strategy |
| Execution | Trading Result | Portfolio Logic |
| Position | Exposure | Strategy |
| Portfolio | Financial State | Trading Decisions |
| Risk | Capital Protection | Opportunity Discovery |
| Analytics | Historical Insight | Live Trading |

Ownership should never overlap.

If ownership becomes unclear, the model should be redesigned.

---

# Fundamental Principles

The following statements are always true.

A Strategy never submits Orders.

A Portfolio never communicates with an Exchange.

Risk never generates Signals.

Market never performs Analysis.

Execution never creates Strategy.

Analytics never changes historical facts.

Business rules remain independent from infrastructure.

These principles define the language of ALFA ATLAS.

Violating them introduces architectural debt.

---

# Conclusion

The Domain Model represents the business vocabulary of ALFA ATLAS.

Programming languages evolve.

Frameworks evolve.

Exchanges evolve.

Technology evolves.

The business language should remain stable.

Every future implementation should strengthen this language rather than weaken it.

---

**End of Part 1**