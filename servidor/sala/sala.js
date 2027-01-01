// La sala de las partidas por Internet de 7K Reborn: la lista de partidas, y el reparto de lo que se mandan los juegos.
// GPL-3.0-or-later. Parte de 7k-moderno.
//
// No entiende las reglas ni las órdenes: lleva paquetes de un jugador a los demás, siempre en el mismo orden para todos, y los guarda para
// quien mire. Es UN solo objeto para todas las partidas, a propósito: en el plan gratuito se cuenta el tiempo que cada objeto está prendido,
// y uno solo prendido el día entero no llega al límite (11.059 de 13.000 GB-s). Sin nadie conectado, se apaga.
//
// Los mensajes de texto son JSON, con "t" que dice qué es. Los binarios son uno o más [largo u32][trama], y la trama empieza con su clase:
//   del juego:  1 [seq u32][para u8] datos      (para 0 = todos)      4 empieza la partida (sólo quien la creó)
//   al juego:   1 [de u8][seq u32] datos        2 [quién u8] se fue   3 [quién u8] llegó
//               6 [tanda u32][última u8]        lo que sigue es para quien mira, o para quien entra con la partida empezada. A éste, la
//                 [quién soy u8]                  última (2) le llega junto con su lugar: lo que viene atrás ya es en vivo
// Todo en little-endian.
import { DurableObject } from "cloudflare:workers";

const LIMITES = {
  salas: 40, jugadores: 7, mirando: 30, conexiones: 300,  claves: 8, claves_en: 60,
  mensaje: 65536, bytes_por_mensaje: 2048, anillo: 600, anillo_pesa: 256 * 1024,
  tanda_pesa: 1 << 20, partida_pesa: 200 * (1 << 20),       // SQLite no guarda más de 2 MB juntos, y la cuenta gratis, 5 GB
  vacia: 2 * 3600, larga: 16 * 3600, pedidos_del_dia: 85000, pedidos_de_uno: 50000,       // de los 100.000 gratis
};
const CALLADO = 25;       // segundos sin una sola palabra: se cortó sin avisar
const VUELVE = 30;        // lo que se espera a quien se le cortó
const DATOS = 1, SE_FUE = 2, LLEGO = 3, EMPIEZA = 4, TANDA = 6;
const LETRAS = new TextEncoder();

export default {
  async fetch(pedido, env) {
    const { pathname } = new URL(pedido.url);
    if (pedido.headers.has("Origin") && pathname === "/sala")
      return new Response("Not for web pages\n", { status: 403 });       // el juego no lo manda: es una página, usando a quien la visita
    if (pathname === "/sala" && pedido.headers.get("Upgrade")?.toLowerCase() === "websocket")
      return env.SALA.get(env.SALA.idFromName("sala"), { locationHint: "weur" }).fetch(pedido);
    if (pathname === "/")
      return new Response("Seven Kingdoms Reborn: online games. Open the game to play.\n", { headers: { "content-type": "text/plain; charset=utf-8", "x-content-type-options": "nosniff" } });
    return new Response("Not found\n", { status: 404 });
  },
};

const ahora = () => Date.now() / 1000;
const hexa = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map((b) => b.toString(16).padStart(2, "0")).join("");

function limpio(que, letras) {
  return [...String(que ?? "").replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\s]+/gu, " ").trim()].slice(0, letras).join("");
}

async function huella(sal, clave) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", LETRAS.encode(sal + "\n" + clave)));
}

function trama(clase, bytes) {
  const t = new Uint8Array(5 + bytes.length);
  new DataView(t.buffer).setUint32(0, 1 + bytes.length, true);
  t[4] = clase;
  t.set(bytes, 5);
  return t;
}

function juntar(tramas) {
  const todo = new Uint8Array(tramas.reduce((n, t) => n + t.length, 0));
  let van = 0;
  for (const t of tramas) {
    todo.set(t, van);
    van += t.length;
  }
  return todo;
}

function texto(s, que) {
  try { s.send(JSON.stringify(que)); } catch { /* ya se cerró: lo dice "close" */ }
}

function bytes(s, que) {
  try { s.send(que); } catch { /* lo mismo */ }
}

export class Sala extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.atraso = Number(env.ATRASO);
    this.tanda = Number(env.TANDA);
    this.por_segundo = Number(env.POR_SEGUNDO);
    this.por_ip = Number(env.POR_IP);
    this.partida_pesa = Number(env.PARTIDA_PESA ?? LIMITES.partida_pesa);
    this.gente = new Map();       // conexión -> { ip, sala, yo, mira o entra, espera, ... }
    this.salas = new Map();
    this.intentos = new Map();    // ip -> [desde, cuántos]: contraseñas erradas
    this.gastan = new Map();      // ip -> pedidos de hoy. No se guarda en ningún lado
    this.cambio = false;
    this.reloj = null;
    this.sql.exec("CREATE TABLE IF NOT EXISTS salas (id TEXT PRIMARY KEY, datos TEXT NOT NULL) WITHOUT ROWID");
    this.sql.exec("CREATE TABLE IF NOT EXISTS tandas (sala TEXT, n INTEGER, hasta REAL, datos BLOB, PRIMARY KEY (sala, n)) WITHOUT ROWID");
    this.sql.exec("CREATE TABLE IF NOT EXISTS cuenta (dia TEXT PRIMARY KEY, pedidos REAL) WITHOUT ROWID");
    for (const f of this.sql.exec("SELECT datos FROM salas")) {       // se reinició: los juegos van a volver solos
      const s = JSON.parse(f.datos);
      Object.assign(s, { ip: "", abierta: s.jugadores.filter((j) => j.fue).map((j) => trama(SE_FUE, [j.id])), pesa_abierta: 0, desde_tanda: ahora() });
      for (const j of s.jugadores)
        Object.assign(j, { s: null, corte: j.fue ? j.corte : ahora(), ultimo: j.guardado, anillo: [], pesa: 0 });
      this.salas.set(s.id, s);
    }
    this.hoy = "";
    this.pedidos = this.anotados = 0;
    this.contar(0);
    if (this.salas.size)
      this.prender();
  }

  // ------------------------------------------------------------ cuenta del día

  contar(cuanto, ip) {
    const dia = new Date().toISOString().slice(0, 10);
    if (dia !== this.hoy) {
      this.hoy = dia;
      this.gastan.clear();
      this.escribir("DELETE FROM cuenta WHERE dia <> ?", dia);
      this.pedidos = this.anotados = this.sql.exec("SELECT pedidos FROM cuenta WHERE dia = ?", dia).toArray()[0]?.pedidos ?? 0;
    }
    this.pedidos += cuanto;
    if (ip !== undefined)
      this.gastan.set(ip, (this.gastan.get(ip) ?? 0) + cuanto);
    if (this.pedidos - this.anotados >= 50) {
      this.escribir("INSERT OR REPLACE INTO cuenta VALUES (?, ?)", dia, this.pedidos);
      this.anotados = this.pedidos;
    }
  }

  // Si se acabó lo que se puede escribir por día, las partidas siguen: están en la memoria. Lo que no se puede es mirarlas
  escribir(...que) {
    try {
      this.sql.exec(...que);
      return true;
    } catch {
      return false;
    }
  }

  gasto_de_mas(ip) {
    return this.gastan.get(ip) > LIMITES.pedidos_de_uno;
  }

  // ------------------------------------------------------------ conexiones

  async fetch(pedido) {
    const ip = pedido.headers.get("CF-Connecting-IP") ?? "";
    this.contar(1, ip);
    const suyas = [...this.gente.values()].filter((g) => g.ip === ip).length;
    if (this.gente.size >= LIMITES.conexiones || suyas >= this.por_ip || this.gasto_de_mas(ip))
      return new Response("Too many connections\n", { status: 429 });
    const [de_ellos, s] = Object.values(new WebSocketPair());
    s.accept();
    s.binaryType = "arraybuffer";
    const g = { ip, sala: null, yo: 0, mira: null, entra: null, espera: null, version: "", oido: ahora(), seg: 0, van: 0, pesan: 0, fila: Promise.resolve() };
    this.gente.set(s, g);
    s.addEventListener("message", (e) => {
      // de a uno y en orden: revisar una contraseña tarda, y lo que viene atrás espera
      if (typeof e.data === "string")
        g.fila = g.fila.then(() => this.llega_texto(s, g, e.data)).catch(() => { s.close(1011); this.se_corto(s); });
      else
        this.llegan_datos(s, g, e.data);
    });
    const fin = () => this.se_corto(s);
    s.addEventListener("close", () => { try { s.close(); } catch { /* ya estaba */ } fin(); });
    s.addEventListener("error", fin);
    this.prender();
    return new Response(null, { status: 101, webSocket: de_ellos });
  }

  pasa(s, g, largo) {
    this.contar(1 / 20, g.ip);
    g.oido = ahora();
    const seg = Math.floor(g.oido);
    if (seg !== g.seg)
      Object.assign(g, { seg, van: 0, pesan: 0, debe: Math.max(0, (g.debe ?? 0) + g.van - this.por_segundo) });
    g.van++;
    g.pesan += largo;
    if (largo <= LIMITES.mensaje && g.pesan <= LIMITES.bytes_por_mensaje * this.por_segundo && g.van + g.debe <= this.por_segundo * 5 && !this.gasto_de_mas(g.ip))      // al volver de un corte sale todo junto
      return true;
    s.close(1008, "limite");
    this.se_corto(s);
    return false;
  }

  se_corto(s) {
    const g = this.gente.get(s);
    if (!g)
      return;
    this.gente.delete(s);
    this.dejar_de_mirar(g);
    this.dejar_de_entrar(g);
    const j = this.jugador(g);
    if (j && j.s === s) {
      j.s = null;
      j.corte = ahora();
      if (!g.sala.empezo && g.yo !== 1)
        this.irse(g.sala, j);       // en la sala no hay nada que esperar: vuelve a entrar
    }
  }

  jugador(g) {
    return g.sala?.jugadores.find((j) => j.id === g.yo);
  }

  // ------------------------------------------------------------ el texto

  async llega_texto(s, g, crudo) {
    if (!this.gente.has(s) || !this.pasa(s, g, crudo.length))
      return;
    let m;
    try { m = JSON.parse(crudo); } catch { return s.close(1008, "json"); }
    if (m?.t === "hola") {
      g.version = limpio(m.version, 24);
      return texto(s, this.lista());
    }
    if (m?.t === "vivo")
      return;
    if (!g.version)
      return s.close(1008, "hola");
    switch (m?.t) {
      case "crear": return this.crear(s, g, m);
      case "unirse": return this.unirse(s, g, m);
      case "vuelvo": return this.volver(s, g, m);
      case "mirar": return this.mirar(s, g, m);
      case "tanda": return this.pedir_tanda(s, g, m);
      case "lugares": return this.quedan_lugares(g, m);
      case "salir": {
        this.dejar_de_mirar(g);
        this.dejar_de_entrar(g);
        const j = this.jugador(g);
        if (j)
          this.irse(g.sala, j);
        Object.assign(g, { sala: null, yo: 0 });
        return texto(s, this.lista());
      }
    }
  }

  lista() {
    return { t: "lista", salas: [...this.salas.values()].filter((x) => !x.fin).map((x) => ({
      id: x.id, nombre: x.nombre, clave: !!x.sal, gente: x.jugadores.filter((j) => !j.fue).length, caben: LIMITES.jugadores, empezo: !!x.empezo,
      minutos: x.empezo ? Math.floor((ahora() - x.empezo) / 60) : 0, mirar: x.mirar, mirando: this.mirones(x).length, version: x.version,
      entran: x.entran, lugares: this.libres(x) })) };
  }

  mirones(x) {
    return [...this.gente].filter(([, g]) => g.mira === x);
  }

  entrando(x) {
    return [...this.gente].filter(([, g]) => g.entra === x);
  }

  // Cuántos más pueden jugar. Los reinos de la computadora también ocupan lugar, y de eso sólo sabe el juego: lo dice uno solo de los que juegan, y acá no se sabe cuál
  libres(x) {
    const caben = LIMITES.jugadores - x.jugadores.filter((j) => !j.fue).length;
    return Math.max(0, (x.empezo ? Math.min(caben, x.lugares ?? caben) : caben) - this.entrando(x).length);
  }

  quedan_lugares(g, m) {
    const x = g.sala;
    if (!x?.empezo || !Number.isInteger(m.n) || m.n < 0 || !this.jugador(g) || x.lugares === m.n)
      return;
    x.lugares = m.n;
    this.guardar(x);
  }

  libre(s, g) {
    if (!g.sala && !g.mira && !g.entra)
      return true;
    texto(s, { t: "no", por: "ocupado" });
    return false;
  }

  async crear(s, g, m) {
    if (!this.libre(s, g))
      return;
    const vivas = [...this.salas.values()].filter((x) => !x.fin);
    if (this.pedidos > LIMITES.pedidos_del_dia)
      return texto(s, { t: "no", por: "hoy" });
    if (vivas.length >= LIMITES.salas || vivas.filter((x) => x.ip && x.ip === g.ip).length >= this.por_ip / 3)
      return texto(s, { t: "no", por: "muchas" });
    const clave = String(m.clave ?? "").slice(0, 64), sal = clave ? hexa(16) : "";
    const x = { id: hexa(6), nombre: limpio(m.nombre, 30) || "7K", sal, clave: clave ? [...await huella(sal, clave)] : null, mirar: m.mirar !== false, entran: m.entran === true, lugares: null, version: g.version,
      nacio: ahora(), empezo: 0, fin: 0, tandas: 0, jugadores: [], proximo: 1, ip: g.ip, abierta: [], pesa_abierta: 0, pesa: 0, desde_tanda: ahora() };
    if (!this.gente.has(s))
      return;
    this.salas.set(x.id, x);
    this.sentar(s, g, x);
  }

  sentar(s, g, x) {
    const j = { id: x.proximo++, ficha: hexa(16), s, corte: 0, fue: false, ultimo: 0, guardado: 0, anillo: [], pesa: 0 };
    x.jugadores.push(j);
    Object.assign(g, { sala: x, yo: j.id });
    texto(s, { t: "dentro", sala: x.id, yo: j.id, ficha: j.ficha });
    const t = trama(LLEGO, [j.id]);
    if (x.empezo) {       // con la partida empezada, todos tienen que saberlo en el mismo lugar
      this.dar(x, t, (o) => o !== j);
      this.para_mirar(x, t);
    } else if (j.id !== 1)
      this.dar(x, t, (o) => o.id === 1);
    this.guardar(x);
  }

  async unirse(s, g, m) {
    if (!this.libre(s, g))
      return;
    const x = this.salas.get(String(m.sala));
    const no = (por) => texto(s, { t: "no", por });
    if (!x || x.fin)
      return no("no_esta");
    if (x.version !== g.version)
      return no("version");
    if (x.sal && !await this.clave_bien(g, x, m.clave))
      return no(this.frenado(g) ? "espera" : "clave");
    if (!this.gente.has(s) || !this.salas.has(x.id))
      return;
    if (x.fin || x.empezo && !x.entran)
      return no("empezo");
    if (!this.libres(x) || x.proximo > 200)
      return no("llena");
    if (!x.empezo)
      return this.sentar(s, g, x);
    g.entra = x;       // primero, todo lo que ya pasó: lo pide de a una tanda
    this.cambio = true;
    texto(s, { t: "entrando", sala: x.id, tandas: x.tandas });
  }

  frenado(g) {
    const i = this.intentos.get(g.ip);
    return i && ahora() - i[0] < LIMITES.claves_en && i[1] >= LIMITES.claves;
  }

  async clave_bien(g, x, clave) {
    if (this.frenado(g))
      return false;
    let i = this.intentos.get(g.ip);       // se cuenta antes de revisar: varias juntas no pasan de largo
    if (!i || ahora() - i[0] >= LIMITES.claves_en)
      this.intentos.set(g.ip, i = [ahora(), 0]);
    i[1]++;
    const bien = crypto.subtle.timingSafeEqual(await huella(x.sal, String(clave ?? "").slice(0, 64)), new Uint8Array(x.clave));
    if (bien)
      i[1]--;
    return bien;
  }

  // A quien se le cortó. Se le manda de nuevo lo último de cada uno, y su juego saltea lo que ya tenía; él hace lo mismo con lo suyo
  volver(s, g, m) {
    if (!this.libre(s, g))
      return;
    const x = this.salas.get(String(m.sala)), j = x?.jugadores.find((o) => o.id === m.yo);
    if (!j || j.fue || x.fin || j.ficha !== m.ficha)
      return texto(s, { t: "no", por: "tarde" });
    const vieja = j.s;
    j.s = s;
    j.corte = 0;
    Object.assign(g, { sala: x, yo: j.id });
    if (vieja && vieja !== s) {
      this.gente.delete(vieja);
      try { vieja.close(1000, "otra"); } catch { /* ya estaba */ }
    }
    texto(s, { t: "volviste" });
    const partes = [];
    if (x.empezo ? x.entran : j.id === 1)
      partes.push(...x.jugadores.filter((o) => o !== j && (x.empezo || !o.fue)).map((o) => trama(LLEGO, [o.id])));
    partes.push(...x.jugadores.filter((o) => o !== j).flatMap((o) => o.anillo.filter((p) => !p.para || p.para === j.id))
      .sort((a, b) => a.orden - b.orden).map((p) => p.t));
    partes.push(...x.jugadores.filter((o) => o.fue).map((o) => trama(SE_FUE, [o.id])));
    if (partes.length)
      bytes(s, juntar(partes));
  }

  // ------------------------------------------------------------ lo del juego

  llegan_datos(s, g, crudo) {
    if (!this.gente.has(s) || !this.pasa(s, g, crudo.byteLength))
      return;
    const x = g.sala, j = this.jugador(g);
    if (!j || j.fue || j.s !== s)
      return;
    const v = new DataView(crudo), todo = new Uint8Array(crudo), salen = [];
    for (let van = 0; van < todo.length;) {
      const largo = van + 4 <= todo.length ? v.getUint32(van, true) : 0;
      if (!largo || van + 4 + largo > todo.length)
        return s.close(1008, "trama");
      const en = van + 4;
      van = en + largo;
      if (todo[en] === EMPIEZA && j.id === 1 && !x.empezo) {
        x.empezo = x.desde_tanda = ahora();
        x.jugadores.forEach((o) => { o.guardado = o.ultimo; });
        this.guardar(x);
      } else if (todo[en] === DATOS && largo >= 6) {
        const seq = v.getUint32(en + 1, true), para = todo[en + 5];
        if (seq <= j.ultimo)
          continue;       // repetido, al volver de un corte
        j.ultimo = seq;
        if (para && x.empezo)
          continue;       // ya jugando, lo que se dice es para todos: si no, cada uno jugaría otra partida
        const t = new Uint8Array(4 + largo);
        t.set(todo.subarray(van - largo - 4, van));
        t[5] = j.id;
        new DataView(t.buffer).setUint32(6, seq, true);
        j.anillo.push({ para, t, orden: x.orden = (x.orden ?? 0) + 1 });
        j.pesa += t.length;
        if (j.anillo.length > LIMITES.anillo || j.pesa > LIMITES.anillo_pesa)
          for (const p of j.anillo.splice(0, Math.ceil(j.anillo.length / 4)))
            j.pesa -= p.t.length;
        salen.push({ para, t });
        if (x.empezo)
          this.para_mirar(x, t);
      }
    }
    // a cada uno en el orden en que se mandaron: el juego saltea lo que llega con un número menor
    if (salen.every((p) => !p.para))
      return salen.length ? this.dar(x, juntar(salen.map((p) => p.t)), (o) => o !== j) : undefined;
    for (const o of x.jugadores) {
      const suyos = salen.filter((p) => !p.para || p.para === o.id).map((p) => p.t);
      if (o !== j && o.s && suyos.length)
        bytes(o.s, juntar(suyos));
    }
  }

  dar(x, que, a_quien) {
    for (const o of x.jugadores)
      if (o.s && !o.fue && a_quien(o))
        bytes(o.s, que);
  }

  // Se fue del todo. Para los demás llega después de lo último que mandó, y a todos en el mismo lugar: la computadora lo reemplaza en el mismo cuadro
  irse(x, j) {
    if (j.fue)
      return;
    j.fue = true;
    j.s = null;
    const t = trama(SE_FUE, [j.id]);
    this.dar(x, t, () => true);
    if (x.empezo)
      this.para_mirar(x, t);
    if (!x.empezo && j.id === 1)
      return this.cerrar(x);
    if (x.jugadores.every((o) => o.fue))
      return this.terminar(x);
    this.guardar(x);
  }

  cerrar(x) {
    for (const o of x.jugadores)
      if (o.s) {
        texto(o.s, { t: "cerrada" });
        Object.assign(this.gente.get(o.s) ?? {}, { sala: null, yo: 0 });
      }
    this.borrar(x);
  }

  terminar(x) {
    x.fin = ahora();
    this.ya_no_entran(x);
    if (!x.empezo || !this.mirones(x).length)
      return this.borrar(x);
    this.cerrar_tanda(x);
    this.guardar(x);
  }

  borrar(x) {
    this.ya_no_entran(x);
    this.salas.delete(x.id);
    this.escribir("DELETE FROM salas WHERE id = ?", x.id);
    this.escribir("DELETE FROM tandas WHERE sala = ?", x.id);
    this.cambio = true;
  }

  guardar(x) {
    if (!this.salas.has(x.id))
      return;       // se terminó de borrar mientras tanto
    const { abierta, pesa_abierta, desde_tanda, ip, ...resto } = x;       // de dónde es cada uno no se guarda
    this.escribir("INSERT OR REPLACE INTO salas VALUES (?, ?)", x.id, JSON.stringify({ ...resto, jugadores: x.jugadores.map(({ s, anillo, pesa, ultimo, ...j }) => j) }));
    this.cambio = true;
  }

  // ------------------------------------------------------------ mirar

  mirar(s, g, m) {
    if (!this.libre(s, g))
      return;
    const x = this.salas.get(String(m.sala));
    const por = !x || x.fin ? "no_esta" : x.version !== g.version ? "version" : !x.empezo ? "no_empezo" : !x.mirar ? "no_se_mira" : this.mirones(x).length >= LIMITES.mirando ? "llena" : "";
    if (por)
      return texto(s, { t: "no", por });
    g.mira = x;
    this.cambio = true;
    texto(s, { t: "mirando", sala: x.id, falta: Math.max(0, Math.ceil(x.empezo + this.tanda + this.atraso - ahora())) });
  }

  dejar_de_mirar(g) {
    const x = g.mira;
    g.mira = g.espera = null;
    if (x) {
      this.cambio = true;
      if (x.fin && !this.mirones(x).length)
        this.borrar(x);
    }
  }

  dejar_de_entrar(g) {
    if (!g.entra)
      return;
    g.entra = g.espera = null;
    this.cambio = true;
  }

  // La partida se terminó, o su historia se perdió, mientras la estaba repasando
  ya_no_entran(x) {
    for (const [s, g] of this.entrando(x)) {
      this.dejar_de_entrar(g);
      texto(s, { t: "no", por: "no_esta" });
    }
  }

  // A quien entra, sin atraso. La última es lo que todavía no se guardó, y en ese mismo momento se sienta: no se pierde ni se repite nada
  dar_historia(s, g, n) {
    const x = g.entra, cabeza = new Uint8Array(6);
    new DataView(cabeza.buffer).setUint32(0, n, true);
    if (n > x.tandas)
      return;
    if (n < x.tandas) {
      const van = [];       // varias juntas: una partida larga son cientos, y de a una sería esperar cientos de idas y vueltas
      let pesan = 0;
      try {
        for (const f of this.sql.exec("SELECT n, datos FROM tandas WHERE sala = ? AND n >= ? ORDER BY n LIMIT 60", x.id, n)) {
          if (f.n !== n + van.length / 2 || van.length && pesan + f.datos.byteLength > LIMITES.tanda_pesa)
            break;
          const c = new Uint8Array(5);
          new DataView(c.buffer).setUint32(0, f.n, true);
          van.push(trama(TANDA, c), new Uint8Array(f.datos));
          pesan += f.datos.byteLength;
        }
      } catch { /* se acabó lo que se puede leer por día */ }
      if (van.length)
        return bytes(s, juntar(van));
      this.dejar_de_entrar(g);
      return texto(s, { t: "no", por: "no_esta" });
    }
    cabeza[4] = 2;
    cabeza[5] = x.proximo;
    const ultima = juntar([trama(TANDA, cabeza), ...x.abierta]);
    g.entra = null;
    this.sentar(s, g, x);       // primero el lugar: si se corta justo acá, sabe que tiene que empezar de nuevo
    bytes(s, ultima);
  }

  pedir_tanda(s, g, m) {
    if (g.entra && Number.isInteger(m.n) && m.n >= 0)
      return this.dar_historia(s, g, m.n);
    if (!g.mira || !Number.isInteger(m.n) || m.n < 0)
      return;
    g.espera = m.n;
    const seg = Math.floor(ahora());
    if (g.seg_tandas !== seg)
      Object.assign(g, { seg_tandas: seg, tandas: 0 });
    if (g.tandas++ < 20)       // quien llega tarde se pone al día pidiendo una tras otra; más que eso, se la da el reloj
      this.dar_tanda(s, g);
  }

  // Nunca nada más nuevo que el atraso: a quien juega no le sirve que un amigo mire
  dar_tanda(s, g) {
    let f;
    try {
      f = this.sql.exec("SELECT datos FROM tandas WHERE sala = ? AND n = ? AND hasta <= ?", g.mira.id, g.espera, ahora() - this.atraso).toArray()[0];
    } catch { /* se acabó lo que se puede leer por día: quien mira espera, y los demás siguen */ }
    if (!f)
      return;
    const cabeza = new Uint8Array(5);
    new DataView(cabeza.buffer).setUint32(0, g.espera, true);
    cabeza[4] = g.mira.fin && g.espera === g.mira.tandas - 1 ? 1 : 0;
    g.espera = null;
    bytes(s, juntar([trama(TANDA, cabeza), new Uint8Array(f.datos)]));
  }

  para_mirar(x, t) {
    if (!x.mirar && !x.entran)
      return;
    if (x.pesa_abierta + t.length > LIMITES.tanda_pesa)
      this.cerrar_tanda(x);
    x.abierta.push(t);
    x.pesa_abierta += t.length;
  }

  // No se puede guardar más: la partida sigue, pero ya no se mira ni se entra
  no_se_mira_mas(x) {
    Object.assign(x, { mirar: false, entran: false, abierta: [], pesa_abierta: 0 });
    this.ya_no_entran(x);
    for (const [s] of this.mirones(x)) {
      try { s.close(1000, "basta"); } catch { /* ya estaba */ }
      this.se_corto(s);
    }
    this.escribir("DELETE FROM tandas WHERE sala = ?", x.id);
    this.guardar(x);
  }

  cerrar_tanda(x) {
    x.pesa += x.pesa_abierta;
    if (x.pesa > this.partida_pesa || !this.escribir("INSERT OR REPLACE INTO tandas VALUES (?, ?, ?, ?)", x.id, x.tandas, ahora(), juntar(x.abierta)))
      return this.no_se_mira_mas(x);
    x.tandas++;
    x.jugadores.forEach((o) => { o.guardado = o.ultimo; });
    x.abierta = [];
    x.pesa_abierta = 0;
    x.desde_tanda = ahora();
    this.guardar_callado(x);
  }

  // Con la tanda va hasta dónde se guardó de cada uno: si esto se reinicia, lo que falte lo vuelven a mandar los juegos
  guardar_callado(x) {
    const antes = this.cambio;
    this.guardar(x);
    this.cambio = antes;
  }

  // ------------------------------------------------------------ una vez por segundo, mientras haya alguien

  prender() {
    this.reloj ??= setInterval(() => this.segundo(), 1000);
  }

  segundo() {
    const t = ahora();
    for (const [s, g] of this.gente)
      if (t - g.oido > CALLADO) {
        try { s.close(1001, "callado"); } catch { /* ya estaba */ }
        this.se_corto(s);
      } else if (g.espera !== null)
        this.dar_tanda(s, g);
    for (const x of [...this.salas.values()]) {
      if (x.fin) {
        if (t - x.fin > LIMITES.larga || !this.mirones(x).length)
          this.borrar(x);
        continue;
      }
      for (const j of x.jugadores)
        if (!j.fue && !j.s && t - j.corte > VUELVE)
          this.irse(x, j);
      if (x.fin || !this.salas.has(x.id))
        continue;
      if (x.empezo ? t - x.empezo > LIMITES.larga : t - x.nacio > LIMITES.vacia)
        this.cerrar(x);
      else if (x.empezo && (x.mirar || x.entran) && t - x.desde_tanda >= this.tanda && x.abierta.length)
        this.cerrar_tanda(x);
    }
    for (const [ip, i] of this.intentos)
      if (t - i[0] >= LIMITES.claves_en)
        this.intentos.delete(ip);
    if (this.cambio) {
      this.cambio = false;
      const l = this.lista();
      for (const [s, g] of this.gente)
        if (g.version && !g.sala && !g.mira && !g.entra)
          texto(s, l);
    }
    if (!this.gente.size && !this.salas.size) {
      clearInterval(this.reloj);
      this.reloj = null;
    }
  }
}
