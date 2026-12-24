"use client";
 
import { useRouter } from "next/navigation";
import { useState, type ChangeEvent } from "react";
import { createProject } from "@/lib/api";
 
const fieldClass = "mt-1 w-full rounded-lg border border-gray-300 bg-transparent p-3";
 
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
    <main className="mx-auto w-full max-w-2xl p-8">
      <h1 className="mb-6 text-2xl font-bold">New Project</h1>
 
      <form onSubmit={handleSubmit} className="space-y-5">
        <label className="block">
          Project name
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            className={fieldClass}
          />
        </label>
 
        <label className="block">
          Upload transcript (.txt, .md, .vtt, .srt)
          <input
            type="file"
            accept=".txt,.md,.vtt,.srt"
            onChange={handleFile}
            className={`${fieldClass} cursor-pointer`}
          />
        </label>
 
        <label className="block">
          Project idea or meeting transcript
          <textarea
            required
            rows={10}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            className={fieldClass}
          />
        </label>
 
        <label className="block">
          Competitor details (optional)
          <textarea
            rows={4}
            value={competitors}
            onChange={(e) => setCompetitors(e.target.value)}
            className={fieldClass}
          />
        </label>
 
        {error && <p className="text-red-500">{error}</p>}
 
        <button
          type="submit"
          disabled={saving}
          className="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {saving ? "Creating..." : "Create Project"}
        </button>
      </form>
    </main>
  );
}
 