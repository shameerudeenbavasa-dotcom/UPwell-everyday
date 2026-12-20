// Upwell Everyday website: small enhancements. The page works without this file.
(function () {
  var REPO = "shameerudeenbavasa-dotcom/UPwell-everyday";

  // Show today's real wallpapers. Keep the bundled sample if the live image can't load.
  document.querySelectorAll("img[data-live]").forEach(function (img) {
    var live = new Image();
    live.onload = function () { img.src = live.src; };
    live.src = img.getAttribute("data-live") + "?d=" + new Date().toISOString().slice(0, 10);
  });

  // Highlight the download that fits this device.
  var ua = navigator.userAgent || "";
  var os = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? "ios"
    : /Android/.test(ua) ? "android"
    : /Windows/.test(ua) ? "windows"
    : /Macintosh|Mac OS X/.test(ua) ? "mac" : "";
  if (os) {
    var match = document.querySelectorAll('.dl[data-os="' + os + '"]');
    match.forEach(function (el) { el.classList.add("recommended"); });
    var hero = document.getElementById("hero-download");
    var label = { ios: "Set up on iPhone", android: "Download for Android", windows: "Download for Windows", mac: "Download for Mac" }[os];
    if (hero && label) hero.textContent = label;
    if (hero && os === "ios") hero.setAttribute("href", "#iphone");
  }

  // Show the latest version number and file sizes.
  function mb(bytes) { return (bytes / 1048576).toFixed(1) + " MB"; }
  fetch("https://api.github.com/repos/" + REPO + "/releases/latest", { headers: { Accept: "application/vnd.github+json" } })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (rel) {
      if (!rel || !rel.tag_name) return;
      var version = rel.tag_name.replace(/^v/, "");
      var date = rel.published_at ? new Date(rel.published_at).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" }) : "";
      var line = "Version " + version + (date ? ", released " + date : "") + ". Every link below always gives you the latest version.";
      var rl = document.getElementById("release-line");
      if (rl) rl.textContent = line;
      var hv = document.getElementById("hero-version");
      if (hv) hv.textContent = "Version " + version + " for Windows, Mac and Android. Free.";
      (rel.assets || []).forEach(function (a) {
        document.querySelectorAll('[data-asset="' + a.name + '"]').forEach(function (el) { el.textContent = mb(a.size); });
      });
    })
    .catch(function () {});

  // Copy buttons for the iPhone links.
  document.querySelectorAll("button.copy").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = document.getElementById(btn.getAttribute("data-copy")).textContent.trim();
      var done = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = "Copy link"; }, 1800); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { window.prompt("Copy this link:", text); });
      } else {
        window.prompt("Copy this link:", text);
      }
    });
  });

  // iPhone links: once sign-in is set up (firebase-config.js filled in), only signed-in visitors see them.
  var cfg = window.UPWELL_FIREBASE || {};
  if (cfg.apiKey) {
    var gated = document.querySelectorAll("[data-needs-signin]");
    gated.forEach(function (el) { el.hidden = true; });
    var load = function (src) {
      return new Promise(function (ok, fail) {
        var s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = fail;
        document.head.appendChild(s);
      });
    };
    var sdk = "https://www.gstatic.com/firebasejs/10.14.1/";
    load(sdk + "firebase-app-compat.js").then(function () { return load(sdk + "firebase-auth-compat.js"); })
      .then(function () {
        firebase.initializeApp(cfg);
        firebase.auth().onAuthStateChanged(function (user) {
          gated.forEach(function (el) { el.hidden = !user; });
          document.getElementById("iphone-gate").hidden = !!user;
          var who = document.getElementById("iphone-user");
          who.hidden = !user;
          if (user) who.textContent = "Signed in as " + (user.email || user.displayName) + ".";
        });
      })
      .catch(function () { gated.forEach(function (el) { el.hidden = false; }); });
  }

  var y = document.getElementById("year");
  if (y) y.textContent = String(new Date().getFullYear());
})();
