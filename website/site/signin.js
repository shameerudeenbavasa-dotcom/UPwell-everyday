// Sign-in page for the Upwell Everyday apps and the iPhone setup.
//
// The apps open signin.html?return=...&state=... in the browser. After signing in, the page sends
// the account (Firebase user id, email and name) back to the app through the return address:
//   http://127.0.0.1:<port>/done   the Mac and Windows apps, which listen on this computer only
//   upwell://signed-in             the Android app
//   site                           this website's iPhone setup (index.html#iphone)
// Any other return address is refused, so the account is never sent anywhere else.
(function () {
  var params = new URLSearchParams(location.search);
  var ret = params.get("return") || "site";
  var state = params.get("state") || "";
  var msg = document.getElementById("msg");

  function say(text, isError) {
    msg.textContent = text;
    msg.className = "msg" + (isError ? " error" : "");
  }

  var allowed = /^http:\/\/127\.0\.0\.1:\d{2,5}\/done$/.test(ret) || ret === "upwell://signed-in" || ret === "site";
  if (!allowed) {
    say("This sign-in link isn't valid. Open Upwell Everyday and sign in from the app.", true);
    document.getElementById("form").hidden = true;
    return;
  }
  var cfg = window.UPWELL_FIREBASE || {};
  if (!cfg.apiKey || !window.firebase) {
    say("Sign-in isn't available yet. Please try again later.", true);
    document.getElementById("form").hidden = true;
    return;
  }
  firebase.initializeApp(cfg);
  var auth = firebase.auth();
  auth.setPersistence(firebase.auth.Auth.Persistence.LOCAL);

  function finish(user) {
    if (ret === "site") {
      location.replace("index.html#iphone");
      return;
    }
    var q = new URLSearchParams({ uid: user.uid, email: user.email || "", name: user.displayName || "", state: state });
    var target = ret + "?" + q.toString();
    document.getElementById("form").hidden = true;
    document.getElementById("lead").textContent = "You're signed in as " + (user.email || user.displayName) + ".";
    say("Returning to the Upwell Everyday app…");
    location.href = target;
    setTimeout(function () {
      var a = document.createElement("a");
      a.href = target; a.textContent = "Back to the Upwell Everyday app"; a.className = "link";
      msg.textContent = "If the app didn't open, tap: "; msg.appendChild(a);
    }, 2500);
  }

  function explain(e) {
    var code = (e && e.code) || "";
    var text = {
      "auth/invalid-email": "That email address doesn't look right.",
      "auth/missing-password": "Please enter a password.",
      "auth/weak-password": "Please use a password of at least 6 characters.",
      "auth/email-already-in-use": "There's already an account with this email. Tap Sign in instead.",
      "auth/invalid-credential": "The email or password is wrong. If you're new, tap Create account.",
      "auth/wrong-password": "The email or password is wrong.",
      "auth/user-not-found": "There's no account with this email yet. Tap Create account.",
      "auth/too-many-requests": "Too many tries. Please wait a few minutes and try again.",
      "auth/popup-blocked": "Your browser blocked the Google window. Allow pop-ups for this site and try again.",
      "auth/popup-closed-by-user": "The Google window was closed before you finished.",
      "auth/network-request-failed": "No internet connection. Please check it and try again."
    }[code];
    say(text || ("Couldn't sign in: " + ((e && e.message) || code)), true);
  }

  document.getElementById("google").addEventListener("click", function () {
    say("Opening Google…");
    var provider = new firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: "select_account" });
    auth.signInWithPopup(provider).then(function (r) { finish(r.user); }, explain);
  });

  var form = document.getElementById("email-form");
  var mode = "signin";
  form.querySelectorAll("button[type=submit]").forEach(function (b) {
    b.addEventListener("click", function () { mode = b.getAttribute("data-mode"); });
  });
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var email = document.getElementById("email").value.trim();
    var password = document.getElementById("password").value;
    say(mode === "create" ? "Creating your account…" : "Signing in…");
    var p = mode === "create"
      ? auth.createUserWithEmailAndPassword(email, password).then(function (r) {
          return r.user.sendEmailVerification().catch(function () {}).then(function () { return r; });
        })
      : auth.signInWithEmailAndPassword(email, password);
    p.then(function (r) { finish(r.user); }, explain);
  });

  document.getElementById("reset").addEventListener("click", function () {
    var email = document.getElementById("email").value.trim();
    if (!email) { say("Type your email above first, then tap Forgot password.", true); return; }
    auth.sendPasswordResetEmail(email).then(function () {
      say("We've sent a link to " + email + " to choose a new password.");
    }, explain);
  });
})();
