# FastCord Cloud

FastCord Cloud is a self-hostable storage API for sharing files up to **1 GiB** through FastCord chat links. It does not change Discord's native attachment limits: recipients open a FastCord Cloud link rather than a Discord-hosted attachment.

## Current implementation status

This branch contains the first backend foundation:
- Discord session validation through Discord's `/users/@me` endpoint.
- Short-lived S3-compatible presigned form uploads.
- A storage policy that caps the actual uploaded object at 1 GiB.
- Random share IDs and short-lived signed download redirects.
- Docker packaging.

It is **not yet a live public service and is not yet integrated into the FastCord desktop client**. Do not deploy this prototype for public use until rate limits, abuse reporting/takedown, retention/deletion policy, monitoring, and security review are in place. Add malware scanning or quarantine for untrusted files before broad public release.

## Requirements

- Public HTTPS endpoint for this API.
- Private S3-compatible bucket (Cloudflare R2, AWS S3, or MinIO).
- Storage credentials configured only as server environment variables.
- A deployment with persistent operational monitoring and backups appropriate to the chosen storage provider.

## Configure and run

Copy `.env.example` to your deployment's environment configuration and fill in the values. Never commit real credentials.

```sh
docker build -t fastcord-cloud ./cloud
docker run --env-file cloud/.env -p 8080:8080 fastcord-cloud
```

Set `PUBLIC_BASE_URL` to the public HTTPS origin of the API. Keep the bucket private.

## API flow

1. FastCord calls `POST /v1/uploads` with `filename`, `content_type`, and `size`, and the current Discord session in the Authorization header.
2. The API validates the session against Discord and returns a short-lived presigned HTML form POST.
3. FastCord submits the file directly to object storage using every returned `fields` entry. The signed storage policy enforces the 1 GiB maximum.
4. FastCord posts the returned `download_url` into the chat.
5. The download endpoint checks that the object exists and redirects to a short-lived signed download URL.

The API does not intentionally persist the Discord session token. Client integration must avoid logging or storing it in FastCord Cloud request logs. Discord may change unofficial client authentication behavior, so validate the session format against the current FastCord implementation before release.

## Public service safeguards still required

Before opening this service to all users, implement per-user/IP rate limits, abuse reporting and takedown, retention and deletion controls, operational quotas/cost alerts, malware scanning/quarantine, and automated tests. A 1 GiB per-file ceiling is not a promise of unlimited storage or unlimited total uploads.