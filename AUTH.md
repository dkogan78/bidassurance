# Sign-in setup

The dashboard and APIs require authentication. Choose one or more providers. Without credentials, the sign-in page displays disabled options. Any user with an account at an enabled provider can join. There is no organization allowlist.

For Docker Compose, copy `auth.env.example` to `.env` at the repository root. For native Python, set the same environment variables in the process launching the server. Do not commit secrets. Restart the web service after changing credentials.

Set APP_ORIGIN to the exact browser origin without a path or trailing slash. For example, use `http://localhost:8080` for local Google testing or `https://app.example.com` behind a TLS reverse proxy. Preserve the Host header. Register these exact paths with the corresponding providers, replacing the example origin with your own.

| Provider | Redirect URL | Setup |
| --- | --- | --- |
| [Google Cloud](https://console.cloud.google.com/auth/clients) | https://app.example.com/auth/google/callback | Configure the consent screen, add test users if needed and create a Web application OAuth client. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET. |
| [LinkedIn Developers](https://www.linkedin.com/developers/apps) | https://app.example.com/auth/linkedin/callback | Enable Sign In with LinkedIn using OpenID Connect under Products. Register the redirect under Auth and set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET. |
| [Apple Developer](https://developer.apple.com/account/resources/identifiers/list) | https://app.example.com/auth/apple/callback | Enable Sign in with Apple for a primary App ID. Associate a Services ID, register the domain and return URL, and set APPLE_CLIENT_ID to the Services ID. Requires a real HTTPS domain. |

Apple uses a signed client secret JWT. Follow [Apple's client secret instructions](https://developer.apple.com/documentation/signinwithapplerestapi/generate-and-validate-tokens) with your Team ID, Services ID and Sign in with Apple key. Set APPLE_CLIENT_SECRET to the JWT and rotate before expiry (at most six months). Keep the .p8 private key outside the repository. The code-only flow requests no optional name or email, so the label defaults to Apple user.

## Verification and storage

For each enabled provider, open the configured origin, sign in, save a job, sign out, and sign in again using the same provider. Check that another account starts with its own workspace. The offline tests mock provider responses and cannot verify live registrations.

Provider plus subject identifies each account. There is no email-based merging. The service verifies signed ID tokens, issuer, audience, expiration and nonce. A browser-bound state expires after ten minutes. Opaque HTTP-only session cookies last eight hours and use Secure on HTTPS. Sign out invalidates the local session only.

SQLite holds sessions, display labels and saved work in private/accounts.sqlite3 or the Docker accounts volume. Native deployments can override AUTH_DB. Back up and restrict access to this storage. Concurrent tabs use last-write-wins. Existing browser-local demo data is left untouched and never assigned to the first person to sign in. Before a public launch, configure TLS, redact callback query strings in proxy logs, and review provider requirements including account deletion and revocation.
