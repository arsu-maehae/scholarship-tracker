from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from database import engine
from models import ScholarshipScheme

SCHEMES = [
    {"name": "Erasmus Mundus", "slug": "erasmus-mundus"},
    {"name": "Thai government (ก.พ.)", "slug": "thai-government"},
    {"name": "Chevening", "slug": "chevening"},
    {"name": "Fulbright", "slug": "fulbright"},
    {"name": "Japanese Government (MEXT)", "slug": "mext"},
    {"name": "DAAD", "slug": "daad"},
    {"name": "Australian Government Research Training Program", "slug": "australian-rtp"},
    {"name": "Global Korea Scholarship", "slug": "global-korea"},
    {"name": "NL Scholarship", "slug": "nl-scholarship"},
    {"name": "NUS Research Scholarship", "slug": "nus-research"},
    {"name": "Oxford Clarendon Fund", "slug": "clarendon"},
    {"name": "Hong Kong PhD Fellowship Scheme", "slug": "hkpfs"},
    {"name": "Gates Cambridge", "slug": "gates-cambridge"},
    {"name": "KAUST", "slug": "kaust"},
    {"name": "VISTEC", "slug": "vistec"},
    {"name": "TaiwanICDF", "slug": "taiwan-icdf"},
    {"name": "Manaaki New Zealand Scholarships", "slug": "manaaki"},
    {"name": "GIST", "slug": "gist"},
]


def main():
    statement = (
        insert(ScholarshipScheme)
        .values(SCHEMES)
        .on_conflict_do_nothing(index_elements=["slug"])
    )

    with engine.begin() as connection:
        connection.execute(statement)
        count = connection.execute(
            select(func.count()).select_from(ScholarshipScheme)
        ).scalar_one()

    print(f"Seed complete. Total schemes: {count}")


if __name__ == "__main__":
    main()
