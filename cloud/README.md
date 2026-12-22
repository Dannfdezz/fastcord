# FastCord Cloud (backend foundation)

FastCord Cloud is a separate, self-hostable storage API intended to let FastCord users share files up to **1 GiB** through ordinary chat links. It does not change Discord's own attachment limits and it does not upload the file to Discord: recipients open the FastCord Cloud link.

## Status

This is the first backend foundation, **not a live service and not yet wired into the FastCord desktop client**. A public HTTPS deployment and an S3-compatible bucket are required before uploads work for users.

## Deploy

1. Create an S3-compatible bucket (Cloudflare R2, AWS S3, or MinIO).
2. Set the environment variables from `.env.example` in your container host.
3. Build and run this directory with Docker.
4. Put the API behind HTTPS and set `PUBLIC_BASE_URL` to its public origin.
5. Keep the bucket private. Never publish storage credentials in the client or repository.

Example local build:

```sh
docker build -t fastcord-cloud ./cloud
docker run --env-file cloud/.env -p 8080:8080 fastcord-cloud
```

## Upload protocol

1. The client calls `POST /v1/uploads` with `filename`, `content_type`, and `size`, and supplies its current Discord session in the Authorization header.
2. The API validates that session with Discord and returns a short-lived signed PUT URL.
3. The client uploads directly to object storage, then posts the returned `download_url` into the chat.

The API enforces a 1 GiB declared-size ceiling and uses short-lived storage URLs. A production rollout still needs server-side object-size verification, rate limiting, abuse reporting/takedown, retention policy, and a durable mapping between share IDs and storage keys. Do not expose this prototype to the public until those controls and the download-key mapping are completed.

## Important

Discord authentication is used only to identify the uploader; the API does not receive or store the user's Discord token. The client must never log or persist that token in FastCord Cloud logs. Discord can change its unofficial client authentication behavior, so validate this flow against the current FastCord session implementation before release.
