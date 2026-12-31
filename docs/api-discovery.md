# API discovery notes

These findings come from a local, value-free summary of the browser HAR captured on 2026-12-31. The raw HAR, phone, OTP, session IDs, device IDs, cookies and tokens are not stored in this repository.

## Web sign-in

The web flow uses these endpoints on `www.urbanclap.com`:

| Stage | Method and path | Captured result |
| --- | --- | --- |
| Start sign-in / send OTP | `POST /api/v2/growth/web/initiateLogin` | HTTP 200 |
| Verify OTP / finish login | `POST /api/v2/growth/web/validateLogin` | HTTP 200 |

The initiate request has `countryId`, `phoneNumber`, `integrityToken`, `integrityType`, `userType`, `loginType`, and `city_key`. The captured non-secret settings were `countryId: IND`, `userType: customer`, `loginType: otp`, `integrityType: captcha`, and `city_key: null`. Phone and challenge-token values are omitted.

The initiate response shape contains `uuid`, `secretLength`, `retryTimeLapse`, `retryTimeLapseUnit`, and retry communication modes. Verification sends `uuid`, the OTP in `secret`, and a `device` object. Its response contains an account token and user data, which are sensitive and must stay out of logs and the repository. The captured verification result had `isUserNew: false` and `nextPage: homescreen`.

The page loads Cloudflare Turnstile assets, and the web bundle obtains a login integrity token before calling `initiateLogin`. A server-only integration needs a legitimate way to obtain this CAPTCHA token. Do not reuse a captured token or attempt to bypass the challenge.

The captured login requests include these relevant header names: `x-brand-key`, `x-device-id`, `x-device-os`, `x-preferred-language`, `x-session-id`, `x-version-code`, `x-version-name`, and `react-bundle-version`, alongside standard browser headers. Safe web-client values observed were `x-brand-key: urbanCompany`, `x-device-os: desktop_web`, `x-preferred-language: english`, `x-version-code: 4.273.58`, `x-version-name: web_v4.273.58`, and `react-bundle-version: 1025`. Device and session header values are omitted.

The same `x-session-id` was present on initiate, verify, and discovery requests. The captured discovery requests had no `Authorization` or `Cookie` header, while verification returned a separate token. The token-to-session handoff still needs confirmation before the integration can safely reuse a web session.

## Device discovery

The web home screen calls:

```text
POST /api/v2/growth/customerHomescreen/getDiscoveryScreenData
```

Its response includes item data with `applianceId`, `applianceRoute`, `applianceType`, and `deviceType`. The captured account had a `SMART_LOCK_GEN3` item with `deviceType: LOCK`; the device ID and route value are omitted.

The capture also includes one call to:

```text
POST /api/v2/supply/appliances/getScreenDetails
```

That call was for `flowType: user_management` and `screenName: request_device_verification`. It does not establish the lock-state or unlock request. Capture the actual lock detail/status page, and its activity or unlock action if the website exposes one, before implementing those features.

## Next capture needed

With the same DevTools Network capture open, navigate from the discovered lock card into its status/details page. If available, open recent activity and the lock/unlock controls. Export another HAR locally and share only the value-free summary. The important new requests are the ones whose response provides state, battery or history, and the one triggered by an explicit unlock action.
