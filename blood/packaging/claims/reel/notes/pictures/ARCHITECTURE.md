# Latch Architecture

Incoming jobs enter the CLI, land in the local queue, and run through isolated workers.

```mermaid
flowchart LR
  CLI --> Queue --> Worker --> Cache
  Worker --> Log
```

## Components

- **Queue:** validates task payloads before dispatch.
- **Worker:** runs each job with retry backoff capped at 30 seconds.
- **Cache:** stores build outputs and prunes stale entries on exit.
