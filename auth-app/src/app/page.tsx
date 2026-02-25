import { SignedIn, SignedOut } from "@clerk/nextjs";
import Link from "next/link";

export default function HomePage() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center p-8">
      <SignedOut>
        <h1 className="text-2xl font-bold mb-4">Sign in to LLM Navigator</h1>
        <p className="text-gray-600 mb-6 text-center max-w-md">
          Sign in or create an account to sync your session with the LLM Navigator
          desktop app.
        </p>
        <div className="flex gap-4">
          <Link
            href="/sign-in"
            className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            Sign In
          </Link>
          <Link
            href="/sign-up"
            className="px-4 py-2 border border-gray-300 rounded hover:bg-gray-50"
          >
            Sign Up
          </Link>
        </div>
      </SignedOut>
      <SignedIn>
        <h1 className="text-2xl font-bold mb-4">You are signed in</h1>
        <p className="text-gray-600 mb-6 text-center max-w-md">
          Your session will sync with the LLM Navigator app. If the app opened
          this page, return to it now.
        </p>
        <Link
          href="/auth/callback"
          className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
        >
          Sync with LLM Navigator
        </Link>
      </SignedIn>
    </main>
  );
}
