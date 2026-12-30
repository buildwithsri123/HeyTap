# HeyTap Main Dashboard

The local dashboard places the existing Train and Flight booking apps behind one browser origin. Their source, assets, APIs, and data stores remain in their original module folders; the dashboard forwards requests without rewriting either booking workflow.

## Run

From the HeyTap repository root:

```powershell
python main-dashboard\run.py
```

Open `http://127.0.0.1:5002/`. Register or sign in with a HeyTap account to access both booking services. The launcher reuses module services only when they report shared-account authentication enabled; it starts missing services and stops only child processes it started when the dashboard exits. If a standalone service occupies a required port, stop that service before starting the integrated dashboard.

## Admin access

Use **Administrator sign in** on the customer sign-in page to open the existing Flight admin login. The Flight module's local-only first-admin setup appears when no admin account exists. Create the first admin with a valid email and a password of at least 12 characters. After setup, the same page becomes sign-in; open admin registration is disabled. This admin account is separate from shared customer accounts.

The existing Flight admin dashboard manages flight inventory, bookings, airports, airlines, audit history, and exports. The Train module remains the customer booking system and does not gain a separate admin system.

## Routing

- `/train/` forwards the existing Train app.
- `/flight/` forwards the existing Flight customer app.
- `/flight/pages/admin/...` forwards the existing Flight admin pages.
- Root `/api/...` routes are forwarded to their owning module so both existing frontends continue using their original API paths.
- Train static paths (`/css`, `/js`, `/assets`) are forwarded to Train; Flight assets resolve under `/flight/`.
- Customer registration and login are handled by the dashboard. Signed, short-lived identity assertions bind Train and Flight booking ownership to the same HeyTap account; direct module requests require those assertions when launched by the dashboard.

All services bind to loopback for local demonstration use. No real railway/airline inventory, booking provider, or payment gateway is connected.
