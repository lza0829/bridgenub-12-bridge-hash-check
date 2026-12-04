import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";

export default function 挂缆单() {
  const [rows, setRows] = useState([]);
  const [子挂, set子挂] = useState([]);
  const [桥号, set桥号] = useState("桥-预置父");
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try {
      setRows(await 取("/挂缆单"));
      set子挂(await 取("/子挂读"));
    } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  const 最新 = rows.find((r) => r.态 === "挂" || r.态 === "忙");
  const 跑 = async (fn) => {
    set错("");
    try { await fn(); await 刷新(); } catch (e) { set错(String(e.message || e)); }
  };
  return (
    <div className="卡">
      <h2>挂缆单</h2>
      <p>口挂入桥；占忙后再强拆应落拆缆账。挂子缆是合并后的子挂入口，与合并入口拆开，没对拍证即「合并对拍空」。</p>
      <div className="钮行">
        <button className="主" onClick={() => 跑(() => 发("/挂缆入桥", {}))}>挂缆入桥</button>
        <button className="次主" disabled={!最新} onClick={() => 跑(() => 发("/占忙点", { 缆号: 最新.缆号 }))}>占忙点</button>
        <button disabled={!最新} onClick={() => 跑(() => 发("/强拆挂缆", { 缆号: 最新.缆号 }))}>强拆</button>
        <button onClick={刷新}>刷新</button>
      </div>
      <div className="钮行">
        <input value={桥号} onChange={(e) => set桥号(e.target.value)} placeholder="父桥号" />
        <button className="次主" onClick={() => 跑(() => 发("/挂子缆", { 桥号 }))}>挂子缆</button>
        <button onClick={() => 跑(() => 发("/抽对拍证", { 桥号 }))}>抽对拍证</button>
      </div>
      {错 && <p className="错">{错}</p>}
      <Table rows={rows} />
      <h2 style={{ marginTop: 18 }}>子挂读（灯）</h2>
      <Table rows={子挂} />
    </div>
  );
}
