from courts_db.models import CourtDict

from .courts import courts

court_dict: dict[str, CourtDict] = {court["id"]: court for court in courts}
