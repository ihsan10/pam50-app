# Deploying the app for free

The app has two parts, and both can run on Render's free plan:

| Part | What it is | Where |
|---|---|---|
| Backend | FastAPI service that loads the model and answers `/api/...` | Render **Web Service** (created from `render.yaml`) |
| Frontend | The built React page (plain files) | Render **Static Site** |

The page and the API have different addresses. Two settings connect them:

| Setting | Set on | Value | When it is read |
|---|---|---|---|
| `VITE_API_URL` | the frontend | the backend's address, e.g. `https://pam50-api.onrender.com` | when the frontend is **built** |
| `PAM50_ORIGINS` | the backend | the frontend's address, e.g. `https://pam50-app.onrender.com` (several can be separated by commas) | when the backend **starts** |

Leave both empty for local work: the Vite dev proxy handles it.

## Backend without a card: SnapDeploy (Docker image)
Render asked some accounts for a card even on the free plan. As an alternative the backend can run as a Docker image on SnapDeploy, which needs no card and no access to your repositories.

1. Merge the PR that adds the `Dockerfile` and `.github/workflows/publish-image.yml`. The workflow then builds the image on GitHub and publishes it as `ghcr.io/ihsan10/pam50-api`. Watch it under the repo's **Actions** tab ("Publish backend image"); it must finish green.
2. The first publish creates a **private** package. On GitHub open your profile, **Packages**, `pam50-api`, **Package settings**, and change the visibility to **Public**. SnapDeploy can only pull public images.
3. In SnapDeploy choose **New container**, then the public Docker image option, and enter `ghcr.io/ihsan10/pam50-api:latest`. The port is `8000` (the image declares it). Menu names may differ a little from this text.
4. Open `https://<your-container>.containers.snapdeploy.app/api/health` and then `/api/model`. Expect `{"status":"ok"}` and version `2.0.0` with 50 genes.
5. Later, set `PAM50_ORIGINS` on the container to the frontend's address (see the settings table above).

Notes:
- SnapDeploy runs on arm64, so the workflow builds on an arm64 runner. An image built for another CPU type fails at start.
- After a new image is published, redeploy the container in SnapDeploy to pick it up.
- Free containers sleep after 15 minutes without visitors. A browser visit wakes them; scripts and uptime monitors do not.
- Run the image locally with `docker build -t pam50-api .` and `docker run -p 8000:8000 pam50-api`, then open `http://localhost:8000/api/health`.

## What the free plan means
- A free web service **goes to sleep after 15 minutes without traffic** and takes up to about a minute to wake up on the next request. The page says "The server may be waking up" while it waits.
- Each account gets 750 free instance hours per month, which is enough for one service.
- The service has 512 MB of RAM. This app needs far less.
- The filesystem is not kept between restarts. The app stores nothing, so this does not matter.
- Static sites are free as well and are always on.

## Part 1: the backend
1. Create an account at render.com and sign in with GitHub. Allow access to the `pam50-app` repository.
2. In the dashboard click **New**, then **Blueprint**, and choose the repository.
3. Render reads `render.yaml` and shows one service, `pam50-api`. It asks for a value for `PAM50_ORIGINS`. The frontend does not exist yet, so enter `http://localhost:5173` for now. You will change it later.
4. Click **Apply**. The first build takes a few minutes. Watch the logs; a successful start ends with a line saying the application is running.
5. Open `https://<your-service>.onrender.com/api/health`. It should show `{"status":"ok"}`. The exact address is at the top of the service page.
6. Open `/api/model` on the same address. It should show version `2.0.0` and 50 genes.

## Part 2: the frontend
Done in the ticket "Deploy: frontend on Render and a live smoke test". In the dashboard: **New**, **Static Site**, the same repository, then:

| Field | Value |
|---|---|
| Root directory | `frontend` |
| Build command | `npm ci && npm run build` |
| Publish directory | `dist` |
| Environment variable | `VITE_API_URL` = the backend's address (no path, no trailing slash needed) |

Then go back to the backend service, **Environment**, and set `PAM50_ORIGINS` to the frontend's address.

Once the app has several pages (the routing ticket), add a rewrite rule to the static site under **Redirects/Rewrites**: source `/*`, destination `/index.html`, action **Rewrite**. Without it, opening `/method` directly gives a "not found" page.

## Part 2b: the frontend on Netlify (no card, no GitHub access)
An alternative to the Render Static Site above. The page is built on your computer and the finished `dist` folder is uploaded by drag and drop.

1. In `frontend`, create a file named `.env.production.local` with one line: `VITE_API_URL=https://<your-backend-address>` (no path, no trailing slash). Files ending in `.local` are ignored by Git, so this stays on your computer.
2. In the `frontend` folder run `npm ci` and then `npm run build`. This creates `frontend/dist`.
3. Open `app.netlify.com/drop`, sign in (email is fine) and drag the `dist` folder onto the page. Netlify answers with an address ending in `netlify.app`.
4. Set `PAM50_ORIGINS` on the backend to that address (`https://...netlify.app`, no path, no trailing slash) and restart or redeploy the backend.
5. Open the Netlify address, click **Try demo data** and check that a result appears. Then open `<address>/method` directly: it must show the page, not "not found" (the file `frontend/public/_redirects` makes that work).

To publish a change, rebuild and drag the new `dist` folder onto the project's **Production deploys** area.

## Measuring the wake-up time
1. Wait at least 20 minutes without opening the backend.
2. Time the first request. PowerShell: `Measure-Command { Invoke-WebRequest https://<your-service>.onrender.com/api/health }`. Mac/Linux: `curl -w "%{time_total}\n" -s -o /dev/null https://<your-service>.onrender.com/api/health`.
3. Write the result below.

First request after sleeping: _not measured yet_ seconds.

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| Build fails | Read the log's last red lines. A missing package means `backend/requirements.txt` is out of date |
| Deploy never becomes healthy | The start command must listen on `0.0.0.0` and on `$PORT`. `render.yaml` already does; do not change it by hand in the dashboard |
| The page loads but shows "Backend not reachable" | `VITE_API_URL` is wrong or empty. It is read at **build** time, so change it and **redeploy** the frontend |
| Browser console shows a CORS error | `PAM50_ORIGINS` must be exactly the frontend's address (`https://...`, no path). Change it and the backend restarts |
| The first request is very slow | Normal after 15 minutes of idleness (see above) |
