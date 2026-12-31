# Render preview deployments

Spindle runs on a free Render web service that deploys each commit on `master` once its CI checks pass. If a check fails, the deploy is skipped and the previous version stays live. The same service is the base for pull request previews. Each labelled pull request gets its own separate Render service preview, including stacked pull requests. Previews are public links and use sample catalog data only. Do not put production credentials, customer data, or private API keys in the base service: Render copies environment variables to previews.

## One-time setup

1. Merge the preview configuration into the repository's default branch, and update PR branches to include it before previewing them.
2. In Render, connect the GitHub repository and create a Blueprint from `render.yaml`. Review that the web service plan is **Free** and that it contains no secrets except the generated Django key. The base service is the public demo and keeps no persistent data.
3. Check the service's **Previews** settings are set to **Manual**. Render creates the `render-preview` label when needed, or create it in GitHub.
4. Add **`render-preview`** to a pull request to start its preview. Render adds a deployment link to the PR; later pushes update the preview. Remove the label, close the PR, or merge it to delete the preview.

The service initializes a fresh SQLite database and loads the bundled catalog on startup. Its filesystem is ephemeral; any created accounts or other state are lost when it restarts, spins down, or redeploys. The rebuild is intentional and no existing production data is used. No Spotify or OpenAI keys are configured.

The free instance spins down after 15 minutes without traffic and can take about a minute to wake. Free instance hours, build minutes and bandwidth have limits. If the workspace has a payment method, overages may be billed; review Render's current [free tier limits](https://render.com/docs/free) and set the workspace spend limit before connecting it. See [Render service previews](https://render.com/docs/service-previews) for current behavior.
