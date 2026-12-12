# Security Policy

## Supported versions

Only the current development branch is supported during the pre-release stage.

## Reporting a vulnerability

Do not publish exploit details or personal data in a public issue. Contact the repository owner privately through GitHub's available reporting channel.

## Development safeguards

- Never commit `.env` files, credentials, private keys, tokens, database dumps, or personal data.
- Use synthetic data and `.env.example` for configuration examples.
- Do not deploy paid infrastructure or expose services publicly without explicit approval.
- Treat dependency and CI security findings as issues to investigate; do not suppress checks just to obtain a green build.
