---
name: macos-curl-connector-file-link-trust
description: On the measured Mac, system curl retrieved a temporary connector file link that Python urllib rejected at certificate verification.
metadata:
  type: observation
  group: systems
  index: System curl retrieved a connector file link that Python rejected
  subject: macOS 27.0.1, system curl 8.7.1 and Python 3.13.7
  observed: 2026-12-15
  status: active
  recheck_after_days: 30
---

## Observed

With authorized network access, Python urllib rejected a temporary HTTPS file
link from a document connector with certificate verification error 20, unable
to get the local issuer certificate. System curl returned HTTP 200 for the
identical link with its default certificate verification.

## Evidence

The same fresh workbook export link was read with both clients in one
authorized command. The comparison exposed only the error code and HTTP
status. A larger authorized download batch also succeeded with curl after
urllib failed in the same environment. The test measured
different client outcomes and left the certificate chain diagnosis open.

## Re-check

Use a fresh, authorized connector link for a small file. Compare Python
urllib with system curl under the same network permissions. Report the
error class and HTTP status and keep the temporary URL out of output.

## Apply

Use system curl with its default TLS verification when urllib reports
this certificate error. Store temporary link parameters in a private
config file and remove it after the download.

## History

- 2026-12-15: Recorded after an identical-link comparison and a successful batch retrieval.
