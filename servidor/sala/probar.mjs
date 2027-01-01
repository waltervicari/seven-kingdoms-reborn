// Prueba del servidor de la sala: node servidor/sala/probar.mjs ws://127.0.0.1:PUERTO/sala (con ATRASO=3 y TANDA=1). GPL-3.0-or-later.
import http from "node:http";
const URL_ = process.argv[2];
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
let fallas = 0;
const bien = (si, que) => { console.log(si ? "bien " : "MAL  ", que); fallas += !si; };
class Uno {
  constructor(version = "p1") { this.textos = []; this.tramas = []; this.seq = 0; this.version = version; }
  async abrir() {
    this.s = new WebSocket(URL_);
    this.s.binaryType = "arraybuffer";
    this.s.onmessage = (e) => {
      if (typeof e.data === "string") return this.textos.push(JSON.parse(e.data));
      const v = new DataView(e.data), b = new Uint8Array(e.data);
      for (let i = 0; i < b.length; i += 4 + v.getUint32(i, true)) this.tramas.push([...b.slice(i + 4, i + 4 + v.getUint32(i, true))]);
    };
    this.cerrado = new Promise((r) => { this.s.onclose = r; });
    await new Promise((r, m) => { this.s.onopen = r; this.s.onerror = m; });
    this.di({ t: "hola", version: this.version });
    await this.oye("lista");
    return this;
  }
  di(m) { this.s.send(JSON.stringify(m)); }
  async oye(...ts) {
    for (let i = 0; i < 300; i++, await esperar(20)) {
      const k = this.textos.findIndex((m) => ts.includes(m.t));
      if (k >= 0) return this.textos.splice(k, 1)[0];
    }
    throw new Error("no llegó " + ts);
  }
  datos(que, para = 0, seq = ++this.seq) { this.s.send(this.trama(que, para, seq)); }
  juntos(...qs) { const t = qs.map(([q, para]) => this.trama(q, para, ++this.seq)); this.s.send(new Uint8Array(t.flatMap((x) => [...x]))); }
  trama(que, para, seq) {
    const d = [...new TextEncoder().encode(que)], t = new Uint8Array(4 + 6 + d.length), v = new DataView(t.buffer);
    v.setUint32(0, 6 + d.length, true); t[4] = 1; v.setUint32(5, seq, true); t[9] = para; t.set(d, 10);
    return t;
  }
  empieza() { this.s.send(new Uint8Array([1, 0, 0, 0, 4])); }
  dichos() { return this.tramas.filter((t) => t[0] === 1).map((t) => t[1] + ":" + new TextDecoder().decode(new Uint8Array(t.slice(6)))); }
}
const nuevo = (v) => new Uno(v).abrir();

const de_pagina = await new Promise((r, m) => {
  const p = http.request(URL_.replace("ws:", "http:"), { headers: { Origin: "https://otra.example", Connection: "Upgrade", Upgrade: "websocket", "Sec-WebSocket-Version": "13", "Sec-WebSocket-Key": "AAAAAAAAAAAAAAAAAAAAAA==" } },
    (x) => { r(x.statusCode); x.resume(); });
  p.on("upgrade", () => r(101)); p.on("error", m); p.end();
});
bien(de_pagina === 403, "una página web no puede usar a quien la visita para conectarse");

const a = await nuevo(), b = await nuevo(), c = await nuevo(), vieja = await nuevo("p0");
a.di({ t: "crear", nombre: "  La\nde   Ana ", clave: "pepe" });
const da = await a.oye("dentro");
await esperar(1200);
const l = (await b.oye("lista")).salas.find((x) => x.id === da.sala);
bien(l?.nombre === "La de Ana" && l.clave && !l.empezo && !JSON.stringify(l).includes("pepe"), "la lista muestra la partida, sin la contraseña");
b.di({ t: "unirse", sala: da.sala, clave: "mala" });
bien((await b.oye("no", "dentro")).por === "clave", "con otra contraseña no entra");
b.datos("intruso");
b.di({ t: "mirar", sala: da.sala });
bien((await b.oye("no")).por === "no_empezo", "todavía no hay nada para mirar");
vieja.di({ t: "unirse", sala: da.sala, clave: "pepe" });
bien((await vieja.oye("no")).por === "version", "con otra versión no entra");
b.di({ t: "unirse", sala: da.sala, clave: "pepe" });
const db = await b.oye("dentro", "no");
await esperar(200);
bien(db.yo === 2 && a.tramas.some((t) => t[0] === 3 && t[1] === 2), "con la contraseña entra, y quien la creó se entera");
bien(!a.dichos().length, "lo que mandó antes de entrar no llega");
c.di({ t: "unirse", sala: da.sala, clave: "pepe" });
await c.oye("dentro");
a.datos("antes"); b.datos("para c", 3); await esperar(200);
bien(c.dichos().join() === "1:antes,2:para c" && !a.dichos().length, "a todos y a uno solo");
a.juntos(["j1", 3], ["j2", 0], ["j3", 2], ["j4", 3]); await esperar(200);
bien(c.dichos().slice(2).join() === "1:j1,1:j2,1:j4" && b.dichos().slice(-2).join() === "1:j2,1:j3", "juntos en un envío, a cada uno en su orden");
c.tramas = c.tramas.slice(0, -3);
a.empieza(); a.datos("comienzo"); await esperar(100);
a.datos("sólo para b", 2); await esperar(100);
bien(!b.dichos().includes("1:sólo para b"), "ya jugando, a uno solo no se le puede decir nada");
const d = await nuevo();
d.di({ t: "unirse", sala: da.sala, clave: "pepe" });
bien((await d.oye("no", "dentro")).por === "empezo", "empezada no se entra");
d.di({ t: "mirar", sala: da.sala });
bien((await d.oye("mirando")).falta > 0, "empezada se mira, sin contraseña");
for (let i = 0; i < 20; i++) { (i % 2 ? b : a).datos("o" + i); await esperar(30); }
d.di({ t: "tanda", n: 0 });
await esperar(1500);
bien(!d.tramas.length, "a quien mira no le llega nada antes del atraso");
b.s.close(); await b.cerrado;       // se le corta, y mientras tanto los demás siguen
a.datos("sin b"); await esperar(300);
const antes = b.dichos().length;
bien(!a.tramas.some((t) => t[0] === 2), "a quien se le corta se lo espera");
const b2 = await nuevo(); b2.seq = b.seq;
b2.di({ t: "vuelvo", sala: da.sala, yo: 2, ficha: "0".repeat(32) });
bien((await b2.oye("no", "volviste")).por === "tarde", "sin su ficha no vuelve");
b2.di({ t: "vuelvo", sala: da.sala, yo: 2, ficha: db.ficha });
await b2.oye("volviste"); await esperar(200);
bien(b2.dichos().includes("1:sin b") && antes, "al volver recibe lo que se perdió");
b2.datos("repetido", 0, 3); b2.datos("sigo"); await esperar(300);
bien(a.dichos().at(-1) === "2:sigo" && !a.dichos().includes("2:repetido"), "lo repetido no se reparte");
b2.di({ t: "salir" }); await esperar(300);
bien(a.tramas.at(-1).join() === "2,2" && c.tramas.at(-1).join() === "2,2", "quien se va, se va para todos después de lo último que mandó");
for (const x of [a, c]) x.di({ t: "salir" });
let fin = false;
for (let n = 0; n < 60 && !fin; n++) {
  const k = d.tramas.length;
  d.di({ t: "tanda", n });
  for (let i = 0; i < 400 && d.tramas.length === k; i++) await esperar(20);
  fin = d.tramas.slice(k).some((t) => t[0] === 6 && t[5] === 1);
}
const visto = d.dichos(), jugado = c.dichos().slice(2);
bien(fin && visto[0] === "1:comienzo" && visto.filter((x) => !x.startsWith("3")).join() === jugado.join(), `quien mira ve lo mismo y en el mismo orden (${visto.length})`);
bien(d.tramas.some((t) => t.join() === "2,2"), "y ve irse a quien se fue");
for (let i = 0; i < 12; i++) d.di({ t: "nada" });
{ // mucho junto: no entra en una tanda, y tampoco en lo que se guarda para quien vuelve
  const g = await nuevo(), h = await nuevo(), m = await nuevo();
  g.di({ t: "crear", nombre: "pesada" }); const s = (await g.oye("dentro")).sala;
  h.di({ t: "unirse", sala: s }); await h.oye("dentro"); g.empieza(); await esperar(100);
  m.di({ t: "mirar", sala: s }); await m.oye("mirando");
  for (let i = 0; i < 60; i++) g.datos(i + "x".repeat(60000));
  await esperar(4500);
  bien(h.dichos().length === 60, "lo que pesa también llega");
  for (let n = 0; n < 4; n++) { m.di({ t: "tanda", n }); await esperar(1300); }
  bien(m.dichos().length === 60 && m.dichos().every((t, i) => t.startsWith("1:" + i + "x")), `y quien mira lo recibe entero, en tandas más chicas (${m.dichos().length})`);
  for (const q of [g, h, m]) q.s.close();
}
a.textos.length = 0; a.di({ t: "crear", nombre: "otra", clave: "x", mirar: false }); const o = await a.oye("dentro");
c.textos.length = 0; const dicen = [];
for (let i = 0; i < 10; i++) { c.di({ t: "unirse", sala: o.sala, clave: "no" + i }); dicen.push((await c.oye("no")).por); }
bien(dicen[0] === "clave" && dicen.at(-1) === "espera", "después de varias contraseñas erradas hay que esperar");
c.s.send(new Uint8Array([9, 9, 9, 9, 9]));
await esperar(200); a.s.send("{mal"); 
bien((await a.cerrado).code === 1008, "lo que no se entiende corta la conexión");
console.log(fallas ? `${fallas} FALLAS` : "todo bien");
process.exit(fallas ? 1 : 0);
