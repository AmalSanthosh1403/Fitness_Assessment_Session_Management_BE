# Extending Device Telemetry to MQTT & Real-Time Communication

Currently, fitness devices push telemetry to `POST /api/v1/telemetry/` over HTTP REST (supporting both single readings and batch lists).

## How to Extend to MQTT / Real-Time Streaming

1. **MQTT Broker Ingestion (`Mosquitto` / `EMQX`)**:
   - Add an `mqtt_broker` service (Eclipse Mosquitto) in `docker-compose.yml` on port `1883` (or `8883` with TLS).
   - Devices publish JSON payloads (`intensity`, `duration_seconds`, `temperature_c`, `recorded_at`) to a structured topic such as:
     ```
     fitness/sessions/{session_id}/devices/{device_id}/telemetry
     ```
   - Use **QoS 1** (at-least-once delivery) with client certificates or username/password auth per device.

2. **MQTT Consumer Worker -> Celery / PostgreSQL**:
   - Run a lightweight Python consumer service (`paho-mqtt` or `aiomqtt`) alongside `web` and `celery_worker` in Docker Compose.
   - When a message arrives on `fitness/sessions/+/devices/+/telemetry`, the consumer validates the payload using the existing `DeviceTelemetrySerializer` and either:
     - Buffers readings into short batches and bulk-inserts them into PostgreSQL (`bulk_create`), or
     - Pushes the validated reading to a Celery task for async persistence.

3. **Real-Time Trainer Dashboard (WebSockets)**:
   - Install `channels` + `channels-redis` (reusing the existing Redis container).
   - After persisting a telemetry reading, publish an event to a session group (`session_{session_id}`) via Redis Pub/Sub so a trainer's web/mobile app receives live heart-rate/intensity/temperature updates without polling.
