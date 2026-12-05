(function () {
  "use strict";
  if (window.__mufasaLeao) return;
  window.__mufasaLeao = true;

  var doc = document, html = doc.documentElement;
  var OLHOS = [[0.403, 0.452], [0.594, 0.452]];
  var calmo = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
  var leoes = [];
  var mouse = null, ultimoMovimento = 0, pedido = 0;

  var estilo = doc.createElement("style");
  estilo.textContent = [
    "img.mf-leao-cabeca{transform-origin:50% 62%;transition:transform .5s cubic-bezier(.34,1.56,.64,1),filter .3s;",
    "will-change:transform;cursor:pointer}",
    "img.mf-leao-cabeca.mf-leao-feliz{filter:brightness(1.06) saturate(1.1)}",
    "img.mf-leao-cabeca.mf-leao-respira{animation:mfLeaoRespira 3.6s ease-in-out infinite}",
    "@keyframes mfLeaoRespira{0%,100%{transform:rotate(0) scale(1)}30%{transform:rotate(-2.5deg) scale(1.025)}",
    "70%{transform:rotate(2.5deg) scale(1.025)}}",
    "#mf-leao-olhos{position:fixed;inset:0;pointer-events:none;z-index:999990}",
    "#mf-leao-olhos span{position:absolute;border-radius:50%;background:#2B1D10;",
    "box-shadow:0 0 0 1px rgba(255,248,230,.85);transition:transform .18s ease-out,height .09s ease-in,margin .09s ease-in}",
    "#mf-leao-olhos span::after{content:'';position:absolute;width:34%;height:34%;left:18%;top:16%;border-radius:50%;",
    "background:#FFF8E6}",
    "html.mf-a-animacoes img.mf-leao-cabeca{animation:none !important;transition:none !important}"
  ].join("");
  doc.head.appendChild(estilo);

  var camada = doc.createElement("div");
  camada.id = "mf-leao-olhos";
  camada.setAttribute("aria-hidden", "true");
  doc.body.appendChild(camada);

  function quieto() {
    return html.classList.contains("mf-a-animacoes") || (calmo && calmo.matches);
  }

  function limitar(v) {
    return Math.max(-1, Math.min(1, v));
  }

  function procurar() {
    var imagens = doc.querySelectorAll('img[alt="Logo do MUFASA"]');
    for (var i = 0; i < imagens.length; i++) {
      var img = imagens[i];
      if (img.__mfLeao) continue;
      img.__mfLeao = true;
      img.classList.add("mf-leao-cabeca");
      var olhos = [doc.createElement("span"), doc.createElement("span")];
      camada.appendChild(olhos[0]);
      camada.appendChild(olhos[1]);
      var leao = { img: img, olhos: olhos };
      img.addEventListener("mouseenter", function () { this.classList.add("mf-leao-feliz"); });
      img.addEventListener("mouseleave", function () { this.classList.remove("mf-leao-feliz"); });
      img.addEventListener("click", saltar);
      leoes.push(leao);
    }
    leoes = leoes.filter(function (l) {
      if (l.img.isConnected) return true;
      l.olhos.forEach(function (o) { o.remove(); });
      return false;
    });
    agendar();
  }

  function saltar() {
    if (quieto()) return;
    var img = this;
    img.style.transition = "transform .22s cubic-bezier(.34,1.56,.64,1)";
    img.style.transform = "translateY(-12%) scale(1.12) rotate(-6deg)";
    setTimeout(function () {
      img.style.transform = "translateY(0) scale(1) rotate(5deg)";
      setTimeout(function () { img.style.transition = ""; agendar(); }, 230);
    }, 220);
  }

  function agendar() {
    if (!pedido) pedido = requestAnimationFrame(desenhar);
  }

  function desenhar() {
    pedido = 0;
    var agora = Date.now();
    var ocioso = !mouse || agora - ultimoMovimento > 4000;
    leoes.forEach(function (l) {
      var r = l.img.getBoundingClientRect();
      var visivel = r.width > 8 && r.bottom > 0 && r.top < innerHeight;
      var tam = Math.max(3, r.width * 0.095);
      var dx = 0, dy = 0, dist = 0;
      if (mouse && visivel) {
        dx = mouse.x - (r.left + r.width / 2);
        dy = mouse.y - (r.top + r.height * 0.45);
        dist = Math.sqrt(dx * dx + dy * dy);
      }
      var parado = quieto();
      if (!parado && !l.img.style.transition) {
        if (ocioso) {
          l.img.style.transform = "";
          l.img.classList.add("mf-leao-respira");
        } else {
          l.img.classList.remove("mf-leao-respira");
          var ax = limitar(dx / 320), ay = limitar(dy / 320);
          l.img.style.transform = "perspective(260px) rotateY(" + (ax * 18).toFixed(2) + "deg) rotateX(" +
            (-ay * 14).toFixed(2) + "deg) rotate(" + (ax * 6).toFixed(2) + "deg) translate(" +
            (ax * 4).toFixed(2) + "%," + (ay * 3).toFixed(2) + "%)";
        }
      } else if (parado) {
        l.img.style.transform = "";
        l.img.classList.remove("mf-leao-respira");
      }
      var alcance = r.width * 0.026;
      var fator = dist ? Math.min(1, dist / 60) : 0;
      var ox = dist ? dx / dist * alcance * fator : 0;
      var oy = dist ? dy / dist * alcance * fator : 0;
      l.olhos.forEach(function (o, i) {
        if (!visivel) { o.style.display = "none"; return; }
        o.style.display = "block";
        var piscando = l.piscaAte && agora < l.piscaAte;
        o.style.width = tam + "px";
        o.style.height = (piscando ? tam * 0.15 : tam) + "px";
        o.style.left = (r.left + r.width * OLHOS[i][0] - tam / 2) + "px";
        o.style.top = (r.top + r.height * OLHOS[i][1] - tam / 2 + (piscando ? tam * 0.42 : 0)) + "px";
        o.style.transform = parado ? "none" : "translate(" + ox.toFixed(2) + "px," + oy.toFixed(2) + "px)";
      });
    });
  }

  function piscar() {
    if (!quieto()) {
      var agora = Date.now();
      leoes.forEach(function (l) { l.piscaAte = agora + 140; });
      agendar();
      setTimeout(agendar, 160);
    }
    setTimeout(piscar, 2600 + Math.random() * 3800);
  }

  doc.addEventListener("mousemove", function (e) {
    mouse = { x: e.clientX, y: e.clientY };
    ultimoMovimento = Date.now();
    agendar();
  }, { passive: true });
  doc.addEventListener("mouseleave", function () { mouse = null; agendar(); });
  addEventListener("scroll", agendar, { passive: true, capture: true });
  addEventListener("resize", agendar);
  setInterval(agendar, 1000);
  new MutationObserver(procurar).observe(doc.body, { childList: true, subtree: true });
  procurar();
  setTimeout(piscar, 2000);
})();
