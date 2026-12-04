"""桥哈希对拍 — 桥规差分合并进父桥，父桥摘要与对拍证同票核对。

故事线：同一父桥预置两条桥规差分 → 合并入口（差分并桥）把置态差分并入父桥，
父桥摘要落合并后差分哈希，对拍证（证号前缀「并哈」）随合并流水一道物化 ——
只此一种物化，父桥摘要列里只放哈希、不另存证。挂缆入口（挂子缆）与合并入口
拆开：没对拍证却挂子缆，错码「合并对拍空」。抽证、撕证（半写）、邻桥证串、
连点合并冒充双差分，桥纽核一律拉起红灯；半截合并由清残收口，子挂指针须空。
"""
from __future__ import annotations

import hashlib
import json

from app.db import 预置目录
from app.modules.桥纽栈 import 桥纽异常, 新号, 现在, 总览 as 核心总览

证前缀 = "并哈"
错码 = "合并对拍空"
预置父桥号 = "桥-预置父"

_料袋好 = "br_hash_ok"
_料袋撕 = "br_hash_torn"


# ---------- 哈希 ----------

def 算摘要(桥号: str, 差列) -> str:
    """合并后差分哈希：桥号入料，邻桥同差分也算不出同摘要。"""
    h = hashlib.sha256()
    h.update("桥哈希对拍\n".encode("utf-8"))
    h.update(桥号.encode("utf-8"))
    h.update(b"\n")
    for d in sorted(差列, key=lambda x: x["差号"]):
        h.update(d["差号"].encode("utf-8"))
        h.update(b"|")
        h.update(d["内容"].encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def 并差分(c, 桥号: str):
    return c.execute(
        "SELECT 差号,内容 FROM 桥规差分 WHERE 桥号=? AND 态='并' ORDER BY 差号",
        (桥号,),
    ).fetchall()


def 重算(c, 桥号: str) -> str:
    """按当前并态差分重算的应有摘要；无并态差分为空串。"""
    并 = 并差分(c, 桥号)
    return 算摘要(桥号, 并) if 并 else ""


# ---------- 对拍证 ----------

def 证有效(c, 桥, 证) -> bool:
    """证、摘要、并态差分三方对拍；半写撕证（哈希残）与邻桥证串一律假。"""
    return bool(
        证 is not None
        and 桥 is not None
        and 证["桥号"] == 桥["桥号"]
        and 证["证号"].startswith(证前缀 + "-")
        and len(证["哈希"]) == 64
        and 桥["摘要"]
        and 证["哈希"] == 桥["摘要"]
        and 桥["摘要"] == 重算(c, 桥["桥号"])
    )


def 有效证(c, 桥):
    """桥上当前唯一有效的对拍证（随合并流水物化的那一条）。"""
    if 桥 is None or not 桥["摘要"]:
        return None
    for 证 in c.execute(
        "SELECT * FROM 对拍证 WHERE 桥号=? AND 哈希=? ORDER BY rowid DESC",
        (桥["桥号"], 桥["摘要"]),
    ).fetchall():
        if 证有效(c, 桥, 证):
            return 证
    return None


# ---------- 预置 ----------

def 读料袋(名: str = _料袋好) -> dict:
    return json.loads((预置目录 / 名 / "差分.json").read_text(encoding="utf-8"))


def 预置(c) -> dict:
    """seed 预置：同一父桥两条差分，置态待并。幂等。"""
    料 = 读料袋()
    ts = 现在()
    c.execute(
        "INSERT OR IGNORE INTO 桥盘台(桥号,名,所属域,态,建时,摘要) VALUES(?,?,?,?,?,'')",
        (料["桥号"], 料.get("名", "预置父桥"), 料.get("所属域", "域甲"), "开", ts),
    )
    for d in 料["差分"]:
        c.execute(
            "INSERT OR IGNORE INTO 桥规差分(差号,桥号,内容,态,置时) VALUES(?,?,?,'置',?)",
            (d["差号"], 料["桥号"], d["内容"], ts),
        )
    c.commit()
    return {"桥号": 料["桥号"], "预置差分": len(料["差分"])}


def 差分预置(c, 桥号: str, 内容: str, 差号: str = "") -> dict:
    桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()
    if not 桥:
        raise 桥纽异常("桥不存在")
    if not 内容:
        raise 桥纽异常("差分内容空")
    差号 = 差号 or 新号("差")
    c.execute(
        "INSERT INTO 桥规差分(差号,桥号,内容,态,置时) VALUES(?,?,?,'置',?)",
        (差号, 桥号, 内容, 现在()),
    )
    c.commit()
    return {"差号": 差号, "桥号": 桥号, "总览": 总览(c)}


# ---------- 合并入口 ----------

def 差分并桥(c, 桥号: str) -> dict:
    """把本桥全部置态差分并入父桥：摘要、并态、对拍证同一事务落库。

    合并提交与挂缆交错时失败闭 —— 证与摘要对外要么同见要么同不见。
    """
    桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()
    if not 桥:
        raise 桥纽异常("桥不存在")
    if 桥["态"] != "开":
        raise 桥纽异常("封印桥不可并差分")
    try:
        c.execute("BEGIN IMMEDIATE")
        领 = c.execute(
            "UPDATE 桥规差分 SET 态='并' WHERE 桥号=? AND 态='置'", (桥号,)
        )
        if 领.rowcount == 0:
            raise 桥纽异常(f"{错码}: 无置态差分可并")
        摘要 = 重算(c, 桥号)
        c.execute("UPDATE 桥盘台 SET 摘要=? WHERE 桥号=?", (摘要, 桥号))
        证号 = 新号(证前缀)
        c.execute(
            "INSERT INTO 对拍证(证号,桥号,哈希,记时) VALUES(?,?,?,?)",
            (证号, 桥号, 摘要, 现在()),
        )
        c.commit()
    except Exception:
        c.rollback()
        raise
    return {
        "桥号": 桥号,
        "证号": 证号,
        "父桥摘要": 摘要,
        "并差分": 领.rowcount,
        "总览": 总览(c),
    }


# ---------- 挂缆入口（与合并入口拆开） ----------

def 挂子缆(c, 桥号: str, 口名: str = "") -> dict:
    桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()
    if not 桥:
        raise 桥纽异常("桥不存在")
    证 = 有效证(c, 桥)
    if not 证:
        raise 桥纽异常(错码)
    if 口名:
        对 = c.execute(
            "SELECT * FROM 对端口 WHERE (甲端=? OR 乙端=?) AND 态='活'",
            (口名, 口名),
        ).fetchone()
        if not 对:
            raise 桥纽异常("口名不在活对端上")
        域号 = 对["甲域"] if 对["甲端"] == 口名 else 对["乙域"]
        if 域号 != 桥["所属域"]:
            raise 桥纽异常("跨域串挂禁")
    else:
        口名 = ""
        域号 = 桥["所属域"]
        for 对 in c.execute(
            "SELECT * FROM 对端口 WHERE 态='活' AND (甲域=? OR 乙域=?) ORDER BY 成对时 DESC",
            (桥["所属域"], 桥["所属域"]),
        ).fetchall():
            候选 = 对["甲端"] if 对["甲域"] == 桥["所属域"] else 对["乙端"]
            已 = c.execute(
                "SELECT 1 FROM 挂缆单 WHERE 口名=? AND 态!='卸'", (候选,)
            ).fetchone()
            if not 已:
                口名 = 候选
                break
        if not 口名:
            raise 桥纽异常("无对端可挂")
    已 = c.execute(
        "SELECT 1 FROM 挂缆单 WHERE 口名=? AND 态!='卸'", (口名,)
    ).fetchone()
    if 已:
        raise 桥纽异常("口已挂缆")
    缆号 = 新号("缆")
    c.execute(
        "INSERT INTO 挂缆单(缆号,口名,桥号,域号,态,挂时,证号) VALUES(?,?,?,?,?,?,?)",
        (缆号, 口名, 桥号, 域号, "挂", 现在(), 证["证号"]),
    )
    c.commit()
    return {
        "缆号": 缆号,
        "口名": 口名,
        "桥号": 桥号,
        "证号": 证["证号"],
        "总览": 总览(c),
    }


# ---------- 读面 ----------

def 子挂读(c, 桥号: str = ""):
    """子挂列表带灯：证、摘要、并态差分对不上即红。桥纽核与联通屏同源于此。"""
    sql = "SELECT * FROM 挂缆单 WHERE 证号!='' AND 态!='卸'"
    参 = []
    if 桥号:
        sql += " AND 桥号=?"
        参.append(桥号)
    行 = c.execute(sql + " ORDER BY 挂时 DESC, rowid DESC", 参).fetchall()
    桥缓存 = {}
    out = []
    for r in 行:
        桥号r = r["桥号"]
        if 桥号r not in 桥缓存:
            桥缓存[桥号r] = c.execute(
                "SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号r,)
            ).fetchone()
        证 = c.execute(
            "SELECT * FROM 对拍证 WHERE 证号=?", (r["证号"],)
        ).fetchone()
        绿 = 证有效(c, 桥缓存[桥号r], 证)
        out.append({**dict(r), "灯": "绿" if 绿 else "红"})
    return out


def 列对拍证(c, 桥号: str = ""):
    sql = "SELECT * FROM 对拍证"
    参 = []
    if 桥号:
        sql += " WHERE 桥号=?"
        参.append(桥号)
    return [dict(r) for r in c.execute(sql + " ORDER BY rowid DESC", 参).fetchall()]


def 列差分(c, 桥号: str = ""):
    sql = "SELECT * FROM 桥规差分"
    参 = []
    if 桥号:
        sql += " WHERE 桥号=?"
        参.append(桥号)
    return [dict(r) for r in c.execute(sql + " ORDER BY 置时, 差号", 参).fetchall()]


def 总览(c) -> dict:
    d = 核心总览(c)
    d["子挂数"] = len(子挂读(c))
    return d


# ---------- 核对 ----------

def 核桥(c):
    """逐桥核：桥号、对拍证有无、父桥摘要、子挂列表。返回 (桥列, 问题)。"""
    桥列 = []
    问题 = []
    for 桥 in c.execute("SELECT * FROM 桥盘台 ORDER BY 建时, rowid").fetchall():
        桥号 = 桥["桥号"]
        期望 = 重算(c, 桥号)
        证 = 有效证(c, 桥)
        子挂 = 子挂读(c, 桥号)
        置数 = c.execute(
            "SELECT COUNT(*) FROM 桥规差分 WHERE 桥号=? AND 态='置'", (桥号,)
        ).fetchone()[0]
        灯 = "绿"
        if 桥["摘要"] != 期望:
            问题.append(f"桥{桥号}摘要漂移")
            灯 = "红"
        if 桥["摘要"] and not 证:
            问题.append(f"桥{桥号}{错码}")
            灯 = "红"
        for 挂 in 子挂:
            if 挂["灯"] == "红":
                证行 = c.execute(
                    "SELECT * FROM 对拍证 WHERE 证号=?", (挂["证号"],)
                ).fetchone()
                if 证行 and 证行["桥号"] != 挂["桥号"]:
                    问题.append(f"缆{挂['缆号']}邻桥证串")
                else:
                    问题.append(f"缆{挂['缆号']}假挂无有效证")
                灯 = "红"
        桥列.append(
            {
                "桥号": 桥号,
                "名": 桥["名"],
                "对拍证": "有" if 证 else "无",
                "证号": 证["证号"] if 证 else "",
                "父桥摘要": 桥["摘要"],
                "期望摘要": 期望,
                "置差分": 置数,
                "并差分": len(并差分(c, 桥号)),
                "子挂列表": 子挂,
                "灯": 灯,
            }
        )
    return 桥列, 问题


# ---------- 半截清残 ----------

def 清残(c, 桥号: str = "") -> dict:
    """半截合并收口：摘要/证/并态差分对不上的桥回收成置态，子挂指针须空。

    桥体健康但挂着红子挂（撕证、证串残留）的，只清红子挂。
    """
    sql = "SELECT * FROM 桥盘台"
    参 = []
    if 桥号:
        sql += " WHERE 桥号=?"
        参.append(桥号)
    清 = []
    for 桥 in c.execute(sql + " ORDER BY 建时, rowid", 参).fetchall():
        号 = 桥["桥号"]
        残 = 桥["摘要"] != 重算(c, 号) or (桥["摘要"] and not 有效证(c, 桥))
        if 残:
            c.execute("DELETE FROM 挂缆单 WHERE 桥号=? AND 证号!=''", (号,))
            c.execute("DELETE FROM 对拍证 WHERE 桥号=?", (号,))
            c.execute("UPDATE 桥盘台 SET 摘要='' WHERE 桥号=?", (号,))
            c.execute("UPDATE 桥规差分 SET 态='置' WHERE 桥号=? AND 态='并'", (号,))
            清.append(号)
        else:
            for 挂 in 子挂读(c, 号):
                if 挂["灯"] == "红":
                    c.execute("DELETE FROM 挂缆单 WHERE 缆号=?", (挂["缆号"],))
                    if 号 not in 清:
                        清.append(号)
    c.commit()
    return {"清残桥": 清, "总览": 总览(c)}


# ---------- 抽证（验伤钩） ----------

def 抽对拍证(c, 桥号: str) -> dict:
    cur = c.execute("DELETE FROM 对拍证 WHERE 桥号=?", (桥号,))
    c.commit()
    return {"桥号": 桥号, "抽走": cur.rowcount, "总览": 总览(c)}
