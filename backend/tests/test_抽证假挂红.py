"""抽证后再读子挂须红；撕证（半写）假挂须红，拉起禁假子挂绿。"""
import json
from pathlib import Path

夹具目录 = Path(__file__).resolve().parents[2] / "fixtures"


def 并好挂好(client):
    client.post("/演示成对")
    assert client.post("/差分并桥", json={"桥号": "桥-预置父"}).status_code == 200
    r = client.post("/挂子缆", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    return r.json()["缆号"]


def test_抽证后再读子挂须红(client):
    并好挂好(client)
    assert client.get("/子挂读").json()[0]["灯"] == "绿"
    r = client.post("/抽对拍证", json={"桥号": "桥-预置父"})
    assert r.json()["抽走"] == 1
    子挂 = client.get("/子挂读").json()
    assert len(子挂) == 1 and 子挂[0]["灯"] == "红"
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "漂移"
    assert any("合并对拍空" in p for p in 核["问题"])
    # 抽证后再挂子缆同样失败闭
    r = client.post("/挂子缆", json={"桥号": "桥-预置父"})
    assert r.status_code == 400
    assert "合并对拍空" in r.json()["detail"]


def test_撕证假挂须红(client):
    并好挂好(client)
    client.post("/抽对拍证", json={"桥号": "桥-预置父"})
    # 料袋 br_hash_torn：半写撕证，哈希只落前八位
    撕 = json.loads((夹具目录 / "br_hash_torn" / "对拍证.json").read_text(encoding="utf-8"))
    from app.db import 连接

    c = 连接()
    c.execute(
        "INSERT INTO 对拍证(证号,桥号,哈希,记时) VALUES(?,?,?,?)",
        (撕["证号"], 撕["桥号"], 撕["哈希"], 撕["记时"]),
    )
    c.commit()
    c.close()
    # 半写证拉起不得放绿
    子挂 = client.get("/子挂读").json()
    assert len(子挂) == 1 and 子挂[0]["灯"] == "红"
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "漂移"
    r = client.post("/挂子缆", json={"桥号": "桥-预置父"})
    assert r.status_code == 400
    assert "合并对拍空" in r.json()["detail"]
