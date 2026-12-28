## Summary

<!-- What changed and why (one or two sentences). -->

## Type

- [ ] Feature
- [ ] Bug fix
- [ ] Documentation
- [ ] Refactor / chore

## Verification

- [ ] `python tests/test_calculations.py` passes
- [ ] `python -m py_compile …` clean for touched Python files
- [ ] `cd web && npm run build` passes (if web changed)
- [ ] Docs updated (`docs/api.md` / `docs/analytics.md` / README) if behaviour changed
- [ ] No secrets, `.env` files, data files or credentials added

## Notes for reviewers

<!-- Anything risky: analytics changes, the duplicated api/ entrypoints,
     deployment config (vercel.json / Root Directory), migrations. -->
