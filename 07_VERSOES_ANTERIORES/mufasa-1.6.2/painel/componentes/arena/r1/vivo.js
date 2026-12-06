import * as THREE from "three";
import { GLTFLoader } from "./js/loaders/GLTFLoader.js";

const CENA = {
  cam: [0, 1.15, 1.55, 0, 0.1, -0.12, 42],
  chao: -0.044,
  oto: { s: 0.27, x: -0.02, z: -0.26 },
  jog: { s: 0.18, x: 0.34, z: 0.36 },
};
const CORES = { sol: 0xffb347, agua: 0x5fc0ff, vento: 0xb6f5d2, fogo: 0xff7a2a, ouro: 0xf2c46a, runa: 0xffa040 };

function ss(t) { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); }
function rumo(de, para) { return Math.atan2(para.x - de.x, para.z - de.z); }
function difAng(a, b) { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; }

export async function criar(el, op) {
  const pasta = op.pasta;
  const tela = document.createElement("canvas");
  tela.className = "vivo";
  const renderer = new THREE.WebGLRenderer({ canvas: tela, antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.9;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const NIVEIS = ["leve", "media", "alta"];
  const PERFIL = {
    alta: { pr: 1.5, sombra: 2048, tipo: THREE.PCFSoftShadowMap, braseiro: 0.55 },
    media: { pr: 1, sombra: 1024, tipo: THREE.PCFShadowMap, braseiro: 0.55 },
    leve: { pr: 0.72, sombra: 512, tipo: THREE.PCFShadowMap, braseiro: 0 },
  };
  let escolha = op.qualidade || "auto", nivel = escolha === "auto" ? "alta" : escolha;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(CENA.cam[6], 16 / 9, 0.01, 50);
  camera.position.set(CENA.cam[0], CENA.cam[1], CENA.cam[2]);
  camera.lookAt(CENA.cam[3], CENA.cam[4], CENA.cam[5]);
  camera.updateMatrixWorld(true);

  scene.add(new THREE.HemisphereLight(0x6f7a8e, 0x140e09, 0.32));
  const chave = new THREE.DirectionalLight(0xb9c4d6, 0.7);
  chave.position.set(-1.0, 2.7, -0.7);
  scene.add(chave);
  const contra = new THREE.DirectionalLight(0xff9450, 1.0);
  contra.position.set(1.5, 1.2, -2.2);
  scene.add(contra);
  const foco = new THREE.SpotLight(0xf3e6cf, 9.0, 6, 0.42, 0.65, 1.2);
  foco.position.set(-0.7, 2.6, 1.1);
  foco.target.position.set(0.12, -0.04, 0);
  foco.castShadow = true;
  foco.shadow.mapSize.set(2048, 2048);
  foco.shadow.bias = -0.0003;
  foco.shadow.normalBias = 0.01;
  foco.shadow.radius = 5;
  scene.add(foco, foco.target);
  const braseiros = [-0.578, 0.567].map(x => { const l = new THREE.PointLight(0xff7a2a, 0.55, 1.1, 2); l.position.set(x, 0.13, 0.14); scene.add(l); return l; });
  const luzMagia = new THREE.PointLight(0xffffff, 0, 0.8, 2);
  luzMagia.position.set(0, -5, 0);
  scene.add(luzMagia);

  const chao = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShadowMaterial({ opacity: 0.5 }));
  chao.rotation.x = -Math.PI / 2;
  chao.position.y = CENA.chao;
  chao.receiveShadow = true;
  scene.add(chao);

  const cv = document.createElement("canvas"); cv.width = cv.height = 128;
  const g2 = cv.getContext("2d"); const gr = g2.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, "rgba(0,0,0,1)"); gr.addColorStop(0.55, "rgba(0,0,0,.45)"); gr.addColorStop(1, "rgba(0,0,0,0)");
  g2.fillStyle = gr; g2.fillRect(0, 0, 128, 128);
  const texSombra = new THREE.CanvasTexture(cv);
  const cl = document.createElement("canvas"); cl.width = cl.height = 128;
  const g3 = cl.getContext("2d"); const gl = g3.createRadialGradient(64, 64, 0, 64, 64, 64);
  gl.addColorStop(0, "rgba(255,255,255,1)"); gl.addColorStop(0.25, "rgba(255,255,255,.75)"); gl.addColorStop(1, "rgba(255,255,255,0)");
  g3.fillStyle = gl; g3.fillRect(0, 0, 128, 128);
  const texLuz = new THREE.CanvasTexture(cl);
  const ca = document.createElement("canvas"); ca.width = ca.height = 256;
  const g4 = ca.getContext("2d"); g4.strokeStyle = "#fff"; g4.lineWidth = 6; g4.shadowColor = "#fff"; g4.shadowBlur = 12;
  g4.beginPath(); g4.arc(128, 128, 104, 0, Math.PI * 2); g4.stroke();
  g4.lineWidth = 2; g4.beginPath(); g4.arc(128, 128, 86, 0, Math.PI * 2); g4.stroke();
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; g4.save(); g4.translate(128 + Math.cos(a) * 95, 128 + Math.sin(a) * 95); g4.rotate(a); g4.strokeRect(-5, -7, 10, 14); g4.restore(); }
  const texAnel = new THREE.CanvasTexture(ca);

  function gradear(m) {
    m.onBeforeCompile = sh => {
      sh.fragmentShader = sh.fragmentShader.replace("#include <colorspace_fragment>", `#include <colorspace_fragment>
      { vec3 c = gl_FragColor.rgb; float l = dot(c, vec3(0.299, 0.587, 0.114));
        c = mix(vec3(l), c, 0.76);
        vec3 sp = vec3(dot(c, vec3(0.393, 0.769, 0.189)), dot(c, vec3(0.349, 0.686, 0.168)), dot(c, vec3(0.272, 0.534, 0.131)));
        c = mix(c, sp, 0.1);
        c = ((c - 0.5) * 1.06 + 0.5) * 0.94;
        gl_FragColor.rgb = clamp(c, 0.0, 1.0); }`);
    };
    m.customProgramCacheKey = () => "souls";
  }
  const geoPlano = new THREE.PlaneGeometry(1, 1), geoAro = new THREE.RingGeometry(0.8, 1, 48);
  const geoEscudo = new THREE.SphereGeometry(1, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2);
  function tirar(m) { if (!m) return; scene.remove(m); if (m.material) { m.material.dispose(); } }

  const loader = new GLTFLoader();
  const [go, gj] = await Promise.all([loader.loadAsync(`${pasta}/oto_vivo.glb`), loader.loadAsync(`${pasta}/jog_vivo.glb`)]);
  const clipes = go.animations;

  let escala = 1, pausaAte = 0, agoraT = 0;
  const tweens = [];
  function tween(dur, fn) { return new Promise(r => tweens.push({ t: 0, dur, fn, r })); }
  function esperar(s) { return tween(s, () => {}); }

  function ator(gltf, lado, conf) {
    const raiz = new THREE.Group();
    const corpo = gltf.scene;
    corpo.scale.setScalar(conf.s);
    raiz.add(corpo);
    scene.add(raiz);
    const mats = [];
    corpo.traverse(o => {
      if (o.isMesh) {
        o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        if (o.material) { o.material = o.material.clone(); o.material.emissive = new THREE.Color(0x000000); gradear(o.material); mats.push(o.material); }
      }
    });
    const mixer = new THREE.AnimationMixer(corpo);
    const acoes = {};
    clipes.forEach(c => { acoes[c.name] = mixer.clipAction(c); });
    const A = { lado, raiz, corpo, mixer, acoes, mats, conf, casa: new THREE.Vector3(conf.x, CENA.chao, conf.z), atual: null, base: "parado", fila: null, ry0: 0, oculto: false };
    acoes.leopard_idle_fight.play(); mixer.update(0); corpo.updateMatrixWorld(true);
    let malha = null; corpo.traverse(o => { if (o.isSkinnedMesh) malha = o; });
    const caixa = new THREE.Box3().setFromObject(malha, true);
    corpo.position.y = -caixa.min.y;
    A.altura = caixa.max.y - caixa.min.y;
    A.atual = acoes.leopard_idle_fight;
    const sombra = new THREE.Mesh(new THREE.PlaneGeometry(conf.s * 1.5, conf.s * 1.0), new THREE.MeshBasicMaterial({ map: texSombra, transparent: true, opacity: 0.55, depthWrite: false, color: 0 }));
    sombra.rotation.x = -Math.PI / 2; sombra.position.y = 0.002; sombra.renderOrder = 1;
    raiz.add(sombra);
    raiz.position.copy(A.casa);
    return A;
  }
  const oto = ator(go, "inimigo", CENA.oto);
  const jog = ator(gj, "jogador", CENA.jog);
  const atores = { inimigo: oto, jogador: jog };
  function encarar(A) { const B = A === oto ? jog : oto; const alvo = B.oculto ? new THREE.Vector3(CENA.oto.x, 0, CENA.oto.z) : B.casa; return rumo(A.casa, alvo); }
  oto.raiz.rotation.y = encarar(oto); jog.raiz.rotation.y = encarar(jog);

  function mudar(A, nome, op) {
    op = op || {};
    const nova = A.acoes[nome];
    if (!nova) return;
    const velha = A.atual;
    nova.reset();
    nova.setLoop(op.laco ? THREE.LoopRepeat : THREE.LoopOnce, Infinity);
    nova.clampWhenFinished = !op.laco;
    nova.timeScale = op.vel || 1;
    nova.time = op.de || 0;
    nova.enabled = true;
    nova.setEffectiveWeight(1);
    nova.play();
    if (velha && velha !== nova) nova.crossFadeFrom(velha, op.fade ?? 0.18, false);
    A.atual = nova;
  }
  function trecho(A, nome, op) {
    op = op || {};
    mudar(A, nome, op);
    const c = A.acoes[nome].getClip();
    const ate = op.ate ?? c.duration;
    const dur = (ate - (op.de || 0)) / (op.vel || 1);
    return { dur, fim: esperar(dur) };
  }
  function ocioso(A) {
    if (A.base === "carregar") mudar(A, "leopard_skill_tuntiannadi_loop", { laco: true, fade: 0.3 });
    else mudar(A, "leopard_idle_fight", { laco: true, fade: 0.3 });
  }
  ocioso(oto); ocioso(jog);

  const efeitos = [];
  function brilho(cor, tam, pos, dur, subir) {
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: texLuz, color: cor, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    m.scale.setScalar(tam); m.position.copy(pos); scene.add(m);
    efeitos.push({ m, t: 0, dur, tam, subir: subir || 0, tipo: "brilho" });
    return m;
  }
  function anel(cor, raio, pos, dur, gira) {
    const m = new THREE.Mesh(geoPlano, new THREE.MeshBasicMaterial({ map: texAnel, color: cor, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.position.copy(pos); m.position.y = CENA.chao + 0.004; m.scale.setScalar(raio * 2); scene.add(m);
    const e = { m, t: 0, dur, raio, gira: gira || 0, tipo: "anel" };
    efeitos.push(e);
    return e;
  }
  function onda(cor, pos, raio, dur) {
    const m = new THREE.Mesh(geoAro, new THREE.MeshBasicMaterial({ color: cor, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.position.copy(pos); m.position.y = CENA.chao + 0.006; scene.add(m);
    efeitos.push({ m, t: 0, dur, raio, tipo: "onda" });
  }
  function faiscas(cor, pos, n, forca) {
    for (let i = 0; i < n; i++) {
      const s = brilho(cor, 0.025 + Math.random() * 0.02, pos.clone(), 0.45 + Math.random() * 0.3);
      const a = Math.random() * Math.PI * 2, v = (0.25 + Math.random() * 0.5) * forca;
      efeitos[efeitos.length - 1].vel = new THREE.Vector3(Math.cos(a) * v, 0.3 + Math.random() * 0.5 * forca, Math.sin(a) * v);
      efeitos[efeitos.length - 1].tipo = "faisca";
    }
  }
  function peito(A) { const p = A.raiz.position.clone(); p.y += A.altura * 0.62; return p; }

  function luzPisca(A, cor, forca) {
    A.mats.forEach(m => m.emissive.setHex(cor));
    return tween(0.28, k => { const v = forca * (1 - k); A.mats.forEach(m => { m.emissiveIntensity = v; }); });
  }

  async function avancar(A, alvoA, distancia) {
    const de = A.raiz.position.clone();
    const alvo = alvoA ? alvoA.raiz.position.clone() : new THREE.Vector3(CENA.oto.x, CENA.chao, CENA.oto.z);
    const dir = alvo.clone().sub(de); const total = dir.length(); dir.normalize();
    const para = de.clone().add(dir.multiplyScalar(Math.max(0, total - distancia)));
    const ry0 = A.raiz.rotation.y, ry1 = rumo(de, alvo);
    mudar(A, "Running", { laco: true, vel: 1.5, fade: 0.12 });
    await tween(0.42, k => { const e = ss(k); A.raiz.position.lerpVectors(de, para, e); A.raiz.rotation.y = ry0 + difAng(ry0, ry1) * Math.min(1, k * 3); });
  }
  async function voltar(A) {
    const de = A.raiz.position.clone(), para = A.casa.clone();
    if (de.distanceTo(para) < 0.01) { ocioso(A); return; }
    const ryv = rumo(de, para), ry0 = A.raiz.rotation.y, ryf = encarar(A);
    mudar(A, "Running", { laco: true, vel: 1.7, fade: 0.15 });
    await tween(0.18, k => { A.raiz.rotation.y = ry0 + difAng(ry0, ryv) * ss(k); });
    await tween(0.4, k => { A.raiz.position.lerpVectors(de, para, ss(k)); });
    ocioso(A);
    await tween(0.25, k => { A.raiz.rotation.y = ryv + difAng(ryv, ryf) * ss(k); });
  }

  const FISICO = {
    atacar: ["leopard_skill_feipu", 0, 1.1, 1.15, 0.42],
    atacar2: ["leopard_skill_baoyin_end", 0, 1.333, 1.1, 0.35],
    atacar3: ["leopard_skill2", 0.4, 2.4, 1.35, 0.4],
    fisico: ["leopard_skill2", 0.2, 3.0, 1.35, 0.45],
    combo: ["leopard_skill_shuaiwei1", 0, 2.6, 1.5, 0.28],
    golpe: ["leopard_skill_feipu", 0, 1.1, 1.05, 0.42],
    golpe2: ["leopard_skill_shuaiwei1", 0, 1.9, 1.15, 0.4],
    golpe3: ["leopard_skill_baoyin_end", 0, 1.333, 1.0, 0.35],
    rajada: ["leopard_skill_shuaiwei1", 0, 3.5, 1.4, 0.3],
    solta: ["leopard_skill2", 0, 3.333, 1.15, 0.5],
  };

  function acao(lado, nome, extra) {
    extra = extra || {};
    const A = atores[lado], B = lado === "inimigo" ? jog : oto;
    let soltarGolpe; const golpe = new Promise(r => { soltarGolpe = r; });
    const fim = (async () => {
      if (FISICO[nome]) {
        const [clip, de, ate, vel, ponto] = FISICO[nome];
        const forte = nome === "solta" || nome === "fisico";
        if (forte) { op.zoom && op.zoom(lado, 1.1); anel(CORES.runa, A.conf.s * 1.2, A.raiz.position, 0.7, 1.5); await esperar(0.25); }
        await avancar(A, B.oculto ? null : B, (A.conf.s + B.conf.s) * 0.95);
        const t = trecho(A, clip, { de, ate, vel, fade: 0.1 });
        esperar(t.dur * ponto).then(() => { soltarGolpe(); if (forte) onda(CORES.runa, B.oculto ? new THREE.Vector3(CENA.oto.x, 0, CENA.oto.z) : B.raiz.position, 0.35, 0.6); });
        await esperar(t.dur * 0.86);
        await voltar(A);
        if (forte) op.zoom && op.zoom(null);
        return;
      }
      if (nome === "magia" || nome === "rugido") {
        const cor = CORES[extra.tipo] || (lado === "inimigo" ? CORES.runa : CORES.sol);
        trecho(A, "leopard_skill_baoyin_start", { vel: 1, fade: 0.15 });
        const aura = anel(cor, A.conf.s * 1.1, A.raiz.position, 1.6, 2);
        await esperar(0.62);
        const t = trecho(A, "leopard_skill_baoyin_end", { fade: 0.08 });
        if (nome === "magia") {
          const ini = peito(A), alvo = B.oculto ? new THREE.Vector3(CENA.oto.x, CENA.chao + 0.12, CENA.oto.z) : peito(B);
          const bola = brilho(cor, 0.09, ini, 10);
          luzMagia.color.setHex(cor); luzMagia.intensity = 1.2;
          await tween(0.38, k => { const p = ini.clone().lerp(alvo, k); p.y += Math.sin(k * Math.PI) * 0.12; bola.position.copy(p); luzMagia.position.copy(p); });
          luzMagia.intensity = 0; luzMagia.position.set(0, -5, 0);
          const ib = efeitos.findIndex(f => f.m === bola); if (ib >= 0) efeitos.splice(ib, 1); tirar(bola);
          brilho(cor, 0.35, alvo, 0.35); faiscas(cor, alvo, 14, 1);
          soltarGolpe();
          await t.fim;
        } else {
          soltarGolpe();
          await t.fim;
          A.base = "carregar";
          A.runas = A.runas || anel(CORES.runa, A.conf.s * 1.4, A.raiz.position, 1e9, 0.6);
        }
        ocioso(A);
        return aura;
      }
      if (nome === "suporte" || nome === "curar") {
        const cor = nome === "curar" ? CORES.ouro : (CORES[extra.tipo] || CORES.ouro);
        const t = nome === "curar" ? trecho(A, "leopard_sit", { vel: 1.2, fade: 0.25 }) : trecho(A, "leopard_skill_tuntiannadi_loop", { vel: 0.8, fade: 0.25 });
        anel(cor, A.conf.s * 1.3, A.raiz.position, 1.4, -1.2);
        for (let i = 0; i < 10; i++) setTimeout(() => brilho(cor, 0.03, A.raiz.position.clone().add(new THREE.Vector3((Math.random() - 0.5) * A.conf.s, 0.02, (Math.random() - 0.5) * A.conf.s)), 1.1, 0.35), i * 90);
        await esperar(t.dur * 0.5); soltarGolpe(); await t.fim; ocioso(A); return;
      }
      if (nome === "defender") {
        const t = trecho(A, "leopard_sit", { vel: 1.4, de: 0, ate: 1.4, fade: 0.15 });
        const escudo = new THREE.Mesh(geoEscudo, new THREE.MeshBasicMaterial({ color: CORES.ouro, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
        escudo.scale.setScalar(A.conf.s * 0.85); escudo.position.copy(A.raiz.position); scene.add(escudo);
        await tween(0.3, k => { escudo.material.opacity = 0.22 * k; });
        soltarGolpe(); await t.fim;
        await tween(0.4, k => { escudo.material.opacity = 0.22 * (1 - k); });
        tirar(escudo); ocioso(A); return;
      }
      if (nome === "observar" || nome === "alerta") {
        const t = trecho(A, "wolf_alert", { vel: 1.4, fade: 0.25 });
        await esperar(t.dur * 0.4); soltarGolpe(); await t.fim; ocioso(A); return;
      }
      if (nome === "respira") {
        const t = trecho(A, "leopard_idle1", { de: 0, ate: 4.6, fade: 0.45 }); soltarGolpe(); await t.fim; ocioso(A); return;
      }
      if (nome === "esquiva") {
        const de = A.raiz.position.clone(), lado2 = new THREE.Vector3(Math.cos(A.raiz.rotation.y), 0, -Math.sin(A.raiz.rotation.y)).multiplyScalar(0.12);
        trecho(A, "leopard_jump_end", { fade: 0.08 });
        await tween(0.25, k => { A.raiz.position.copy(de).addScaledVector(lado2, Math.sin(k * Math.PI)); });
        soltarGolpe(); ocioso(A); return;
      }
      if (nome === "queda") {
        if (A.runas) { tirar(A.runas.m); A.runas = null; }
        const t = trecho(A, "leopard_dead", { de: 0, ate: 1.55, vel: 0.8, fade: 0.2 });
        soltarGolpe(); await t.fim; A.atual.paused = true; return;
      }
      if (nome === "vitoria") {
        trecho(A, "leopard_skill_baoyin_start", { fade: 0.2 }); await esperar(0.62);
        const t = trecho(A, "leopard_skill_baoyin_end", { fade: 0.1 }); soltarGolpe(); await t.fim; ocioso(A); return;
      }
      soltarGolpe(); ocioso(A);
    })();
    if (nome === "solta" || nome === "golpe" || nome === "golpe2" || nome === "golpe3" || nome === "rajada") {
      if (A.runas && nome === "solta") { tirar(A.runas.m); A.runas = null; }
      if (nome === "solta") A.base = "parado";
    }
    return { golpe, fim };
  }

  function atingido(lado, forte) {
    const A = atores[lado], B = lado === "inimigo" ? jog : oto;
    if (A.oculto) return;
    pausaAte = agoraT + (forte ? 0.12 : 0.07);
    const p = peito(A);
    faiscas(forte ? 0xffd27a : 0xffe2b0, p, forte ? 18 : 9, forte ? 1.4 : 0.9);
    brilho(0xffe8c0, forte ? 0.32 : 0.2, p, 0.22);
    luzPisca(A, 0xffc890, forte ? 0.45 : 0.28);
    const casa = A.raiz.position.clone();
    const dir = A.raiz.position.clone().sub(B.raiz.position).setY(0).normalize().multiplyScalar(forte ? 0.05 : 0.028);
    tween(0.3, k => { A.raiz.position.copy(casa).addScaledVector(dir, Math.sin(Math.min(1, k * 1.4) * Math.PI) * (1 - k * 0.3)); }).then(() => A.raiz.position.copy(casa));
  }

  function projetar(lado, alturaRel) {
    const A = atores[lado];
    const p = A.oculto ? new THREE.Vector3(CENA.oto.x, CENA.chao + 0.12, CENA.oto.z) : A.raiz.position.clone();
    if (!A.oculto) p.y += A.altura * (alturaRel ?? 0.55);
    p.project(camera);
    return { x: (p.x + 1) / 2, y: (1 - p.y) / 2 };
  }

  function configurar(c) {
    oto.oculto = !c.chefe; oto.raiz.visible = !!c.chefe;
    [oto, jog].forEach(A => { A.raiz.position.copy(A.casa); A.raiz.rotation.y = encarar(A); });
    if (c.baseOto) oto.base = c.baseOto;
    if (oto.base !== "carregar" && oto.runas) { tirar(oto.runas.m); oto.runas = null; }
    if (c.fimOto === "queda") { mudar(oto, "leopard_dead", { fade: 0 }); oto.atual.time = 1.5; oto.mixer.update(0); oto.atual.paused = true; }
    else ocioso(oto);
    if (c.fimJog === "queda") { mudar(jog, "leopard_dead", { fade: 0 }); jog.atual.time = 1.5; jog.mixer.update(0); jog.atual.paused = true; }
    else ocioso(jog);
  }

  let rodando = true, ultimo = performance.now(), quadros = 0, larg = 0, alt = 0;
  const janela = [], ritmo = { base: 16.7, desde: 0, ruins: 0, bons: 0, travado: {} };
  function medir() {
    const r = el.getBoundingClientRect();
    larg = Math.max(2, Math.round(r.width)); alt = Math.max(2, Math.round(r.height));
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, PERFIL[nivel].pr));
    renderer.setSize(larg, alt, false);
  }
  function aplicar(n) {
    const pf = PERFIL[n], antes = PERFIL[nivel];
    nivel = n;
    if (antes.tipo !== pf.tipo) renderer.shadowMap.type = pf.tipo;
    if (foco.shadow.mapSize.x !== pf.sombra) { foco.shadow.mapSize.set(pf.sombra, pf.sombra); if (foco.shadow.map) { foco.shadow.map.dispose(); foco.shadow.map = null; } }
    foco.shadow.radius = pf.tipo === THREE.PCFSoftShadowMap ? 5 : 1;
    braseiros.forEach(l => { l.intensity = pf.braseiro; });
    janela.length = 0; ritmo.desde = agoraT; ritmo.ruins = 0; ritmo.bons = 0;
    medir();
  }
  function adaptar(ms) {
    if (document.hidden) { janela.length = 0; return; }
    janela.push(ms); if (janela.length > 90) janela.shift();
    if (janela.length < 90 || agoraT - ritmo.desde < 2) return;
    const ord = janela.slice().sort((a, b) => a - b);
    ritmo.base = Math.min(ritmo.base, Math.max(6, ord[Math.floor(ord.length * 0.1)]));
    const med = janela.reduce((a, b) => a + b, 0) / janela.length;
    if (escolha !== "auto") return;
    const i = NIVEIS.indexOf(nivel);
    if (med > Math.max(20, ritmo.base * 1.3)) {
      if (++ritmo.ruins > 30 && i > 0) { ritmo.travado[nivel] = agoraT; aplicar(NIVEIS[i - 1]); }
    } else ritmo.ruins = 0;
    if (med < ritmo.base * 1.08 && i < 2) {
      const prox = NIVEIS[i + 1];
      if (++ritmo.bons > 480 && !(ritmo.travado[prox] && agoraT - ritmo.travado[prox] < 60)) aplicar(prox);
    } else ritmo.bons = 0;
  }
  const obs = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => medir()) : null;
  if (obs) obs.observe(el);
  function quadro(agora) {
    if (!rodando) return;
    const bruto = agora - ultimo;
    let dt = Math.min(0.05, bruto / 1000); ultimo = agora;
    quadros++; if (quadros > 10) adaptar(bruto);
    agoraT += dt;
    const e = agoraT < pausaAte ? 0 : dt * escala;
    oto.mixer.update(e); jog.mixer.update(e);
    for (let i = tweens.length - 1; i >= 0; i--) { const w = tweens[i]; w.t += e; const k = Math.min(1, w.t / w.dur); w.fn(k); if (k >= 1) { tweens.splice(i, 1); w.r(); } }
    for (let i = efeitos.length - 1; i >= 0; i--) {
      const f = efeitos[i]; f.t += e; const k = f.t / f.dur;
      if (f.tipo === "brilho") { f.m.material.opacity = 1 - ss(k); f.m.position.y += f.subir * e; }
      else if (f.tipo === "faisca") { f.vel.y -= 1.6 * e; f.m.position.addScaledVector(f.vel, e); f.m.material.opacity = 1 - k; }
      else if (f.tipo === "anel") { f.m.rotation.z += f.gira * e; f.m.material.opacity = Math.min(1, f.t * 4) * (f.dur > 1e8 ? 0.55 + 0.25 * Math.sin(agoraT * 3) : 1 - ss(k)); }
      else if (f.tipo === "onda") { f.m.scale.setScalar(0.05 + f.raio * ss(k)); f.m.material.opacity = 0.9 * (1 - k); }
      if (k >= 1) { tirar(f.m); efeitos.splice(i, 1); }
    }
    if (!obs && quadros % 30 === 0) { const r = el.getBoundingClientRect(); if (Math.round(r.width) !== larg || Math.round(r.height) !== alt) medir(); }
    renderer.render(scene, camera);
    requestAnimationFrame(quadro);
  }
  medir();
  (function aquecer() {
    const tmp = [brilho(0xffffff, 0.01, new THREE.Vector3(0, -5, 0), 0.01), anel(0xffffff, 0.01, new THREE.Vector3(0, -5, 0), 0.01).m];
    onda(0xffffff, new THREE.Vector3(0, -5, 0), 0.01, 0.01);
    const esc = new THREE.Mesh(geoEscudo, new THREE.MeshBasicMaterial({ color: CORES.ouro, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    esc.position.set(0, -5, 0); scene.add(esc);
    luzMagia.intensity = 0;
    renderer.compile(scene, camera);
    tirar(esc);
    void tmp;
  })();
  if (escolha !== "auto") aplicar(escolha);
  requestAnimationFrame(quadro);

  return {
    tela, acao, atingido, projetar, configurar,
    lento: () => nivel === "leve" && janela.length >= 90 && janela.reduce((a, b) => a + b, 0) / janela.length > 55,
    qualidade(q) { escolha = q; aplicar(q === "auto" ? "alta" : q); },
    qualidadeAtual: () => escolha === "auto" ? "auto:" + nivel : nivel,
    prender(novo) { if (obs) { obs.disconnect(); obs.observe(novo); } el = novo; novo.appendChild(tela); medir(); },
    tempo(v) { escala = v; },
    base(lado, b) { atores[lado].base = b; },
    ocioso: lado => ocioso(atores[lado]),
    parar() { rodando = false; if (obs) obs.disconnect(); },
  };
}
