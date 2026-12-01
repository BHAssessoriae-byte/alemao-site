// Promoção de Fim de Ano · Alemão Afiação (BH Comunicação)
// Liga sozinha entre as datas do src/config.json (campo "promo"), no horário de Brasília, e desliga sozinha depois.
// O gerador põe as datas no <html data-promo-inicio="AAAA-MM-DD" data-promo-fim="AAAA-MM-DD">.
// Prévia antes da data: acrescente ?promo=1 no endereço (?promo=0 esconde).
// Com a promoção ativa: <html class="promo"> mostra tudo que tem a classe "so-promo" e solta 8 balões (4 de cada lado).
(function () {
  var h = document.documentElement;
  var ini = h.getAttribute("data-promo-inicio"), fim = h.getAttribute("data-promo-fim");
  var q = /[?&]promo=([01])\b/.exec(location.search);
  var hoje;
  try {
    var p = new Intl.DateTimeFormat("en-US", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
    var v = {}; p.forEach(function (x) { v[x.type] = x.value; });
    hoje = v.year + "-" + v.month + "-" + v.day;
  } catch (e) { hoje = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10); }
  var ativa = q ? q[1] === "1" : !!(ini && fim && hoje >= ini && hoje <= fim);
  window.PROMO_ATIVA = ativa;
  if (!ativa) return;
  h.classList.add("promo");

  // 4 balões de cada lado: laranja (verde no tema verde) e preto, subindo devagar e balançando
  var LADO = [
    { x: 0.4, w: 66, d: 17, dl: 0, s: 5.2 },
    { x: 2.9, w: 54, d: 22, dl: -7, s: 6.1 },
    { x: 1.2, w: 60, d: 19, dl: -13, s: 4.6 },
    { x: 3.8, w: 48, d: 24, dl: -3.5, s: 5.7 }
  ];
  function baloes() {
    if (document.querySelector(".baloes")) return;
    var box = document.createElement("div");
    box.className = "baloes"; box.setAttribute("aria-hidden", "true");
    ["esq", "dir"].forEach(function (lado, li) {
      LADO.forEach(function (c, i) {
        var b = document.createElement("span");
        b.className = "balao balao--" + lado + " balao--" + ((i + li) % 2 ? "preto" : "cor");
        b.style.cssText = "--x:" + c.x + "vw;--w:" + c.w + ";--d:" + (c.d + li * 1.3) + "s;--dl:" + (c.dl - li * 4.1) + "s;--s:" + c.s + "s";
        b.appendChild(document.createElement("i"));
        box.appendChild(b);
      });
    });
    document.body.appendChild(box);
  }
  if (document.body) baloes(); else document.addEventListener("DOMContentLoaded", baloes);

  // Vídeo da promoção (.pv): começa sozinho e sem som; X fecha (some até fechar o navegador);
  // toque no vídeo ou no botão liga/desliga o som; barra embaixo mostra o andamento e o que já carregou.
  function videos() {
    var calmo = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    var fechado = false; try { fechado = sessionStorage.getItem("pv-fechado") === "1"; } catch (e) {}
    [].forEach.call(document.querySelectorAll(".pv"), function (box) {
      var v = box.querySelector("video"); if (!v) return;
      if (box.classList.contains("pv--flutua") && fechado) { box.remove(); return; }
      v.muted = true; v.setAttribute("muted", ""); v.src = v.getAttribute("data-src");
      var som = box.querySelector(".pv__som"), barra = box.querySelector(".pv__barra i"), buf = box.querySelector(".pv__barra b");
      function rotulo() {
        box.classList.toggle("pv--som", !v.muted);
        if (som) som.setAttribute("aria-label", v.muted ? som.getAttribute("data-ligar") : som.getAttribute("data-desligar"));
      }
      function alternaSom(ev) { if (ev) ev.stopPropagation(); if (v.paused) v.play(); v.muted = !v.muted; rotulo(); }
      if (som) som.addEventListener("click", alternaSom);
      v.addEventListener("click", function () { if (v.paused) { v.play(); } else alternaSom(); });
      function anda() {
        if (v.duration) {
          if (barra) barra.style.transform = "scaleX(" + (v.currentTime / v.duration) + ")";
          if (buf && v.buffered.length) buf.style.transform = "scaleX(" + (v.buffered.end(v.buffered.length - 1) / v.duration) + ")";
        }
        if (!v.paused) requestAnimationFrame(anda);
      }
      v.addEventListener("play", function () { box.classList.add("pv--tocando"); requestAnimationFrame(anda); });
      v.addEventListener("pause", function () { box.classList.remove("pv--tocando"); });
      v.addEventListener("progress", anda);
      v.addEventListener("waiting", function () { box.classList.add("pv--carregando"); });
      v.addEventListener("playing", function () { box.classList.remove("pv--carregando"); });
      var x = box.querySelector(".pv__fechar");
      if (x) x.addEventListener("click", function () {
        v.pause(); box.classList.remove("pv--vis");
        try { sessionStorage.setItem("pv-fechado", "1"); } catch (e) {}
        setTimeout(function () { box.remove(); }, 400);
      });
      rotulo();
      if (!calmo) { var t = v.play(); if (t && t.catch) t.catch(function () {}); }
      setTimeout(function () { box.classList.add("pv--vis"); }, box.classList.contains("pv--flutua") ? 900 : 0);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", videos); else videos();
})();
