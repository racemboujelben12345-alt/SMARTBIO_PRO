import * as SecureStore from "expo-secure-store";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Platform } from "react-native";

export type AppLanguage = "fr" | "en" | "ar";

const translations: Record<AppLanguage, Record<string, string>> = {
  fr: {
    "Home": "Accueil", "Capture": "Acquisition", "Research": "Recherche", "Profile": "Profil",
    "Language": "Langue", "Français": "Français", "English": "Anglais", "العربية": "Arabe",
    "Account": "Compte", "Profile & privacy": "Profil et confidentialité",
    "Personal details": "Informations personnelles", "Security & data care": "Sécurité et protection des données",
    "Full name": "Nom complet", "Your name": "Votre nom", "Organization (optional)": "Organisation (facultatif)",
    "Role (optional)": "Rôle (facultatif)", "Save changes": "Enregistrer les modifications",
    "Email address": "Adresse e-mail", "Password": "Mot de passe", "Sign in": "Se connecter",
    "Create account": "Créer un compte", "Continue with Google": "Continuer avec Google",
    "or continue with email": "ou continuer avec e-mail", "Forgot password?": "Mot de passe oublié ?",
    "Welcome": "Bienvenue", "Workspace summary": "Résumé de l’espace de travail",
    "Workflows": "Parcours", "Start a guided capture": "Démarrer une acquisition guidée",
    "Review research and results": "Consulter la recherche et les résultats",
    "Research observatory": "Observatoire de recherche", "Research & results": "Recherche et résultats",
    "New research capture": "Nouvelle acquisition de recherche", "Guided capture": "Acquisition guidée",
    "Save record": "Enregistrer la fiche", "Back": "Retour", "Remove record": "Supprimer la fiche",
    "Sign out": "Se déconnecter", "Session active": "Session active",
  },
  en: {},
  ar: {
    "Home": "الرئيسية", "Capture": "التقاط", "Research": "البحث", "Profile": "الملف الشخصي",
    "Language": "اللغة", "Français": "الفرنسية", "English": "الإنجليزية", "العربية": "العربية",
    "Account": "الحساب", "Profile & privacy": "الملف الشخصي والخصوصية",
    "Personal details": "المعلومات الشخصية", "Security & data care": "الأمان وحماية البيانات",
    "Full name": "الاسم الكامل", "Your name": "اسمك", "Organization (optional)": "المؤسسة (اختياري)",
    "Role (optional)": "الدور (اختياري)", "Save changes": "حفظ التغييرات",
    "Email address": "البريد الإلكتروني", "Password": "كلمة المرور", "Sign in": "تسجيل الدخول",
    "Create account": "إنشاء حساب", "Continue with Google": "المتابعة باستخدام Google",
    "or continue with email": "أو المتابعة بالبريد الإلكتروني", "Forgot password?": "هل نسيت كلمة المرور؟",
    "Research observatory": "مرصد البحث", "Research & results": "البحث والنتائج",
    "New research capture": "عملية بحث جديدة", "Guided capture": "التقاط موجّه",
    "Save record": "حفظ السجل", "Back": "رجوع", "Remove record": "حذف السجل",
    "Sign out": "تسجيل الخروج", "Session active": "الجلسة نشطة",
  },
};

type LanguageContextValue = {
  language: AppLanguage;
  setLanguage: (language: AppLanguage) => void;
  t: (text: string) => string;
};

const LanguageContext = createContext<LanguageContextValue | null>(null);
const STORAGE_KEY = "smartbio-language";

async function readLanguage(): Promise<AppLanguage> {
  try {
    const value = Platform.OS === "web"
      ? (typeof localStorage !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null)
      : await SecureStore.getItemAsync(STORAGE_KEY);
    return value === "en" || value === "ar" ? value : "fr";
  } catch {
    return "fr";
  }
}

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<AppLanguage>("fr");

  useEffect(() => {
    let active = true;
    readLanguage().then((saved) => { if (active) setLanguageState(saved); });
    return () => { active = false; };
  }, []);

  const setLanguage = useCallback((next: AppLanguage) => {
    setLanguageState(next);
    if (Platform.OS === "web") {
      try { if (typeof localStorage !== "undefined") localStorage.setItem(STORAGE_KEY, next); } catch {}
    } else {
      SecureStore.setItemAsync(STORAGE_KEY, next).catch(() => {});
    }
  }, []);

  const value = useMemo(() => ({
    language,
    setLanguage,
    t: (text: string) => translations[language][text] ?? text,
  }), [language, setLanguage]);

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("useLanguage must be used inside LanguageProvider");
  return context;
}
