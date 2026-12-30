import os
import re
from glob import iglob
from string import Template

db_root = os.path.dirname(os.path.realpath(__file__))

# def get_court_data_from_ids(id_list):
#     cd = {}
#     for id in id_list:
#         cd[id] = court
#     return cd


def make_court_dictionary(courts: list[dict]) -> dict[str, dict]:
    cd = {}
    for court in courts:
        cd[court["id"]] = court
    return cd


def load_courts_db() -> list[dict]:
    """Load the court data from disk, and render regex variables

    Court data is on disk as one main JSON file, another containing variables,
    and several others containing placenames. These get combined via Python's
    template system and loaded as a Python object

    :return: A python object containing the rendered courts DB
    """
    variables = {}

    for path in iglob(os.path.join(db_root, "data", "places", "*.txt")):
        with open(path, encoding="utf-8") as p:
            places = f"({'|'.join(p.read().splitlines())})"
            variables[path.split(os.path.sep)[-1].split(".txt")[0]] = places

    from .data.courts import courts as data

    # Add in code to allow ordinal creation for many many judicial district numbers
    # for example 1 to 56 judicial districts
    for court in data:
        for i in range(len(court["regex"])):
            try:
                court["regex"][i] = Template(
                    court["regex"][i]
                ).safe_substitute(**variables)
            except Exception:
                print(court["regex"][i])
                raise

    for k in data:
        # If a child of a parent court - add parent data to child if not present
        # this should allow for streamed down data.  Inheritance
        if "parent" in k and not {"dates", "type", "location"} <= set(
            k.keys()
        ):
            parent = [x for x in data if x["id"] == k["parent"]][0]
            if "dates" not in k:
                k["dates"] = parent["dates"]
            if "type" not in k:
                k["type"] = parent["type"]
            if "location" not in k:
                k["location"] = parent["location"]

    return data


def gather_regexes(courts: list[dict]) -> list[tuple]:
    """Create a variable mapping regexes to court IDs

    :param courts: The court DB
    :type courts: list
    :return: A list of tuples, with tuple[0] being a compiled regex,
    tuple[1] being the court ID, tuple[2] being the court name, and tuple[3]
    being the court type. Example: (<_sre.SRE_Pattern object>, u'ala',
    'Supreme Court of Alabama', 'appellate')
    :rtype: list
    """
    regexes = []
    for court in courts:
        court_regexes = court["regex"] + [court["name"]]
        for reg_str in court_regexes:
            # Unwind the extra gruff in regexes
            reg_str = reg_str.replace("\\\\", "\\")
            regex = re.compile(reg_str, (re.I | re.U))
            regexes.append(
                (
                    regex,
                    court["id"],
                    court["name"],
                    court["type"],
                    court.get("location"),
                    court.get("parent"),
                )
            )
    return regexes
