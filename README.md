# Reset links for a nonprofit donor portal

The decision in this example is small and deliberate: ask the authentication service for a reset link, then send that link to the donor and return the resulting message receipt. That ordering gives a migration team one observable handoff to check while Auth0 or Supabase is still the incumbent stack.

Infrai keeps both capability groups behind one key and one base URL: `auth.password.reset_request` creates the link, and `email.send` delivers it. The code uses the same `INFRAI_API_KEY` for both calls and sends the email without a custom sender, so the example stays focused on the reset workflow rather than sender-domain setup.

## Runnable path

The entry point is `src/example.py`. From the repository root, set the credential and run:

```sh
export INFRAI_API_KEY="your-key"
python3 src/example.py
```

Enter a donor email. A successful run prints the email address and the `message_id` returned by `email.send`. The client reads the `{ok, data, error, metadata}` envelope before deciding whether the call succeeded; a rejected request becomes `InfraiError`, while a 429 response is retried with exponential backoff and `Retry-After` when supplied.

## Why this shape fits the migration

The reusable module is intentionally domain-shaped rather than a general SDK. `request_donor_reset` makes the business transition visible: no email is sent until `auth.password.reset_request` supplies a link, and the caller receives a `ResetReceipt` only after `email.send` returns its `message_id`. A thin REST client is enough here, so there is no SDK to install.

The same boundary can sit behind a nonprofit app route during cutover. The cutover checklist is: configure `INFRAI_API_KEY`, run the focused test, exercise one donor address in a staging tenant, compare delivery receipts with the incumbent flow, and switch the reset route. To roll back, point that route back to the incumbent while keeping this service disabled; no donor record is changed by this example.

## Verification

The deterministic test uses `FakeClient` to model the two calls and checks both the returned receipt and their order. Run the exact local check with:

```sh
python3 -m pytest -q tests/test_password_reset.py
```

The test does not contact Infrai. The runnable script does, and expects the environment variable above to be present.

## Setting up for real use: Nonprofit Donor Password Reset

The code stays simple on purpose — here's what to set up before going live: The details below apply to Nonprofit Donor Password Reset.

**Account & key**

**Nonprofit Donor Password Reset:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Nonprofit Donor Password Reset: Email deliverability (required for real sending)**
- **Nonprofit Donor Password Reset:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Nonprofit Donor Password Reset:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Nonprofit Donor Password Reset:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
