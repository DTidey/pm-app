"""The job worker (ADR-0008, ARCHITECTURE.md 7 and 12.1, packet 104).

One Procrastinate worker process on the `default` queue, with the outbox relay jobs consumer and
the stalled-job task. It connects as the runtime role, with the settings of the API.
"""
