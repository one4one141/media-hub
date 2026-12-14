# MediaHub backend

MediaHub runs as a separate service from CinemaHub. The default port is **4546**.

## First-run setup

1. Create a dedicated Linux service account and data directory.
2. Create a Fernet key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
3. Put that key in the root-readable environment file as `MEDIAHUB_SECRET_KEY`. Never commit it or share it.
4. Install dependencies from `backend/requirements.txt`.
5. Run `python -m backend.setup_admin` once to create the single-user password.
6. Build the React app with `npm ci && npm run build`.
7. Start with `uvicorn backend.main:app --host 0.0.0.0 --port 4546`.

The service settings API encrypts API keys, passwords and tokens at rest. The encryption key must remain stable; losing it makes saved credentials unreadable. The browser receives only configured flags and masked placeholders, never stored secrets.

## API

- `GET /api/health` — health check
- `GET /api/auth/status` — whether first-run password setup has happened
- `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout`
- `GET /api/settings/services`
- `PUT /api/settings/services/{sonarr|radarr|qbittorrent|seerr|plex|jellyfin}`
- `DELETE /api/settings/services/{service}`

All settings endpoints require a session and CSRF token. Service connection testing will be added with each integration so it can use the credentials on the server, not the browser.

For local-only use, keep the host on the home LAN and do not forward port 4546 from your router. Use a VPN for remote access.
