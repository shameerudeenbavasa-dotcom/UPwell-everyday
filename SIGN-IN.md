# Signing in to Upwell Everyday

The apps need people to sign in once, with a Google account or any email address, so you can
see who uses Upwell Everyday. The accounts are kept by **Google Firebase Authentication**
(free for this use). You see them in the Firebase console under **Authentication → Users**:
email, sign-in method, when they signed up and when they last signed in.

## How it works

Every app signs in through one page on the website, `signin.html`:

- **Android:** the app opens the page in the browser. After signing in, the page sends the person
  back to the app (`upwell://signed-in`), which saves the account and sets the first wallpaper.
- **Mac and Windows:** the app opens the page in the browser and waits for it to send the
  account back to a one-off address on the same computer (`http://127.0.0.1:<port>/done`).
- **iPhone** has no app, so iPhone users don't sign in. The website itself never asks anyone
  to sign in: anyone can read about Upwell, download the apps and copy the iPhone links.

Until someone signs in, the apps don't change the wallpaper: Android shows a "Sign in" screen
and a daily reminder, and the Mac and Windows apps open the sign-in page at their next run.
`upwell_everyday.py --sign-out` signs a computer out.

The page sends nothing but the Firebase user id, email and name, and only to those two
places; any other return address is refused. The website's [privacy policy](website/site/privacy.html)
says what is kept and why.

## Set up Firebase (once, about 10 minutes)

1. Open https://console.firebase.google.com with the Google account that should own the users
   list, and click **Create a project**. Name it `Upwell Everyday`. Google Analytics isn't needed.
2. **Build → Authentication → Get started**, then on the **Sign-in method** tab:
   - **Google:** turn it on, pick your email as the support email, **Save**.
   - **Email/Password:** turn on the first switch (Email/Password), **Save**.
3. **Authentication → Settings → Authorized domains → Add domain:** `upwelltoday.duckdns.org`.
4. **Project settings** (the gear icon) **→ General → Your apps →** the **`</>`** (Web) button.
   Name it `Upwell website`, leave Firebase Hosting off, **Register app**. Firebase shows a
   `firebaseConfig` block with `apiKey`, `authDomain`, `projectId` and `appId`.
5. Put those four values into [`website/site/firebase-config.js`](website/site/firebase-config.js).
   They aren't secret: Firebase puts them in every web page that signs in with it.
6. Optional but recommended: **Authentication → Templates** to set the sender name of the
   "verify your email" and "reset your password" emails to `Upwell Everyday`.

Then deploy the website (see [website/HOSTING.md](website/HOSTING.md)) and release new app
versions. Release the apps **only after** the sign-in page works at
https://upwelltoday.duckdns.org/signin.html, because the new versions don't set a wallpaper
until the person signs in.

## Deleting someone's account

Firebase console → **Authentication → Users**, find the email, **⋮ → Delete account**.
The privacy policy promises this within 30 days of a request.
