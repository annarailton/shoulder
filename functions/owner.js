export const OWNER_EMAIL = "anna.railton@gmail.com";
export const PROJECT_ID = "shoulder-atlas-railton";

export function isOwner(claims) {
  return claims?.email === OWNER_EMAIL
    && claims.email_verified === true
    && claims.firebase?.sign_in_provider === "google.com";
}
