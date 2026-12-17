# Deploy Hibi with free Render and Supabase

Vercel hosts the frontend, a free Render web service runs Django, and a free Supabase project provides PostgreSQL. Django continues to manage authentication and workspace data. This deployment starts with an empty database.

## Create the database and API

1. Create a **Free** Supabase project near the API's Frankfurt region. Disable its **Data API** in project settings because Hibi accesses PostgreSQL only through Django. In the project's **Connect** dialog, copy the **Session pooler** URI on port `5432`. This endpoint supports IPv4. Replace the password placeholder with the URL-encoded database password and append `?sslmode=require` to the URI.
2. In Render, choose **New → Blueprint**, connect the GitHub repository, and select the branch containing `render.yaml`. Verify the preview shows one **Free** web service. Enter the Supabase URI as `DATABASE_URL` and a fresh random value of at least 50 characters as `DJANGO_SECRET_KEY`. Enter both secrets in Render's dashboard. Render runs Django migrations before starting Gunicorn because free services lack a pre-deploy hook.
3. Open `https://<api-host>/api/health` using the actual Render host. Once `/api/health` responds, test registration and saving a task to verify the database connection. The health route checks only whether the API responds.

## Reconnect Vercel

1. Set Vercel's production `HIBI_API_BASE_URL` to the Render HTTPS origin without `/api` or a trailing slash. If the frontend origin changes, update `HIBI_FRONTEND_ORIGINS` in `render.yaml` to match it exactly.
2. Deploy the current frontend from the repository root with build command `npm run build` and output directory `dist`. The old landing page linked to a missing `/workspace.html`. Check that both account actions open and `/src/config.js` contains the new API origin.
3. Create a test account, sign out and back in, save a task, and reload to confirm it persisted.

## Free-tier behavior

- Render sleeps after 15 minutes of inactivity. The next request may take about a minute to wake the API. Supabase keeps the database separate from Render's temporary filesystem. See [Render's free-tier limits](https://render.com/docs/free) and [Supabase connection options](https://supabase.com/docs/guides/database/connecting-to-postgres).
- Render Free blocks Gmail's SMTP ports. Password reset by email needs an HTTPS email provider integration. Background reminders need a separate scheduler. Those features are pending for this deployment.
- Rule-based task extraction and schedule previews work without an OpenAI key.
- To enable **Draft with AI** in Hibi Revamp, set `OPENROUTER_API_KEY` in Render's API service environment. The endpoint selects free models only. When drafting is unavailable, the frontend uses its built-in planner.
