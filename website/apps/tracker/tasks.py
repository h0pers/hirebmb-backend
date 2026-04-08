import json
import logging
from time import sleep

from celery import shared_task
from django_redis import get_redis_connection

from apps.tracker.models import Report
from apps.tracker.services import ReportSnapshotService

logger = logging.getLogger(__name__)

REPORT_CHANNEL = "report:{report_id}"


def _notify_report_done(report_id: str) -> None:
    """Publish to the report's Pub/Sub channel so any waiting SSE stream wakes up."""
    r = get_redis_connection("default")
    r.publish(
        REPORT_CHANNEL.format(report_id=report_id), json.dumps({"report_id": report_id})
    )


@shared_task(bind=True, max_retries=3)
def generate_report_snapshot(self, report_id: str) -> None:
    """Compute and persist the snapshot for a Report, then mark it ready."""
    try:
        report = Report.objects.select_related("user").get(pk=report_id)
    except Report.DoesNotExist:
        logger.error("generate_report_snapshot: Report %s not found", report_id)
        return

    try:
        snapshot = ReportSnapshotService.build(report)
        pdf_file = ReportSnapshotService.generate_pdf(report, snapshot)
        ReportSnapshotService.mark_ready(report, snapshot, pdf_file)
        logger.info("generate_report_snapshot: Report %s ready", report_id)
    except Exception:
        logger.exception("generate_report_snapshot: failed for report %s", report_id)
        ReportSnapshotService.mark_failed(report)
        raise
    finally:
        sleep(3)
        _notify_report_done(report_id)
