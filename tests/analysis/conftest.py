import pytest

from stringing_lab.db import queries


@pytest.fixture
def add_jobs(conn):
    """Add jobs from (customer, date, string) rows. Returns the connection."""

    def add(*rows):
        for number, (customer, strung_on, string) in enumerate(rows, start=1):
            queries.insert_job(
                conn,
                job_number=number,
                customer=customer,
                racket="AX99",
                string=string,
                tension=26,
                status="picked_up" if strung_on else "received",
                strung_on=strung_on,
                is_paid=True,
            )
        return conn

    return add
