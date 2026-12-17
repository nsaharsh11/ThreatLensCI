"""RAGSec governance controls applied around retrieval and generation.

Every module here is a pure function of its inputs (no network, no model, no
file I/O) so each control can be unit-tested and ablated on its own. See the
README section "Governance controls" for what each control does and, just as
importantly, what it does not establish.
"""
