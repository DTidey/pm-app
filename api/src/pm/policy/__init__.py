"""The policy boundary (POL-01, POL-02, POL-03, ARCHITECTURE.md 4.5).

The actor, the selectors, the action checks and the write-transaction helper. Every protected
read goes through a selector, and every action through `authorize()`. Unknown actions deny.
"""
