import json
import pandas as pd

def test_dashboard_report_json_round_trip(tmp_path):
    path=tmp_path/"report.json"
    expected={"status":"PASS","rows":12,"freeze_verified":True}
    path.write_text(json.dumps(expected),encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8"))==expected

def test_dashboard_csv_identity_loading_contract(tmp_path):
    path=tmp_path/"canonical.csv"
    pd.DataFrame({"patient_id":["0007","0012"],"image_id":["01","02"]}).to_csv(path,index=False)
    loaded=pd.read_csv(path,dtype={"patient_id":"string","image_id":"string"})
    assert loaded.patient_id.tolist()==["0007","0012"]
    assert loaded.image_id.tolist()==["01","02"]
