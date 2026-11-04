# HealthNav App

Streamlit UI connecting to GCP (`db-fa26.health`)

![stage 4 checkpoint 1](../doc/stage4-chkpt.png)

## Contents
- [0 - Setup](#0---setup)
- [1 - Credentials](#1---credentials)
- [2 - Running](#2---running)
- [Files](#files)
- [TODO](#todo)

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

## Files

- `frontend.py`: pages (Find care, My visit) and app entry point
- `queries.py`: all SQL, stored in the `queries` dict by name
- `db.py`: connection and query helpers
- `auth.py`: sign in / sign up sidebar
- `utils.py`: shared constants and helpers

## TODO

### `queries.py`: empty queries
Each query's parameters (in order) and expected columns are in the comment above it in `queries.py`.
1. `queries["next_id"]` Gets the next id (for sign up, making a new healthcare request). Update `next_id(table, column)` in
 `db.py` accordingly.
2. `queries["insert_request"]` Add the new request to `healthcare_request` (Find care form).
3. `queries["request_by_id"]` Fetch a single healthcare request (used to show "Why it matched").
4. `queries["user_active_visit"]` The user's current active visit and its facility. **The Find care page crashes on load until this is filled in.**
5. `queries["insert_allocation"]` Allocate the selected facility to a request, status `'active'`.
6. `queries["insert_visit"]` Start a visit log for the new allocation, status `'active'`.
7. `queries["complete_visit"]` End visit: set the visit log to `'completed'` with an end time.
8. `queries["delete_visit"]` Cancel visit: remove the visit log row.
9. `queries["set_allocation_status"]` Set an allocation's status (`'completed'` on end, `'cancelled'` on cancel).
10. `queries["insert_feedback"]` Save feedback submitted after a visit ends.

### `frontend.py`
1. ZIP codes aren't checked before creating a request. A ZIP not in `ZipCode` fails the foreign key with an `IntegrityError` instead of showing an error message.
2. Add active visits + estimated wait time (`active_visits`, `est_wait_minutes`), based on the wait time advanced query.

## AI Attribution

All database-related code and design decisions are our own, without assistance from AI tools. We leveraged `Claude Opus 5.5` to speed up development of the `streamlit` UI, as the course policy permits. We reviewed all proposed edits against our original system design (see [stage 1](../doc/project_proposal.md), [stage 2](../doc/conceptual_and_logical_database_design.md), and [stage 3](../doc/DatabaseDesign.md)). To demonstrate this, we also added manually-written explanatory comments to the frontend scripts.