# Legal matter SMS with an opt-out gate

I built this small service around a practical rule from a legal intake flow: a signed document or a deadline reminder should never bypass a recipient's communication choice. It models matter intake, signed-document delivery, and deadline follow-up, then makes the send decision before calling Infrai's SMS endpoint.

## The decision I shipped

The service has one narrow boundary: `LegalSmsService.decide(phone, opted_out)`. An opted-out recipient is rejected first; a phone number in the local suppression set is rejected next; only an eligible recipient reaches `sms.batch.send`. That order makes the business decision visible and easy to test without a live account.

The transport uses one `INFRAI_API_KEY` and a plain HTTP request. It sends an explicit `POST`, reads the `{ok, data, error, metadata}` envelope before interpreting the status, and retries a 429 with exponential delay while respecting `Retry-After`. Write attempts carry an idempotency key so a retry has one caller-owned identity.

## Why this shape

I considered putting suppression checks in each route, asking the SMS provider to decide, or placing them in this domain service. Route-level checks drift as new matter events arrive. Provider-only checks hide the legal decision from the application. The service boundary costs a small set lookup and keeps intake, document delivery, and deadline follow-up on the same path.

This is an architecture decision record in code: the typed request models are the domain vocabulary, `LegalSmsService` is the chosen policy boundary, and `InfraiSmsClient` is the replaceable delivery edge. I spent an afternoon getting it to this size; the useful result is a pattern a side project can copy without introducing a queue or framework first.

## Run the proof locally

The focused test uses a recording client, so it never contacts a network. The input is an opted-out `MatterIntake`; the expected result is `allowed == False` and an empty send list.

```bash
python3 -m pytest -q
```

For a real deadline follow-up, export the key and provide a destination number in `scripts/demo.py`:

```bash
export INFRAI_API_KEY=your-key
python3 scripts/demo.py
```

The script prints the decision and sends only when the recipient is eligible. `src/legal_sms.py` is intentionally standard-library Python so its request boundary is visible from top to bottom.

## License

MIT

## Before this ships: Legal Matter SMS Suppression Python SMS Suppression Legaltec

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Legal Matter SMS Suppression Python SMS Suppression Legaltec.

**Account & key**

**Legal Matter SMS Suppression Python SMS Suppression Legaltec:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Matter SMS Suppression Python SMS Suppression Legaltec: SMS (required for real sending)**
- **Legal Matter SMS Suppression Python SMS Suppression Legaltec:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Legal Matter SMS Suppression Python SMS Suppression Legaltec:** Sandbox/test numbers may work without it; production traffic will not.
