import { auth } from "@clerk/nextjs/server";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

const ELECTRON_CALLBACK_PORT = 38473;

export default async function AuthCallbackPage() {
  const { userId } = await auth();
  if (!userId) {
    redirect("/sign-in");
  }

  const token = await auth().getToken();
  if (!token) {
    redirect("/sign-in");
  }

  const cookieStore = await cookies();
  const useElectronCallback = cookieStore.get("electron_callback")?.value === "1";
  // Cookie expires after 5 min (set in middleware); no need to delete here

  if (useElectronCallback) {
    redirect(`http://127.0.0.1:${ELECTRON_CALLBACK_PORT}/callback?token=${encodeURIComponent(token)}`);
  }

  redirect(`llmnavigator://auth?token=${encodeURIComponent(token)}`);
}
