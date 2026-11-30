"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { portfolioService } from "@/services/portfolio";
import { Portfolio } from "@/types";

interface PortfolioContextType {
  portfolios: Portfolio[];
  selectedPortfolioId: string;
  setSelectedPortfolioId: (id: string) => void;
  selectedPortfolio?: Portfolio;
  isTradeModalOpen: boolean;
  setIsTradeModalOpen: (open: boolean) => void;
  refetchPortfolios: () => void;
}

const PortfolioContext = createContext<PortfolioContextType | undefined>(undefined);

export function PortfolioProvider({ children }: { children: React.ReactNode }) {
  const [selectedPortfolioId, setSelectedPortfolioId] = useState<string>("");
  const [isTradeModalOpen, setIsTradeModalOpen] = useState(false);

  const { data: portfolios = [], refetch } = useQuery({
    queryKey: ["portfolios"],
    queryFn: portfolioService.listPortfolios,
  });

  useEffect(() => {
    if (portfolios.length > 0 && !selectedPortfolioId) {
      setSelectedPortfolioId(portfolios[0].id);
    }
  }, [portfolios, selectedPortfolioId]);

  const selectedPortfolio =
    portfolios.find((p) => p.id === selectedPortfolioId) || portfolios[0];

  return (
    <PortfolioContext.Provider
      value={{
        portfolios,
        selectedPortfolioId,
        setSelectedPortfolioId,
        selectedPortfolio,
        isTradeModalOpen,
        setIsTradeModalOpen,
        refetchPortfolios: refetch,
      }}
    >
      {children}
    </PortfolioContext.Provider>
  );
}

export function usePortfolio() {
  const context = useContext(PortfolioContext);
  if (!context) {
    throw new Error("usePortfolio must be used within a PortfolioProvider");
  }
  return context;
}
