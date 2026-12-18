/* Giro 360° · Alemão Afiação
   Visualizador de fotos em vários ângulos: arraste (dedo ou mouse) para girar a máquina, troque a cor, use as setas.
   Dados: /catalogo/img/ang/giro.json  →  { "<produto>": { "laranja": ["url", ...], "verde": [...], "preto": [...] } }
   Botões que abrem: qualquer elemento com data-giro="<produto>" (e opcional data-giro-cor="Laranja|Verde"). */
(() => {
  "use strict";
  const html = document.documentElement;
  const lang = (html.lang || "pt").slice(0, 2);
  const TXT = {
    pt: { abrir: "Girar 360°", dica: "Arraste para girar", fechar: "Fechar", ant: "Ângulo anterior", prox: "Próximo ângulo", angulo: "Ângulo {n} de {t}", Laranja: "Laranja", Verde: "Verde", Preto: "Preto", cor: "Cor" },
    en: { abrir: "Spin 360°", dica: "Drag to spin", fechar: "Close", ant: "Previous angle", prox: "Next angle", angulo: "Angle {n} of {t}", Laranja: "Orange", Verde: "Green", Preto: "Black", cor: "Color" },
    es: { abrir: "Girar 360°", dica: "Arrastra para girar", fechar: "Cerrar", ant: "Ángulo anterior", prox: "Siguiente ángulo", angulo: "Ángulo {n} de {t}", Laranja: "Naranja", Verde: "Verde", Preto: "Negro", cor: "Color" },
  }[lang] || {};
  const COR_HEX = { laranja: "#F47A1F", verde: "#7FD400", preto: "#1a1a1a", cinza: "#8a8f94" };
  const reduz = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  let dados = null, pedido = null;
  const carrega = () => pedido || (pedido = fetch("/catalogo/img/ang/giro.json", { cache: "no-cache" })
    .then(r => r.ok ? r.json() : {}).catch(() => ({})).then(j => (dados = j)));

  /* ---------- janela ---------- */
  let el, palco, imgs = [], idx = 0, prod = null, cor = null, nome = "", auto = null, ultimoFoco = null;
  function monta() {
    el = document.createElement("div");
    el.className = "giro"; el.setAttribute("role", "dialog"); el.setAttribute("aria-modal", "true"); el.hidden = true;
    el.innerHTML = `
      <div class="giro__fundo" data-fecha></div>
      <div class="giro__caixa">
        <div class="giro__topo"><b class="giro__nome"></b><button type="button" class="giro__x" data-fecha aria-label="${TXT.fechar}">✕</button></div>
        <div class="giro__palco" tabindex="0" aria-roledescription="360"><div class="giro__fotos"></div>
          <div class="giro__dica"><span class="giro__mao" aria-hidden="true">⟷</span>${TXT.dica}</div>
          <button type="button" class="giro__seta giro__seta--ant" aria-label="${TXT.ant}">‹</button>
          <button type="button" class="giro__seta giro__seta--prox" aria-label="${TXT.prox}">›</button>
        </div>
        <div class="giro__barra"><div class="giro__pontos" role="tablist"></div><div class="giro__cores" role="group" aria-label="${TXT.cor}"></div></div>
        <p class="giro__status" aria-live="polite"></p>
      </div>`;
    document.body.appendChild(el);
    palco = el.querySelector(".giro__palco");
    el.querySelectorAll("[data-fecha]").forEach(b => b.addEventListener("click", fecha));
    el.querySelector(".giro__seta--ant").addEventListener("click", () => { para(); vai(idx - 1); });
    el.querySelector(".giro__seta--prox").addEventListener("click", () => { para(); vai(idx + 1); });
    el.addEventListener("keydown", e => {
      if (e.key === "Escape") fecha();
      else if (e.key === "ArrowLeft") { para(); vai(idx - 1); }
      else if (e.key === "ArrowRight") { para(); vai(idx + 1); }
      else if (e.key === "Tab") prende(e);
    });
    arrasta();
  }
  function prende(e) {
    const f = [...el.querySelectorAll("button, [tabindex='0']")].filter(x => !x.hidden && x.offsetParent);
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  }

  /* ---------- arrastar para girar ---------- */
  function arrasta() {
    let x0 = null, i0 = 0, moveu = false, larg = 1;
    const passo = () => Math.max(40, Math.min(110, larg / (imgs.length * 1.2 || 1)));
    palco.addEventListener("pointerdown", e => {
      if (e.target.closest(".giro__seta")) return;
      para(); x0 = e.clientX; i0 = idx; moveu = false; larg = palco.clientWidth;
      palco.setPointerCapture(e.pointerId); palco.classList.add("arrastando");
    });
    palco.addEventListener("pointermove", e => {
      if (x0 === null) return;
      const dx = e.clientX - x0, n = Math.round(-dx / passo());
      if (Math.abs(dx) > 4) moveu = true;
      const fotos = el.querySelector(".giro__fotos");
      fotos.style.setProperty("--incl", `${Math.max(-14, Math.min(14, dx / 18))}deg`);
      if (i0 + n !== idx) vai(i0 + n, true);
    });
    const solta = () => {
      if (x0 === null) return;
      x0 = null; palco.classList.remove("arrastando");
      el.querySelector(".giro__fotos").style.setProperty("--incl", "0deg");
      if (moveu) el.querySelector(".giro__dica").classList.add("some");
    };
    palco.addEventListener("pointerup", solta); palco.addEventListener("pointercancel", solta);
    palco.addEventListener("wheel", e => { if (Math.abs(e.deltaX) > Math.abs(e.deltaY) && Math.abs(e.deltaX) > 20) { e.preventDefault(); para(); vai(idx + (e.deltaX > 0 ? 1 : -1)); } }, { passive: false });
  }

  /* ---------- troca de ângulo ---------- */
  function vai(n, rapido) {
    if (!imgs.length) return;
    const t = imgs.length; n = ((n % t) + t) % t;
    imgs.forEach((im, i) => im.classList.toggle("on", i === n));
    imgs.forEach(im => im.classList.toggle("rapido", !!rapido));
    idx = n;
    el.querySelectorAll(".giro__pontos button").forEach((b, i) => b.setAttribute("aria-selected", i === n));
    el.querySelector(".giro__status").textContent = TXT.angulo.replace("{n}", n + 1).replace("{t}", t);
  }
  function para() { if (auto) { clearInterval(auto); auto = null; } }
  function rodaSozinho() {
    para(); if (reduz || imgs.length < 2) return;
    let voltas = 0;
    auto = setInterval(() => { vai(idx + 1); if (idx === 0 && ++voltas >= 1) para(); }, 1100);
  }

  function mostra(corNova) {
    cor = corNova;
    const lista = dados[prod][cor] || [];
    const fotos = el.querySelector(".giro__fotos");
    fotos.innerHTML = "";
    imgs = lista.map((src, i) => {
      const im = new Image(); im.decoding = "async"; im.alt = `${nome} · ${TXT.angulo.replace("{n}", i + 1).replace("{t}", lista.length)}`;
      im.draggable = false; im.src = src; fotos.appendChild(im); return im;
    });
    const pontos = el.querySelector(".giro__pontos");
    pontos.innerHTML = lista.map((src, i) => `<button type="button" role="tab" aria-label="${TXT.angulo.replace("{n}", i + 1).replace("{t}", lista.length)}"><img src="${src}" alt="" loading="lazy"></button>`).join("");
    pontos.querySelectorAll("button").forEach((b, i) => b.addEventListener("click", () => { para(); vai(i); }));
    el.querySelectorAll(".giro__cores button").forEach(b => b.setAttribute("aria-pressed", b.dataset.cor === cor));
    vai(Math.min(idx, imgs.length - 1));
    const um = lista.length < 2;
    el.querySelectorAll(".giro__seta, .giro__dica").forEach(x => x.hidden = um);
  }

  async function abre(produto, corPedida, nomeProd, origem) {
    await carrega();
    if (!dados || !dados[produto]) return false;
    if (!el) monta();
    prod = produto; nome = nomeProd || ""; idx = 0; ultimoFoco = origem || document.activeElement;
    el.querySelector(".giro__nome").textContent = nome;
    el.setAttribute("aria-label", `${nome} · 360°`);
    const cores = Object.keys(dados[produto]);
    const alvo = (corPedida || "").toLowerCase();
    const corIni = cores.includes(alvo) ? alvo : cores[0];
    const caixaCores = el.querySelector(".giro__cores");
    caixaCores.innerHTML = cores.length > 1 ? cores.map(c => `<button type="button" data-cor="${c}" aria-pressed="false" title="${TXT[cap(c)] || c}" aria-label="${TXT[cap(c)] || c}" style="--c:${COR_HEX[c] || "#999"}"></button>`).join("") : "";
    caixaCores.querySelectorAll("button").forEach(b => b.addEventListener("click", () => { para(); mostra(b.dataset.cor); }));
    mostra(corIni);
    el.querySelector(".giro__dica").classList.remove("some");
    el.hidden = false; html.classList.add("giro-aberto");
    requestAnimationFrame(() => el.classList.add("aberto"));
    palco.focus({ preventScroll: true });
    setTimeout(rodaSozinho, 900);
    return true;
  }
  function fecha() {
    para(); el.classList.remove("aberto"); html.classList.remove("giro-aberto");
    setTimeout(() => { el.hidden = true; }, reduz ? 0 : 250);
    if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus({ preventScroll: true });
  }

  /* ---------- botões nos cartões ---------- */
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-giro]");
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    const card = b.closest("[data-cor]");
    const corAtual = b.dataset.giroCor || (card && card.dataset.cor) || "";
    abre(b.dataset.giro, corAtual, b.dataset.giroNome || "", b);
  }, true);

  // pré-carrega a lista quando um botão aparece na tela (para abrir rápido)
  const algum = document.querySelector("[data-giro]");
  if (algum && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) { carrega(); io.disconnect(); } });
    document.querySelectorAll("[data-giro]").forEach(x => io.observe(x));
  }
  window.Giro360 = { abre, texto: TXT };
})();
