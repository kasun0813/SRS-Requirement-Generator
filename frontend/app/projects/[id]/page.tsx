"use client";
 
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { analyzeProject, createIssues, generateSrs, getProject } from "@/lib/api";
import type { Project } from "@/lib/types";
 
const buttonClass =
  "rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50";
 
export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [issueUrls, setIssueUrls] = useState<string[]>([]);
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
 
  function handleCreateIssues() {
    if (!window.confirm("Create real GitHub issues from this SRS?")) return;
    run("Creating GitHub issues...", async () => {
      const result = await createIssues(id);
      setIssueUrls(result.urls);
      setProject(await getProject(id));
    });
  }
 
  function handleDownload() {
    if (!project?.srs) return;
    const url = URL.createObjectURL(new Blob([project.srs], { type: "text/markdown" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${project.name}-SRS.md`;
    link.click();
    URL.revokeObjectURL(url);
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
 
      {project.srs && (
        <section className="space-y-4">
          <div className="flex gap-3">
            <button onClick={handleDownload} className={buttonClass}>
              Download SRS
            </button>
            {project.status === "srs_ready" && (
              <button onClick={handleCreateIssues} disabled={busy !== ""} className={buttonClass}>
                Create GitHub Issues
              </button>
            )}
          </div>
 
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
 
          <article className="prose max-w-none rounded-lg border border-gray-300 p-6 dark:prose-invert">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{project.srs}</ReactMarkdown>
          </article>
        </section>
      )}
    </main>
  );
}
 