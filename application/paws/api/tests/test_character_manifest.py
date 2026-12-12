import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
PUB = ROOT / "web" / "public" / "illustrations"
M = json.loads((PUB / "manifest.json").read_text())

def test_every_asset_exists_and_ids_unique():
    assert len({e["id"] for e in M}) == len(M)
    for e in M:
        assert (PUB / e["file"]).is_file(), e["file"]
        assert (ROOT / "references" / e["source"]).is_file()

def test_no_character_without_source_views_recorded():
    for e in M:
        assert e["character"] and e["pose"] and e["size"][0] > 20
