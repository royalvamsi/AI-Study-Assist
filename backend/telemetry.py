import logging
import os

from opentelemetry import trace

if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)

tracer = trace.get_tracer("study")
logger = logging.getLogger("study.runtime")


def usage_of(value):
    usage = getattr(value, "usage", None) or getattr(
        getattr(value, "x_groq", None), "usage", None
    )
    prompt = getattr(usage, "prompt_tokens", None)
    generated = getattr(usage, "completion_tokens", None)
    if not isinstance(prompt, int) or not isinstance(generated, int):
        return None
    return {"input": prompt, "output": generated}


def summarize(calls):
    totals = {"requests": len(calls), "reported": sum(x is not None for x in calls)}
    if totals["reported"] != len(calls):
        return totals
    totals.update({k: sum(v[k] for v in calls) for k in ("input", "output")})
    try:
        totals["estimated_usd"] = (
            sum(
                totals[k] * float(os.environ[k.upper() + "_USD_PER_MILLION"])
                for k in ("input", "output")
            )
            / 1e6
        )
    except (KeyError, ValueError):
        pass
    return totals


def instrument(events):
    span = tracer.start_span("study.run")
    status = "interrupted"
    try:
        for item in events:
            kind = item.splitlines()[0][7:]
            if kind == "run_started":
                import json

                span.set_attribute(
                    "study.run_id", json.loads(item.splitlines()[1][6:])["id"]
                )
            if kind in ("tool_started", "tool_completed"):
                span.add_event(kind, {"action": item.splitlines()[1][6:][:48]})
            if kind == "error":
                span.set_status(trace.StatusCode.ERROR)
                logger.error("Agent run failed")
                status = "failed"
            if kind == "done":
                status = "complete"
            yield item
    finally:
        span.set_attribute("study.status", status)
        span.end()
