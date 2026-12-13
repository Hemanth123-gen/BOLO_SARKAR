# Bolo-Sarkar

Voice-first Telugu / Hindi / English helper for Andhra Pradesh NTR Bharosa pensions (hackathon project).
**Read `docs/HANDOFF.md` first** (full context, status, open items), then `README.md` and `docs/AUDIT.md`.

Rules:
- Work on the `finale` branch. Do not modify `main`. Never push: the owner pushes.
- Never commit `.env`, keys or model files. Install nothing on the host: run everything in Docker.
- Pension decisions come only from `backend/config/rules.yaml` + `backend/app/diagnose.py`. Never invent pension
  rules, amounts, procedures or sources; flag anything unverified.
- Keep all three languages working. Don't change test expectations to make tests pass.
- Don't claim government integration, keypad/IVR support or production readiness.
- Explain simply and briefly.

Run: `docker compose up -d --build`, open http://localhost:8000. Tests: see `docs/HANDOFF.md` section 9.
