# House Printer

Web app to print task tickets to a Brother QL-700 (62 mm tape). One page: task, urgency, date. Print goes to the printer with no dialog.

---

## Run it

1. Put **cloudflared.exe** in this folder (or on PATH): [releases](https://github.com/cloudflare/cloudflared/releases) → *cloudflared-windows-amd64.exe* → rename to *cloudflared.exe*.
2. Double‑click **House Printer.bat** → choose **1** (Run). One window: server + tunnel. Use the URL it shows or http://localhost:3000.
3. Menu: **2** = add to startup, **3** = remove from startup, **4** = one-time permanent tunnel setup, **5** = exit.

---

## Fixed URL (permanent tunnel)

Run **House Printer.bat** → **4** once. Log in in the browser, enter a hostname (e.g. print.002413.xyz), add the CNAME in Cloudflare DNS. After that, option **1** uses the permanent tunnel.

---

## Host the website

Put **index.html** on Cloudflare Pages (or Netlify/Vercel). Set the backend URL to your tunnel (e.g. https://print.002413.xyz). Then you can print from anywhere.

---

## Requirements

- Windows, Brother QL-700 connected, driver installed.
- Python 3: `pip install -r requirements.txt`
