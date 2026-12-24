"use client";
 
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import MarkdownView from "@/components/MarkdownView";
import {
  analyzeProject,
  approveSrs,
  createIssues,
  generateDesign,
  generateSrs,
  getProject,
  reviseSrs,
  saveSrs,
} from "@/lib/api";
import type { Project } from "@/lib/types";
 
const buttonClass =
  "rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50";
 
export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [issueUrls, setIssueUrls] = useState<string[]>([]);
  const [draft, setDraft] = useState<string | null>(null); // null = not editing
  const [instructions, setInstructions] = useState("");
  const [designNotes, setDesignNotes] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
 
  useEffect(() => {
    getProject(id)
      .then(setProject)
      .catch(() => setError("Could not load the project."));
  }, [id]);
 
  // Show a busy message while an API call runs, and an error if it fails
  async function run(message: string, action: () => Promise<void>) {
    setBusy(message);
    setError("");
    try {
      await action();
    } catch {
      setError("Something went wrong. Check the backend terminal and try again.");
    } finally {
      setBusy("");
    }
  }
 
  function handleAnalyze() {
    run("Analyzing the transcript...", async () => {
      setProject(await analyzeProject(id));
    });
  }
 
  function handleGenerate() {
    const payload = (project?.questions ?? []).map((q, index) => ({
      question: q.question,
      answer: answers[index]?.trim() || "Not decided yet",
    }));
    run("Writing and reviewing the SRS. This can take a few minutes...", async () => {
      setProject(await generateSrs(id, payload));
    });
  }
 
  function handleSave(text: string) {
    run("Saving...", async () => {
      setProject(await saveSrs(id, text));
      setDraft(null);
    });
  }
 
  function handleRevise() {
    run("Updating the SRS with your changes...", async () => {
      setProject(await reviseSrs(id, instructions));
      setInstructions("");
    });
  }
 
  function handleApprove() {
    if (!window.confirm("Approve this SRS? You cannot edit it after this.")) return;
    run("Approving...", async () => {
      setProject(await approveSrs(id));
    });
  }
 
  function handleDesign() {
    run("Designing the system. This can take a few minutes...", async () => {
      setProject(await generateDesign(id, designNotes));
      setDesignNotes("");
    });
  }
 
  function handleCreateIssues() {
    if (!window.confirm("Create real GitHub issues from this SRS?")) return;
    run("Creating GitHub issues...", async () => {
      const result = await createIssues(id);
      setIssueUrls(result.urls);
      setProject(await getProject(id));
    });
  }
 
  if (!project) {
    return <main className="mx-auto w-full max-w-4xl p-8">{error || "Loading..."}</main>;
  }
 
  return (
    <main className="mx-auto w-full max-w-4xl space-y-6 p-8">
      <Link href="/" className="text-sm text-blue-600 hover:underline">
        Back to projects
      </Link>
 
      <div>
        <h1 className="text-2xl font-bold">{project.name}</h1>
        <p className="text-gray-500">
          {project.status}
          {project.score !== null && ` · Score: ${project.score}/10`}
        </p>
      </div>
 
      {busy && <p className="rounded-lg border border-blue-500 p-3">{busy}</p>}
      {error && <p className="text-red-500">{error}</p>}
 
      {project.status === "draft" && (
        <section className="space-y-4">
          <p className="whitespace-pre-wrap rounded-lg border border-gray-300 p-4">
            {project.transcript}
          </p>
          <button onClick={handleAnalyze} disabled={busy !== ""} className={buttonClass}>
            Analyze
          </button>
        </section>
      )}
 
      {project.status === "questions" && (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Clarification questions</h2>
 
          {(project.questions ?? []).map((q, index) => (
            <div key={index} className="space-y-3 rounded-lg border border-gray-300 p-4">
              <p className="font-medium">{q.question}</p>
              <p className="text-sm text-gray-500">{q.why_it_matters}</p>
 
              <div className="flex flex-wrap gap-2">
                {q.suggested_answers.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => setAnswers({ ...answers, [index]: suggestion })}
                    className={`rounded-full border px-3 py-1 text-sm ${
                      answers[index] === suggestion
                        ? "border-blue-600 bg-blue-600 text-white"
                        : "border-gray-300 hover:border-blue-500"
                    }`}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
 
              <input
                aria-label={`Answer for: ${q.question}`}
                placeholder="Pick a suggestion or type your own answer"
                value={answers[index] ?? ""}
                onChange={(e) => setAnswers({ ...answers, [index]: e.target.value })}
                className="w-full rounded-lg border border-gray-300 bg-transparent p-2"
              />
            </div>
          ))}
 
          <button onClick={handleGenerate} disabled={busy !== ""} className={buttonClass}>
            Generate SRS
          </button>
        </section>
      )}
 
      {["approved", "design_ready"].includes(project.status) && (
        <section className="space-y-3 rounded-lg border border-gray-300 p-4">
          <label className="block font-medium">
            {project.design ? "Change the design" : "Preferences for the design (optional)"}
            <textarea
              rows={3}
              value={designNotes}
              onChange={(e) => setDesignNotes(e.target.value)}
              placeholder="Example: The team knows React and Node.js. Keep hosting costs low"
              className="mt-2 w-full rounded-lg border border-gray-300 bg-transparent p-2 font-normal"
            />
          </label>
          <button
            onClick={handleDesign}
            disabled={busy !== "" || (project.design !== null && !designNotes.trim())}
            className={buttonClass}
          >
            {project.design ? "Update Design" : "Generate Design"}
          </button>
        </section>
      )}
 
      {project.design && (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Design and architecture</h2>
          {project.status === "design_ready" && (
            <button onClick={handleCreateIssues} disabled={busy !== ""} className={buttonClass}>
              Create GitHub Issues
            </button>
          )}
          <MarkdownView text={project.design} fileName={`${project.name} - Design`} />
        </section>
      )}
 
      {project.srs && (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">Requirements (SRS)</h2>
          {project.status === "srs_ready" && draft === null && (
            <div className="flex flex-wrap gap-3">
              <button
                onClick={() => setDraft(project.srs)}
                disabled={busy !== ""}
                className={buttonClass}
              >
                Edit SRS
              </button>
              <button onClick={handleApprove} disabled={busy !== ""} className={buttonClass}>
                Approve SRS
              </button>
            </div>
          )}
 
          {project.status === "srs_ready" && draft === null && (
            <div className="space-y-3 rounded-lg border border-gray-300 p-4">
              <label className="block font-medium">
                Something wrong or missing? Describe the change
                <textarea
                  rows={3}
                  value={instructions}
                  onChange={(e) => setInstructions(e.target.value)}
                  placeholder="Example: Add a requirement for the owner to create trainer schedules"
                  className="mt-2 w-full rounded-lg border border-gray-300 bg-transparent p-2 font-normal"
                />
              </label>
              <button
                onClick={handleRevise}
                disabled={busy !== "" || !instructions.trim()}
                className={buttonClass}
              >
                Update with AI
              </button>
            </div>
          )}
 
          {issueUrls.length > 0 && (
            <ul className="list-disc pl-5">
              {issueUrls.map((url) => (
                <li key={url}>
                  <a href={url} target="_blank" rel="noreferrer" className="text-blue-600 hover:underline">
                    {url}
                  </a>
                </li>
              ))}
            </ul>
          )}
 
          {draft === null ? (
            <MarkdownView text={project.srs} fileName={`${project.name} - SRS`} />
          ) : (
            <div className="space-y-3">
              <textarea
                aria-label="SRS text"
                rows={30}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                className="w-full rounded-lg border border-gray-300 bg-transparent p-4 font-mono text-sm"
              />
              <div className="flex gap-3">
                <button
                  onClick={() => handleSave(draft)}
                  disabled={busy !== "" || !draft.trim()}
                  className={buttonClass}
                >
                  Save
                </button>
                <button
                  onClick={() => setDraft(null)}
                  disabled={busy !== ""}
                  className="rounded-lg border border-gray-300 px-4 py-2 hover:border-blue-500"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
 