export function formatAuthError(error: unknown): string {
  const raw =
    error instanceof Error
      ? error.message
      : typeof error === "string"
        ? error
        : "An unexpected authentication error occurred.";

  const lower = raw.toLowerCase();

  if (lower.includes("invalid login credentials")) {
    return "Email or password is incorrect. Please check your credentials and try again.";
  }
  if (lower.includes("email not confirmed")) {
    return "Please confirm your email address using the link sent to your inbox before signing in.";
  }
  if (lower.includes("user already registered") || lower.includes("already been registered")) {
    return "An account with this email already exists. Try signing in instead.";
  }
  if (lower.includes("password should be at least") || lower.includes("weak password")) {
    return "Please choose a stronger password with at least 8 characters.";
  }
  if (lower.includes("invalid email") || lower.includes("unable to validate email")) {
    return "Please enter a valid email address.";
  }
  if (lower.includes("rate limit") || lower.includes("too many requests")) {
    return "Too many attempts. Please wait a moment before trying again.";
  }
  if (lower.includes("network") || lower.includes("failed to fetch")) {
    return "Could not reach the authentication service. Check your internet connection and Supabase URL.";
  }
  if (lower.includes("provider is not enabled")) {
    return "Google sign-in is not yet enabled in your Supabase Authentication providers.";
  }
  if (lower.includes("cancel") || lower.includes("dismiss")) {
    return "Sign-in was cancelled before completing.";
  }

  return raw;
}
