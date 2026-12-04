# RunAsh AI — Reactive Latent Video Synthesis for Agentic Live Commerce

RunAsh is an experimental MVP scaffold for reacting to live-commerce events and preparing context-aware video scene concepts. This repository started as a MoViNet video-classification implementation; the original `modeling/`, `configs/`, training code, and notebooks remain available. RunAsh is added as a separate, lightweight prototype in `runash/`.

> **What this MVP does:** accepts session and commerce events, maintains a short event history, produces a deterministic conditioning vector and a scene brief, and proposes bounded agent actions. It exposes these capabilities through a local HTTP JSON API.
>
> **What it does not do yet:** generate or stream actual video, run a trained latent video model, connect to a storefront, or execute purchases, discounts, or other external commerce actions. The latent vector is a deterministic placeholder for wiring in a trained encoder/decoder; it is not a learned representation.

## Quick start

Requires Python 3.9+ and uses only the standard library.

```bash
python -m unittest discover -s tests -v
python -m runash.api
```

The API listens on `http://127.0.0.1:8000` by default. Override with `RUNASH_HOST` and `RUNASH_PORT`.

## Try the API

Create a live session:

```bash
curl -sS -X POST http://127.0.0.1:8000/sessions \
  -H 'Content-Type: application/json' \
  -d '{"product_id":"shoe-01","product_name":"Trail Runner","product_context":"Lightweight waterproof trail shoe"}'
```

Use the returned `session_id` in the following examples:

```bash
curl -sS -X POST http://127.0.0.1:8000/sessions/SESSION_ID/events \
  -H 'Content-Type: application/json' \
  -d '{"type":"viewer_question","text":"Is it waterproof?"}'

curl -sS -X POST http://127.0.0.1:8000/sessions/SESSION_ID/synthesis
curl -sS http://127.0.0.1:8000/health
```

Supported event types are `viewer_question`, `product_view`, `add_to_cart`, `low_inventory`, `product_demo`, and `silence`. Unknown event types and malformed requests return a JSON error with an appropriate 4xx status.

## MVP flow

1. **Reactive stream:** clients send timestamped events to a live session. Events are validated and retained in a bounded in-memory history.
2. **Latent conditioning:** the conditioner turns the latest event context into a repeatable, normalized vector. This is a replaceable interface/demo implementation—not a trained model.
3. **Scene planning:** the planner returns a short scene brief, event references, duration, and conditioning vector for a future video-generation backend.
4. **Agentic commerce:** the policy layer proposes simple content actions. Any offer/discount suggestion is marked `requires_approval`; no action calls a storefront or changes an order.

Sessions and history are in memory and disappear when the server exits. Use synthetic or consented data only. Do not send sensitive viewer data to this demo.

## HTTP API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness check |
| `POST` | `/sessions` | Create a session with `product_id`, `product_name`, and optional `product_context` |
| `GET` | `/sessions/{session_id}` | Get session metadata, recent events, and proposed actions |
| `POST` | `/sessions/{session_id}/events` | Append a typed event (`type`, optional `text`) and receive new recommendations |
| `POST` | `/sessions/{session_id}/synthesis` | Return the current latent-conditioning and scene-plan placeholder |
| `POST` | `/sessions/{session_id}/actions/{action_id}/approve` | Record human approval for an approval-gated suggestion; does not execute it |

## Project layout

- `runash/`: standalone RunAsh MVP (models, reactive service, policy, scene/latent planning, HTTP API).
- `tests/`: standard-library unit and API tests.
- `modeling/`, `configs/`, `tools/`, `train.py`, and notebooks: retained MoViNet source project.

## Next steps toward a real system

- Replace the deterministic conditioner with a trained multimodal encoder and connect a licensed latent video decoder.
- Add a real-time transport (for example, WebSocket/WebRTC) and explicit latency/backpressure measurements.
- Ground responses in verified product catalog data; add moderation, privacy controls, audit logs, and human approval workflows.
- Add a storefront integration behind explicit authorization and idempotent, auditable action handlers.
- Evaluate temporal consistency, factual product claims, safety, and generation latency on consented commerce footage.

## Attribution

The existing MoViNet implementation and its original documentation are retained in the source tree. See the upstream [MoViNets project](https://github.com/tensorflow/models/tree/master/official/projects/movinet) and its [Apache 2.0 license](https://github.com/tensorflow/models/blob/master/LICENSE). The RunAsh MVP code is a separate prototype and does not imply ownership of or affiliation with the upstream MoViNet authors.
