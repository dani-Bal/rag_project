import logging

from openinference.instrumentation.pydantic_ai import OpenInferenceSpanProcessor
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from pydantic_ai import Agent

logger = logging.getLogger(__name__)


def setup_tracing(address: str | None, project_name: str) -> None:
    if not address:
        logger.info("Tracing ist deaktiviert")
        return
    resource = Resource(attributes={"openinference.project.name": project_name})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=address + "/v1/traces")

    provider.add_span_processor(OpenInferenceSpanProcessor())
    provider.add_span_processor(SimpleSpanProcessor(exporter))

    trace.set_tracer_provider(provider)
    Agent.instrument_all()
    logger.info("Tracing aktiv")
