import { SignUp } from "@clerk/nextjs";

export default function SignUpPage() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <SignUp
        signInUrl="/sign-in"
        forceRedirectUrl="/auth/callback"
        fallbackRedirectUrl="/auth/callback"
      />
    </div>
  );
}
