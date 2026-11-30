import { api, setTokens, clearTokens } from "./api";
import { AuthUser, TokenPair } from "@/types";

export const authService = {
  register: (email: string, password: string) =>
    api.post<{ id: string; email: string; email_verified: boolean; message: string }>("/api/v1/auth/register", {
      email,
      password,
    }),

  verifyEmail: async (email: string, code: string) => {
    const tokens = await api.post<TokenPair>("/api/v1/auth/verify-email", { email, code });
    setTokens(tokens.access_token, tokens.refresh_token);
    return tokens;
  },

  resendVerification: (email: string) =>
    api.post<{ message: string }>("/api/v1/auth/resend-verification", { email }),

  login: async (email: string, password: string) => {
    const tokens = await api.post<TokenPair>("/api/v1/auth/login", { email, password });
    setTokens(tokens.access_token, tokens.refresh_token);
    return tokens;
  },

  requestPasswordReset: (email: string) =>
    api.post<{ message: string }>("/api/v1/auth/request-password-reset", { email }),

  resetPassword: (token: string, new_password: string) =>
    api.post<{ message: string }>("/api/v1/auth/reset-password", { token, new_password }),

  me: () => api.get<AuthUser>("/api/v1/auth/me"),

  logout: () => {
    clearTokens();
  },
};
