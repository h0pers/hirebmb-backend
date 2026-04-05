import logging

from celery import shared_task

from apps.tracker.models import Report
from apps.tracker.services import ReportSnapshotService

logger = logging.getLogger(__name__)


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
        ReportSnapshotService.mark_ready(report, snapshot)
        logger.info("generate_report_snapshot: Report %s ready", report_id)
    except Exception:
        logger.exception("generate_report_snapshot: failed for report %s", report_id)
        ReportSnapshotService.mark_failed(report)
        raise
