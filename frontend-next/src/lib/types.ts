/**
 * Shared API types mirroring the FastAPI Pydantic schemas:
 * backend/schemas/{auth,book,profile,recommendation,evaluation}.py
 */

export interface UserResponse {
  id: number;
  username: string;
  email: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export type ReadingStatus =
  | "Want to Read"
  | "Reading"
  | "Completed"
  | "On Hold"
  | "Dropped";

export const READING_STATUSES: ReadingStatus[] = [
  "Want to Read",
  "Reading",
  "Completed",
  "On Hold",
  "Dropped",
];

export type Pacing = "Slow" | "Moderate" | "Fast";
export type LengthCategory = "Short" | "Medium" | "Long" | "Epic";

export interface Book {
  id: number;
  title: string;
  author: string | null;
  description: string | null;
  source: string;
  external_id: string | null;
  cover_url: string | null;
  genres: string[];
  themes: string[];
  tags: string[];
  tone: string | null;
  pacing: Pacing | null;
  length_category: LengthCategory | null;
  /** Authenticated caller's library status for this book; null when not shelved/guest. */
  status: string | null;
  created_at: string;
  updated_at: string;
}

export interface BookCreateRequest {
  title: string;
  author?: string | null;
  description?: string | null;
  source?: string;
  external_id?: string | null;
  cover_url?: string | null;
  genres?: string[];
  themes?: string[];
  tags?: string[];
  tone?: string | null;
  pacing?: Pacing | null;
  length_category?: LengthCategory | null;
  status?: ReadingStatus | null;
}

export interface BookUpdateRequest {
  genres?: string[] | null;
  themes?: string[] | null;
  tags?: string[] | null;
  tone?: string | null;
  pacing?: Pacing | null;
  length_category?: LengthCategory | null;
}

export interface RoyalRoadImportRequest {
  url: string;
}

export interface LibraryEntryCreateRequest {
  status?: ReadingStatus;
  rating?: number | null;
  chapters_read?: number | null;
  personal_notes?: string | null;
}

export interface LibraryEntryUpdateRequest {
  status?: ReadingStatus;
  rating?: number | null;
  chapters_read?: number | null;
  personal_notes?: string | null;
}

export interface LibraryEntry {
  book_id: number;
  status: ReadingStatus;
  rating: number | null;
  chapters_read: number | null;
  date_added: string;
  updated_at: string;
  personal_notes: string | null;
  book: Book;
}

export interface ReadingPreferences {
  preferred_themes: string[];
  preferred_tones: string[];
  pacing: string | null;
  desired_length: string | null;
  content_to_avoid: string[];
}

export interface ProfileResponse {
  user_id: number;
  display_name: string | null;
  bio: string | null;
  preferred_language: string;
  preferred_genres: string[];
  reading_preferences: ReadingPreferences | null;
  created_at: string;
  updated_at: string;
}

export interface ProfileUpdateRequest {
  display_name?: string | null;
  bio?: string | null;
  preferred_language?: string;
  preferred_genres?: string[] | null;
  reading_preferences?: ReadingPreferences | null;
}

export interface ExternalBook {
  candidate_id: string;
  title: string;
  author: string | null;
  description: string | null;
  cover_url: string | null;
  source: string;
  external_id: string;
  source_url: string;
  genres: string[];
  tags: string[];
  metadata_available: boolean;
  source_domain: string | null;
  discovery_provider: string | null;
  metadata_provenance: string | null;
  source_urls: string[];
  review_source_domains: string[];
  review_count: number;
}

export interface BookSourceReference {
  source: string;
  external_id: string | null;
  url: string | null;
}

export interface RatingEvidence {
  source: string;
  average_rating: number;
  rating_count: number;
  rating_scale: number;
  reference_url: string | null;
}

export interface ReviewFinding {
  kind: "strength" | "criticism";
  finding: string;
  review_count: number;
  source_references: string[];
}

export interface SuitabilityEvaluation {
  suitability: "strong" | "moderate" | "weak" | "insufficient evidence";
  description_evidence_status: "available" | "unavailable";
  description_assessment: string | null;
  metadata_evidence_status: "available" | "unavailable";
  metadata_assessment: string | null;
  rating_evidence_status: "available" | "unavailable";
  ratings: RatingEvidence[];
  rating_interpretation: string | null;
  review_evidence_status: "available" | "unavailable";
  review_sentiment: "positive" | "mixed" | "neutral" | "negative" | null;
  review_count_assessed: number;
  review_source_domains: string[];
  recurring_review_findings: ReviewFinding[];
  missing_data: string[];
}

export interface Recommendation {
  book: Book | null;
  external_book: ExternalBook | null;
  source_reference: BookSourceReference | null;
  /** Relevance score 0-100; explicitly not a probability. */
  score: number;
  explanation: string;
  matching_preferences: string[];
  matching_genres: string[];
  matching_evidence: string[];
  analyst_rank: number | null;
  evaluation: SuitabilityEvaluation | null;
  evidence_confidence: "high" | "medium" | "low" | "unknown" | null;
  relevance_score: number | null;
}

export interface RecommendationSearchRequest {
  query?: string;
  limit: number;
  genre_filter?: string | null;
  theme_filter?: string | null;
  tone_filter?: string | null;
  pacing_filter?: string | null;
  length_filter?: string | null;
}

export type RecommendationMode =
  | "agentic"
  | "semantic"
  | "deterministic_fallback"
  | "live_research";

export interface RecommendationSearchResponse {
  recommendations: Recommendation[];
  potential_matches?: Recommendation[];
  mode: RecommendationMode;
  message: string | null;
  research_status: "complete" | "partial" | "degraded" | null;
}

export interface HealthResponse {
  status: string;
  application?: string;
  database?: string;
}

/** Option lists mirrored from frontend/app.py (Streamlit) constants. */
export const GENRE_OPTIONS = [
  "Fantasy",
  "Progression Fantasy",
  "LitRPG",
  "Academy",
  "Mystery",
  "Science Fiction",
  "Romance",
  "Adventure",
  "Horror",
  "Historical",
] as const;

export const THEME_OPTIONS = [
  "Survival",
  "Revenge",
  "Family",
  "Friendship",
  "Found Family",
  "Political Intrigue",
  "Coming of Age",
  "Redemption",
  "Competition",
] as const;

export const TAG_OPTIONS = [
  "Progression",
  "Slow Burn",
  "Academy",
  "Found Family",
  "Portal Fantasy",
] as const;

export const TONE_OPTIONS = [
  "Dark",
  "Humorous",
  "Hopeful",
  "Grim",
  "Lighthearted",
  "Serious",
  "Other",
] as const;

export const PACING_OPTIONS: Pacing[] = ["Slow", "Moderate", "Fast"];
export const LENGTH_OPTIONS: LengthCategory[] = ["Short", "Medium", "Long", "Epic"];
