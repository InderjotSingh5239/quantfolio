import { api } from "./api";
import { MonteCarloResult } from "@/types";

export const simulationService = {
  runSimulation: async (params: {
    portfolio_id: string;
    horizon_days: number;
    num_simulations: number;
    target_value?: number;
  }): Promise<MonteCarloResult> => {
    // 1. Submit job
    const job = await api.post<any>("/api/v1/simulate", params);

    // If completed immediately
    if (job.status === "COMPLETED" && job.result) {
      return job.result;
    }

    // 2. Poll job status
    const jobId = job.job_id;
    for (let i = 0; i < 30; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      const statusRes = await api.get<any>(`/api/v1/jobs/${jobId}`);
      if (statusRes.status === "COMPLETED" && statusRes.result) {
        return statusRes.result;
      }
      if (statusRes.status === "FAILED") {
        throw new Error(statusRes.error_message || "Simulation failed.");
      }
    }
    throw new Error("Simulation job timed out. Please try again.");
  },
};
