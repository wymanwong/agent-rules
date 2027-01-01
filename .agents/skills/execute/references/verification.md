# Verification

Every change must pass before committing. Fix and re-verify on failure. Never commit failing code.

## Full Test Suite

After each change, run the checks that match the files you touched:

- HotelOps API: from `hotel-ops/apps/api`, `python -m pytest`
- HotelOps web and domain: from `hotel-ops`, `pnpm typecheck` and `pnpm build:web`
- Rules and docs: confirm the edited `.mdc` or markdown still has valid frontmatter and the paths it names exist

## Runtime Proof

When a change affects HotelOps behavior, run the real app and keep the evidence:

- API: start the app and `curl -s http://127.0.0.1:8000/health`
- Web: open the printed local URL and confirm the page shows `HotelOps`

A claim that the change works is not proof. Keep the command output, screenshot, or recording.

## Scope Check

- `git diff --stat` matches the expected scope
- All checklist items addressed (plan phase, todo criteria, or ad-hoc requirements)
