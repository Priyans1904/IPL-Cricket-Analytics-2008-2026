import json
import zipfile
import pytest

from python.ingest import original_csv, read_matches


def test_original_csv():
    match = original_csv("""version,1.9.0
info,date,2024/04/01
info,team,Team A
info,team,Team B
info,super_over,2
ball,1,0.1,Team A,A,B,C,4,0,,,,,,,,0.1,,,,
ball,2,0.1,Team B,C,D,A,0,1,1,,,,,,,0.1,,,,
""")
    assert match["info"]["dates"] == ["2024-04-01"]
    assert match["innings"][1]["super_over"]
    assert match["innings"][1]["overs"][0]["deliveries"][0]["extras"] == {"wides": 1}


def test_duplicate_ids_fail(tmp_path):
    (tmp_path / "1.json").write_text(json.dumps({"info": {}}))
    with zipfile.ZipFile(tmp_path / "other.zip", "w") as z:
        z.writestr("1.json", json.dumps({"info": {}}))
    with pytest.raises(ValueError, match="Duplicate match id"):
        list(read_matches(tmp_path))
