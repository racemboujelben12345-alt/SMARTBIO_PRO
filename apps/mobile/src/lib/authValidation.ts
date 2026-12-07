export function validateEmailInput(email: string): string | null {
  const trimmed = email.trim();
  if (!trimmed) {
    return "Please enter your email address.";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
    return "Please enter a valid email address (for example, name@institution.org).";
  }
  return null;
}

export function validateAuthForm(input: {
  mode: "signin" | "signup";
  email: string;
  password: string;
  fullName: string;
}): string | null {
  if (input.mode === "signup" && input.fullName.trim().length < 2) {
    return "Please enter your full name (at least 2 characters) so we can set up your profile.";
  }

  const emailError = validateEmailInput(input.email);
  if (emailError) return emailError;

  if (input.password.length < 8) {
    return "Password must be at least 8 characters long.";
  }

  return null;
}
