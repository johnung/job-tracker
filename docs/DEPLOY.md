# Deploying to AWS (EC2 + RDS)

One EC2 server runs the app and [Caddy](https://caddyserver.com) (HTTPS) in Docker.
Postgres 16 runs in RDS and is reachable only from the EC2 server.

```
browser ──https──> EC2 (Caddy :443 ──> app :8000) ──5432, TLS──> RDS Postgres
```

Region: `us-east-2` (Ohio); keep every resource in the same region. Approximate cost: ~$24/month (EC2 t4g.micro ~$6, public IPv4 ~$3.65,
RDS db.t4g.micro ~$11.70, storage ~$3).

## One-time setup

### 1. Security groups (EC2 → Security Groups → Create)

| Name | Inbound rules |
|---|---|
| `jt-app-sg` | SSH 22 from **My IP**; HTTP 80 and HTTPS 443 from `0.0.0.0/0` |
| `jt-db-sg` | PostgreSQL 5432 from source **`jt-app-sg`** (the group, not an IP) |

Use the default VPC for both.

### 2. RDS database (RDS → Create database)

- Standard create, **PostgreSQL 16**
- Template: **Free tier** (or Dev/Test), **Single-AZ**
- DB instance identifier: `job-tracker-db`; master username `jobtracker`; save the generated
  or chosen password in a password manager
- Instance: **db.t4g.micro**; storage **gp3, 20 GB**, storage autoscaling **off**
- Connectivity: **Don't connect to an EC2 instance**; public access **No**; security group
  **`jt-db-sg`** only (remove `default`)
- Monitoring: Performance Insights and Enhanced Monitoring **off**
- Additional configuration: initial database name **`jobtracker`**; backups 1–7 days
- After it's available, copy the **Endpoint** from Connectivity & security

### 3. EC2 instance (EC2 → Launch instance)

- Name `job-tracker`; AMI **Ubuntu Server 24.04 LTS, 64-bit (Arm)**
- Instance type **t4g.micro**
- Key pair: create `job-tracker`, ED25519, `.pem`; move it to `~/.ssh/` and `chmod 400` it
- Network: existing security group **`jt-app-sg`**
- Storage: 8 GB gp3 (default)
- Then **Elastic IPs → Allocate → Associate** with the instance, so the IP survives stop/start

### 4. Server setup

```bash
ssh -i ~/.ssh/job-tracker.pem ubuntu@<elastic-ip>

git clone https://github.com/johnung/job-tracker.git   # private repo: add a read-only deploy key first
cd job-tracker
./scripts/bootstrap-ec2.sh
exit                                                   # log back in for the docker group
```

### 5. Secrets

```bash
ssh -i ~/.ssh/job-tracker.pem ubuntu@<elastic-ip>
cd job-tracker
cp .env.prod.example .env.prod
chmod 600 .env.prod
nano .env.prod   # DATABASE_URL (RDS endpoint + password), JWT_SECRET_KEY, SITE_HOST
```

`SITE_HOST` is the Elastic IP with dashes: `3.91.12.34` → `3-91-12-34.sslip.io`.
If the DB password has special characters (`@`, `/`, `:`, `#`, `?`), URL-encode them in `DATABASE_URL`.

### 6. First deploy and user

```bash
./scripts/deploy.sh
docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm app python -m app.cli create-user
```

Open `https://<SITE_HOST>/docs`.

## Day to day

| Task | Command (on the server, in `~/job-tracker`) |
|---|---|
| Deploy latest `main` | `./scripts/deploy.sh` |
| App logs | `docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f app` |
| Status | `docker compose -f docker-compose.prod.yml --env-file .env.prod ps` |
| Migration status | `docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm app alembic current` |

## Saving money

- **Stop RDS** (RDS → Databases → Actions → Stop temporarily) when not demoing. Storage is
  still billed, and AWS restarts it after 7 days.
- **Stop EC2** (Instance state → Stop). The Elastic IP is still billed while the instance is stopped.

## Teardown

Delete in this order: EC2 instance → release Elastic IP → RDS database (take a final snapshot
only if you want to keep the data; snapshots are billed) → security groups → key pair.
Check Billing the next day.
