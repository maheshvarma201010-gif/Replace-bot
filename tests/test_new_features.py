import pytest
from services.spawn import REGIONS, LEGENDARY_IDS, RARE_IDS

def test_regions_mapping():
    assert "Kanto" in REGIONS
    assert "Johto" in REGIONS
    assert "Hoenn" in REGIONS
    assert "Paldea" in REGIONS

    kanto_min, kanto_max = REGIONS["Kanto"]
    assert kanto_min == 1
    assert kanto_max == 151

def test_region_legendary_overlap():
    kanto_range = set(range(1, 152))
    kanto_legs = LEGENDARY_IDS & kanto_range
    assert 150 in kanto_legs # Mewtwo
    assert 151 in kanto_legs # Mew
