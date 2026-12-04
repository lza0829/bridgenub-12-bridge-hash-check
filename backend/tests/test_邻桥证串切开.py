"""邻桥对拍证禁串：缝到邻桥须红，邻桥证贴本父须失败闭。"""


def 建邻桥(client):
    r = client.post("/演示建桥", json={"域号": "域甲"})
    assert r.status_code == 200
    return r.json()["桥号"]


def 本父证(client):
    assert client.post("/差分并桥", json={"桥号": "桥-预置父"}).status_code == 200
    return client.get("/对拍证", params={"桥号": "桥-预置父"}).json()[0]


def test_邻桥证串切开(client):
    证 = 本父证(client)
    邻 = 建邻桥(client)
    # 把本父的证号缝到邻桥的一条子挂上（邻桥证串）
    from app.db import 连接

    c = 连接()
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时,证号)"
        " VALUES('缆-串','口-串',?,'域甲','挂','2026-01-01T00:00:00Z',?)",
        (邻, 证["证号"]),
    )
    c.commit()
    c.close()
    子挂 = client.get("/子挂读", params={"桥号": 邻}).json()
    assert len(子挂) == 1 and 子挂[0]["灯"] == "红"
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "漂移"
    assert any("邻桥证串" in p for p in 核["问题"])
    # 本父侧不受串扰
    本父行 = [b for b in 核["桥列"] if b["桥号"] == "桥-预置父"][0]
    assert 本父行["灯"] == "绿"


def test_邻桥对拍证贴本父须失败闭(client):
    证 = 本父证(client)
    邻 = 建邻桥(client)
    # 邻桥对拍证贴本父：证行桥号改贴邻桥，邻桥摘要也涂成该哈希
    from app.db import 连接

    c = 连接()
    c.execute(
        "INSERT INTO 对拍证(证号,桥号,哈希,记时) VALUES('并哈-贴0001',?,?,'2026-01-01T00:00:00Z')",
        (邻, 证["哈希"]),
    )
    c.execute("UPDATE 桥盘台 SET 摘要=? WHERE 桥号=?", (证["哈希"], 邻))
    c.commit()
    c.close()
    # 邻桥并无并态差分，重算为空，摘要与证再像也对不上 → 失败闭
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "漂移"
    assert any("摘要漂移" in p for p in 核["问题"])
    r = client.post("/挂子缆", json={"桥号": 邻})
    assert r.status_code == 400
    assert "合并对拍空" in r.json()["detail"]
    # 清残后邻桥回收干净
    r = client.post("/合并清残", json={"桥号": 邻})
    assert 邻 in r.json()["清残桥"]
    assert client.get("/桥纽核").json()["核对位"] == "通过"
