# API guide

The interactive OpenAPI specification is served at `/docs`. `/health` is
liveness-only and public; `/ready` checks metadata database access. All
`/api/*` routes require `X-API-Key`. List endpoints accept bounded `limit`
pagination; dataset history is ordered newest first.

## Main endpoints

| Area | Routes |
|---|---|
| Connections | `GET/POST /api/connections`; `GET/PATCH/DELETE /api/connections/{id}`; `POST /api/connections/{id}/test` and `/discover` |
| Datasets | `GET /api/datasets`; `GET /api/datasets/{id}`; `PATCH /api/datasets/{id}/monitor`; `POST /api/datasets/{id}/scan`; `GET /api/datasets/{id}/profile` and `/history` |
| Checks | `GET/POST /api/checks`; `PATCH/DELETE /api/checks/{id}`; `POST /api/checks/{id}/execute` |
| Scans | `GET /api/scans`; `GET /api/scans/{id}` and `/results` |
| Alerts | `GET /api/alerts`; `GET /api/alerts/{id}`; `POST /api/alerts/{id}/acknowledge` and `/resolve` |
| Lineage | `GET /api/lineage`; `POST /api/lineage/edges`; `DELETE /api/lineage/edges/{id}` |
| Reports | `GET /api/reports/quality`, `/alerts`, `/datasets/{id}` with `format=json|csv` |
| Demo lab | `GET /api/demo/scenarios`; `POST /api/demo/scenarios/{scenario}/run`; `POST /api/demo/reset` |

Demo mutation routes use a separate, fixed bundled-demo DSN and reject targets
that do not match the known `shop` database, host, port and demo admin account.
They never derive a write connection from a registered source connection.

Connection credentials are accepted only on create/update and are never
serialized. Check configuration is JSON but check types are selected from the
implemented rule engine; arbitrary SQL is not accepted. Invalid source
connectivity returns a sanitized response and records the connection status.
