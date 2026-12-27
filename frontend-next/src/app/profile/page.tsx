"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ErrorAlert, LoadingBlock, Notice } from "@/components/states";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { joinList, splitListInput } from "@/lib/cover";
import { friendlyError } from "@/lib/errors";
import { ApiError } from "@/lib/errors";
import {
  LENGTH_OPTIONS,
  PACING_OPTIONS,
  type LengthCategory,
  type Pacing,
} from "@/lib/types";

const ANY_PACING = "Any pacing";
const ANY_LENGTH = "Any length";

function includeCurrent<T extends string>(options: readonly T[], current: string): T[] {
  return current && !options.includes(current as T) ? [current as T, ...options] : [...options];
}

export default function ProfilePage() {
  const { user, token, status } = useAuth();
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [displayName, setDisplayName] = useState("");
  const [bio, setBio] = useState("");
  const [language, setLanguage] = useState("en");
  const [genres, setGenres] = useState("");
  const [themes, setThemes] = useState("");
  const [tones, setTones] = useState("");
  const [pacing, setPacing] = useState("");
  const [desiredLength, setDesiredLength] = useState("");
  const [avoid, setAvoid] = useState("");

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const profile = await api.getProfile(token);
      setDisplayName(profile.display_name ?? "");
      setBio(profile.bio ?? "");
      setLanguage(profile.preferred_language || "en");
      setGenres(joinList(profile.preferred_genres));
      const prefs = profile.reading_preferences;
      setThemes(joinList(prefs?.preferred_themes));
      setTones(joinList(prefs?.preferred_tones));
      setPacing(prefs?.pacing ?? "");
      setDesiredLength(prefs?.desired_length ?? "");
      setAvoid(joinList(prefs?.content_to_avoid));
      setError(null);
    } catch (err) {
      // Backend returns 404 before the first save; Streamlit treats that as
      // an empty profile. PUT /profile/ creates the row on first save.
      if (err instanceof ApiError && err.status === 404) {
        setError(null);
      } else {
        setError(friendlyError(err));
      }
    } finally {
      setLoaded(true);
    }
  }, [token]);

  useEffect(() => {
    if (status === "authenticated") void load();
  }, [status, load]);

  if (status === "loading") return <LoadingBlock label="Loading your profile…" />;
  if (!user) {
    return (
      <Notice>
        Please{" "}
        <Link href="/login" className="link-accent">
          log in
        </Link>{" "}
        to view your profile.
      </Notice>
    );
  }

  async function onSave(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    setError(null);
    setSaved(null);
    try {
      await api.updateProfile(
        {
          display_name: displayName.trim() || null,
          bio: bio.trim() || null,
          preferred_language: language.trim() || "en",
          preferred_genres: splitListInput(genres),
          reading_preferences: {
            preferred_themes: splitListInput(themes),
            preferred_tones: splitListInput(tones),
            pacing: pacing.trim() || null,
            desired_length: desiredLength.trim() || null,
            content_to_avoid: splitListInput(avoid),
          },
        },
        token,
      );
      setSaved("Profile preferences saved.");
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  const pacingOptions = includeCurrent(PACING_OPTIONS, pacing);
  const lengthOptions = includeCurrent(LENGTH_OPTIONS, desiredLength);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,320px)_minmax(0,1fr)] lg:items-start">
      <aside className="card-flat p-6">
        <p className="eyebrow">Account</p>
        <h2 className="mt-1 font-editorial text-2xl text-ink">{user.username}</h2>
        <p className="mt-1 break-all text-sm text-muted">{user.email}</p>
        <dl className="mt-4 space-y-2 text-sm">
          <div className="flex items-center justify-between gap-3">
            <dt className="text-muted">User ID</dt>
            <dd className="font-medium text-ink">{user.id}</dd>
          </div>
          <div className="flex items-center justify-between gap-3">
            <dt className="text-muted">Status</dt>
            <dd className="font-medium text-ink">{user.is_active ? "Active" : "Inactive"}</dd>
          </div>
        </dl>
        <p className="mt-4 text-xs text-faint">
          Reading preferences are used to rank personalized suggestions.
        </p>
      </aside>

      <section className="card-flat p-6">
        <h2 className="font-editorial text-2xl text-ink">Your Profile</h2>
        <p className="mt-1 text-sm text-muted">
          Tune how you describe your reading taste. These preferences feed personalized
          recommendations.
        </p>

        {!loaded ? (
          <LoadingBlock label="Loading preferences…" />
        ) : (
          <form onSubmit={onSave} className="mt-5 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="profile-name" className="text-xs font-medium text-muted">
                  Display name
                </label>
                <input
                  id="profile-name"
                  className="input mt-1"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="profile-lang" className="text-xs font-medium text-muted">
                  Preferred language
                </label>
                <input
                  id="profile-lang"
                  className="input mt-1"
                  maxLength={10}
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label htmlFor="profile-bio" className="text-xs font-medium text-muted">
                Bio
              </label>
              <textarea
                id="profile-bio"
                className="input mt-1 min-h-20"
                value={bio}
                onChange={(e) => setBio(e.target.value)}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="profile-genres" className="text-xs font-medium text-muted">
                  Preferred genres (comma separated)
                </label>
                <input
                  id="profile-genres"
                  className="input mt-1"
                  value={genres}
                  onChange={(e) => setGenres(e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="profile-themes" className="text-xs font-medium text-muted">
                  Themes you enjoy (comma separated)
                </label>
                <input
                  id="profile-themes"
                  className="input mt-1"
                  value={themes}
                  onChange={(e) => setThemes(e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="profile-tones" className="text-xs font-medium text-muted">
                  Tones you enjoy (comma separated)
                </label>
                <input
                  id="profile-tones"
                  className="input mt-1"
                  value={tones}
                  onChange={(e) => setTones(e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="profile-avoid" className="text-xs font-medium text-muted">
                  Content to avoid (comma separated)
                </label>
                <input
                  id="profile-avoid"
                  className="input mt-1"
                  value={avoid}
                  onChange={(e) => setAvoid(e.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="profile-pacing" className="text-xs font-medium text-muted">
                  Preferred pacing
                </label>
                <select
                  id="profile-pacing"
                  className="input mt-1"
                  value={pacing}
                  onChange={(e) => setPacing(e.target.value)}
                >
                  <option value="">{ANY_PACING}</option>
                  {pacingOptions.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="profile-length" className="text-xs font-medium text-muted">
                  Preferred story length
                </label>
                <select
                  id="profile-length"
                  className="input mt-1"
                  value={desiredLength}
                  onChange={(e) => setDesiredLength(e.target.value)}
                >
                  <option value="">{ANY_LENGTH}</option>
                  {lengthOptions.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button type="submit" className="btn-primary" disabled={busy}>
                {busy ? "Saving…" : "Save profile"}
              </button>
              {saved ? <p className="text-sm text-success">{saved}</p> : null}
            </div>
          </form>
        )}
        {error ? <ErrorAlert message={error} /> : null}
      </section>
    </div>
  );
}