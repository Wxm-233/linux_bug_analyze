"""Standalone static analyzer core package (converged from case_taxonomy rounds)."""
from . import (
    anyver_recv,
    pipeline,
    postproc,
    ranker,
    recv_candidates,
    recv_premise,
    req_extract,
    textutil,
    upstream_scan,
    ws_merge,
)

__all__ = [
    "textutil",
    "req_extract",
    "recv_premise",
    "postproc",
    "anyver_recv",
    "upstream_scan",
    "ranker",
    "recv_candidates",
    "ws_merge",
    "pipeline",
]
