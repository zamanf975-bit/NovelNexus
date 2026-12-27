"use client";

import Link from "next/link";
import type { Recommendation } from "@/lib/types";
import { BookCover } from "./book-cover";
import { sourceBadge } from "./book-card";

/**
 * Recommendation result card: explanation and evidence are rendered exactly
 * as returned by the backend (score is relevance 0-100, not a probability).
 * Mirrors the evidence rendering in the Streamlit Discover page.
 */
export function RecommendationCard({ recommendation }: { recommendation: Recommendation }) {
  const book = recommendation.book;
  const external = recommendation.external_book;
  const title = book?.title ?? external?.title ?? "Untitled book";
  const author = book?.author ?? external?.author;
  const description = book?.description ?? external?.description;
  const genres = book?.genres ?? external?.genres ?? [];
  const sourceLabel = book ? sourceBadge(book.source) : external ? sourceBadge(external.source) : null;

  const urls: string[] = [];
  const primary = recommendation.source_reference?.url ?? external?.source_url ?? null;
  if (primary) urls.push(primary);
  for (const u of external?.source_urls ?? []) {
    if (!urls.includes(u)) urls.push(u);
  }

  const ev = recommendation.evaluation;
  const score = Number.isFinite(recommendation.score) ? recommendation.score : 0;
  const scorePct = Math.max(0, Math.min(100, score));

  return (
    <article className="flex flex-col gap-4 rounded-xl border border-soft bg-surface p-4 transition hover:border-[var(--border-strong)] sm:flex-row">
      <div className="w-32 shrink-0 self-start sm:w-36">
        <BookCover
          title={title}
          author={author}
          coverUrl={book?.cover_url ?? external?.cover_url}
        />
      </div>
      <div className="min-w-0 flex-1">
        {book ? (
          <Link
            href={`/books/${book.id}`}
            className="font-editorial text-xl text-ink hover:text-accent"
          >
            {title}
          </Link>
        ) : (
          <h3 className="font-editorial text-xl text-ink">{title}</h3>
        )}
        <p className="mt-0.5 text-sm text-muted">By {author || "Unknown author"}</p>
        {external && (external.discovery_provider || external.source_domain) ? (
          <p className="mt-0.5 text-xs text-faint">
            External web discovery via {external.discovery_provider || "direct"}
            {external.source_domain ? ` · ${external.source_domain}` : ""}
          </p>
        ) : null}
        {sourceLabel ? (
          <p className="mt-1 text-[11px] font-semibold tracking-wider text-accent">
            {sourceLabel}
          </p>
        ) : null}
        {description ? <p className="mt-2 text-sm text-muted">{description}</p> : null}

        <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
          <span>
            Relevance: {Math.round(score)}/100 (not a probability)
            {recommendation.relevance_score != null
              ? ` · Relevance score ${recommendation.relevance_score.toFixed(1)}`
              : ""}
            {recommendation.evidence_confidence
              ? ` · Evidence confidence: ${recommendation.evidence_confidence}`
              : ""}
            {recommendation.analyst_rank
              ? ` · Analyst rank: ${recommendation.analyst_rank}`
              : ""}
          </span>
        </div>
        <div
          className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-3"
          role="progressbar"
          aria-valuenow={Math.round(scorePct)}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Relevance score out of 100"
        >
          <span className="block h-full bg-accent" style={{ width: `${scorePct}%` }} />
        </div>

        <p className="mt-3 text-sm leading-relaxed text-ink">{recommendation.explanation}</p>

        {recommendation.matching_preferences.length > 0 ||
        recommendation.matching_genres.length > 0 ||
        recommendation.matching_evidence.length > 0 ? (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {[...recommendation.matching_genres, ...recommendation.matching_preferences].map((m) => (
              <span key={`m-${m}`} className="chip">
                {m}
              </span>
            ))}
            {recommendation.matching_evidence.map((m) => (
              <span key={`e-${m}`} className="chip border-[var(--border-strong)] text-muted">
                {m}
              </span>
            ))}
          </div>
        ) : null}

        {genres.length > 0 ? (
          <p className="mt-2 text-xs text-faint">Genres: {genres.join(", ")}</p>
        ) : null}

        {urls.length > 0 ? (
          <div className="mt-2 text-sm">
            {urls.length === 1 ? (
              <a
                href={urls[0]}
                target="_blank"
                rel="noreferrer"
                className="link-accent"
              >
                Open source record
              </a>
            ) : (
              <>
                <span className="font-medium text-muted">Source records:</span>
                <ol className="list-inside list-decimal text-muted">
                  {urls.map((u) => (
                    <li key={u}>
                      <a
                        href={u}
                        target="_blank"
                        rel="noreferrer"
                        className="break-all text-accent underline-offset-2 hover:underline"
                      >
                        {u}
                      </a>
                    </li>
                  ))}
                </ol>
              </>
            )}
          </div>
        ) : null}

        {(external?.review_source_domains?.length ?? 0) > 0 ? (
          <p className="mt-1 text-xs text-faint">
            Review sources: {external!.review_source_domains.join(", ")} ({external!.review_count}{" "}
            review snippets)
          </p>
        ) : null}

        {ev ? (
          <details className="mt-3 rounded-lg border border-soft bg-surface-2 px-3 py-2">
            <summary className="cursor-pointer text-sm font-medium text-ink">
              Suitability and evidence
            </summary>
            <div className="mt-2 space-y-2 text-sm text-muted">
              <p>
                Suitability assessment:{" "}
                <span className="font-semibold text-ink">
                  {ev.suitability.charAt(0).toUpperCase() + ev.suitability.slice(1)}
                </span>
              </p>
              {ev.description_assessment ? <p>Description evidence: {ev.description_assessment}</p> : null}
              {ev.metadata_assessment ? <p>Structured metadata evidence: {ev.metadata_assessment}</p> : null}
              {ev.rating_evidence_status === "available" ? (
                <div>
                  <p className="text-muted">
                    Source ratings (popularity context, not personal fit):
                  </p>
                  <ul className="list-inside list-disc">
                    {ev.ratings.map((r, i) => (
                      <li key={`${r.source}-${i}`}>
                        {r.source}: {r.average_rating}/{r.rating_scale} from {r.rating_count} ratings
                      </li>
                    ))}
                  </ul>
                  {ev.rating_interpretation ? <p>{ev.rating_interpretation}</p> : null}
                </div>
              ) : (
                <p className="text-muted">Source rating evidence unavailable.</p>
              )}
              {ev.review_evidence_status === "available" ? (
                <div>
                  <p className="text-muted">
                    Review evidence analyzed: {ev.review_count_assessed} snippets from{" "}
                    {new Set(ev.review_source_domains).size} independent domain
                    {new Set(ev.review_source_domains).size === 1 ? "" : "s"}
                    {ev.review_source_domains.length > 0
                      ? ` (${ev.review_source_domains.join(", ")})`
                      : ""}
                  </p>
                  {ev.review_sentiment ? <p>Review sentiment: {ev.review_sentiment}</p> : null}
                  {ev.recurring_review_findings.map((f, i) => (
                    <p key={i}>
                      Recurring {f.kind}: {f.finding} ({f.review_count} cited reviews
                      {f.source_references.length > 0 ? `; sources: ${f.source_references.join(", ")}` : ""})
                    </p>
                  ))}
                </div>
              ) : (
                <p className="text-muted">Reader review evidence unavailable.</p>
              )}
              {ev.missing_data.map((m) => (
                <p key={m} className="text-muted">
                  Missing data: {m}
                </p>
              ))}
            </div>
          </details>
        ) : null}
      </div>
    </article>
  );
}