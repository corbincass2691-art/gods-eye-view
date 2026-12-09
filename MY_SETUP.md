# My God's Eye View setup

My personal fork of [bilawalsidhu/gods-eye-view](https://github.com/bilawalsidhu/gods-eye-view).
It runs on my own computer and opens in my browser. No account or API key is
needed to start.

Checked on 2026-12-09: `npm ci`, `npm run doctor`, `npm run build` and
`npm run dev` all work from this fork on Node 24.

## 1. Install (one time)

### Option A: no terminal (Windows, macOS, Linux)

1. Install [Pinokio](https://desktop.pinokio.co/) 8.2 or later.
2. Open [God's Eye View in Pinokio](https://pinokio.co/apps/github-com-bilawalsidhu-gods-eye-view).
3. Click **Install**, then **Start**. It opens in your browser.

Note: Pinokio installs the original project, not this fork. That's fine unless
I change the code here.

### Option B: from this fork, in a terminal

1. Install **Node.js 24** (LTS) from [nodejs.org](https://nodejs.org/). Node 22
   and older won't work.
2. Install [Git](https://git-scm.com/downloads).
3. Run:

```bash
git clone https://github.com/corbincass2691-art/gods-eye-view.git
cd gods-eye-view
npm ci
npm run doctor
```

`npm run doctor` should end with `Ready.`

## 2. Start it (every time)

```bash
cd gods-eye-view
npm run dev
```

Open **http://localhost:4173**. Leave the terminal open while you use it, and
press `Ctrl+C` to stop.

Docker instead of Node: `docker compose up`, then open the same address.

## 3. What works with no keys

Satellite map, terrain, flights, military traffic, satellites, earthquakes,
public cameras, radio, rocket launches, weather (wind, rain, clouds,
lightning), transit, and simulated traffic.

## 4. Add keys later (optional)

Click **POWER UP** in the bottom-right of the app, paste a key, and click
**SAVE KEYS**. The keys are saved to `.env` on my computer. Git ignores that
file, so it never gets pushed to GitHub.

Best keys to add first:

| Key | Unlocks | Cost |
| --- | --- | --- |
| [Cesium ion](https://cesium.com/ion) | Photorealistic 3D cities and world terrain | Free (personal use) |
| [AISStream](https://aisstream.io) | Live ships | Free |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/map_key/) | Live wildfires | Free |
| [TomTom](https://my.tomtom.com/keys) | Real traffic speeds | Free tier |
| [Mapillary](https://www.mapillary.com/dashboard/developers) | Street-level photos | Free |
| [OpenAI](https://platform.openai.com) | Talk to the globe with voice | Paid per use |
| [Google Maps](https://console.cloud.google.com/) | Google 3D and Street View | Paid per use |

Never paste keys into a GitHub file or commit `.env`.

## 5. Keep my fork up to date

On GitHub, open my fork and click **Sync fork** → **Update branch**. Then on
my computer:

```bash
cd gods-eye-view
git pull
npm ci
```

## Safety

The app only listens on my own computer (`localhost`). Don't expose it to the
internet or my local network unless I've read the "Sharing an instance" section
in `README.md` and `SECURITY.md`, because whoever can reach it can use my keys.
