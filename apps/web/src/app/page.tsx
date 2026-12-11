import { Suspense } from "react";
import { connection } from "next/server";
async function isApiHealthy(): Promise<boolean> {
  try {
     const apiUrl = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";
    const response = await fetch(`${apiUrl}/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(3000),
    });

    if (!response.ok) return false;

    const data: unknown = await response.json();

    return (
      typeof data === "object" &&
      data !== null &&
      "status" in data &&
      data.status === "ok"
    );
  } catch {
    return false;
  }
}

async function ApiStatus() {
  await connection();
  const apiHealthy = await isApiHealthy();

  return <p>{apiHealthy ? "API reachable" : "API unavailable"}</p>;
}

export default function Home() {
  return (
    <main style={{ padding: "2rem", display: "grid", gap: "1rem" }}>
      <h1>LifeOS</h1>
      <h2>System status</h2>
      <Suspense fallback={<p>Checking API...</p>}>
        <ApiStatus />
      </Suspense>
    </main>
  );
}