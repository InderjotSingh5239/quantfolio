import { api } from "./api";
import { PerformanceData, RiskMetrics, HealthScore, DrawdownData, AllocationData } from "@/types";

export const analyticsService = {
  getPerformance: (portfolioId: string, benchmark: string = "SPY", days: number = 180) =>
    api.get<PerformanceData>(`/api/v1/portfolios/${portfolioId}/performance?benchmark=${benchmark}&days=${days}`),

  getRiskMetrics: (portfolioId: string) =>
    api.get<{ metrics: RiskMetrics | null; parameters: any }>(`/api/v1/portfolios/${portfolioId}/metrics`),

  getDrawdown: (portfolioId: string) =>
    api.get<DrawdownData>(`/api/v1/portfolios/${portfolioId}/drawdown`),

  getAllocation: (portfolioId: string) =>
    api.get<AllocationData>(`/api/v1/portfolios/${portfolioId}/allocation`),

  getHealthScore: (portfolioId: string) =>
    api.get<HealthScore>(`/api/v1/portfolios/${portfolioId}/health`),

  getCorrelation: (portfolioId: string) =>
    api.get<{ symbols: string[]; matrix: number[][] }>(`/api/v1/portfolios/${portfolioId}/correlation`),
};
