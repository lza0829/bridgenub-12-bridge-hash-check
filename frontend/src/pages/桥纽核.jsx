import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";

export default function 桥纽核() {
  const [核, set核] = useState(null);
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try { set核(await 取("/桥纽核")); } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  return (
    <div className="卡">
      <h2>桥纽核</h2>
      <p>域 / 对端 / 桥 / 挂缆同票核对；逐桥回桥号、对拍证有无、父桥摘要、子挂列表。</p>
      <div className="钮行"><button className="主" onClick={刷新}>再核</button></div>
      {错 && <p className="错">{错}</p>}
      {核 && (
        <>
          <p className={核.核对位 === "通过" ? "过" : "漂"}>核对位：{核.核对位}</p>
          {核.问题?.length > 0 && (
            <ul>{核.问题.map((x, i) => <li key={i}>{x}</li>)}</ul>
          )}
          {核.桥列 && (
            <div className="表壳" style={{ marginBottom: 12 }}>
              <table>
                <thead>
                  <tr><th>桥号</th><th>对拍证</th><th>证号</th><th>父桥摘要</th><th>子挂列表</th><th>灯</th></tr>
                </thead>
                <tbody>
                  {核.桥列.map((b) => (
                    <tr key={b.桥号}>
                      <td>{b.桥号}</td>
                      <td>{b.对拍证}</td>
                      <td>{b.证号}</td>
                      <td>{b.父桥摘要 ? `${b.父桥摘要.slice(0, 16)}…` : ""}</td>
                      <td>{b.子挂列表.map((g) => `${g.缆号}(${g.灯})`).join("、")}</td>
                      <td className={b.灯 === "绿" ? "过" : "漂"}>{b.灯}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="格" style={{ marginTop: 12 }}>
            {Object.entries(核.总览 || {}).map(([k, v]) => (
              <div className="项" key={k}><span>{k}</span><b>{v}</b></div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
