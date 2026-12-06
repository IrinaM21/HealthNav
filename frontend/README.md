# HealthNav App

Streamlit UI connecting to GCP (`db-fa26.health`)

![Front Page](../doc/stage4-chkpt.png)

[Project Video](https://drive.google.com/file/d/1xYGG8pCEBfNkB055J6-T7IqQZQizB24z/view?usp=sharing)

## Contents
- [0 - Setup](#0---setup)
- [1 - Credentials](#1---credentials)
- [2 - Running](#2---running)
- [3 - Deploying (Cloud Run)](#3---deploying-cloud-run)
- [Files](#files)

## 0 - Setup

`https://github.com/cs411-alawini` uses SSO, to `git clone`:

1. generate SSH key
In your terminal (i.e. in VS Code), run

```bash
ssh-keygen -t ed25519 -C "your_github_email"
```

2. copy to clipboard

```bash
pbcopy < chosen_path/.ssh/id_ed25519.pub
```

3. cache in memory

```bash
ssh-add chosen_path/.ssh/id_ed25519
```

4. add the ssh key to github

github > settings > SSH and GPG keys > New SSH Key
Paste the copied key into Key textbox

5. "configure SSO" for the key: select cs411-alawini

6. clone

git clone https://github.com/cs411-alawini/fa26-cs411-team072-Team072.git

(may need to erase cached github credential)

7. run from the repo root:

```bash
python3 -m venv 411venv
source 411venv/bin/activate
pip3 install -r frontend/requirements.txt
```

## 1 - Credentials

The app connects through the Cloud SQL Python Connector, so your IP doesn't need to be added to Authorized networks. It needs Google credentials:

  ```bash
  brew install --cask google-cloud-sdk
  gcloud auth application-default login
  ```

## 2 - Running

Set the connection variables in the terminal (each new terminal session), then start the app:

```bash
export INSTANCE_CONNECTION_NAME="project-511618:us-east1:db-fa26"   # on the instance's Overview page
export DB_USER=<mysql user> # username you use to login to `db-fa26.health`
export DB_PASSWORD=<mysql password>
export DB_NAME=health

streamlit run frontend/frontend.py
```

## 3 - Deploying (Cloud Run)

The app is deployed to Cloud Run as `healthnav` (`us-central1`), behind IAP (Google sign-in).

**Deploy from inside `frontend/`**, not the repo root. Cloud Run's build looks for `Procfile` and `requirements.txt` in the folder you deploy, and fails with "provide a main.py or app.py file..." if it can't find them.

```bash
cd frontend
gcloud run deploy healthnav --source . --project project-511618 --region us-central1 --iap \
  --set-env-vars INSTANCE_CONNECTION_NAME=project-511618:us-east1:db-fa26,DB_NAME=health,DB_USER=<db user>,DB_PASSWORD=<db password>
```

Tip: `gcloud config set project project-511618` and `gcloud config set run/region us-central1` let you drop `--project` / `--region`.

**Give someone access** (they sign in with this Google account):

```bash
gcloud iap web add-iam-policy-binding --resource-type=cloud-run --service=healthnav --region=us-central1 \
  --member=user:<email> --role=roles/iap.httpsResourceAccessor
```

If the OAuth consent screen is in "Testing", also add them as a test user under Google Auth Platform > Audience.

**One-time setup** (already done, for reference). Our project isn't in a Google Cloud organization, so IAP needs our own OAuth client. Without one, the app shows "Empty Google Account OAuth client ID(s)/secret(s)".
1. Console > Google Auth Platform: set Branding, and set Audience to External.
2. Clients > Create client > Web application. Add the redirect URI `https://iap.googleapis.com/v1/oauth/clientIds/<client ID>:handleRedirect`. Use the generated client ID (`...apps.googleusercontent.com`), not the client's name.
3. Attach the client to IAP:
   ```bash
   cat > /tmp/iap_settings.yaml <<EOF
   access_settings:
     oauth_settings:
       client_id: <client ID>
       client_secret: <client secret>
   EOF
   gcloud iap settings set /tmp/iap_settings.yaml --project=project-511618 && rm /tmp/iap_settings.yaml
   ```
4. Let the service reach the database:
   ```bash
   gcloud projects add-iam-policy-binding project-511618 \
     --member=serviceAccount:977277678875-compute@developer.gserviceaccount.com \
     --role=roles/cloudsql.client
   ```

## Files

- `frontend.py`: pages (Find care, My visit, Visit history) and app entry point
  - Find care: request form, then the recommendation list from the stored procedure `sp_request_and_recommend`. Booking a facility runs the `safe_booking` transaction.
  - My visit: the active visit, with End visit (the `AllocateTrig` trigger completes the allocation) and Cancel visit.
  - Visit history: keyword search over the user's previous visits (`queries["visit_history"]`).
- `queries.py`: all SQL, stored in the `queries` dict by name. Each query's parameters (in order) and expected columns are in the comment above it.
- `db.py`: connection and query helpers. Each connection's time zone is set to the app's, so `FROM_UNIXTIME` matches the times shown on the page.
- `auth.py`: sign in / sign up sidebar
- `utils.py`: shared constants and helpers
- `Procfile`: start command for Cloud Run (`streamlit run frontend.py` on `$PORT`)

## AI Attribution

All database-related code and design decisions are our own, without assistance from AI tools. We leveraged `Claude Opus 5.5` to speed up development of the `streamlit` UI, as the course policy permits. We reviewed all proposed edits against our original system design (see [stage 1](../doc/project_proposal.md), [stage 2](../doc/conceptual_and_logical_database_design.md), and [stage 3](../doc/DatabaseDesign.md)). To demonstrate this, we also added manually-written explanatory comments to the frontend scripts.
