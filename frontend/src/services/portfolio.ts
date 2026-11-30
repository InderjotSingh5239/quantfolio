import { api } from "./api";
import { Portfolio, PortfolioValuation, Holding, Transaction } from "@/types";

export interface PortfolioSummary {
  portfolio: PortfolioValuation;
  holdings: Holding[];
}

export const portfolioService = {
  listPortfolios: () => api.get<Portfolio[]>("/api/v1/portfolios"),
  
  getPortfolio: (id: string) => api.get<PortfolioSummary>(`/api/v1/portfolios/${id}`),
  
  createPortfolio: (data: { name: string; base_currency?: string; description?: string; initial_cash?: number }) =>
    api.post<Portfolio>("/api/v1/portfolios", data),
    
  seedDemo: () => api.post<Portfolio>("/api/v1/portfolios/demo/seed"),

  getHoldings: (portfolioId: string) => api.get<Holding[]>(`/api/v1/portfolios/${portfolioId}/holdings`),

  listTransactions: (portfolioId: string, limit = 50) =>
    api.get<Transaction[]>(`/api/v1/portfolios/${portfolioId}/transactions?limit=${limit}`),

  recordTransaction: (portfolioId: string, data: {
    type: "BUY" | "SELL" | "DEPOSIT" | "WITHDRAWAL" | "DIVIDEND";
    quantity: number;
    price: number;
    fees?: number;
    symbol?: string;
    asset_type?: string;
    notes?: string;
  }) => api.post<Transaction>(`/api/v1/portfolios/${portfolioId}/transactions`, data),
};
