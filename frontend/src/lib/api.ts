import { apiClient } from "@/lib/apiClient";
import type {
  AskRequest,
  AskResponse,
  DocumentDetail,
  DocumentSearchResponse,
  IngestionJobSummary,
  MetricsSummary,
} from "@/types/api";

export async function askQuestion(payload: AskRequest): Promise<AskResponse> {
  const { data } = await apiClient.post<AskResponse>("/chat/ask", payload);
  return data;
}

export async function getTurnEvidence(turnId: string) {
  const { data } = await apiClient.get(`/chat/turns/${turnId}/evidence`);
  return data;
}

export async function searchDocuments(params: {
  q?: string;
  court?: string;
  page?: number;
  page_size?: number;
}): Promise<DocumentSearchResponse> {
  const { data } = await apiClient.get<DocumentSearchResponse>("/documents/search", { params });
  return data;
}

export async function getDocument(id: string): Promise<DocumentDetail> {
  const { data } = await apiClient.get<DocumentDetail>(`/documents/${id}`);
  return data;
}

export async function listIngestionJobs(): Promise<IngestionJobSummary[]> {
  const { data } = await apiClient.get<IngestionJobSummary[]>("/admin/ingestion-jobs");
  return data;
}

export async function startIngestionJob(payload: {
  court?: string;
  query?: string;
  max_results: number;
}): Promise<IngestionJobSummary> {
  const { data } = await apiClient.post<IngestionJobSummary>("/admin/ingestion-jobs", payload);
  return data;
}

export async function getMetricsSummary(): Promise<MetricsSummary> {
  const { data } = await apiClient.get<MetricsSummary>("/metrics/summary");
  return data;
}
