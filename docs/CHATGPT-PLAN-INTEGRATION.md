# HORÚS AI — Sign in with ChatGPT plan bridge

## Purpose and availability

The optional `chatgpt-plan` provider lets a user authorize eligible Responses API requests with their own ChatGPT plan through OpenAI's documented open-source Sign in with ChatGPT flow. It is separate from identity-only sign-in, the OpenAI API key provider, and local Ollama inference.

This feature is for HARPY OS running locally on the user's own machine. Do not use it as a credential-sharing service, a remote proxy, or a way to pool multiple users' allowances. Eligibility, supported models, limits, and regional availability are controlled by OpenAI and the user's account/workspace.

## Security design

- OAuth Authorization Code + PKCE; loopback callback bound only to 127.0.0.1.
- Fresh state, nonce, and PKCE verifier for each authorization.
- Dynamic first-time client registration; issued client ID is retained for subsequent authorization. `dynamic_agent_client` is never stored as a client.
- ID token signature, issuer, audience, expiration, subject, and nonce validation against OpenAI's published OIDC metadata/JWKS.
- Inference is blocked unless the token response grants `chatgpt.tokens.use.direct`.
- OAuth access/refresh/ID tokens are stored in the operating-system keyring. Only the first-party Secret Service and KWallet backends are accepted; positive backend priority alone is not treated as proof of secure storage. File, fallback, and plaintext backends are rejected.
- A stable opaque `ext_agent_host_id` is stored with owner-only permissions.
- Refresh-token rotation is persisted after successful refresh.
- Requests use only `POST /v1/responses`, `store=false`, and `stream=true`. A response is accepted only after `response.completed`.
- No shell, endpoint actions, or evidence modification are exposed to this bridge.
- Disconnect attempts OAuth refresh-token revocation before clearing local credentials. If remote revocation cannot be confirmed, the user must also disconnect HARPY from ChatGPT Settings.

## Runtime dependencies

The Debian image installs `python3-jwt`, `python3-keyring`, `python3-secretstorage`, and `gnome-keyring`. A desktop Secret Service session must be available and unlocked before connecting. The project does not bundle or copy the OpenAI DevKit source; this bridge follows the published protocol and keeps HARPY's Apache-2.0 source separate from the DevKit's noncommercial license.

## Operator commands

```bash
horus chatgpt connect
horus chatgpt status
horus chatgpt models
horus configure --provider chatgpt-plan --model MODEL_SLUG --allow-cloud
horus chat
horus analyze /path/to/alert.json
horus chatgpt disconnect
```

Cloud consent remains explicit in HORÚS configuration. `chatgpt-plan` does not need an API key. The user must separately authorize plan usage in the OpenAI browser flow. Identity-only approval without the direct-use scope is not enough.

## Limitations and recovery

- Initial implementation supports one active ChatGPT account per OS user.
- If the user declines plan usage, reconnect and grant the requested scope.
- A usage-limit error pauses the request and points to https://chatgpt.com/settings/usage. The bridge never silently switches billing.
- Account/workspace ineligibility and unsupported capabilities are surfaced; the bridge does not loop OAuth or silently retry another model.
- The bridge has unit tests for PKCE encoding, streaming completion, non-storage, and usage-limit handling. A real OAuth consent and live inference smoke test still requires an eligible user account and an interactive desktop session.

## Official references

- https://developers.openai.com/siwc/token-sharing-open-source
- https://developers.openai.com/siwc/token-sharing-open-source/sign-in
- https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference
- https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions
- https://developers.openai.com/siwc/token-sharing-open-source/errors-and-recovery
- https://github.com/openai/sign-in-with-chatgpt-devkit