export type MatrixMetrics = {
  TP: number;
  FP: number;
  TN: number;
  FN: number;
  precision_pct?: number | null;
  recall_pct?: number | null;
  accuracy_pct?: number | null;
  f1_pct?: number | null;
};

export type TradeRow = {
  ticker: string;
  sector?: string;
  phoenix_signal?: string;
  phoenix_score?: number;
  classification: string;
  target_hit?: boolean;
};
