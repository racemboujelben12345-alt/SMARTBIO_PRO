import * as SecureStore from "expo-secure-store";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Platform } from "react-native";

export type AppLanguage = "fr" | "en";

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
    "or continue with email": "ou continuer avec e-mail",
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
    "Home": "Accueil",
    "Capture": "Acquisition",
    "Research": "Recherche",
    "Profile": "Profil",
    "Welcome": "Bienvenue",
    "Save record": "Enregistrer la fiche",
    "Back": "Retour",
    "Remove record": "Supprimer la fiche",
    "Sign out": "Se déconnecter",
    "Session active": "Session active",
    "SMARTBIO PRO": "SMARTBIO PRO",
    "Supabase setup required": "Configuration Supabase requise",
    "Unable to continue": "Impossible de continuer",
    "Forgot password": "Mot de passe oublié",
    "SMARTBIO": "SMARTBIO",
    "Optical Biomarker Research": "Recherche sur les biomarqueurs optiques",
    "Open your researcher profile": "Ouvrir votre profil chercheur",
    "Careful smartphone capture for trustworthy biomarker science.": "Des acquisitions sur smartphone rigoureuses pour une recherche fiable.",
    "Document acquisitions calmly under clear conditions while keeping raw images private on your device.": "Documentez les acquisitions dans des conditions maîtrisées, en gardant les images privées sur votre appareil.",
    "STUDY BRANCHES": "AXES DE RECHERCHE",
    "INTENDED USE": "UTILISATION PRÉVUE",
    "A quiet overview of your recorded sessions and local research workspace.": "Un aperçu de vos acquisitions et de votre espace de recherche local.",
    "Refresh workspace status": "Actualiser l’état de l’espace de travail",
    "Saved privately to your research log": "Enregistré de façon privée dans votre journal de recherche",
    "No clinical estimate is generated here": "Aucune estimation clinique n’est produite ici",
    "Working offline from the local research server": "Fonctionnement hors ligne depuis le serveur de recherche local",
    "3 simple steps": "3 étapes simples",
    "Transparency": "Transparence",
    "View your recorded sessions, check what analysis steps are pending, and inspect local Python file counts.": "Consultez vos acquisitions, les étapes d’analyse en attente et les fichiers Python locaux.",
    "SMARTBIO PRO is a research prototype for exploring smartphone optical signals. It is not a medical device and does not replace laboratory Hemoglobin or Bilirubin testing.": "SMARTBIO PRO est un prototype de recherche sur les signaux optiques du smartphone. Ce n’est pas un dispositif médical et il ne remplace pas les analyses de laboratoire de l’hémoglobine ou de la bilirubine.",
    "Follow three simple steps. Any photo you take stays privately on this device.": "Suivez trois étapes simples. Toute photo prise reste privée sur cet appareil.",
    "Device only": "Sur cet appareil uniquement",
    "Select the research area and lighting conditions before opening the camera.": "Sélectionnez la zone de recherche et les conditions d’éclairage avant d’ouvrir la caméra.",
    "Step 1: Study focus": "Étape 1 : objectif de l’étude",
    "Which research focus are you recording?": "Quel axe de recherche souhaitez-vous documenter ?",
    "Which area are you observing?": "Quelle zone observez-vous ?",
    "How is the lighting?": "Quelles sont les conditions d’éclairage ?",
    "Continue to camera": "Continuer vers la caméra",
    "Hold steady in even lighting. Your photo stays on this device and is never uploaded.": "Gardez l’appareil stable avec un éclairage uniforme. La photo reste sur cet appareil et n’est jamais téléversée.",
    "Step 2: Take a local photo": "Étape 2 : prendre une photo locale",
    "Camera notice": "Information sur la caméra",
    "Preparing camera access…": "Préparation de l’accès à la caméra…",
    "Camera permission needed": "Autorisation de caméra requise",
    "Allow camera access to preview and take a photo on this device. Images are never sent to a server.": "Autorisez l’accès à la caméra pour prévisualiser et prendre une photo. Les images ne sont jamais envoyées à un serveur.",
    "Allow camera access": "Autoriser l’accès à la caméra",
    "Retake photo": "Reprendre la photo",
    "Confirm these study details before adding the record to your private log.": "Vérifiez ces informations avant d’ajouter la fiche à votre journal privé.",
    "Step 3: Review and save": "Étape 3 : vérifier et enregistrer",
    "Capture record saved": "Fiche d’acquisition enregistrée",
    "New capture": "Nouvelle acquisition",
    "View in Research": "Consulter la recherche",
    "Study focus": "Objectif de l’étude",
    "Body area": "Zone du corps",
    "Lighting": "Éclairage",
    "Photo": "Photo",
    "Quality & analysis": "Qualité et analyse",
    "Pending / Unavailable": "En attente / indisponible",
    "Observation notes (optional)": "Notes d’observation (facultatif)",
    "e.g., Soft indoor daylight, steady framing": "Ex. : lumière naturelle douce, cadrage stable",
    "For privacy, please do not enter names, birthdates, or patient ID numbers.": "Pour protéger la confidentialité, ne saisissez ni noms, ni dates de naissance, ni identifiants de patients.",
    "Could not save record": "Impossible d’enregistrer la fiche",
    "Only the non-identifying notes and study settings above are saved. Your photo stays strictly on this device.": "Seules les notes non identifiantes et les paramètres d’étude sont enregistrés. La photo reste uniquement sur cet appareil.",
    "A transparent view of your capture records, scientific safeguards, and local research files.": "Une vue transparente de vos acquisitions, des garanties scientifiques et des fichiers de recherche locaux.",
    "SMARTBIO clearly distinguishes available study checks from features still in development.": "SMARTBIO distingue clairement les contrôles disponibles des fonctionnalités encore en développement.",
    "Results & readiness status": "Résultats et état de préparation",
    "No automated biomarker results yet": "Aucun résultat automatisé de biomarqueur pour le moment",
    "Private acquisition metadata saved by you. Photos remain on your device.": "Métadonnées d’acquisition privées. Les photos restent sur votre appareil.",
    "Your recorded captures": "Vos acquisitions enregistrées",
    "Could not load records": "Impossible de charger les fiches",
    "Loading your recorded captures…": "Chargement de vos acquisitions…",
    "No capture records yet": "Aucune acquisition enregistrée",
    "Quality: Pending": "Qualité : en attente",
    "Analysis: Unavailable": "Analyse : indisponible",
    "Remove this capture record from your log?": "Supprimer cette fiche de votre journal ?",
    "Keep": "Conserver",
    "Remove": "Supprimer",
    "Remove capture record": "Supprimer la fiche d’acquisition",
    "Summary of output files produced locally by the Python research engine.": "Résumé des fichiers produits localement par le moteur de recherche Python.",
    "Local research files": "Fichiers de recherche locaux",
    "Refresh local research files": "Actualiser les fichiers de recherche locaux",
    "Checking local research server…": "Vérification du serveur de recherche local…",
    "Local server not connected": "Serveur local non connecté",
    "No local report files found": "Aucun fichier de rapport local trouvé",
    "Choose the language used throughout the app.": "Choisissez la langue utilisée dans toute l’application.",
    "Database sync pending": "Synchronisation de la base de données en attente",
    "Manage how you sign in and how your research records are protected.": "Gérez votre méthode de connexion et la protection de vos données de recherche.",
    "Signed in with Google": "Connecté avec Google",
    "New password": "Nouveau mot de passe",
    "Confirm new password": "Confirmer le nouveau mot de passe",
    "Re-enter new password": "Saisissez à nouveau le mot de passe",
    "Update password": "Mettre à jour le mot de passe",
    "How your data is handled": "Comment vos données sont traitées",
    "Your profile is stored separately from capture records using Row Level Security. Photos taken in Capture remain on your device and are never uploaded.": "Votre profil est stocké séparément des fiches d’acquisition grâce à la sécurité au niveau des lignes (RLS). Les photos restent sur votre appareil et ne sont jamais téléversées.",
    "Sign out of SMARTBIO on this device?": "Voulez-vous vous déconnecter de SMARTBIO sur cet appareil ?",
    "Stay signed in": "Rester connecté",
    "Confirm sign out": "Confirmer la déconnexion",
    "SMARTBIO PRO · Research Prototype · Not for Clinical Diagnosis": "SMARTBIO PRO · Prototype de recherche · Pas destiné au diagnostic clinique",
  },
    "Researcher": "Chercheur",
    "{{count}} saved": "{{count}} acquisitions enregistrées",
    "Take photo": "Prendre une photo",
    "Review & save": "Vérifier et enregistrer",
    "Continue without photo": "Continuer sans photo",
    "Taking photo…": "Prise de la photo…",
    "Kept on device": "Conservée sur l’appareil",
    "No photo taken": "Aucune photo prise",
    "Hemoglobin (Hb)": "Hémoglobine (Hb)",
    "Hemoglobin": "Hémoglobine",
    "Bilirubin": "Bilirubine",
    "Separate research branch for conjunctiva or nailbed imaging.": "Axe de recherche distinct pour l’imagerie de la conjonctive ou de l’ongle.",
    "Separate research branch for forehead, sternum, or abdomen imaging.": "Axe de recherche distinct pour l’imagerie du front, du sternum ou de l’abdomen.",
    "Conjunctiva": "Conjonctive",
    "Nail bed": "Lit de l’ongle",
    "Forehead": "Front",
    "Sternum": "Sternum",
    "Abdomen": "Abdomen",
    "Controlled ambient": "Éclairage ambiant contrôlé",
    "Flash off": "Flash désactivé",
    "Flash on": "Flash activé",
    "Unknown / unverified": "Inconnu / non vérifié",
    "The camera did not return a photo. Please try again.": "La caméra n’a pas fourni de photo. Veuillez réessayer.",
    "Could not take a photo with this device camera. You can still continue and record the session details without a photo.": "Impossible de prendre une photo avec la caméra de cet appareil. Vous pouvez continuer et enregistrer les détails sans photo.",
    "Please sign in with a configured Supabase project before saving a record.": "Connectez-vous à un projet Supabase configuré avant d’enregistrer une fiche.",
    "Could not save this record. Please check your connection and try again.": "Impossible d’enregistrer cette fiche. Vérifiez votre connexion et réessayez.",
    "Please enter your name (at least 2 characters).": "Veuillez saisir votre nom (au moins 2 caractères).",
    "Your profile details have been saved.": "Les informations de votre profil ont été enregistrées.",
    "Could not save profile.": "Impossible d’enregistrer le profil.",
    "Please choose a password with at least 8 characters.": "Choisissez un mot de passe d’au moins 8 caractères.",
    "The two passwords do not match.": "Les deux mots de passe ne correspondent pas.",
    "Your password has been updated.": "Votre mot de passe a été mis à jour.",
    "Could not update password.": "Impossible de mettre à jour le mot de passe.",
    "Could not sign out.": "Impossible de se déconnecter.",
    "Confirm new password": "Confirmer le nouveau mot de passe",
    "Hide new password": "Masquer le nouveau mot de passe",
    "Show new password": "Afficher le nouveau mot de passe",
    "Google account": "Compte Google",
    "Email sign-in": "Connexion par e-mail",
    "Signed in": "Connecté",
    "Full name": "Nom complet",
    "Capture": "Acquisition",
    "Photo taken on this device": "Photo prise sur cet appareil",
    "Notes only": "Notes uniquement",
    "Local photo taken": "Photo locale prise",
    "In Python": "Dans Python",
    "Pending": "En attente",
    "Unavailable": "Indisponible",
    "saved": "enregistrées",
    "Set EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env to activate sign-in, registration, and Google OAuth.": "Ajoutez EXPO_PUBLIC_SUPABASE_URL et EXPO_PUBLIC_SUPABASE_ANON_KEY dans apps/mobile/.env pour activer la connexion, l’inscription et Google OAuth.",
    "You can still capture photos locally and save session details. Start the Node.js API whenever you want to inspect local Python output files.": "Vous pouvez toujours prendre des photos localement et enregistrer les détails de session. Démarrez l’API Node.js pour consulter les fichiers Python locaux.",
    "Try connecting again": "Réessayer la connexion",
    "This application does not compute Hemoglobin or Bilirubin values. Image quality review is pending, and scientific analysis remains in the Python research pipeline.": "Cette application ne calcule pas les valeurs d’hémoglobine ou de bilirubine. Le contrôle de qualité des images est en attente et l’analyse scientifique reste dans le pipeline Python.",
    "Try again": "Réessayer",
    "Use the Capture tab to document your first Hemoglobin or Bilirubin session.": "Utilisez l’onglet Acquisition pour documenter votre première session d’hémoglobine ou de bilirubine.",
    "Start a capture": "Démarrer une acquisition",
    "Check again": "Vérifier à nouveau",
    "Your password and two-step verification are managed through your Google account.": "Votre mot de passe et la validation en deux étapes sont gérés depuis votre compte Google.",
    "Participants stay strictly separated": "Les participants restent strictement séparés",
    "The Python research package ensures no individual appears in both training and test groups.": "Le package de recherche Python garantit qu’aucune personne ne figure à la fois dans les groupes d’entraînement et de test.",
    "Laboratory reference provenance": "Traçabilité des références de laboratoire",
    "Benchmark evaluations require documented laboratory Hemoglobin or Bilirubin references.": "Les évaluations de référence exigent des mesures documentées d’hémoglobine ou de bilirubine en laboratoire.",
    "Body-area review": "Vérification de la zone corporelle",
    "Manual review pilot; automated region detection is not yet validated.": "Phase pilote de vérification manuelle ; la détection automatique de région n’est pas encore validée.",
    "Automated biomarker reading": "Lecture automatisée des biomarqueurs",
    "Not available in the mobile app. No estimates or diagnostic results are produced here.": "Non disponible dans l’application mobile. Aucune estimation ni aucun résultat diagnostique n’est produit ici.",
    "Profile table is not synced yet. Apply the Supabase SQL migration to persist profile edits.": "La table de profil n’est pas encore synchronisée. Appliquez la migration SQL Supabase pour enregistrer les modifications du profil.",
    "Your account is created. Please open the confirmation link sent to your email before signing in.": "Votre compte est créé. Ouvrez le lien de confirmation envoyé par e-mail avant de vous connecter.",
    "Your account is ready.": "Votre compte est prêt.",
    "Check your inbox": "Vérifiez votre boîte e-mail",
    "Account ready": "Compte prêt",
    "Enter your account email above first, then choose Forgot password.": "Saisissez d’abord l’adresse e-mail de votre compte ci-dessus, puis choisissez « Mot de passe oublié ».",
    "Unable to complete sign-in. Please try again.": "Impossible de terminer la connexion. Veuillez réessayer.",
    "Google sign-in could not be completed.": "La connexion Google n’a pas pu aboutir.",
    "Could not send password reset email.": "Impossible d’envoyer l’e-mail de réinitialisation du mot de passe.",
  en: {},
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
    return value === "en" ? value : "fr";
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
