"use client";

import React from "react";
import { Sidebar } from "@/components/layout/Sidebar";
import { Header } from "@/components/layout/Header";
import { TransactionModal } from "@/components/portfolio/TransactionModal";
import { PortfolioProvider, usePortfolio } from "@/context/PortfolioContext";
import { AuthGate } from "@/components/auth/AuthGate";

function DashboardLayoutContent({ children }: { children: React.ReactNode }) {
  const {
    selectedPortfolioId,
    setSelectedPortfolioId,
    isTradeModalOpen,
    setIsTradeModalOpen,
    refetchPortfolios,
  } = usePortfolio();

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Sidebar Navigation */}
      <Sidebar />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          selectedPortfolioId={selectedPortfolioId}
          onSelectPortfolio={setSelectedPortfolioId}
          onOpenTradeModal={() => setIsTradeModalOpen(true)}
        />

        <main className="flex-1 p-6 md:p-8 max-w-7xl w-full mx-auto space-y-6">
          {children}
        </main>
      </div>

      {/* Trade Execution Modal */}
      {selectedPortfolioId && (
        <TransactionModal
          isOpen={isTradeModalOpen}
          onClose={() => setIsTradeModalOpen(false)}
          portfolioId={selectedPortfolioId}
          onSuccess={() => refetchPortfolios()}
        />
      )}
    </div>
  );
}

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthGate>
      <PortfolioProvider>
        <DashboardLayoutContent>{children}</DashboardLayoutContent>
      </PortfolioProvider>
    </AuthGate>
  );
}
