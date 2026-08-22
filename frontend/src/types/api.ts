export interface SourceCitation {
  index: number;
  chunk_id: string;
  document_id: string;
  case_name: string | null;
  court: string | null;
  citation: string | null;
  section_heading: string | null;
  source_url: string | null;
  excerpt: string;
  vector_score: number | null;
  bm25_score: number | null;
  rerank_score: number | null;
  was_cited_by_model: boolean;
}

export interface AskResponse {
  session_id: string;
  turn_id: string;
  answer: string;
  sources: SourceCitation[];
  is_low_confidence: boolean;
  was_cache_hit: boolean;
  timings_ms: Record<string, number>;
  model: string;
}

export interface AskRequest {
  question: string;
  session_id?: string | null;
  court_filter?: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  response?: AskResponse;
  pending?: boolean;
}

export interface DocumentSummary {
  id: string;
  case_name: string | null;
  court: string | null;
  docket_number: string | null;
  filed_date: string | null;
  citation: string | null;
  status: string;
  chunk_count: number;
  source_url: string;
}

export interface DocumentDetail extends DocumentSummary {
  cleaned_text: string | null;
  extra_metadata: Record<string, unknown>;
}

export interface DocumentSearchResponse {
  total: number;
  page: number;
  page_size: number;
  results: DocumentSummary[];
}

export interface IngestionJobSummary {
  id: string;
  source: string;
  status: string;
  documents_found: number;
  documents_ingested: number;
  documents_failed: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface MetricsSummary {
  corpus: {
    total_documents: number;
    indexed_documents: number;
  };
  queries_last_7d: {
    total: number;
    cache_hit_rate: number;
    low_confidence_rate: number;
    avg_retrieval_ms: number | null;
    avg_rerank_ms: number | null;
    avg_generation_ms: number | null;
    avg_total_ms: number | null;
  };
}
