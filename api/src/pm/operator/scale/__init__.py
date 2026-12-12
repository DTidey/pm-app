"""The FIX-02 scale profile generator and its loader (packet 046, DEC-47.9).

`generate()` builds the rows in memory from a seed, a reference time and an issuer. It reads no
database and no clock. `load.py` writes the rows with COPY in one transaction. A later packet adds
a table (comments, risks/issues, updates, custom fields) as one more part module with its own
random stream, so the rows of the existing tables do not change.
"""
