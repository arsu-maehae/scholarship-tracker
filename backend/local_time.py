"""Calendar dates as the catalogue counts them: in Asia/Bangkok."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

BANGKOK = ZoneInfo("Asia/Bangkok")


def bangkok_date(moment: datetime) -> date:
    """The Bangkok date of a stored time. A time without a zone is read as UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(BANGKOK).date()
