// Escena 3D: el celular es el protagonista. Todo lo que hace TutelApp pasa y sale de ese chat.
import * as T from '/static/landing3d/three.module.min.js';

const AZUL = '#1B50C8', TINTA = '#0B1B33', VERDE = '#D6F8C9', WA = '#0B6B52';
const mezcla = (a, b, t) => a + (b - a) * t;
const suave = t => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const tramo = (v, a, b) => suave((v - a) / (b - a));
const PRECIO = [[[["M",0.337,-0.012],["Q",0.267,-0.012,0.2055,0.0135],["Q",0.144,0.039,0.0995,0.086],["Q",0.055,0.133,0.033,0.197],["L",0.16,0.254],["Q",0.188,0.193,0.2375,0.158],["Q",0.287,0.123,0.347,0.123],["Q",0.379,0.123,0.402,0.133],["Q",0.425,0.143,0.438,0.1605],["Q",0.451,0.178,0.451,0.202],["Q",0.451,0.228,0.435,0.2465],["Q",0.419,0.265,0.385,0.276],["L",0.239,0.324],["Q",0.15,0.353,0.105,0.4065],["Q",0.06,0.46,0.06,0.535],["Q",0.06,0.601,0.0925,0.651],["Q",0.125,0.701,0.1835,0.729],["Q",0.242,0.757,0.318,0.757],["Q",0.385,0.757,0.442,0.734],["Q",0.499,0.711,0.5405,0.669],["Q",0.582,0.627,0.603,0.568],["L",0.477,0.511],["Q",0.456,0.563,0.414,0.5925],["Q",0.372,0.622,0.318,0.622],["Q",0.287,0.622,0.263,0.612],["Q",0.239,0.602,0.226,0.5835],["Q",0.213,0.565,0.213,0.541],["Q",0.213,0.515,0.23,0.4955],["Q",0.247,0.476,0.281,0.465],["L",0.424,0.419],["Q",0.514,0.39,0.5585,0.338],["Q",0.603,0.286,0.603,0.211],["Q",0.603,0.146,0.569,0.0955],["Q",0.535,0.045,0.4755,0.0165],["Q",0.416,-0.012,0.337,-0.012]],[["M",0.288,-0.1],["L",0.288,0.845],["L",0.378,0.845],["L",0.378,-0.1]]],[[["M",0.6696,0.0],["L",0.6696,0.12],["L",0.8696,0.326],["Q",0.9286,0.387,0.9591,0.4225],["Q",0.9896,0.458,1.0011,0.482],["Q",1.0126,0.506,1.0126,0.529],["Q",1.0126,0.57,0.9861,0.5935],["Q",0.9596,0.617,0.9196,0.617],["Q",0.8786,0.617,0.8466,0.5935],["Q",0.8146,0.57,0.7996,0.522],["L",0.6646,0.566],["Q",0.6766,0.624,0.7146,0.667],["Q",0.7526,0.71,0.8066,0.7335],["Q",0.8606,0.757,0.9196,0.757],["Q",0.9936,0.757,1.0496,0.731],["Q",1.1056,0.705,1.1366,0.658],["Q",1.1676,0.611,1.1676,0.548],["Q",1.1676,0.508,1.1536,0.4695],["Q",1.1396,0.431,1.1111,0.3915],["Q",1.0826,0.352,1.0376,0.306],["L",0.8666,0.13],["L",1.1746,0.13],["L",1.1746,0.0]]],[[["M",1.2827,0.0],["L",1.5337,0.321],["L",1.5587,0.286],["Q",1.5447,0.28,1.5322,0.2755],["Q",1.5197,0.271,1.5067,0.269],["Q",1.4937,0.267,1.4797,0.267],["Q",1.4107,0.267,1.3572,0.298],["Q",1.3037,0.329,1.2732,0.3825],["Q",1.2427,0.436,1.2427,0.503],["Q",1.2427,0.577,1.2767,0.634],["Q",1.3107,0.691,1.3707,0.724],["Q",1.4307,0.757,1.5077,0.757],["Q",1.5857,0.757,1.6452,0.7245],["Q",1.7047,0.692,1.7387,0.6365],["Q",1.7727,0.581,1.7727,0.51],["Q",1.7727,0.475,1.7657,0.44],["Q",1.7587,0.405,1.7377,0.3635],["Q",1.7167,0.322,1.6747,0.267],["L",1.4677,0.0]],[["M",1.5077,0.394],["Q",1.5387,0.394,1.5632,0.408],["Q",1.5877,0.422,1.6027,0.447],["Q",1.6177,0.472,1.6177,0.505],["Q",1.6177,0.539,1.6027,0.564],["Q",1.5877,0.589,1.5632,0.603],["Q",1.5387,0.617,1.5077,0.617],["Q",1.4777,0.617,1.4527,0.603],["Q",1.4277,0.589,1.4127,0.564],["Q",1.3977,0.539,1.3977,0.505],["Q",1.3977,0.472,1.4127,0.447],["Q",1.4277,0.422,1.4527,0.408],["Q",1.4777,0.394,1.5077,0.394]]],[[["M",1.9206,0.0],["L",1.9206,0.15],["L",2.0706,0.15],["L",2.0706,0.0]]],[[["M",2.5374,-0.012],["Q",2.4484,-0.012,2.3809,0.036],["Q",2.3134,0.084,2.2754,0.171],["Q",2.2374,0.258,2.2374,0.373],["Q",2.2374,0.489,2.2749,0.575],["Q",2.3124,0.661,2.3799,0.709],["Q",2.4474,0.757,2.5364,0.757],["Q",2.6274,0.757,2.6949,0.709],["Q",2.7624,0.661,2.7999,0.5745],["Q",2.8374,0.488,2.8374,0.373],["Q",2.8374,0.258,2.7999,0.1715],["Q",2.7624,0.085,2.6949,0.0365],["Q",2.6274,-0.012,2.5374,-0.012]],[["M",2.5384,0.128],["Q",2.5844,0.128,2.6164,0.157],["Q",2.6484,0.186,2.6654,0.241],["Q",2.6824,0.296,2.6824,0.373],["Q",2.6824,0.45,2.6654,0.5045],["Q",2.6484,0.559,2.6159,0.588],["Q",2.5834,0.617,2.5364,0.617],["Q",2.4904,0.617,2.4584,0.588],["Q",2.4264,0.559,2.4094,0.5045],["Q",2.3924,0.45,2.3924,0.373],["Q",2.3924,0.297,2.4094,0.242],["Q",2.4264,0.187,2.4589,0.1575],["Q",2.4914,0.128,2.5384,0.128]]],[[["M",3.2164,-0.012],["Q",3.1274,-0.012,3.0599,0.036],["Q",2.9924,0.084,2.9544,0.171],["Q",2.9164,0.258,2.9164,0.373],["Q",2.9164,0.489,2.9539,0.575],["Q",2.9914,0.661,3.0589,0.709],["Q",3.1264,0.757,3.2154,0.757],["Q",3.3064,0.757,3.3739,0.709],["Q",3.4414,0.661,3.4789,0.5745],["Q",3.5164,0.488,3.5164,0.373],["Q",3.5164,0.258,3.4789,0.1715],["Q",3.4414,0.085,3.3739,0.0365],["Q",3.3064,-0.012,3.2164,-0.012]],[["M",3.2174,0.128],["Q",3.2634,0.128,3.2954,0.157],["Q",3.3274,0.186,3.3444,0.241],["Q",3.3614,0.296,3.3614,0.373],["Q",3.3614,0.45,3.3444,0.5045],["Q",3.3274,0.559,3.2949,0.588],["Q",3.2624,0.617,3.2154,0.617],["Q",3.1694,0.617,3.1374,0.588],["Q",3.1054,0.559,3.0884,0.5045],["Q",3.0714,0.45,3.0714,0.373],["Q",3.0714,0.297,3.0884,0.242],["Q",3.1054,0.187,3.1379,0.1575],["Q",3.1704,0.128,3.2174,0.128]]],[[["M",3.8954,-0.012],["Q",3.8064,-0.012,3.7389,0.036],["Q",3.6714,0.084,3.6334,0.171],["Q",3.5954,0.258,3.5954,0.373],["Q",3.5954,0.489,3.6329,0.575],["Q",3.6704,0.661,3.7379,0.709],["Q",3.8054,0.757,3.8944,0.757],["Q",3.9854,0.757,4.0529,0.709],["Q",4.1204,0.661,4.1579,0.5745],["Q",4.1954,0.488,4.1954,0.373],["Q",4.1954,0.258,4.1579,0.1715],["Q",4.1204,0.085,4.0529,0.0365],["Q",3.9854,-0.012,3.8954,-0.012]],[["M",3.8964,0.128],["Q",3.9424,0.128,3.9744,0.157],["Q",4.0064,0.186,4.0234,0.241],["Q",4.0404,0.296,4.0404,0.373],["Q",4.0404,0.45,4.0234,0.5045],["Q",4.0064,0.559,3.9739,0.588],["Q",3.9414,0.617,3.8944,0.617],["Q",3.8484,0.617,3.8164,0.588],["Q",3.7844,0.559,3.7674,0.5045],["Q",3.7504,0.45,3.7504,0.373],["Q",3.7504,0.297,3.7674,0.242],["Q",3.7844,0.187,3.8169,0.1575],["Q",3.8494,0.128,3.8964,0.128]]]]; // contornos de "$29.000" en Plus Jakarta Sans 800 (em = 1)

const PW = 780, PH = 1620, logo = new Image(); logo.src = new URL('./img/logo.webp', import.meta.url).href;
const caja = (g, x, y, w, h, r, c) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const letra = (g, s, x, y, f, c = TINTA) => { g.fillStyle = c; g.font = f + ' "Plus Jakarta Sans",Arial'; g.fillText(s, x, y); };
const parte = (g, s, f, ancho) => { g.font = f + ' "Plus Jakarta Sans",Arial'; const l = []; let a = ''; for (const p of s.split(' ')) { const b = a ? a + ' ' + p : p; if (g.measureText(b).width > ancho && a) { l.push(a); a = p; } else a = b; } l.push(a); return l; };
const textura = c => { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t; };
const lienzo = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); return textura(c); };

/* ---------- piezas del chat ---------- */
const onda = (g, x, y, n, paso, alto, c) => { g.fillStyle = c; for (let i = 0; i < n; i++) { const a = alto * (.18 + .82 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * .6))); g.beginPath(); g.roundRect(x + i * paso, y - a / 2, paso * .5, a, paso * .25); g.fill(); } };
const formula = (g, x, y, w, h) => {
  caja(g, x, y, w, h, 10, '#fff'); const u = w / 300; caja(g, x + 24 * u, y + 26 * u, 44 * u, 44 * u, 10 * u, '#2E6BE6'); g.fillStyle = '#fff'; g.fillRect(x + 42 * u, y + 34 * u, 8 * u, 28 * u); g.fillRect(x + 32 * u, y + 44 * u, 28 * u, 8 * u);
  letra(g, 'Orden médica', x + 82 * u, y + 57 * u, `700 ${25 * u}px`);
  for (let i = 0; y + (100 + i * 27) * u < y + h - 20 * u; i++) caja(g, x + 24 * u, y + (98 + i * 27) * u, [246, 200, 230, 160, 238, 190][i % 6] * u, 10 * u, 5 * u, '#A3B4CC');
};
const F = '500 45px', LH = 59, M = 28;
const globo = (yo, s) => ({ yo, s, mide(g) { this.l = parte(g, s, F, 560); this.w = Math.max(...this.l.map(q => g.measureText(q).width)) + 60; this.h = this.l.length * LH + 40; },
  pinta(g, x, y) { caja(g, x, y, this.w, this.h, 30, yo ? VERDE : '#fff'); this.l.forEach((q, i) => letra(g, q, x + 30, y + 63 + i * LH, F, '#101C22')); } });
const audio = () => ({ yo: 1, mide() { this.w = 590; this.h = 140; }, pinta(g, x, y) { caja(g, x, y, 590, 140, 30, VERDE); caja(g, x + 26, y + 26, 88, 88, 44, WA); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(x + 59, y + 48); g.lineTo(x + 59, y + 92); g.lineTo(x + 94, y + 70); g.fill(); onda(g, x + 142, y + 70, 24, 13, 74, '#4C8E68'); letra(g, '0:24', x + 470, y + 85, '600 38px', '#3C5F4B'); } });
const foto = () => ({ yo: 1, mide() { this.w = 400; this.h = 330; }, pinta(g, x, y) { caja(g, x, y, 400, 330, 30, VERDE); formula(g, x + 18, y + 18, 364, 294); } });
const pdf = (t, sub) => ({ mide() { this.w = 610; this.h = 172; }, pinta(g, x, y) { caja(g, x, y, 610, 172, 30, '#fff'); caja(g, x + 22, y + 22, 100, 128, 12, '#C4224E'); letra(g, 'PDF', x + 37, y + 99, '800 36px', '#fff'); letra(g, t, x + 148, y + 78, '700 44px'); letra(g, sub, x + 148, y + 132, '500 36px', '#51617A'); } });
const boton = s => ({ mide() { this.w = 610; this.h = 116; }, pinta(g, x, y) { caja(g, x, y, 610, 116, 30, WA); g.textAlign = 'center'; letra(g, s, x + 305, y + 76, '700 47px', '#fff'); g.textAlign = 'left'; } });

function guion(caso, paso) {
  const r = [globo(0, 'Hola, soy TutelApp. ¿Qué te negó tu EPS?')];
  // al inicio y al final se ve la conversación completa, en corto
  if (!paso) return [...r, globo(1, caso.digo), audio(), pdf('Tu tutela', 'Léela completa'), globo(0, 'La presentamos ante el juez por $29.000.'), boton('Pagar $29.000')];
  // desde el pago el chat ya va más abajo: se ven los últimos mensajes
  if (paso > 2) return [pdf('Tu tutela', 'Léela completa'), globo(1, 'Está bien, radíquenla'), globo(0, 'La presentamos ante el juez por $29.000.'), boton('Pagar $29.000'), ...(paso > 3 ? [globo(0, 'Listo, ya está radicada.'), pdf('Comprobante', 'De tu tutela')] : [])];
  r.push(globo(1, caso.digo), globo(0, 'Te hacemos la tutela. Cuéntame qué pasó.'), audio(), foto());
  if (paso > 1) r.push(pdf('Tu tutela', 'Léela completa'), globo(0, '¿Todo está bien escrito?'));
  return r;
}
/* nuevos = cuántos mensajes del final se están escribiendo; t = avance de 0 a 1 */
function pintaChat(g, caso, paso, t = 1, nuevos = 0) {
  const r = guion(caso, paso); r.forEach(m => m.mide(g));
  const k = m => m < r.length - nuevos ? 1 : suave((t * nuevos - (m - (r.length - nuevos))) * 2.6 - .5);
  g.fillStyle = '#EAE4DA'; g.fillRect(0, 0, PW, PH);
  let total = 0; r.forEach((m, i) => { m.k = k(i); total += (m.h + 20) * Math.min(1, m.k * 1.6); });
  let y = 236 - Math.max(0, total - (PH - 236 - 176));
  r.forEach(m => { if (m.k > 0) { const x = m.yo ? PW - M - m.w : M; g.save(); g.globalAlpha = m.k; const cx = m.yo ? PW - M : M; g.translate(cx, y + m.h); g.scale(.85 + .15 * m.k, .85 + .15 * m.k); g.translate(-cx, -y - m.h); if (y + m.h > 190) m.pinta(g, x, y); g.restore(); y += (m.h + 20) * Math.min(1, m.k * 1.6); } });
  g.fillStyle = '#0B5C48'; g.fillRect(0, 0, PW, 206); caja(g, 36, 92, 88, 88, 44, '#fff'); if (logo.complete && logo.naturalWidth) g.drawImage(logo, 50, 106, 60, 60); letra(g, 'TutelApp', 148, 153, '700 50px', '#fff');
  g.fillStyle = '#EAE4DA'; g.fillRect(0, PH - 150, PW, 150); caja(g, 26, PH - 132, 600, 98, 49, '#fff'); letra(g, 'Mensaje', 66, PH - 68, '500 42px', '#7A8792'); caja(g, 648, PH - 132, 98, 98, 49, WA);
  g.fillStyle = '#fff'; g.beginPath(); g.roundRect(683, PH - 110, 28, 44, 14); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 5; g.beginPath(); g.arc(697, PH - 84, 23, .15, Math.PI - .15); g.stroke();
}
/* ---------- la tutela ---------- */
const hoja = (caso, sello) => lienzo(900, 1272, (g, w, h) => {
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);
  const lin = (y, k, s) => { for (let i = 0; i < k; i++) caja(g, 84, y + i * 30, i === k - 1 ? 420 : 728 - (i * 37 + s * 53) % 50, 10, 5, '#A3B4CC'); };
  letra(g, 'Señor juez', 84, 126, '600 36px'); letra(g, 'Acción de tutela', 84, 222, '800 78px'); letra(g, 'Por mi derecho a la salud', 84, 282, '600 40px');
  letra(g, 'Qué pasó', 84, 400, '800 44px'); lin(434, 6, 1);
  letra(g, 'Lo que pido', 84, 686, '800 44px'); caja(g, 60, 716, 780, 206, 18, '#CFDFFF');
  parte(g, caso.pido, '700 46px', 720).forEach((l, i) => letra(g, l, 84, 780 + i * 58, '700 46px', '#1742A8'));
  letra(g, 'Mis pruebas', 84, 1006, '800 44px'); lin(1040, 4, 5);
  if (sello) { g.save(); g.translate(620, 480); g.rotate(-.1); caja(g, -262, -104, 524, 208, 24, 'rgba(255,255,255,.93)'); g.strokeStyle = '#0B7A4B'; g.lineWidth = 12; g.beginPath(); g.roundRect(-256, -98, 512, 196, 22); g.stroke(); g.textAlign = 'center'; letra(g, 'RADICADA', 0, 14, '800 84px', '#0B7A4B'); letra(g, 'Ejemplo', 0, 66, '600 37px', '#0B7A4B'); g.restore(); }
});
const redondo = (w, h, r) => { const s = new T.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2); s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return s; };
const plana = (w, h, r) => { const g = new T.ShapeGeometry(redondo(w, h, r), 16), p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5); return g; };

export function crearEscena(canvas, quieto) {
  const R = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  R.toneMapping = T.NoToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;
  const S = new T.Scene(), cam = new T.PerspectiveCamera(28, 1, .1, 120);
  S.background = new T.Color(AZUL); S.fog = new T.Fog(AZUL, 20, 46);
  const est = new T.Scene(); est.background = new T.Color('#9FB0D6');
  [[0, 8, 2, 8, 4, 3.6], [-7, 3, 4, 2, 9, 3.4], [7, 2, 4, 1.4, 9, 2.6]].forEach(([x, y, z, a, b, k]) => { const m = new T.Mesh(new T.PlaneGeometry(a, b), new T.MeshBasicMaterial({ color: new T.Color(k, k, k), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); est.add(m); });
  const pm = new T.PMREMGenerator(R); S.environment = pm.fromScene(est, .03).texture; S.environmentIntensity = .62; pm.dispose();
  const sol = new T.DirectionalLight('#fff', 1.7); sol.position.set(-5, 11, 9); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.radius = 9; sol.shadow.bias = -.0004; sol.shadow.normalBias = .03;
  Object.assign(sol.shadow.camera, { left: -8, right: 8, top: 10, bottom: -4, near: 1, far: 34 }); S.add(sol);
  const piso = new T.Mesh(new T.PlaneGeometry(120, 120), new T.ShadowMaterial({ color: '#06205F', opacity: .5 })); piso.rotation.x = -Math.PI / 2; piso.receiveShadow = true; S.add(piso);
  const halo = new T.Mesh(new T.PlaneGeometry(15, 9), new T.MeshBasicMaterial({ transparent: true, depthWrite: false, map: lienzo(256, 256, g => { const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(130,175,255,.5)'); r.addColorStop(1, 'rgba(130,175,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); }) })); halo.rotation.x = -Math.PI / 2; halo.position.set(0, .004, .6); S.add(halo);
  const pared = new T.Mesh(new T.PlaneGeometry(26, 20), halo.material.clone()); pared.material.fog = false; pared.position.set(1.5, 4, -9); S.add(pared);
  const fis = (c, o) => new T.MeshPhysicalMaterial({ color: c, roughness: .35, ...o });
  const solido = (g, m, p) => { const k = new T.Mesh(g, m); k.castShadow = k.receiveShadow = true; p.add(k); return k; };

  // celular
  const AN = 3.02, AL = 6.26, cel = new T.Group(); S.add(cel);
  const cg = new T.ExtrudeGeometry(redondo(AN + .04, AL + .04, .44), { depth: .2, bevelEnabled: true, bevelSize: .08, bevelThickness: .08, bevelSegments: 8, curveSegments: 24 }); cg.translate(0, 0, -.28);
  solido(cg, fis('#0A0E17', { metalness: .55, roughness: .24, clearcoat: 1, clearcoatRoughness: .1 }), cel);
  const pc = document.createElement('canvas'); pc.width = PW; pc.height = PH; const pg = pc.getContext('2d'), pt = textura(pc);
  const pan = new T.Mesh(plana(AN - .06, AL - .06, .4), new T.MeshBasicMaterial({ map: pt })); pan.position.z = .006; cel.add(pan);
  [[1.74, 1.1, .7], [1.74, .1, .42], [-1.74, .8, .5]].forEach(([x, y, l]) => { const b = solido(new T.CapsuleGeometry(.035, l, 6, 12), fis('#1B2230', { metalness: .8 }), cel); b.position.set(x * .925, y, -.17); });

  // nota de voz y orden médica: salen del chat
  const voz = new T.Group(); S.add(voz); const vg = new T.ExtrudeGeometry(redondo(3.1, .82, .26), { depth: .16, bevelEnabled: true, bevelSize: .05, bevelThickness: .05, bevelSegments: 6, curveSegments: 20 }); vg.translate(0, 0, -.22); solido(vg, fis(VERDE, { roughness: .5 }), voz);
  const vt = new T.Mesh(plana(3.1, .82, .26), new T.MeshBasicMaterial({ map: lienzo(930, 246, g => { g.fillStyle = VERDE; g.fillRect(0, 0, 930, 246); caja(g, 44, 48, 150, 150, 75, WA); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(100, 86); g.lineTo(100, 160); g.lineTo(160, 123); g.fill(); onda(g, 238, 123, 26, 20, 140, '#3F8A60'); letra(g, '0:24', 776, 143, '700 54px', '#2F5B45'); }) })); vt.position.z = -.004; voz.add(vt);
  const papel = (w, h, mapa) => { const g = new T.PlaneGeometry(w, h, 20, 28), m = solido(g, new T.MeshStandardMaterial({ map: mapa, roughness: .85, side: T.DoubleSide, envMapIntensity: .5, emissive: '#fff', emissiveMap: mapa, emissiveIntensity: .5 }), S); m.userData.b = g.attributes.position.array.slice(); return m; };
  const dobla = (m, k) => { const p = m.geometry.attributes.position, b = m.userData.b; for (let i = 0; i < p.count; i++) p.setZ(i, Math.pow(b[i * 3 + 1] / 2, 2) * k + b[i * 3] * b[i * 3 + 1] * k * .12); p.needsUpdate = true; m.geometry.computeVertexNormals(); };
  const orden = papel(1.9, 2.5, lienzo(600, 790, g => { g.fillStyle = '#fff'; g.fillRect(0, 0, 600, 790); formula(g, 0, 20, 600, 740); })); dobla(orden, .16);
  const limpia = [], sellada = []; let casos = [];
  const vacia = lienzo(8, 8, g => { g.fillStyle = '#fff'; g.fillRect(0, 0, 8, 8); });
  const tutela = papel(3.5, 4.95, vacia), detras = papel(3.5, 4.95, vacia);

  // $29.000 en volumen
  const precio = new T.Group(); S.add(precio);
  const mp = [fis('#FFFFFF', { roughness: .4, envMapIntensity: .9, emissive: '#fff', emissiveIntensity: .22 }), fis('#A9C1F7', { roughness: .45 })];
  PRECIO.forEach(cs => {
    const lazo = c => { const p = new T.Path(); c.forEach(o => o[0] === 'M' ? p.moveTo(o[1], o[2]) : o[0] === 'L' ? p.lineTo(o[1], o[2]) : o[0] === 'Q' ? p.quadraticCurveTo(...o.slice(1)) : p.bezierCurveTo(...o.slice(1))); return p; };
    const ps = cs.map(lazo).map(p => p.getPoints(10)).sort((a, b) => Math.abs(T.ShapeUtils.area(b)) - Math.abs(T.ShapeUtils.area(a)));
    // el "$" puede traer contornos separados: solo es hueco lo que queda dentro del primero
    const dentro = (q, c) => { let d = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) if ((c[i].y > q.y) !== (c[j].y > q.y) && q.x < (c[j].x - c[i].x) * (q.y - c[i].y) / (c[j].y - c[i].y) + c[i].x) d = !d; return d; };
    const fs = []; ps.forEach(p => { const m = fs.find(f => dentro(p[0], f.c)); if (m) m.s.holes.push(new T.Path(p)); else fs.push({ c: p, s: new T.Shape(p) }); });
    solido(new T.ExtrudeGeometry(fs.map(f => f.s), { depth: .26, bevelEnabled: true, bevelSize: .012, bevelThickness: .016, bevelSegments: 4, curveSegments: 10 }), mp, precio);
  });
  precio.children.forEach(c => c.geometry.translate(-2.1, 0, 0));

  // cámara por paso: posición y punto de mira. ancha = computador, alta = celular
  const ancha = [[[-2.4, 3.9, 16], [0, 3.3, 0]], [[1.6, 3.9, 16.4], [.1, 3.1, .4]], [[-.8, 3.6, 16.2], [.1, 3.1, .6]], [[-1.7, 3.2, 17.4], [0, 2.95, 1]], [[.9, 3.8, 16.6], [.1, 3.1, .6]], [[-2.4, 3.9, 16], [0, 3.3, 0]]];
  const alta = [[[-1.4, 3.9, 16.4], [0, 3.4, 0]], [[1.5, 3.7, 20.5], [.1, 3.2, .4]], [[-.6, 3.5, 20.5], [.15, 3.2, .6]], [[-1.1, 3.4, 21], [.1, 3.2, 1]], [[.7, 3.7, 20], [.15, 3.2, .6]], [[-1.2, 3.9, 19], [0, 3.4, 0]]];
  let base = 0, W = 1, H = 1, avance = 0, actual = 0, antes = 0, caso = -1, hechoCaso = -1, paso = -1, t0 = -9, nuevos = 0, sucio = true, idx = -1;
  const va = new T.Vector3(), vb = new T.Vector3();
  function medida() {
    W = canvas.clientWidth || innerWidth; H = canvas.clientHeight || innerHeight; R.setPixelRatio(Math.min(devicePixelRatio || 1, W < 861 ? 2 : 1.75)); R.setSize(W, H, false); cam.aspect = W / H; sucio = true;
  }
  function cuadro(seg) {
    const dt = Math.min(.05, seg - antes || .016); antes = seg;
    actual = quieto ? avance : actual + (avance - actual) * (1 - Math.exp(-dt * 7)); if (Math.abs(avance - actual) < .0004) actual = avance;
    const movil = W < 861, K = movil ? alta : ancha, i = Math.min(K.length - 2, Math.floor(actual)), u = suave((actual - i - .08) / .84), v = actual;

    // chat: se escribe solo cuando cambia el paso o el caso
    const np = v < .55 ? 0 : v < 1.55 ? 1 : v < 2.55 ? 2 : v < 3.55 ? 3 : v > 4.5 ? 0 : 4;
    if (np !== paso || caso !== hechoCaso) { nuevos = caso !== hechoCaso && caso >= 0 ? (np ? 2 : 5) : np > paso && paso >= 0 ? [0, 2, 2, 2, 2][np] : 0; paso = np; hechoCaso = caso; t0 = seg; sucio = true; }
    const av = quieto || !nuevos ? 1 : Math.min(1, (seg - t0) / (nuevos * .5));
    const escribe = av < 1 || sucio; if (escribe) { pintaChat(pg, casos[Math.max(0, caso)], paso, av, av < 1 ? nuevos : 0); pt.needsUpdate = true; }
    const cual = Math.max(0, caso);
    if (cual !== idx && casos.length) { idx = cual; limpia[idx] ||= hoja(casos[idx], 0); sellada[idx] ||= hoja(casos[idx], 1); }
    if (!escribe && !sucio && actual === avance && quieto) return; sucio = false;

    va.fromArray(K[i][0]).lerp(vb.fromArray(K[i + 1][0]), u); cam.position.copy(va); va.fromArray(K[i][1]).lerp(vb.fromArray(K[i + 1][1]), u); cam.lookAt(va);
    cam.fov = movil ? 28 * Math.max(1, .5 / cam.aspect) : 28 * Math.max(1, 1.62 / cam.aspect);
    // el centro del celular va a la derecha en computador, y abajo en celular
    // en celular el teléfono empieza justo debajo del texto, mida lo que mida
    const sx = movil ? 0 : .235; let sy = .01;
    if (movil) { cam.clearViewOffset(); cam.updateMatrixWorld(); vb.set(0, AL + .2, 0).project(cam); sy = (base + 22) / H - (.5 - vb.y / 2); }
    cam.setViewOffset(W, H, -sx * W, -sy * H, W, H);

    const s1 = tramo(v, .35, .95) * (1 - tramo(v, 1.2, 1.7)), s2 = tramo(v, 1.3, 1.95), s3 = tramo(v, 2.3, 2.95) * (1 - tramo(v, 3.15, 3.65)), s4 = tramo(v, 3.3, 3.95), fin = tramo(v, 4.3, 4.9);
    const giro = mezcla(mezcla(mezcla(-.2, .2, tramo(v, .2, .95)), -.3, tramo(v, 1.2, 1.95)), -.16, tramo(v, 2.2, 2.9));
    cel.position.set(mezcla(0, movil ? -.75 : -.95, s2 * (1 - s3) * (1 - fin)), AL / 2 + .1, mezcla(0, -.9, s2 * (1 - fin))); cel.rotation.set(-.035, mezcla(giro, -.2, fin), 0);

    voz.visible = s1 > .01; voz.position.set(mezcla(.3, .55, s1), mezcla(3.2, 4.1, s1), mezcla(-.1, 1.5, s1)); voz.rotation.set(0, mezcla(.2, -.08, s1), .035 * s1); voz.scale.setScalar(mezcla(.6, movil ? .86 : 1.06, s1));
    orden.visible = s1 > .01; orden.position.set(mezcla(.5, movil ? .55 : 1.0, s1), mezcla(2.4, 2.0, s1), mezcla(-.2, 1.25, s1)); orden.rotation.set(-.05, mezcla(.2, -.12, s1), -.07 * s1); orden.scale.setScalar(mezcla(.4, movil ? .9 : 1.08, s1));

    const ve = s2 * (1 - fin) * (movil ? 1 - s3 : 1), q = Math.sin(seg * .8) * .02 * (quieto ? 0 : 1);
    tutela.visible = detras.visible = ve > .02;
    tutela.position.set(mezcla(mezcla(-.2, .75, s2), movil ? .2 : .75, s4) + s3 * (movil ? 0 : 1.3), mezcla(mezcla(2.4, 2.95, ve), movil ? 2.95 : 4.1, s3) + q, mezcla(mezcla(-.1, 1.25, ve), -.35, s3)); tutela.rotation.set(-.03, mezcla(mezcla(-.2, .07, ve), -.2, s3), mezcla(-.02, -.06, s3)); tutela.scale.setScalar(mezcla(.3, mezcla(movil ? .82 : .96, .74, s3), ve));
    dobla(tutela, .06 + .3 * Math.sin(ve * Math.PI)); detras.position.copy(tutela.position); detras.position.z -= .05; detras.position.x += .07; detras.rotation.copy(tutela.rotation); detras.rotation.z -= .045; detras.scale.copy(tutela.scale);
    const mapa = v > 3.3 ? sellada[idx] : limpia[idx]; if (mapa && tutela.material.map !== mapa) { tutela.material.map = tutela.material.emissiveMap = mapa; }

    // en celular el precio ya está en el título y en el botón del chat
    precio.visible = s3 > .01 && !movil; const pe = 1.34; precio.scale.set(pe, pe * Math.max(.02, s3), pe); precio.position.set(-.05, .02, 2.5); precio.rotation.y = -.13;
    R.render(S, cam);
  }
  medida();
  return { medida: () => medida(), cuadro, ir: (x, b) => { avance = x; if (b !== base) { base = b; sucio = true; } }, elegir: k => caso = k, datos: c => { casos = c; sucio = true; } };
}
