import { api } from "./api";
import { OptimizationResult } from "@/types";

export const optimizationService = {
  runOptimization: async (params: {
    portfolio_id?: string;
    symbols?: string[];
    method: string;
    target_return?: number;
    min_weight?: number;
    max_weight?: number;
    lookback_days?: number;
  }): Promise<OptimizationResult> => {
    // 1. Submit job
    const job = await api.post<any>("/api/v1/optimize", params);
    
    // If completed immediately (e.g. eager mode)
    if (job.status === "COMPLETED" && job.result) {
      return job.result;
    }

    // 2. Poll job status
    const jobId = job.job_id;
    for (let i = 0; i < 90; i++) {
      await new Promise((r) => setTimeout(r, 2000));
      const statusRes = await api.get<any>(`/api/v1/jobs/${jobId}`);
      if (statusRes.status === "COMPLETED" && statusRes.result) {
        return statusRes.result;
      }
      if (statusRes.status === "FAILED") {
        throw new Error(statusRes.error_message || "Optimization failed.");
      }
    }
    throw new Error("Optimization job timed out. Please try again.");
  },
};
