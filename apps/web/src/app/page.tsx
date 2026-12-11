"use client";

import { useEffect, useState } from "react";
import type { User } from "oidc-client-ts";
import { createCognitoManager } from "@/lib/cognito";

export default function Home() {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    createCognitoManager()
      .getUser()
      .then(setUser)
      .catch(() => setUser(null));
  }, []);

  async function callMe() {
    if (!user) return;

    const response = await fetch("http://localhost:8000/api/v1/me", {
      headers: { Authorization: `Bearer ${user.access_token}` },
    });

    alert(JSON.stringify(await response.json(), null, 2));
  }

  async function logout() {
    const manager = createCognitoManager();
    await manager.removeUser();

    const logoutUrl = new URL(
      "https://us-east-1vlqlkiykr.auth.us-east-1.amazoncognito.com/logout",
    );
    logoutUrl.searchParams.set("client_id", "aobo50h3vuvcideqhvdpalpjt");
    logoutUrl.searchParams.set("logout_uri", "http://localhost:3000/");
    window.location.assign(logoutUrl.toString());
  }

  return (
    <main style={{ padding: "2rem", display: "grid", gap: "1rem" }}>
      <h1>LifeOS</h1>
      {user ? (
        <>
          <p>Signed in as {user.profile.email ?? user.profile.sub}</p>
          <button onClick={callMe}>Call protected API</button>
          <button onClick={logout}>Sign out</button>
        </>
      ) : (
        <button onClick={() => createCognitoManager().signinRedirect()}>
          Sign in
        </button>
      )}
    </main>
  );
}