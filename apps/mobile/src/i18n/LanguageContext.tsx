import * as SecureStore from "expo-secure-store";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Platform } from "react-native";

export type AppLanguage = "fr" | "en" | "ar";

const translations: Record<AppLanguage, Record<string, string>> = {
  fr: {
    "Opening your SMARTBIO workspace…": "Ouverture de votre espace SMARTBIO…",
    "Welcome,": "Bienvenue,",
    "Optical biomarker research companion": "Plateforme de recherche sur les biomarqueurs optiques",
    "Thoughtful research, built around human care.": "Une recherche rigoureuse au service de l’humain.",
    "Create your researcher account.": "Créez votre compte chercheur.",
    "Sign in to document guided acquisitions, review your study notes, and check local research records.": "Connectez-vous pour documenter vos acquisitions, consulter vos notes et vos données de recherche.",
    "Set up a private workspace for Hemoglobin and Bilirubin research documentation.": "Créez un espace privé pour documenter les recherches sur l’hémoglobine et la bilirubine.",
    "Sign in": "Se connecter",
    "Create account": "Créer un compte",
    "Continue with Google": "Continuer avec Google",
    "or continue with email": "ou continuer avec votre adresse e-mail",
    "Full name": "Nom complet",
    "Dr. Amina Benali": "Dr Amina Benali",
    "Organization (optional)": "Organisation (facultatif)",
    "University clinic or lab": "Clinique universitaire ou laboratoire",
    "Role (optional)": "Rôle (facultatif)",
    "Researcher or coordinator": "Chercheur ou coordinateur",
    "Email address": "Adresse e-mail",
    "name@institution.org": "nom@institution.org",
    "Password": "Mot de passe",
    "At least 8 characters": "8 caractères minimum",
    "Forgot password?": "Mot de passe oublié ?",
    "Sending reset email…": "Envoi de l’e-mail de réinitialisation…",
    "New to SMARTBIO PRO?": "Nouveau sur SMARTBIO PRO ?",
    "Already have an account?": "Vous avez déjà un compte ?",
    "Create an account": "Créer un compte",
    "Hide password": "Masquer le mot de passe",
    "Show password": "Afficher le mot de passe",
    "SMARTBIO PRO is a non-diagnostic research companion. Any photo you capture remains privately on your device and is never uploaded.": "SMARTBIO PRO est un outil de recherche non diagnostique. Les photos prises restent sur votre appareil et ne sont jamais téléversées.",
    "Account": "Compte",
    "Profile & privacy": "Profil et confidentialité",
    "Manage your researcher information, sign-in security, and active session.": "Gérez vos informations de chercheur, la sécurité de connexion et votre session active.",
    "Personal details": "Informations personnelles",
    "Optional organization and role details help keep team workspaces clear.": "Les informations facultatives sur votre organisation et votre rôle facilitent le travail en équipe.",
    "Your name": "Votre nom",
    "Clinic, hospital, or university": "Clinique, hôpital ou université",
    "e.g., Clinical Coordinator, Researcher": "Ex. : coordinateur clinique, chercheur",
    "Save changes": "Enregistrer les modifications",
    "Used to sign in to your SMARTBIO account.": "Utilisée pour vous connecter à SMARTBIO.",
    "Security & data care": "Sécurité et protection des données",
    "Research & results": "Recherche et résultats",
    "Research observatory": "Observatoire de recherche",
    "Guided capture": "Acquisition guidée",
    "New research capture": "Nouvelle acquisition de recherche",
    "Choose where you would like to begin.": "Choisissez par où commencer.",
    "Workflows": "Parcours",
    "Start a guided capture": "Démarrer une acquisition guidée",
    "Review research and results": "Consulter la recherche et les résultats",
    "Workspace summary": "Résumé de l’espace de travail",
    "Recorded captures": "Acquisitions enregistrées",
    "Local report files": "Fichiers de rapport locaux",
    "Automated reading": "Analyse automatisée",
    "Not available yet": "Pas encore disponible",
    "Hemoglobin and Bilirubin": "Hémoglobine et bilirubine",
    "Non-diagnostic research": "Recherche non diagnostique",
    "Local API connected": "API locale connectée",
    "Local API offline": "API locale hors ligne",
    "Checking API": "Vérification de l’API",
    "Choose the study area, note the lighting, and take a local photo that remains on this device.": "Choisissez la zone d’étude, indiquez l’éclairage et prenez une photo conservée sur cet appareil.",
    "Language": "Langue",
    "Français": "Français",
    "English": "Anglais",
    "العربية": "Arabe",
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
    "Opening your SMARTBIO workspace…": "جارٍ فتح مساحة SMARTBIO…",
    "Thoughtful research, built around human care.": "بحث علمي دقيق يتمحور حول الإنسان.",
    "Create your researcher account.": "أنشئ حساب الباحث.",
    "Sign in": "تسجيل الدخول",
    "Create account": "إنشاء حساب",
    "Continue with Google": "المتابعة باستخدام Google",
    "or continue with email": "أو المتابعة بالبريد الإلكتروني",
    "Full name": "الاسم الكامل",
    "Organization (optional)": "المؤسسة (اختياري)",
    "Role (optional)": "الدور (اختياري)",
    "Email address": "البريد الإلكتروني",
    "Password": "كلمة المرور",
    "Forgot password?": "هل نسيت كلمة المرور؟",
    "Account": "الحساب",
    "Profile & privacy": "الملف الشخصي والخصوصية",
    "Personal details": "المعلومات الشخصية",
    "Security & data care": "الأمان وحماية البيانات",
    "Save changes": "حفظ التغييرات",
    "Workspace summary": "ملخص مساحة العمل",
    "Recorded captures": "عمليات الالتقاط المسجلة",
    "Local report files": "ملفات التقارير المحلية",
    "Automated reading": "التحليل الآلي",
    "Workflows": "مسارات العمل",
    "Start a guided capture": "بدء التقاط موجّه",
    "Review research and results": "مراجعة البحث والنتائج",
    "Research observatory": "مرصد البحث",
    "Language": "اللغة",
    "Français": "الفرنسية",
    "English": "الإنجليزية",
    "العربية": "العربية",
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
