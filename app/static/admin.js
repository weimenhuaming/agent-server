/* 后台各页共用导航与样式。包在 IIFE 里，避免与宿主页的变量名冲突。 */
(function () {
  "use strict";

  var STYLE_ID = "admin-common-style";
  var NAV_ID = "admin-nav";

  var CSS = `
    .admin-nav {
      background: #1d1d1f; color: #f5f5f7;
      display: flex; align-items: center; gap: 4px;
      padding: 0 20px; height: 46px;
      font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
      position: sticky; top: 0; z-index: 100;
      flex-wrap: wrap;
    }
    .admin-nav .brand {
      font-size: 14px; font-weight: 600; margin-right: 16px;
      letter-spacing: .3px; color: #fff; text-decoration: none;
    }
    .admin-nav a {
      color: #c7c7cc; text-decoration: none; font-size: 13px;
      padding: 6px 12px; border-radius: 6px; white-space: nowrap;
    }
    .admin-nav a:hover { background: rgba(255,255,255,.08); color: #fff; }
    .admin-nav a.active { background: #0071e3; color: #fff; }

    .admin-sub {
      background: #f5f5f7; border-bottom: 1px solid #e5e5ea;
      padding: 8px 20px; display: flex; gap: 18px;
      font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
      font-size: 13px; position: sticky; top: 46px; z-index: 99;
    }
    .admin-sub a { color: #6e6e73; text-decoration: none; padding: 2px 0; }
    .admin-sub a:hover { color: #0071e3; }

    .pill {
      display: inline-block; font-size: 12px; padding: 2px 10px;
      border-radius: 999px; font-weight: 500;
    }
    .pill.ok    { background: #e3f6e9; color: #1d7a35; }
    .pill.todo  { background: #fff4e0; color: #9a6400; }
    .pill.empty { background: #eeeef2; color: #6e6e73; }
    .pill.error { background: #ffe9e9; color: #c10015; }

    .toast {
      position: fixed; right: 20px; bottom: 20px; z-index: 9999;
      background: #1d1d1f; color: #fff; padding: 12px 18px;
      border-radius: 10px; font-size: 13px; max-width: 420px;
      box-shadow: 0 8px 24px rgba(0,0,0,.2);
      font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
      opacity: 0; transform: translateY(10px);
      transition: opacity .2s, transform .2s;
    }
    .toast.show { opacity: 1; transform: translateY(0); }
    .toast.err { background: #c10015; }
  `;

  function injectStyle() {
    if (document.getElementById(STYLE_ID)) return;
    var el = document.createElement("style");
    el.id = STYLE_ID;
    el.textContent = CSS;
    document.head.appendChild(el);
  }

  // 模块导航
  var MODULES = [
    { href: "/admin", label: "总览" },
    { href: "/static/index.html", label: "对话" },
    { href: "/kb", label: "知识库" }
  ];

  // 知识库页内的分区
  var KB_SECTIONS = [
    { id: "sec-ingest", label: "① 手工录入" },
    { id: "sec-sources", label: "② 建库材料" },
    { id: "sec-mine", label: "③ 对话挖知识" },
    { id: "sec-vector", label: "④ 向量化与双写" },
    { id: "sec-search", label: "⑤ 检索自测" },
    { id: "sec-recent", label: "⑥ 最近入库" }
  ];

  function mountAdminNav(active) {
    injectStyle();
    if (document.getElementById(NAV_ID)) return;

    var nav = document.createElement("nav");
    nav.id = NAV_ID;
    nav.className = "admin-nav";

    var brand = document.createElement("a");
    brand.className = "brand";
    brand.href = "/admin";
    brand.textContent = "MewHelp 后台";
    nav.appendChild(brand);

    MODULES.forEach(function (m) {
      var a = document.createElement("a");
      a.href = m.href;
      a.textContent = m.label;
      if (m.href === active) a.className = "active";
      nav.appendChild(a);
    });

    document.body.insertBefore(nav, document.body.firstChild);

    // 知识库页再加一层分区导航
    if (active === "/kb") {
      var sub = document.createElement("div");
      sub.className = "admin-sub";
      KB_SECTIONS.forEach(function (s) {
        var a = document.createElement("a");
        a.href = "#" + s.id;
        a.textContent = s.label;
        sub.appendChild(a);
      });
      nav.parentNode.insertBefore(sub, nav.nextSibling);
    }
  }

  var toastTimer = null;
  function toast(msg, isError) {
    injectStyle();
    var el = document.getElementById("admin-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "admin-toast";
      el.className = "toast";
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.className = "toast show" + (isError ? " err" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.className = "toast";
    }, 4000);
  }

  function statusPill(status) {
    var map = {
      ok: ["ok", "正常"],
      todo: ["todo", "要干活"],
      empty: ["empty", "没数据"],
      error: ["error", "读数失败"]
    };
    var m = map[status] || ["empty", status];
    return '<span class="pill ' + m[0] + '">' + m[1] + "</span>";
  }

  window.mountAdminNav = mountAdminNav;
  window.adminToast = toast;
  window.adminStatusPill = statusPill;
})();