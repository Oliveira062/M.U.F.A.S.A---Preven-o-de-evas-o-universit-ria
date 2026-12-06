(function () {
  "use strict";
  if (window.__mufasaTour) return;
  var doc = document;
  var ativo = null;
  var ultimoNonce = null;

  var estilo = doc.createElement("style");
  estilo.textContent = [
    "#mf-tour{position:fixed;inset:0;z-index:999995;pointer-events:none}",
    "#mf-tour .mf-tour-fundo{position:fixed;inset:0;background:rgba(30,24,18,.55);pointer-events:auto}",
    "#mf-tour .mf-tour-luz{position:fixed;border-radius:14px;box-shadow:0 0 0 9999px rgba(30,24,18,.55),",
    "0 0 0 3px #C99720;transition:all .35s ease;pointer-events:none}",
    "#mf-tour.com-luz .mf-tour-fundo{background:transparent}",
    "#mf-tour .mf-tour-balao{position:fixed;width:min(360px,calc(100vw - 32px));background:#FFFFFF;color:#3D2B1F;",
    "border:1px solid #E6D5AC;border-radius:18px;padding:18px 18px 14px 18px;box-shadow:0 18px 48px rgba(61,43,31,.28);",
    "pointer-events:auto;font-family:Inter,system-ui,sans-serif;transition:top .35s ease,left .35s ease}",
    "#mf-tour .mf-tour-topo{display:flex;gap:12px;align-items:flex-start}",
    "#mf-tour .mf-tour-leao{width:58px;height:58px;flex:none;border-radius:14px;background:#F5EBD3;padding:4px;",
    "box-sizing:border-box;animation:mfTourFala .42s ease-in-out infinite alternate}",
    "#mf-tour .mf-tour-leao.quieto{animation:none}",
    "@keyframes mfTourFala{from{transform:translateY(0) rotate(-2deg) scale(1)}to{transform:translateY(-3px) rotate(2deg) scale(1.04)}}",
    "#mf-tour h2{font-size:16px;line-height:22px;margin:2px 0 4px 0;color:#3D2B1F;font-weight:700}",
    "#mf-tour p{font-size:14px;line-height:21px;margin:0;color:#6B5432;min-height:42px}",
    "#mf-tour .mf-tour-pe{display:flex;align-items:center;justify-content:space-between;margin-top:14px;gap:8px}",
    "#mf-tour .mf-tour-pontos{display:flex;gap:6px}",
    "#mf-tour .mf-tour-pontos i{width:7px;height:7px;border-radius:50%;background:#E6D5AC}",
    "#mf-tour .mf-tour-pontos i.at{background:#C99720;width:18px;border-radius:999px}",
    "#mf-tour button{font:600 13px Inter,system-ui,sans-serif;border-radius:10px;padding:8px 14px;cursor:pointer;",
    "min-height:38px}",
    "#mf-tour .mf-tour-pular{background:transparent;border:none;color:#6B5432}",
    "#mf-tour .mf-tour-prox{background:#C99720;border:1px solid #C99720;color:#3D2B1F}",
    "#mf-tour button:focus-visible{outline:3px solid #8C6410;outline-offset:2px}",
    "#mf-tour .mf-tour-seta{position:absolute;width:14px;height:14px;background:#FFFFFF;border:1px solid #E6D5AC;",
    "transform:rotate(45deg)}",
    "html.mf-tema-escuro #mf-tour .mf-tour-balao,html.mf-tema-escuro #mf-tour .mf-tour-seta{background:#2A221A;",
    "border-color:#4A3D2C}",
    "html.mf-tema-escuro #mf-tour h2{color:#F5EBD3}html.mf-tema-escuro #mf-tour p{color:#D9C7A0}",
    "html.mf-tema-escuro #mf-tour .mf-tour-pular{color:#D9C7A0}",
    "@media (prefers-reduced-motion: reduce){#mf-tour .mf-tour-leao{animation:none}}"
  ].join("");
  doc.head.appendChild(estilo);

  function visivel(el) {
    if (!el) return false;
    var r = el.getBoundingClientRect();
    return r.width > 4 && r.height > 4 && r.right > 0 && r.left < window.innerWidth && r.top < window.innerHeight;
  }

  function alvo(seletor) {
    if (!seletor) return null;
    var lista = doc.querySelectorAll(seletor);
    for (var i = 0; i < lista.length; i++) {
      if (visivel(lista[i])) return lista[i];
    }
    return null;
  }

  function fechar(concluido) {
    if (!ativo) return;
    if (ativo.chave) {
      try { window.localStorage.setItem(ativo.chave, concluido ? "visto" : "pulado"); } catch (e) {}
    }
    if (ativo.raiz && ativo.raiz.parentNode) ativo.raiz.parentNode.removeChild(ativo.raiz);
    doc.removeEventListener("keydown", ativo.teclas, true);
    window.removeEventListener("resize", ativo.reposicionar);
    clearInterval(ativo.digitando);
    ativo = null;
  }

  function digitar(p, texto, leao) {
    clearInterval(ativo.digitando);
    var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (quieto || doc.documentElement.classList.contains("mf-a-animacoes")) {
      p.textContent = texto;
      leao.classList.add("quieto");
      return;
    }
    leao.classList.remove("quieto");
    var i = 0;
    p.textContent = "";
    ativo.digitando = setInterval(function () {
      i += 2;
      p.textContent = texto.slice(0, i);
      if (i >= texto.length) {
        clearInterval(ativo.digitando);
        leao.classList.add("quieto");
      }
    }, 18);
  }

  function posicionar() {
    if (!ativo) return;
    var passo = ativo.passos[ativo.atual];
    var el = alvo(passo.alvo);
    var luz = ativo.luz, balao = ativo.balao, seta = ativo.seta;
    var largura = balao.offsetWidth || 340, altura = balao.offsetHeight || 190;
    var vw = window.innerWidth, vh = window.innerHeight;
    if (!el) {
      ativo.raiz.classList.remove("com-luz");
      luz.style.display = "none";
      seta.style.display = "none";
      balao.style.left = Math.max(16, (vw - largura) / 2) + "px";
      balao.style.top = Math.max(16, (vh - altura) / 2) + "px";
      return;
    }
    var r = el.getBoundingClientRect();
    ativo.raiz.classList.add("com-luz");
    luz.style.display = "block";
    luz.style.left = (r.left - 6) + "px";
    luz.style.top = (r.top - 6) + "px";
    luz.style.width = (r.width + 12) + "px";
    luz.style.height = (r.height + 12) + "px";
    seta.style.display = "block";
    var esquerda, topo;
    if (r.right + largura + 28 < vw && r.left < vw / 2) {
      esquerda = r.right + 20;
      topo = Math.min(Math.max(16, r.top + r.height / 2 - 40), vh - altura - 16);
      seta.style.left = "-8px";
      seta.style.top = Math.max(18, Math.min(altura - 30, r.top + r.height / 2 - topo - 7)) + "px";
      seta.style.borderWidth = "0 0 1px 1px";
      seta.style.borderStyle = "solid";
    } else {
      esquerda = Math.min(Math.max(16, r.left + r.width / 2 - largura + 40), vw - largura - 16);
      topo = r.bottom + 18;
      if (topo + altura > vh - 16) topo = Math.max(16, r.top - altura - 18);
      seta.style.top = topo > r.bottom ? "-8px" : (altura - 7) + "px";
      seta.style.left = Math.max(18, Math.min(largura - 30, r.left + r.width / 2 - esquerda - 7)) + "px";
      seta.style.borderWidth = topo > r.bottom ? "1px 0 0 1px" : "0 1px 1px 0";
      seta.style.borderStyle = "solid";
    }
    balao.style.left = esquerda + "px";
    balao.style.top = topo + "px";
  }

  function mostrar(indice) {
    ativo.atual = indice;
    var passo = ativo.passos[indice];
    var ultimo = indice === ativo.passos.length - 1;
    ativo.titulo.textContent = passo.titulo;
    ativo.botao.textContent = ultimo ? "Começar a usar" : "Próximo";
    ativo.pontos.innerHTML = ativo.passos.map(function (_, i) {
      return "<i class='" + (i === indice ? "at" : "") + "'></i>";
    }).join("");
    ativo.contador.textContent = "Passo " + (indice + 1) + " de " + ativo.passos.length;
    digitar(ativo.texto, passo.texto, ativo.leao);
    posicionar();
    setTimeout(posicionar, 60);
    ativo.botao.focus();
  }

  function iniciar(cfg) {
    if (!cfg || !cfg.passos || !cfg.passos.length) return;
    var chave = "mufasa_tour_v1_" + (cfg.perfil || "geral");
    var forcar = cfg.nonce && cfg.nonce !== ultimoNonce;
    if (cfg.nonce) ultimoNonce = cfg.nonce;
    if (ativo) return;
    if (!forcar) {
      try { if (window.localStorage.getItem(chave)) return; } catch (e) { return; }
    }
    var tentativas = 0;
    (function esperar() {
      var prontos = cfg.passos.filter(function (p) { return !p.alvo || alvo(p.alvo); });
      if (prontos.length < cfg.passos.length && tentativas++ < 25) {
        setTimeout(esperar, 200);
        return;
      }
      if (!prontos.length) return;
      montar(chave, prontos, cfg.logo);
    })();
  }

  function montar(chave, passos, logo) {
    var raiz = doc.createElement("div");
    raiz.id = "mf-tour";
    raiz.innerHTML = "<div class='mf-tour-fundo'></div><div class='mf-tour-luz'></div>" +
      "<div class='mf-tour-balao' role='dialog' aria-modal='true' aria-labelledby='mf-tour-t' aria-describedby='mf-tour-p'>" +
      "<span class='mf-tour-seta'></span><div class='mf-tour-topo'><img class='mf-tour-leao' alt='' src='" + logo + "'>" +
      "<div><h2 id='mf-tour-t'></h2><p id='mf-tour-p' aria-live='polite'></p></div></div>" +
      "<div class='mf-tour-pe'><button type='button' class='mf-tour-pular'>Pular tour</button>" +
      "<span class='mf-tour-pontos' aria-hidden='true'></span><span class='mf-tour-cont' style='position:absolute;" +
      "width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)'></span>" +
      "<button type='button' class='mf-tour-prox'></button></div></div>";
    doc.body.appendChild(raiz);
    ativo = {
      chave: chave, passos: passos, atual: 0, raiz: raiz,
      luz: raiz.querySelector(".mf-tour-luz"), balao: raiz.querySelector(".mf-tour-balao"),
      seta: raiz.querySelector(".mf-tour-seta"), titulo: raiz.querySelector("h2"), texto: raiz.querySelector("p"),
      leao: raiz.querySelector(".mf-tour-leao"), botao: raiz.querySelector(".mf-tour-prox"),
      pontos: raiz.querySelector(".mf-tour-pontos"), contador: raiz.querySelector(".mf-tour-cont")
    };
    ativo.botao.addEventListener("click", function () {
      if (ativo.atual >= ativo.passos.length - 1) fechar(true); else mostrar(ativo.atual + 1);
    });
    raiz.querySelector(".mf-tour-pular").addEventListener("click", function () { fechar(false); });
    ativo.teclas = function (ev) {
      if (!ativo) return;
      if (ev.key === "Escape") { ev.preventDefault(); fechar(false); }
      if (ev.key === "ArrowRight") { ev.preventDefault(); ativo.botao.click(); }
      if (ev.key === "ArrowLeft" && ativo.atual > 0) { ev.preventDefault(); mostrar(ativo.atual - 1); }
      if (ev.key === "Tab") {
        var focos = [raiz.querySelector(".mf-tour-pular"), ativo.botao];
        var i = focos.indexOf(doc.activeElement);
        ev.preventDefault();
        focos[(i + (ev.shiftKey ? 1 : 1)) % 2].focus();
      }
    };
    doc.addEventListener("keydown", ativo.teclas, true);
    ativo.reposicionar = function () { posicionar(); };
    window.addEventListener("resize", ativo.reposicionar);
    mostrar(0);
  }

  window.__mufasaTour = { iniciar: iniciar, fechar: fechar };
})();
