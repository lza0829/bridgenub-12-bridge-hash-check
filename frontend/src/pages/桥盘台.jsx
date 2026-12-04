import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";

export default function 桥盘台() {
  const [rows, setRows] = useState([]);
  const [证, set证] = useState([]);
  const [差, set差] = useState([]);
  const [滤, set滤] = useState("");
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try {
      setRows(await 取("/桥盘台"));
      set证(await 取("/对拍证" + (滤 ? `?桥号=${encodeURIComponent(滤)}` : "")));
      set差(await 取("/桥规差分"));
    } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, [滤]);
  const 跑 = async (fn) => {
    set错("");
    try { await fn(); await 刷新(); } catch (e) { set错(String(e.message || e)); }
  };
  return (
    <div className="卡">
      <h2>桥盘台</h2>
      <p>在指定网域建桥；差分并桥后父桥摘要落合并哈希，对拍证随合并流水物化（证号前缀「并哈」）。</p>
      <div className="钮行">
        <button className="主" onClick={() => 跑(() => 发("/演示建桥", { 域号: "域甲" }))}>演示建桥</button>
        <button className="次主" onClick={() => 跑(() => 发("/差分并桥", { 桥号: "桥-预置父" }))}>差分并桥</button>
        <button onClick={() => 跑(() => 发("/合并清残", {}))}>合并清残</button>
        <button onClick={刷新}>刷新</button>
      </div>
      {错 && <p className="错">{错}</p>}
      <Table rows={rows} />
      <h2 style={{ marginTop: 18 }}>桥规差分</h2>
      <Table rows={差} />
      <h2 style={{ marginTop: 18 }}>对拍证</h2>
      <div className="钮行">
        <input placeholder="按桥号过滤对拍行" value={滤} onChange={(e) => set滤(e.target.value)} />
      </div>
      <Table rows={证} />
    </div>
  );
}
