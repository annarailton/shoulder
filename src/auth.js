import { isOwner, OWNER_EMAIL, PROJECT_ID } from "../functions/owner.js";

export function bindQuizSignIn({ enter, leave }) {
  const dialog = document.querySelector("#quiz-sign-in");
  const message = document.querySelector("#sign-in-status");
  const signIn = document.querySelector("#sign-in");
  const signOut = document.querySelector("#sign-out");
  let owner = null;

  async function getHeaders() {
    if (!owner) throw new Error("Sign in again to continue.");
    return { Authorization: "Bearer " + await owner.getIdToken() };
  }

  function openQuiz() {
    if (dialog.open) dialog.close();
    enter(getHeaders);
  }

  async function initialize() {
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

      sdk.onIdTokenChanged(auth, async user => {
        if (!user) {
          owner = null;
          signOut.hidden = true;
          leave();
          return;
        }
        try {
          const { claims } = await user.getIdTokenResult();
          if (auth.currentUser !== user) return;
          if (!isOwner(claims)) {
            message.textContent = "The quiz is restricted to the owner. Choose another Google account.";
            await sdk.signOut(auth);
            return;
          }
          owner = user;
          signOut.hidden = false;
          if (dialog.open) openQuiz();
        } catch {
          if (auth.currentUser !== user) return;
          owner = null;
          signOut.hidden = true;
          leave();
          message.textContent = "Unable to verify your account. Reload and try again.";
        }
      });

      message.textContent = "";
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

  initialize();
  return () => {
    if (owner) openQuiz();
    else dialog.showModal();
  };
}
