import { api } from "./api";
import { Alert } from "@/types";

export const alertService = {
  list: (portfolioId: string) => api.get<Alert[]>(`/api/v1/portfolios/${portfolioId}/alerts`),
  create: (
    portfolioId: string,
    data: { type: string; threshold: number; enabled?: boolean; portfolio_id?: string },
  ) =>
    api.post<Alert>(`/api/v1/portfolios/${portfolioId}/alerts`, {
      portfolio_id: portfolioId,
      ...data,
    }),
  update: (alertId: string, data: { threshold?: number; enabled?: boolean }) =>
    api.patch<Alert>(`/api/v1/alerts/${alertId}`, data),
  remove: (alertId: string) => api.delete(`/api/v1/alerts/${alertId}`),
};
