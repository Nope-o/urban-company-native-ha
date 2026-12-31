# Urban Company Web for Home Assistant

This is a clean restart of the Home Assistant integration project. The earlier Native cloud client and its documentation have been removed. The new implementation will be based on the requests the Urban Company website actually makes after sign-in.

The project is currently in API discovery. It does not send OTPs or control devices yet.

The first website capture is documented in [API discovery notes](docs/api-discovery.md). It found the current web OTP flow and a Native Lock Pro discovery response; a lock-state/control request still needs to be captured.

## Capture the website requests

Use Chrome DevTools on your Mac:

1. Open [Urban Company sign-in](https://www.urbancompany.com/auth). Open DevTools with **⌥ Option + ⌘ Command + I**, then select **Network**.
2. Turn on **Preserve log** and **Disable cache**. Select **Fetch/XHR**; use **All** if the page does not show the requests there.
3. Clear the request list. Enter your phone number, request a code, and complete sign-in on the website.
4. After sign-in, open the page that shows the Native lock. In Network, find the request whose response contains the lock list or lock details.
5. Export **Save all as HAR with content** to a local file. Keep that raw file private; it contains session cookies, tokens, phone numbers and account data.
6. Run the local summarizer below. Share only its output with this project.

```sh
python3 -m urban_company_web.har_summary ~/Downloads/urban-company.har \
  --output /private/tmp/urban-company-network-summary.json
```

The summary keeps request method, host, route path, header names, status codes, and JSON field names/types. It removes query values, header values, request values and response values. The raw HAR stays on your Mac.

If the command says no HTTP requests were captured, the Network panel was not recording when the HAR was saved. Open DevTools first, reload the sign-in page, and confirm requests appear in the table before exporting again.

If you prefer to summarize manually, share the same information for these request stages:

- OTP request
- OTP verification or login completion
- lock list / lock details

For each stage, share the method, host and path, status, request header names, JSON field names with value types, and response field names with value types. Never share an OTP, phone number, cookie, authorization value, CSRF value, full response body, or raw HAR.

## Development

Python 3.11 or newer is required. Run the local checks with:

```sh
python3 -m unittest discover -s tests -v
```

Home Assistant and HACS metadata will be added after the website sign-in and device-data contract is understood.
