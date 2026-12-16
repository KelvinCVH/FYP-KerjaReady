import { fetchAuthSession, signOut } from "aws-amplify/auth";
import type { NavigateFunction } from "react-router";
import { saveSignInError } from "./signInNotice";

export type UserRole = "recruiter" | "candidate";

export const DASHBOARD_PATHS: Record<UserRole, string> = {
  candidate: "/candidate/dashboard",
  recruiter: "/recruiter/dashboard",
};

export const NO_ROLE_MESSAGE = "We couldn’t load your account. Try again.";

async function readRole(forceRefresh: boolean): Promise<UserRole | null | undefined> {
  try {
    const { tokens } = await fetchAuthSession({ forceRefresh });
    if (!tokens) return undefined;
    const groups = tokens.idToken?.payload["cognito:groups"];
    const list = Array.isArray(groups) ? groups : [];
    if (list.includes("recruiter")) return "recruiter";
    if (list.includes("candidate")) return "candidate";
    return null;
  } catch {
    return undefined;
  }
}

export async function getUserRole(): Promise<UserRole | null> {
  const role = await readRole(false);
  if (role !== null) return role ?? null;
  return (await readRole(true)) ?? null;
}

export async function hasSession() {
  try {
    const { tokens } = await fetchAuthSession();
    return Boolean(tokens);
  } catch {
    return false;
  }
}

export async function signOutWithoutRole() {
  saveSignInError(NO_ROLE_MESSAGE);
  try {
    await signOut();
  } catch {
    // Sign In still shows the saved error
  }
}

export async function redirectSignedInUser(navigate: NavigateFunction) {
  const role = await getUserRole();
  if (role) {
    navigate(DASHBOARD_PATHS[role], { replace: true });
    return true;
  }
  await signOutWithoutRole();
  return false;
}
