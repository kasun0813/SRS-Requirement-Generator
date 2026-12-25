"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import IssuesPanel from "@/components/IssuesPanel";
import MarkdownView from "@/components/MarkdownView";
import { BusyNotice, ErrorNotice } from "@/components/Notice";
import PrototypePanel from "@/components/PrototypePanel";
import QuestionCard from "@/components/QuestionCard";
import ScoreRing from "@/components/ScoreRing";
import StepNav from "@/components/StepNav";
import {
  ApiError,
  analyzeProject,
  approveSrs,
  createIssues,
  generateDesign,
  generateSrs,
  getProject,
  reviseSrs,
  saveRepo,
  saveSrs,
} from "@/lib/api";
import { scrollToElement } from "@/lib/scroll";
import { currentStep, formatDate, isOpen, type StepId } from "@/lib/steps";
import type { Project } from "@/lib/types";
import { card, cardTitle, field, pageTitle, primaryButton, secondaryButton } from "@/lib/ui";

export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [repoInput, setRepoInput] = useState<string | null>(null); // null = not changed
  const [draft, setDraft] = useState<string | null>(null); // null = not editing
  const [instructions, setInstructions] = useState("");
  const [designNotes, setDesignNotes] = useState("");
  const [selected, setSelected] = useState<StepId | null>(null); // null = the current step
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    getProject(id)
      .then(setProject)
      .catch(() => setError("Could not load the project."));
  }, [id]);

  // Open a step (null = the current step) and scroll up to its start
  function openStep(next: StepId | null) {
    setSelected(next);
    scrollToElement(mainRef.current);
  }

  // Pick a suggested answer, then move on to the next question without an answer
  function pickAnswer(index: number, answer: string) {
    const updated = { ...answers, [index]: answer };
    setAnswers(updated);
    const next = (project?.questions ?? []).findIndex((_, i) => i > index && !updated[i]?.trim());
    if (next !== -1) scrollToElement(document.getElementById(`question-${next + 1}`), "center");
  }

  // Show a busy message while an API call runs, and an error if it fails
  async function run(message: string, action: () => Promise<void>) {
    setBusy(message);
    setError("");
    scrollToElement(mainRef.current); // The messages are at the top
    try {
      await action();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Something went wrong. Check the backend terminal and try again.",
      );
      scrollToElement(mainRef.current);
    } finally {
      setBusy("");
    }
  }

  function handleAnalyze() {
    run("Analyzing the transcript...", async () => {
      setProject(await analyzeProject(id));
      openStep(null);
    });
  }

  function handleGenerate() {
    const payload = (project?.questions ?? []).map((q, index) => ({
      question: q.question,
      answer: answers[index]?.trim() || "Not decided yet",
    }));
    run("Writing and reviewing the SRS. This can take a few minutes...", async () => {
      setProject(await generateSrs(id, payload));
      openStep(null);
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
      openStep(null);
    });
  }

  function handleDesign() {
    run("Designing the system. This can take a few minutes...", async () => {
      setProject(await generateDesign(id, designNotes));
      setDesignNotes("");
    });
  }

  function handleSaveRepo(repo: string) {
    run("Checking the repo on GitHub...", async () => {
      setProject(await saveRepo(id, repo));
      setRepoInput(null);
    });
  }

  function handleCreateIssues() {
    if (!window.confirm(`Create real GitHub issues in ${project?.github_repo}?`)) return;
    run("Writing and creating GitHub issues. This can take a few minutes...", async () => {
      try {
        setProject(await createIssues(id));
      } catch (err) {
        // Some issues may exist already, so show them before the error
        setProject(await getProject(id));
        throw err;
      }
    });
  }

  if (!project) {
    return (
      <main className="mx-auto w-full max-w-3xl p-6">
        {error ? <ErrorNotice message={error} /> : <BusyNotice message="Loading..." />}
      </main>
    );
  }

  const step = selected && isOpen(selected, project) ? selected : currentStep(project.status);
  const questions = project.questions ?? [];
  const answered = questions.filter((_, index) => answers[index]?.trim()).length;

  return (
    <div className="flex flex-1 flex-col lg:flex-row">
      <aside className="border-b border-line bg-card px-4 pt-4 pb-2 lg:w-64 lg:shrink-0 lg:border-r lg:border-b-0 lg:py-6">
        <div className="lg:sticky lg:top-21">
          <Link href="/" className="inline-flex items-center gap-1 text-sm hover:underline">
            <Icon name="back" />
            All projects
          </Link>
          <p className="mt-3 font-heading text-lg leading-snug font-semibold wrap-break-word lg:mt-5">
            {project.name}
          </p>
          <p className="mb-3 text-sm text-muted lg:mb-6">
            Created {formatDate(project.created_at)}
            {project.score !== null && ` · Score: ${project.score}/10`}
          </p>
          <StepNav project={project} active={step} onSelect={openStep} />
        </div>
      </aside>

      <main
        ref={mainRef}
        className="min-w-0 flex-1 scroll-mt-15 space-y-6 px-4 py-6 sm:px-6 lg:px-8 lg:py-8"
      >
        {busy && <BusyNotice message={busy} />}
        {error && <ErrorNotice message={error} />}

        {step === "transcript" && (
          <section className="mx-auto max-w-4xl animate-rise space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h1 className={pageTitle}>Transcript</h1>
              {project.status === "draft" && (
                <button onClick={handleAnalyze} disabled={busy !== ""} className={primaryButton}>
                  Analyze
                </button>
              )}
            </div>
            <p className={`${card} p-5 leading-relaxed wrap-break-word whitespace-pre-wrap sm:p-8`}>
              {project.transcript}
            </p>
          </section>
        )}

        {step === "questions" && project.status === "questions" && (
          <section className="mx-auto max-w-4xl animate-rise space-y-5">
            <div>
              <h1 className={pageTitle}>Clarification questions</h1>
              <p className="mt-1 text-muted">
                The transcript does not answer these. Your answers go into the SRS.
              </p>
            </div>

            {questions.map((question, index) => (
              <QuestionCard
                key={index}
                number={index + 1}
                question={question}
                answer={answers[index] ?? ""}
                onPick={(answer) => pickAnswer(index, answer)}
                onAnswer={(answer) => setAnswers({ ...answers, [index]: answer })}
              />
            ))}

            <div
              className={`${card} sticky bottom-4 flex flex-wrap items-center justify-between gap-3 px-5 py-4`}
            >
              <div>
                <p className="font-semibold">
                  {answered} of {questions.length} answered
                </p>
                <p className="text-sm text-muted">
                  Empty answers are saved as &quot;Not decided yet&quot;.
                </p>
              </div>
              <button onClick={handleGenerate} disabled={busy !== ""} className={primaryButton}>
                Generate SRS
              </button>
            </div>
          </section>
        )}

        {step === "questions" && project.status !== "questions" && (
          <section className="mx-auto max-w-4xl animate-rise space-y-5">
            <h1 className={pageTitle}>Your answers</h1>
            <dl className={`${card} divide-y divide-line px-5 sm:px-8`}>
              {(project.answers ?? []).map((item, index) => (
                <div key={index} className="py-5">
                  <dt className="font-semibold">{item.question}</dt>
                  <dd className="mt-1 text-muted">{item.answer}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}

        {step === "srs" && project.srs && (
          <div
            className={
              project.status === "srs_ready" && draft === null
                ? "grid animate-rise grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_19rem]"
                : "mx-auto max-w-5xl animate-rise"
            }
          >
            {draft === null ? (
              <MarkdownView
                title="Requirements (SRS)"
                text={project.srs}
                fileName={`${project.name} - SRS`}
                actions={
                  project.status === "srs_ready" && (
                    <button
                      onClick={() => setDraft(project.srs)}
                      disabled={busy !== ""}
                      className={secondaryButton}
                    >
                      <Icon name="edit" />
                      Edit
                    </button>
                  )
                }
              />
            ) : (
              <section className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h1 className={pageTitle}>Edit the SRS</h1>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setDraft(null)}
                      disabled={busy !== ""}
                      className={secondaryButton}
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => handleSave(draft)}
                      disabled={busy !== "" || !draft.trim()}
                      className={primaryButton}
                    >
                      Save
                    </button>
                  </div>
                </div>
                <textarea
                  aria-label="SRS text"
                  rows={30}
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  className={`${field} p-5 font-mono text-sm leading-relaxed`}
                />
              </section>
            )}

            {project.status === "srs_ready" && draft === null && (
              <div className="space-y-4 xl:sticky xl:top-21">
                <div className={`${card} p-5`}>
                  {project.score !== null && (
                    <div className="mb-4 flex items-center gap-4">
                      <ScoreRing score={project.score} />
                      <h2 className={cardTitle}>Review score</h2>
                    </div>
                  )}
                  <p className="mb-4 text-sm text-muted">
                    Read the document, then approve it to start the design. You cannot edit it after
                    that.
                  </p>
                  <button
                    onClick={handleApprove}
                    disabled={busy !== ""}
                    className={`${primaryButton} w-full`}
                  >
                    Approve SRS
                  </button>
                </div>

                <div className={`${card} space-y-3 p-5`}>
                  <label className={`block ${cardTitle}`}>
                    Something wrong or missing?
                    <textarea
                      rows={4}
                      value={instructions}
                      onChange={(e) => setInstructions(e.target.value)}
                      placeholder="Example: Add a requirement for the owner to create trainer schedules"
                      className={`${field} mt-3 font-sans text-sm font-normal`}
                    />
                  </label>
                  <button
                    onClick={handleRevise}
                    disabled={busy !== "" || !instructions.trim()}
                    className={`${secondaryButton} w-full`}
                  >
                    Update with AI
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {step === "design" && (
          <div
            className={
              project.design && project.status === "design_ready"
                ? "grid animate-rise grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_19rem]"
                : "mx-auto max-w-5xl animate-rise space-y-5"
            }
          >
            {project.design ? (
              <MarkdownView
                title="Design and architecture"
                text={project.design}
                fileName={`${project.name} - Design`}
              />
            ) : (
              <div>
                <h1 className={pageTitle}>Design and architecture</h1>
                <p className="mt-1 text-muted">
                  The SRS is approved. The AI can now plan how to build the system.
                </p>
              </div>
            )}

            {["approved", "design_ready"].includes(project.status) && (
              <div className="space-y-4 xl:sticky xl:top-21">
                {project.design && (
                  <div className={`${card} p-5`}>
                    <h2 className={cardTitle}>The design is ready</h2>
                    <p className="mt-1 mb-4 text-sm text-muted">
                      Next, make a prototype to show the client.
                    </p>
                    <button
                      onClick={() => openStep("prototype")}
                      className={`${primaryButton} w-full`}
                    >
                      Go to prototype
                    </button>
                  </div>
                )}

                <div className={`${card} space-y-3 p-5`}>
                  <label className={`block ${cardTitle}`}>
                    {project.design ? "Change the design" : "Preferences for the design (optional)"}
                    <textarea
                      rows={4}
                      value={designNotes}
                      onChange={(e) => setDesignNotes(e.target.value)}
                      placeholder="Example: The team knows React and Node.js. Keep hosting costs low"
                      className={`${field} mt-3 font-sans text-sm font-normal`}
                    />
                  </label>
                  <button
                    onClick={handleDesign}
                    disabled={busy !== "" || (project.design !== null && !designNotes.trim())}
                    className={project.design ? `${secondaryButton} w-full` : primaryButton}
                  >
                    {project.design ? "Update design" : "Generate design"}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Hidden instead of removed, so notes and the open prototype screen are kept */}
        {project.design && (
          <div hidden={step !== "prototype"}>
            <PrototypePanel
              project={project}
              disabled={busy !== ""}
              run={run}
              onUpdate={setProject}
            />
          </div>
        )}

        {step === "issues" && (
          <IssuesPanel
            project={project}
            busy={busy !== ""}
            repoInput={repoInput}
            onRepoChange={setRepoInput}
            onSaveRepo={handleSaveRepo}
            onCreateIssues={handleCreateIssues}
          />
        )}
      </main>
    </div>
  );
}
