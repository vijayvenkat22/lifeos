import { UserManager, WebStorageStateStore } from "oidc-client-ts";

export function createCognitoManager() {
  if (typeof window === "undefined") {
    throw new Error("Cognito authentication must run in the browser");
  }

  return new UserManager({
    authority:
      "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_vLQlKiYkr",
    client_id: "aobo50h3vuvcideqhvdpalpjt",
    redirect_uri: "http://localhost:3000/auth/callback",
    post_logout_redirect_uri: "http://localhost:3000/",
    response_type: "code",
    scope: "openid email phone",
    automaticSilentRenew: true,
    userStore: new WebStorageStateStore({ store: window.sessionStorage }),
  });
}