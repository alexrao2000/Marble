---
name: langfuse-image-runtime-after-low-disk-pull
description: Re-pulling a Langfuse image restored its Node runtime after a low-disk Docker image unpack failure
metadata:
  type: observation
  group: agent-tools
  index: Langfuse image runtime recovered after a low-disk pull
  subject: Langfuse 4.97.0, Docker Desktop Engine 29.9.2, macOS arm64
  observed: 2026-12-11
  status: active
  recheck_after_days: 30
---

## Observed

After a Docker image unpack failed with an input/output error and the Mac had under 1 GiB available, a later pull appeared to succeed. Langfuse responded to health and project API requests. The sign-in page and compressed trace ingestion returned HTTP 500, with unexpected-token errors in Next.js and Node gzip. Invoking `node --version` through `docker exec` in the web container exited with signal status 139. The worker reported its Node version normally.

## Evidence

With more disk space available, we stopped and removed the two newly created application containers, removed their images, then pulled the same pinned image digests and brought the containers back up using the existing data volumes. In the recreated web container, both `node --version` and an isolated gzip call succeeded. The sign-in page returned HTTP 200. The measurements establish the repair and leave the internal cause of the failure undetermined.

## Re-check

On an affected installation, compare the health route, sign-in page, and a fresh `docker exec` Node command. If the host has space and the application images can be replaced safely, test the same commands after a clean pull of the pinned digests. Leave the project volumes attached.

## Apply

After a failed unpack, a successful startup or health check covers only part of the application. Check the Node runtime and a real ingestion request before changing client compression or credentials.

## History

- 2026-12-11 — Recorded the initial failure and recovery on the same image digests.
