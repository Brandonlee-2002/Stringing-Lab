import pandas as pd
import pytest

from stringing_lab.analysis.stats import bootstrap_range, group_strings, rate


def use(**strings):
    """string="abc" means customers a, b and c used it for one job each."""
    return pd.DataFrame(
        [(name, customer, 1) for name, who in strings.items() for customer in who],
        columns=["string", "customer_id", "jobs"],
    )


def as_dict(table):
    return {name: (int(row["jobs"]), int(row["customers"])) for name, row in table.iterrows()}


def test_rate_matches_a_published_wilson_example():
    # 10 of 20: the 95% Wilson interval is 29.9% to 70.1%.
    assert rate(10, 20) == {"count": 10, "total": 20, "rate": 0.5, "low": 0.299, "high": 0.701}


def test_bootstrap_range_is_a_point_when_every_group_is_the_same():
    assert bootstrap_range([3, 3, 3], lambda draw: sum(draw) / len(draw)) == (3, 3)


def test_bootstrap_range_is_the_same_every_time():
    def mean(draw):
        return sum(draw) / len(draw)

    low, high = bootstrap_range([0, 1, 2, 3], mean)
    assert 0 <= low < 1.5 < high <= 3
    assert bootstrap_range([0, 1, 2, 3], mean) == (low, high)


def test_string_with_fewer_than_5_customers_goes_into_other():
    table = group_strings(use(BG80="abcdef", AB="abc", Ex65="cde"))
    assert as_dict(table) == {"BG80": (6, 6), "Other": (6, 5)}
    assert list(table.index)[-1] == "Other"


def test_other_with_fewer_than_5_customers_takes_in_the_next_smallest_string():
    table = group_strings(use(BG80="abcdef", BG65="abcde", AB="a"))
    assert as_dict(table) == {"BG80": (6, 6), "Other": (6, 5)}


def test_too_few_customers_in_total_is_an_error():
    with pytest.raises(ValueError, match="Fewer than 5"):
        group_strings(use(BG80="abcd"))
