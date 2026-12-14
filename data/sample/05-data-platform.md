# Data Platform

## Telemetry pipeline

Each robot sends telemetry every second: position, battery level, current task and any error codes. Messages travel over MQTT to a site gateway, which batches them and forwards them to the cloud ingestion service every 10 seconds. If the site loses its internet connection, the gateway buffers up to 48 hours of telemetry on local disk and replays it when the connection returns.

Raw telemetry is stored in object storage as Parquet files partitioned by site and by day. Aggregated metrics, such as picks per hour, are written to the metrics warehouse every 15 minutes.

## Retention

Raw telemetry is kept for 13 months, then deleted. Aggregated metrics are kept for 7 years because customers use them for contract reporting. Camera images are never sent to the cloud; they stay on the robot and are overwritten after 24 hours.

## Access rules

Analysts get read access to aggregated metrics by default. Access to raw telemetry requires a ticket approved by the data owner for that customer, because raw telemetry can reveal a customer's warehouse layout.

Queries against the metrics warehouse must go through the shared query service, not direct database connections, so that cost and access can be tracked. Any query scanning more than 1 terabyte is blocked unless it is tagged with an approved project code.

## Machine learning datasets

Training datasets for the grasp model are built from the labelled pick attempts table. A dataset snapshot is frozen with a version tag, such as grasp-ds-2026-09, and every model card must name the exact snapshot it was trained on.

Labelling is done by an external vendor. Images sent for labelling are blurred to remove any people before they leave the robot.
