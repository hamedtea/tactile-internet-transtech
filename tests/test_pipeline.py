"""Regression tests: the pipeline reproduces the published key numbers."""
from pathlib import Path

import pytest

from tactile_biblio import descriptive, networks, references, topics, wos

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "wos_tactile_internet_2026-11-13.txt"

pytestmark = pytest.mark.skipif(not DATA.exists(), reason="WoS export not present")


@pytest.fixture(scope="module")
def records():
    return wos.load_records([DATA])


@pytest.fixture(scope="module")
def index(records):
    return references.ReferenceIndex(records)


def test_sample(records):
    assert len(records) == 500
    assert sum(int(r["TC"] or 0) for r in records.values()) == 14737


def test_countries(records):
    top = descriptive.countries(records).most_common(3)
    assert top == [("China", 86), ("Germany", 82), ("USA", 70)]


def test_most_cited(index):
    top = descriptive.most_cited(index, 2)
    assert (top[0]["work"], top[0]["cited_by_sample_papers"]) == ("Fettweis 2014", 178)
    assert (top[1]["work"], top[1]["cited_by_sample_papers"]) == ("Simsek 2016", 136)


def test_subset(records):
    cfg = topics.load_config(ROOT / "config" / "topics.yaml")
    s = topics.subset(records, cfg)
    assert (len(s["period"]), len(s["industry"]), len(s["teleoperation"]),
            len(s["both"]), len(s["selected"])) == (488, 112, 80, 20, 172)


def test_coupling(records):
    g, fronts = networks.coupling(records)
    assert g.number_of_nodes() == 124
    assert [len(f) for f in fronts[:8]] == [47, 19, 17, 11, 9, 6, 5, 4]


def test_reference_parsing():
    cr = "Fettweis GP, 2014, IEEE VEH TECHNOL MAG, V9, P64, DOI 10.1109/MVT.2013.2295069"
    p = references.parse(cr)
    assert p["year"] == "2014" and p["doi"] == "10.1109/mvt.2013.2295069"
    assert references.label(cr) == "Fettweis 2014"
