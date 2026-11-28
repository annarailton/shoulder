import { isOwner, OWNER_EMAIL, PROJECT_ID } from "../functions/owner.js";

export async function authenticate(openAtlas) {
  const panel = document.querySelector("#sign-in-panel");
  const message = document.querySelector("#sign-in-status");
  const signIn = document.querySelector("#sign-in");
  const signOut = document.querySelector("#sign-out");
  const main = document.querySelector("main");
  const actions = document.querySelector(".mast-actions");
  panel.hidden = false;

  try {
    const [{ initializeApp }, sdk, response] = await Promise.all([
      import("https://www.gstatic.com/firebasejs/12.19.0/firebase-app.js"),
      import("https://www.gstatic.com/firebasejs/12.19.0/firebase-auth.js"),
      fetch("/__/firebase/init.json"),
    ]);
    if (!response.ok) throw new Error("Firebase configuration is unavailable.");
    const config = await response.json();
    if (config.projectId !== PROJECT_ID) throw new Error("Unexpected Firebase project.");
    const auth = sdk.getAuth(initializeApp(config));
    await sdk.setPersistence(auth, sdk.browserLocalPersistence);
    const provider = new sdk.GoogleAuthProvider();
    provider.setCustomParameters({ login_hint: OWNER_EMAIL, prompt: "select_account" });
    let started = false;

    async function getHeaders() {
      const user = auth.currentUser;
      if (!user) throw new Error("Sign in again to continue.");
      return { Authorization: "Bearer " + await user.getIdToken() };
    }

    sdk.onIdTokenChanged(auth, async user => {
      if (!user) {
        if (started) {
          actions.hidden = true;
          main.hidden = true;
          location.reload();
        }
        return;
      }
      try {
        const { claims } = await user.getIdTokenResult();
        if (auth.currentUser !== user) return;
        if (!isOwner(claims)) {
          message.textContent = "Access is restricted to the owner. Choose another Google account.";
          await sdk.signOut(auth);
          return;
        }
        if (started) return;
        started = true;
        panel.hidden = true;
        actions.hidden = false;
        main.hidden = false;
        signOut.hidden = false;
        openAtlas({ getHeaders });
      } catch {
        actions.hidden = true;
        main.hidden = true;
        panel.hidden = false;
        message.textContent = "Unable to verify your account. Reload and try again.";
      }
    });

    signIn.disabled = false;
    signIn.onclick = async () => {
      signIn.disabled = true;
      message.textContent = "";
      try {
        await sdk.signInWithPopup(auth, provider);
      } catch (error) {
        message.textContent = error.code === "auth/popup-blocked"
          ? "Allow the Google sign-in popup, then try again."
          : "Google sign-in did not complete. Try again.";
      } finally {
        signIn.disabled = false;
      }
    };
    signOut.onclick = () => sdk.signOut(auth);
  } catch {
    message.textContent = "Sign-in is unavailable. Reload and try again.";
  }
}
