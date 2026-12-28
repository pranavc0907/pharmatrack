# Security Policy

## Reporting a vulnerability

Please report suspected vulnerabilities **privately** to the repository
owner via GitHub's "Report a vulnerability" advisory flow (Security tab
→ Report a vulnerability) rather than opening a public issue. Include
reproduction steps and impact. Maintainers aim to acknowledge within a
few days.

## Current security posture (prototype)

This is a read-only analytics prototype over synthetic data. Current
controls, stated honestly:

- **No secrets in the repository.** Database credentials live only in
  deployment environment variables (`DATABASE_URL` on Vercel) and local
  shells. `.env`, `.streamlit/secrets.toml`, raw data and local databases
  are gitignored. If you ever find a credential committed, treat it as
  compromised: rotate it immediately and purge it from history — do not
  just delete the latest line.
- **No authentication.** The API is public and read-only by design;
  CORS is `Access-Control-Allow-Origin: *`, which is acceptable only
  because there are no authenticated or mutating endpoints. **Do not add
  authenticated/write endpoints without replacing this posture first**
  (authn/authz, narrow CORS, audit logging, rate limiting).
- **Database exposure.** Supabase Postgres has RLS enabled; the API
  connects server-side with the pooler string. The connection string is
  a secret — never place it in frontend code, Streamlit secrets, or
  screenshots.
- **No personal data.** The dataset is synthetic; screenshots in `docs/`
  show the prototype session only. Keep credentials and personal
  information out of screenshots and GIFs.

## Out of scope

Load/DoS testing against the free-tier deployments, and anything
requiring the owner's cloud accounts. Responsible disclosure for the
code in this repository is appreciated.
