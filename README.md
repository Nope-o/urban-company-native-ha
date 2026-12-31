# Urban Company Lock for Home Assistant

This custom integration reads a Native lock's display name and battery level from the Urban Company website homescreen response. It creates a lock device in Home Assistant with two sensors:

- **Lock name** — the name shown on the Urban Company card.
- **Battery** — the percentage parsed from the card description, for example `Battery: 70%`.

The battery is not returned as a separate numeric field in the captured response. It is text in the lock card's `description` field, so this integration extracts the number and publishes it as a percentage sensor. Lock control, door state and activity are not implemented because the captured web requests do not yet establish those capabilities.

## Install

### HACS custom repository

1. In HACS, open **Integrations** and choose **Custom repositories** from the menu.
2. Add `https://github.com/Nope-o/urban-company-native-ha` as an **Integration**.
3. Install **Urban Company Lock** and restart Home Assistant.

### Manual install

Copy `custom_components/urbancompany` into the `custom_components` directory of your Home Assistant configuration, then restart Home Assistant.

## Set up

The Urban Company website asks for a browser CAPTCHA at sign-in. Home Assistant cannot complete that browser challenge, so this version uses a session token from a sign-in you complete on the website:

1. Sign in at [urbancompany.com/auth](https://www.urbancompany.com/auth) and open the page showing your lock.
2. In Chrome DevTools **Network**, select the successful `validateLogin` request and find `success → data → token` in its **Response** tab.
3. In Home Assistant, go to **Settings → Devices & services → Add integration → Urban Company Lock**. Paste that token into the password field. Keep it private; do not put it in an issue, chat, or screenshot.
4. Leave the city key as `city_agra_v2` if that matches the city used by your account. Otherwise, use the `cityKey` value from the successful `getDiscoveryScreenData` request payload.

The integration sends the token directly from Home Assistant to Urban Company's discovery endpoint. It stores the token in the config entry and polls the homescreen every five minutes. The request uses the Home Assistant latitude and longitude, so set the correct home location in **Settings → System → General**.

If the token expires, open the integration's **Configure** page and paste a new token from a fresh website sign-in. The integration validates the new token before saving it.

## Development

Python 3.11 or newer is required for the local checks:

```sh
python3 -m unittest discover -s tests -v
```

The original value-free HAR summarizer remains available for API discovery. Keep raw HAR files private; they contain tokens, cookies and account information. See [API discovery notes](docs/api-discovery.md) for the captured endpoint details.
