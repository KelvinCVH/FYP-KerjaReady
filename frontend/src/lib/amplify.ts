import { Amplify } from "aws-amplify";

export function configureAmplify() {
  const userPoolId = import.meta.env.VITE_USER_POOL_ID;
  const userPoolClientId = import.meta.env.VITE_USER_POOL_CLIENT_ID;
  const cognitoDomain = import.meta.env.VITE_COGNITO_DOMAIN;
  const apiUrl = import.meta.env.VITE_API_URL;

  if (!userPoolId || !userPoolClientId || !cognitoDomain || !apiUrl) {
    throw new Error(
      "Missing config: set VITE_USER_POOL_ID, VITE_USER_POOL_CLIENT_ID, VITE_COGNITO_DOMAIN and VITE_API_URL in frontend/.env.local (see .env.example).",
    );
  }

  const origin = window.location.origin;

  Amplify.configure({
    Auth: {
      Cognito: {
        userPoolId,
        userPoolClientId,
        loginWith: {
          email: true,
          oauth: {
            domain: cognitoDomain,
            scopes: ["openid", "email", "profile"],
            redirectSignIn: [`${origin}/auth/callback`],
            redirectSignOut: [`${origin}/sign-in`],
            responseType: "code",
            providers: ["Google"],
          },
        },
        signUpVerificationMethod: "code",
      },
    },
  });
}
