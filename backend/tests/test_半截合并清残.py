"""半截合并：摘要已写、证未落、子挂抢挂 —— 清残后子挂指针须空。"""
from pathlib import Path

夹具目录 = Path(__file__).resolve().parents[2] / "fixtures"
期望 = (夹具目录 / "br_hash_ok" / "期望摘要.txt").read_text(encoding="utf-8").strip()


def 造半截():
    """模拟半截合并：摘要落库、差分标并，但证没写，还抢挂了一条子缆。"""
    from app.db import 连接

    c = 连接()
    c.execute("UPDATE 桥规差分 SET 态='并' WHERE 桥号='桥-预置父'")
    c.execute("UPDATE 桥盘台 SET 摘要='deadbeef' WHERE 桥号='桥-预置父'")
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时,证号)"
        " VALUES('缆-半截','口-半截','桥-预置父','域甲','挂','2026-01-01T00:00:00Z','并哈-半截0001')"
    )
    c.commit()
    c.close()


def test_半截合并先红(client):
    造半截()
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "漂移"
    子挂 = client.get("/子挂读").json()
    assert len(子挂) == 1 and 子挂[0]["灯"] == "红"


def test_半截合并清残后子挂指针须空(client):
    造半截()
    r = client.post("/合并清残", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    assert "桥-预置父" in r.json()["清残桥"]
    # 子挂指针须空
    assert client.get("/子挂读").json() == []
    assert all(g["证号"] == "" for g in client.get("/挂缆单").json())
    # 摘要清回空栏、差分回置态
    桥 = [b for b in client.get("/桥盘台").json() if b["桥号"] == "桥-预置父"][0]
    assert 桥["摘要"] == ""
    差 = client.get("/桥规差分", params={"桥号": "桥-预置父"}).json()
    assert len(差) == 2 and all(d["态"] == "置" for d in 差)
    # 清残后核对回绿，且能重新合并、摘要仍与夹具期望对拍
    assert client.get("/桥纽核").json()["核对位"] == "通过"
    r = client.post("/差分并桥", json={"桥号": "桥-预置父"})
    assert r.status_code == 200
    assert r.json()["父桥摘要"] == 期望
    assert client.get("/桥纽核").json()["核对位"] == "通过"
