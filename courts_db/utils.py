from courts_db.models import CourtDict


def make_court_dictionary(courts: list[CourtDict]) -> dict[str, CourtDict]:
    return {court["id"]: court for court in courts}
