import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Platform } from "react-native";
import * as Linking from "expo-linking";
import * as WebBrowser from "expo-web-browser";
import type { Session, User } from "@supabase/supabase-js";
import { formatAuthError } from "../lib/authErrors";
import { fetchUserProfile, upsertUserProfile } from "../lib/researchData";
import {
  getAuthRedirectUrl,
  isSupabaseConfigured,
  supabase,
} from "../lib/supabase";
import type { UserProfile } from "../lib/types";

WebBrowser.maybeCompleteAuthSession();

type SignUpInput = {
  email: string;
  password: string;
  fullName: string;
  organization?: string;
  role?: string;
};

type UpdateProfileInput = {
  fullName: string;
  organization: string;
  role: string;
};

type AuthContextValue = {
  isConfigured: boolean;
  initializing: boolean;
  session: Session | null;
  user: User | null;
  profile: UserProfile | null;
  profileSyncWarning: string | null;
  authProvider: string;
  signInWithEmail: (email: string, password: string) => Promise<void>;
  signUpWithEmail: (
    input: SignUpInput,
  ) => Promise<{ needsEmailConfirmation: boolean }>;
  requestPasswordReset: (email: string) => Promise<void>;
  signInWithGoogle: () => Promise<void>;
  handleAuthCallbackUrl: (url: string) => Promise<boolean>;
  refreshProfile: () => Promise<void>;
  updateProfile: (input: UpdateProfileInput) => Promise<void>;
  updatePassword: (newPassword: string) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

const SUPABASE_MISSING_MESSAGE =
  "Supabase authentication is not configured yet. Add EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY to apps/mobile/.env and restart the app.";

function fallbackProfileFromUser(user: User): UserProfile {
  const meta = (user.user_metadata ?? {}) as Record<string, unknown>;
  return {
    id: user.id,
    email: user.email ?? "",
    fullName:
      (typeof meta.full_name === "string" && meta.full_name) ||
      (typeof meta.name === "string" && meta.name) ||
      "",
    organization:
      typeof meta.organization === "string" ? meta.organization : "",
    role: typeof meta.role === "string" ? meta.role : "",
  };
}

function parseCallbackParams(url: string): {
  code?: string;
  accessToken?: string;
  refreshToken?: string;
  errorDescription?: string;
} {
  const [withoutHash, hashPart = ""] = url.split("#");
  const queryPart = withoutHash.includes("?")
    ? withoutHash.split("?")[1] ?? ""
    : "";

  const queryParams = new URLSearchParams(queryPart);
  const hashParams = new URLSearchParams(hashPart);

  return {
    code: queryParams.get("code") || hashParams.get("code") || undefined,
    accessToken:
      hashParams.get("access_token") ||
      queryParams.get("access_token") ||
      undefined,
    refreshToken:
      hashParams.get("refresh_token") ||
      queryParams.get("refresh_token") ||
      undefined,
    errorDescription:
      queryParams.get("error_description") ||
      hashParams.get("error_description") ||
      queryParams.get("error") ||
      hashParams.get("error") ||
      undefined,
  };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [initializing, setInitializing] = useState(true);
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [profileSyncWarning, setProfileSyncWarning] = useState<string | null>(
    null,
  );

  const loadProfileForUser = useCallback(async (currentUser: User | null) => {
    if (!currentUser || !supabase) {
      setProfile(null);
      setProfileSyncWarning(null);
      return;
    }

    const fallback = fallbackProfileFromUser(currentUser);
    try {
      const existing = await fetchUserProfile(currentUser.id);
      if (existing) {
        setProfile(existing);
        setProfileSyncWarning(null);
        return;
      }

      const created = await upsertUserProfile({
        id: currentUser.id,
        email: currentUser.email ?? "",
        fullName: fallback.fullName,
        organization: fallback.organization,
        role: fallback.role,
      });
      setProfile(created);
      setProfileSyncWarning(null);
    } catch {
      setProfile(fallback);
      setProfileSyncWarning(
        "Profile table is not synced yet. Apply the Supabase SQL migration to persist profile edits.",
      );
    }
  }, []);

  const handleAuthCallbackUrl = useCallback(async (url: string) => {
    if (!supabase) return false;

    const { code, accessToken, refreshToken, errorDescription } =
      parseCallbackParams(url);

    if (errorDescription) {
      throw new Error(decodeURIComponent(errorDescription));
    }

    // On web, detectSessionInUrl may have already exchanged the PKCE code on boot.
    const { data: existingSession } = await supabase.auth.getSession();
    if (existingSession.session) {
      return true;
    }

    if (code) {
      const { error } = await supabase.auth.exchangeCodeForSession(code);
      if (error) throw new Error(formatAuthError(error));
      return true;
    }

    if (accessToken && refreshToken) {
      const { error } = await supabase.auth.setSession({
        access_token: accessToken,
        refresh_token: refreshToken,
      });
      if (error) throw new Error(formatAuthError(error));
      return true;
    }

    return false;
  }, []);

  useEffect(() => {
    if (!supabase) {
      setInitializing(false);
      return;
    }

    let mounted = true;

    supabase.auth
      .getSession()
      .then(async ({ data }) => {
        if (!mounted) return;
        setSession(data.session ?? null);
        await loadProfileForUser(data.session?.user ?? null);
      })
      .finally(() => {
        if (mounted) setInitializing(false);
      });

    const { data: subscription } = supabase.auth.onAuthStateChange(
      async (_event, nextSession) => {
        if (!mounted) return;
        setSession(nextSession);
        await loadProfileForUser(nextSession?.user ?? null);
      },
    );

    const linkSub = Linking.addEventListener("url", (event) => {
      handleAuthCallbackUrl(event.url).catch(() => {
        // Callback errors are surfaced in interactive flows
      });
    });

    return () => {
      mounted = false;
      subscription.subscription.unsubscribe();
      linkSub.remove();
    };
  }, [handleAuthCallbackUrl, loadProfileForUser]);

  const signInWithEmail = useCallback(
    async (email: string, password: string) => {
      if (!supabase) {
        throw new Error(SUPABASE_MISSING_MESSAGE);
      }

      const { error } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      });
      if (error) throw new Error(formatAuthError(error));
    },
    [],
  );

  const signUpWithEmail = useCallback(async (input: SignUpInput) => {
    if (!supabase) {
      throw new Error(SUPABASE_MISSING_MESSAGE);
    }

    const { data, error } = await supabase.auth.signUp({
      email: input.email.trim(),
      password: input.password,
      options: {
        emailRedirectTo: getAuthRedirectUrl(),
        data: {
          full_name: input.fullName.trim(),
          organization: (input.organization ?? "").trim(),
          role: (input.role ?? "").trim(),
        },
      },
    });
    if (error) throw new Error(formatAuthError(error));

    return { needsEmailConfirmation: !data.session };
  }, []);

  const requestPasswordReset = useCallback(async (email: string) => {
    if (!supabase) {
      throw new Error(SUPABASE_MISSING_MESSAGE);
    }

    const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
      redirectTo: getAuthRedirectUrl(),
    });
    if (error) throw new Error(formatAuthError(error));
  }, []);

  const signInWithGoogle = useCallback(async () => {
    if (!supabase) {
      throw new Error(
        "Google sign-in requires Supabase configuration. Add EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env, and enable the Google provider in Supabase Authentication.",
      );
    }

    const redirectTo = getAuthRedirectUrl();

    if (Platform.OS === "web") {
      const { data, error } = await supabase.auth.signInWithOAuth({
        provider: "google",
        options: {
          redirectTo,
          queryParams: { access_type: "offline", prompt: "select_account" },
        },
      });
      if (error) throw new Error(formatAuthError(error));
      if (data?.url && typeof window !== "undefined") {
        window.location.assign(data.url);
      }
      return;
    }

    const { data, error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo,
        skipBrowserRedirect: true,
        queryParams: { access_type: "offline", prompt: "select_account" },
      },
    });
    if (error) throw new Error(formatAuthError(error));
    if (!data?.url) {
      throw new Error("Could not initialize Google sign-in URL.");
    }

    const result = await WebBrowser.openAuthSessionAsync(data.url, redirectTo);
    if (result.type === "cancel" || result.type === "dismiss") {
      throw new Error("Sign-in was cancelled before completing.");
    }
    if (result.type === "success" && result.url) {
      await handleAuthCallbackUrl(result.url);
    }
  }, [handleAuthCallbackUrl]);

  const refreshProfile = useCallback(async () => {
    await loadProfileForUser(session?.user ?? null);
  }, [loadProfileForUser, session?.user]);

  const updateProfile = useCallback(
    async (input: UpdateProfileInput) => {
      if (!supabase || !session?.user) {
        throw new Error("You must be signed in to update your profile.");
      }

      const fullName = input.fullName.trim();
      const organization = input.organization.trim();
      const role = input.role.trim();

      const { error: authMetaError } = await supabase.auth.updateUser({
        data: {
          full_name: fullName,
          organization,
          role,
        },
      });
      if (authMetaError) throw new Error(formatAuthError(authMetaError));

      try {
        const saved = await upsertUserProfile({
          id: session.user.id,
          email: session.user.email ?? "",
          fullName,
          organization,
          role,
        });
        setProfile(saved);
        setProfileSyncWarning(null);
      } catch {
        setProfile({
          id: session.user.id,
          email: session.user.email ?? "",
          fullName,
          organization,
          role,
        });
        setProfileSyncWarning(
          "Saved to your auth account. Apply the Supabase SQL migration to also sync the user_profiles table.",
        );
      }
    },
    [session?.user],
  );

  const updatePassword = useCallback(async (newPassword: string) => {
    if (!supabase) {
      throw new Error(SUPABASE_MISSING_MESSAGE);
    }
    const { error } = await supabase.auth.updateUser({ password: newPassword });
    if (error) throw new Error(formatAuthError(error));
  }, []);

  const signOut = useCallback(async () => {
    if (!supabase) return;
    const { error } = await supabase.auth.signOut();
    if (error) throw new Error(formatAuthError(error));
    setSession(null);
    setProfile(null);
  }, []);

  const authProvider = useMemo(() => {
    const provider = session?.user?.app_metadata?.provider;
    return typeof provider === "string" ? provider : "email";
  }, [session?.user]);

  const value = useMemo<AuthContextValue>(
    () => ({
      isConfigured: isSupabaseConfigured,
      initializing,
      session,
      user: session?.user ?? null,
      profile,
      profileSyncWarning,
      authProvider,
      signInWithEmail,
      signUpWithEmail,
      requestPasswordReset,
      signInWithGoogle,
      handleAuthCallbackUrl,
      refreshProfile,
      updateProfile,
      updatePassword,
      signOut,
    }),
    [
      initializing,
      session,
      profile,
      profileSyncWarning,
      authProvider,
      signInWithEmail,
      signUpWithEmail,
      requestPasswordReset,
      signInWithGoogle,
      handleAuthCallbackUrl,
      refreshProfile,
      updateProfile,
      updatePassword,
      signOut,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return ctx;
}
