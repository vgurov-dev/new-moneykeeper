# Secrets with SOPS and age

Agents and CI operate on **dev** and **stand** only. Secrets never belong in git history, agent prompts, or PR comments.

## What may be committed

| Artifact | Content |
|----------|---------|
| `.env.example` | Variable **names** and placeholder values |
| `docs/**` | Names only |
| Encrypted blobs | `secrets/*.enc.yaml` via SOPS |

Forbidden: production URLs, real API keys, customer domains, live connection strings with passwords.

## Local development

1. Copy `templates/app/.env.example` → `.env` (gitignored).
2. Fill values locally; never commit `.env`.
3. `ENV_KIND=dev` for agents (**fastapi-security-baseline**).

## Settings in code

Use `pydantic-settings` with `SecretStr` for sensitive fields. Log `***` only.

## Stand workflow (SOPS + age)

Tools: [age](https://age-encryption.org/) and [SOPS](https://github.com/getsops/sops).

1. Team generates age keypair; public key in repo `.sops.yaml`.
2. Encrypt stand secrets to `secrets/.env.stand.enc.yaml`.
3. Decrypt on approved stand runners during deploy — **not** in cloud agent VMs by default.

Example `.sops.yaml`:

```yaml
creation_rules:
  - path_regex: secrets/.*\.enc\.yaml$
    age: age1examplepublickeyxxxxxxxxxxxxxxxxxxxxxxxxxx
```

Replace with your team's public key material managed outside the kit.

## Example `.env.example` entries

```bash
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/app_dev
LLM_API_KEY=replace-me
```

Placeholders use neutral hosts only (`localhost`).

## LLM provider keys

When `llm.enabled`, store provider keys as env vars; inject via settings. Eval budgets do not increase secret exposure — they cap spend (**llm-safety-and-cost**).

## Scanning

`gitleaks` runs in `check.sh`. Fail closed on findings unless proven false positive with waiver.

## Hooks

Cloud `hooks.json` blocks obvious secret exfil patterns in shell commands. Still rely on review for accidental paste.

## Checklist

- [ ] New secret documented in `.env.example` only
- [ ] `SecretStr` in settings
- [ ] No secret in test fixtures committed to repo
- [ ] Stand decrypt path documented in runbook (outside kit)
