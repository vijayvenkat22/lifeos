"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { createCognitoManager } from "@/lib/cognito";

export default function AuthCallbackPage() {
  const router = useRouter();

  useEffect(() => {
    createCognitoManager()
      .signinRedirectCallback()
      .then(() => router.replace("/"))
      .catch(() => router.replace("/?auth_error=callback_failed"));
  }, [router]);

  return <main style={{ padding: "2rem" }}>Completing sign-in...</main>;
}