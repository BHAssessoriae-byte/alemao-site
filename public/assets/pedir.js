// /pedir/?p=<id do produto>: monta a mensagem do WhatsApp com o preço ATUAL e abre o WhatsApp.
// Os links do catálogo em PDF passam por aqui. Assim, mesmo um PDF guardado no celular sempre manda o preço de hoje.
(function () {
  var UI = JSON.parse(document.getElementById("ui").textContent);
  var q = new URLSearchParams(location.search), id = q.get("p");
  var fmt = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] != null ? o[k] : ""; }); };
  var brl = function (v) { return UI.idioma === "en" ? "R$ " + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" }); };
  var cent = function (v) { return Math.round(v * 100) / 100; };
  function hojeSP() {
    try { var p = new Intl.DateTimeFormat("en-US", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date()), v = {};
      p.forEach(function (x) { v[x.type] = x.value; }); return v.year + "-" + v.month + "-" + v.day; } catch (e) { return new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10); }
  }
  function abre(texto) {
    var url = "https://wa.me/" + UI.whatsapp + "?text=" + encodeURIComponent(texto);
    var a = document.getElementById("ir"); if (a) a.href = url;
    location.replace(url);
  }
  fetch(UI.dados, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (D) {
    var p = (D.produtos || []).filter(function (x) { return x.id === id; })[0];
    if (!p) return abre(UI.msgGeral);
    var modelo = p.tipo === "maquina" ? UI.msgMaquina : p.tipo === "equipamento" ? UI.msgEquip : UI.msgPeca;
    var texto = fmt(modelo, { nome: p.nome, preco: brl(p.preco) });
    var PR = D.promo, h = hojeSP();
    if (PR && h >= PR.inicio && h <= PR.fim) {
      var pix = brl(cent(p.preco * (1 - PR.pixDesconto / 100)));
      texto += "\n" + fmt(p.tipo === "maquina" ? UI.promoMsg : UI.promoMsgPix, { pix: pix, n: PR.parcelas });
    }
    abre(texto);
  }).catch(function () { abre(UI.msgGeral); });
})();
