# DataSifter cryptographic bill of materials

Application version: **0.010**
Generated: 2026-12-04T15:58:32.448878+00:00

CycloneDX 1.6 CBOM generated from cryptographic algorithms and protocols observed in
the application source. Installed provider versions are included when resolved by
the SBOM generator; see [cbom.json](./cbom.json) for structured assets and links.

| Cryptographic asset | Type | Observed use |
|---|---|---|
| SHA-256 | algorithm | SHA-256 for certificate fingerprints and local model integrity |
| Transport Layer Security | protocol | TLS for LDAP StartTLS and LDAPS; negotiation is runtime-dependent |

## Scope and limitations

- TLS versions, cipher suites, and remote certificates are runtime-negotiated or supplied.
- User-provided certificates, private keys, and GGUF model files are not included.
- OS keyring internals are platform-managed and are not inventoried.
- SHA-256 checks provide integrity/fingerprinting, not publisher authentication.
- `hmac.compare_digest` is used for constant-time comparisons; no HMAC construction is inventoried.

Regenerate this CBOM and the SBOM with `python tools\generate_bom.py`.