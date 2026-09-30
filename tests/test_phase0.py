import pytest
import os
import csv
from archive import append_csv
from teams import normalize_team

def test_team_normalization():
    assert normalize_team("Utah Hockey Club") == "UTA"
    assert normalize_team("Montréal Canadiens") == "MTL"
    assert normalize_team("Unknown Team") == "Unknown Team"

def test_append_csv_idempotency(tmp_path):
    filepath = os.path.join(tmp_path, "test_archive.csv")
    fieldnames = ["id", "val"]
    rows = [{"id": "1", "val": "A"}, {"id": "2", "val": "B"}]
    
    added_first = append_csv(filepath, fieldnames, rows, ["id"])
    assert added_first == 2
    
    added_second = append_csv(filepath, fieldnames, rows, ["id"])
    assert added_second == 0 # Idempotent

    rows_new = [{"id": "2", "val": "B"}, {"id": "3", "val": "C"}]
    added_third = append_csv(filepath, fieldnames, rows_new, ["id"])
    assert added_third == 1
