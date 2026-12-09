# Security Policy

## Supported Versions

| Version | Supported | Notes |
| :--- | :---: | :--- |
| `v1.0.0` (`main`) | Yes | Active research release and FastAPI dashboard |

---

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

If you discover a security issue (for example, in the FastAPI server, file upload/decompression handling, path handling, or dashboard rendering), please report it privately via email to the maintainers:

- **Viraj Ravani:** `viraj.ravani26@sakec.ac.in`
- **Prithvi Kharje:** `prithvi.kharje@somaiya.edu`

Please include:
1. A clear description of the vulnerability and affected file(s) / endpoint(s).
2. Steps or a minimal proof-of-concept to reproduce the issue.
3. Potential impact and any suggested remediation if known.

You can expect an acknowledgment within **72 hours** and status updates as a fix is prepared and verified.

---

## Security Design & Operational Scope

- **Local-First Execution:** The FastAPI dashboard (`src.api.server:app`) is intended to bind to `127.0.0.1:8765` for local research and evaluation, not as an unauthenticated multi-tenant internet service.
- **Upload & Decompression Caps:** `POST /data` and `POST /api/workloads/upload` enforce bounded request sizes (`16 MiB`) and bounded GZIP decompression (`64 MiB`) to prevent memory exhaustion / decompression bombs.
- **Synthetic Data Only:** All benchmark datasets (`code/dataset-research/batches/`) are 100% synthetic and contain no real patient, PII, or proprietary enterprise data.
- **Path Safety:** Research result retrieval endpoints validate identifiers to prevent directory-traversal reads.
