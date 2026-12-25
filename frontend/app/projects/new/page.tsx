"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type ChangeEvent } from "react";
import Icon from "@/components/Icon";
import { ErrorNotice } from "@/components/Notice";
import { createProject } from "@/lib/api";
import { card, field, pageTitle, primaryButton, secondaryLink } from "@/lib/ui";

export default function NewProject() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [transcript, setTranscript] = useState("");
  const [competitors, setCompetitors] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Read the chosen text file in the browser and put its content in the textarea
  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      setTranscript(await file.text());
      setError("");
    } catch {
      setError("Could not read the file.");
    }
  }

  async function handleSubmit(event: { preventDefault: () => void }) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const project = await createProject({ name, transcript, competitors });
      router.push(`/projects/${project.id}`);
    } catch {
      setError("Could not create the project. Is the backend running?");
      setSaving(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-6xl animate-rise px-4 py-8 sm:px-6 sm:py-10">
      <Link href="/" className="inline-flex items-center gap-1 text-sm hover:underline">
        <Icon name="back" />
        All projects
      </Link>
      <h1 className={`${pageTitle} mt-4`}>New project</h1>
      <p className="mt-1 text-muted">
        Add the client meeting. The AI reads it and asks you about anything that is missing.
      </p>

      <form
        onSubmit={handleSubmit}
        className="mt-8 grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]"
      >
        <div className={`${card} overflow-hidden`}>
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-raised px-5 py-4">
            <div>
              <label htmlFor="transcript" className="font-semibold">
                Project idea or meeting transcript
              </label>
              <p className="text-sm text-muted">
                Paste the text, or upload a .txt, .md, .vtt or .srt file
              </p>
            </div>
            <label
              className={`${secondaryLink} cursor-pointer focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-brand-text`}
            >
              <Icon name="upload" />
              Upload transcript
              <input
                type="file"
                accept=".txt,.md,.vtt,.srt"
                onChange={handleFile}
                className="sr-only"
              />
            </label>
          </div>
          <textarea
            id="transcript"
            required
            rows={18}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            className="block w-full resize-y bg-field px-5 py-4 leading-relaxed focus-visible:-outline-offset-2"
          />
        </div>

        <div className={`${card} space-y-5 p-5`}>
          <label className="block font-semibold">
            Project name
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className={`${field} mt-2 font-normal`}
            />
          </label>

          <label className="block font-semibold">
            Competitor details <span className="font-normal text-muted">(optional)</span>
            <textarea
              rows={6}
              value={competitors}
              onChange={(e) => setCompetitors(e.target.value)}
              className={`${field} mt-2 font-normal`}
            />
          </label>

          {error && <ErrorNotice message={error} />}

          <button type="submit" disabled={saving} className={`${primaryButton} w-full`}>
            {saving ? "Creating..." : "Create project"}
          </button>
        </div>
      </form>
    </main>
  );
}
