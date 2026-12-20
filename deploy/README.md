# Public ERP cloud demo (read-only, fake data)

A small public demo of the Petrol Pump ERP web UI + API. **Nothing here changes the desktop app.**

> ## RULE: real Morex / HP (or any real client) data must NEVER be used here
> The demo only ever builds its database from `scripts/seed_demo_data.py` (randomly generated, made-up people and numbers) at container start.
> Never copy a real database, backup, export or screenshot into this image, the instance, or this repo. `.dockerignore` excludes `*.db`/backups, but you are the last check.

## What it is
- `deploy/demo_server.py`: seeds a fresh SQLite DB with fake data, replaces **every** seeded password with `DEMO_PASSWORD` (or a random one printed once in the container log), then serves the built web UI + API.
- **Read-only:** every write is rejected (HTTP 403) except sign-in/sign-out. Backups, mail, device and shutdown endpoints are blocked even for GET.
- **Rate limits** per client IP: 300 requests/min overall, 10 sign-ins/min (`DEMO_RATE_LIMIT_PER_MIN`, `DEMO_LOGIN_LIMIT_PER_MIN`).
- **Scheduled reset:** the process exits every `DEMO_RESET_HOURS` (default 24) and Docker (`--restart always`) restarts it with a fresh DB **and a new random password**.
- `deploy/Dockerfile`: one container. `deploy/terraform/`: one t3.micro EC2, security group 80/443 only, SSM-only IAM role (no SSH, no keys), $5/month budget alarm. No NAT gateway, RDS, load balancer or Elastic IP.

## Run locally (Docker)
```
docker build -f deploy/Dockerfile -t erp-demo .
docker run --rm -p 8000:8000 erp-demo        # password printed once in the log
# or: -e DEMO_PASSWORD='something-12+-chars-long'
```
Open http://localhost:8000. Usernames are printed in the log (admin, manager1, ...).

## Deploy to AWS: exact steps (do them in this order)
1. **Budget alarm first (manual, 2 minutes).** AWS console > Billing > Budgets > Create budget > Cost budget, monthly, $5, alert at 80% to your email, and confirm the email subscription. (Terraform also creates one, but make this one before anything exists.)
2. **State bucket (once).** Create a private S3 bucket (e.g. `rahil-erp-demo-tfstate`) in your region with versioning and default encryption on and "Block all public access" on. Terraform state is never committed to git.
3. **OIDC provider + role (once).** IAM > Identity providers > Add > OpenID Connect: URL `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`. Then create a role with this trust policy (replace `ACCOUNT_ID`):
```json
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"Federated":"arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"},
 "Action":"sts:AssumeRoleWithWebIdentity",
 "Condition":{"StringEquals":{"token.actions.githubusercontent.com:aud":"sts.amazonaws.com"},
  "StringLike":{"token.actions.githubusercontent.com:sub":"repo:Rahil-Mokashi/initial-capstone:ref:refs/heads/*"}}}]}
```
   Tighten `sub` to a single branch (e.g. `...:ref:refs/heads/main`) once you merge. Permissions the role needs: EC2 (instances, security groups, describe), IAM (create/delete role, instance profile, attach policy, PassRole) limited to `erp-demo-*` names, `budgets:*` on the budget, `ssm:GetParameter` on `/aws/service/ami-amazon-linux-latest/*`, and read/write on the state bucket. This list is a sketch, not tested; start with it and trim.
4. **Repo variables** (GitHub > Settings > Secrets and variables > Actions > *Variables*; no secrets needed): `AWS_DEMO_ROLE_ARN` (the role ARN), `TF_STATE_BUCKET`, and optionally `AWS_REGION` (default `ap-south-1`).
5. **Run the workflow:** Actions > "Deploy demo (manual)" > Run workflow, choose the branch, enter your email, leave **apply unticked** to get a plan. Read it. Run again with **apply ticked** to create it. The instance clones this repo at the branch you ran from, so that branch must contain `deploy/Dockerfile` (and be public). Allow ~10 minutes for first boot (the image builds on the instance, with 2 GB swap).
6. **Get the password:** `public_ip`/`instance_id` are in the Terraform log. In the console, EC2 > the instance > Connect > Session Manager, then `sudo docker logs erp-demo`. Open `http://<public_ip>`.
7. **HTTPS (optional):** point a DNS name at the IP and set Terraform variable `domain` (Caddy gets a certificate automatically). Without it the site is plain HTTP, so treat the demo password as non-secret.

## Teardown
Run the workflow with **apply** and **destroy** both ticked (same state bucket). Then delete the state bucket and, if you like, the OIDC role. Check EC2 and Billing afterwards.

## Expected cost
t3.micro is about $0.01/hour (about $8/month on-demand, region dependent) plus a 12 GB gp3 volume (about $1/month). **That is above the $5 budget if left running for a full month**, so the alarm will fire; stop or destroy it when you are not showing it (free-tier accounts may cover a t3.micro, check yours). A public IPv4 address also costs about $0.005/hour. Budget alerts warn you; they do not stop spending.

## Not verified yet
Terraform was not validated or applied and the Docker image was not built in the environment this was written in (see the PR description). Run the workflow in plan mode first.
