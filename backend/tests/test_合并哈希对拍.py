"""合并对外成功：父桥摘要与合并后差分哈希对拍，对拍证（桥号、哈希、证号）可核。"""
from pathlib import Path

夹具目录 = Path(__file__).resolve().parents[2] / "fixtures"
期望 = (夹具目录 / "br_hash_ok" / "期望摘要.txt").read_text(encoding="utf-8").strip()


def 预置父行(client):
    return [b for b in client.get("/桥盘台").json() if b["桥号"] == "桥-预置父"][0]


def test_预置两差分同父(client):
    差 = client.get("/桥规差分", params={"桥号": "桥-预置父"}).json()
    assert len(差) == 2
    assert {d["差号"] for d in 差} == {"差-预置甲", "差-预置乙"}
    assert all(d["态"] == "置" for d in 差)
    assert 预置父行(client)["摘要"] == ""


def test_合并成功父桥摘要字节级对拍(client):
    r = client.post("/差分并桥", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    体 = r.json()
    assert 体["证号"].startswith("并哈-")
    assert 体["父桥摘要"] == 期望
    assert 体["并差分"] == 2
    # 父桥摘要栏不停旧值：与夹具期望字节级对拍
    assert 预置父行(client)["摘要"] == 期望
    # 对拍证可核：桥号、哈希、证号
    证列 = client.get("/对拍证", params={"桥号": "桥-预置父"}).json()
    assert len(证列) == 1
    证 = 证列[0]
    assert 证["证号"] == 体["证号"]
    assert 证["桥号"] == "桥-预置父"
    assert 证["哈希"] == 期望
    # 按桥号过滤对拍行可下
    assert client.get("/对拍证", params={"桥号": "桥-不存在"}).json() == []
    assert len(client.get("/对拍证").json()) >= 1
    # 差分全部转并态
    差 = client.get("/桥规差分", params={"桥号": "桥-预置父"}).json()
    assert all(d["态"] == "并" for d in 差)


def test_无差分再并报合并对拍空(client):
    assert client.post("/差分并桥", json={"桥号": "桥-预置父"}).status_code == 200
    r = client.post("/差分并桥", json={"桥号": "桥-预置父"})
    assert r.status_code == 400
    assert "合并对拍空" in r.json()["detail"]


def test_没对拍证却挂子缆错(client):
    r = client.post("/挂子缆", json={"桥号": "桥-预置父"})
    assert r.status_code == 400
    assert "合并对拍空" in r.json()["detail"]


def test_合并后挂子缆绿且子挂数同源(client):
    client.post("/演示成对")
    client.post("/差分并桥", json={"桥号": "桥-预置父"})
    r = client.post("/挂子缆", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    缆号 = r.json()["缆号"]
    assert r.json()["证号"].startswith("并哈-")
    子挂 = client.get("/子挂读", params={"桥号": "桥-预置父"}).json()
    assert len(子挂) == 1
    assert 子挂[0]["缆号"] == 缆号 and 子挂[0]["灯"] == "绿"
    # 桥纽核回桥号、对拍证有无、父桥摘要、子挂列表
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "通过"
    行 = [b for b in 核["桥列"] if b["桥号"] == "桥-预置父"][0]
    assert 行["对拍证"] == "有"
    assert 行["证号"].startswith("并哈-")
    assert 行["父桥摘要"] == 期望 and 行["父桥摘要"] == 行["期望摘要"]
    assert [g["缆号"] for g in 行["子挂列表"]] == [缆号]
    # 联通屏子挂数与桥纽核同源
    概 = client.get("/总览").json()
    assert 概["子挂数"] == 核["子挂数"] == len(client.get("/子挂读").json()) == 1


def test_连点合并别冒充双差分(client):
    client.post("/差分并桥", json={"桥号": "桥-预置父"})
    assert 预置父行(client)["摘要"] == 期望
    # 连点：再置一条差分并第二次，摘要不得冒充双差分期望
    client.post("/差分预置", json={"桥号": "桥-预置父", "内容": "桥规丙:连点追加"})
    r = client.post("/差分并桥", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    assert 预置父行(client)["摘要"] != 期望
    # 但仍是自洽合并：证、摘要、并态差分三方对得上
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "通过"
    行 = [b for b in 核["桥列"] if b["桥号"] == "桥-预置父"][0]
    assert 行["并差分"] == 3
    assert 行["父桥摘要"] == 行["期望摘要"]
