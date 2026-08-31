"""OpenTelemetry setup and structured audit logging for Cloud Run."""
from __future__ import annotations

import json
import logging
import os
from functools import lru_cache

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter


@lru_cache(maxsize=1)
def configure_telemetry():
    provider = TracerProvider(resource=Resource.create({
        "service.name": "equalizeed-orchestrator",
        "service.version": "0.3.0",
        "deployment.environment": os.getenv("ENVIRONMENT", "development"),
    }))
    if os.getenv("OTEL_EXPORTER", "console") == "gcp":
        from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
        provider.add_span_processor(BatchSpanProcessor(CloudTraceSpanExporter(
            project_id=os.environ["GOOGLE_CLOUD_PROJECT"]
        )))
    else:
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    return trace.get_tracer("equalizeed.gateway")


TRACER = configure_telemetry()
LOGGER = logging.getLogger("equalizeed.audit")
logging.basicConfig(level=logging.INFO)


def audit(event: str, **fields) -> None:
    span = trace.get_current_span().get_span_context()
    payload = {
        "severity": "INFO",
        "event": event,
        "trace_id": f"{span.trace_id:032x}" if span.is_valid else None,
        **fields,
    }
    LOGGER.info(json.dumps(payload, sort_keys=True, default=str))
