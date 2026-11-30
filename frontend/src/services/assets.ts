import { api } from "./api";
import { AssetSearchItem, AssetQuote } from "@/types";

export const assetService = {
  search: (q: string) => api.get<AssetSearchItem[]>(`/api/v1/assets/search?q=${encodeURIComponent(q)}`),
  getQuote: (symbol: string, assetType: string = "stock") =>
    api.get<AssetQuote>(`/api/v1/assets/${symbol}/quote?asset_type=${assetType}`),
  getMarketStatus: () => api.get<any>("/api/v1/assets/market/status"),
};
