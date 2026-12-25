import type { Project } from "./types";

export type StepId = "transcript" | "questions" | "srs" | "design" | "prototype" | "issues";

export const STEPS: { id: StepId; label: string }[] = [
  { id: "transcript", label: "Transcript" },
  { id: "questions", label: "Questions" },
  { id: "srs", label: "SRS" },
  { id: "design", label: "Design" },
  { id: "prototype", label: "Prototype" },
  { id: "issues", label: "GitHub issues" },
];

// The dashboard list has no prototype details, so its last two steps share one column
export const DASHBOARD_STEPS = ["Transcript", "Questions", "SRS", "Design", "Prototype, issues"];

// For each status from the backend: how many dashboard steps are done, and what comes next
const PROGRESS: Record<string, { done: number; action: string; next: string }> = {
  draft: { done: 0, action: "Analyze", next: "Next: analyze the transcript" },
  questions: { done: 1, action: "Answer", next: "Next: answer the questions" },
  srs_ready: { done: 2, action: "Review", next: "Next: review the SRS" },
  approved: { done: 3, action: "Generate", next: "Next: generate the design" },
  design_ready: { done: 4, action: "Create", next: "Next: prototype and GitHub issues" },
  issues_created: { done: 5, action: "", next: "Finished" },
};

export function getProgress(status: string) {
  // Show a status we do not know as it is, instead of hiding it
  return PROGRESS[status] ?? { done: 0, action: status, next: status };
}

// The step to open first
export function currentStep(status: string): StepId {
  if (status === "draft") return "transcript";
  if (status === "questions") return "questions";
  if (status === "approved" || status === "design_ready") return "design";
  if (status === "issues_created") return "issues";
  return "srs";
}

// A step is open when there is something to see or do in it
export function isOpen(step: StepId, project: Project): boolean {
  switch (step) {
    case "transcript":
      return true;
    case "questions":
      return project.questions !== null && project.status !== "draft";
    case "srs":
      return project.srs !== null;
    case "design":
      return project.design !== null || project.status === "approved";
    case "prototype":
      return project.design !== null;
    case "issues":
      return ["design_ready", "issues_created"].includes(project.status);
  }
}

export function isDone(step: StepId, project: Project): boolean {
  const screens = project.prototype?.screens ?? [];
  switch (step) {
    case "transcript":
      return project.status !== "draft";
    case "questions":
      return project.srs !== null;
    case "srs":
      return ["approved", "design_ready", "issues_created"].includes(project.status);
    case "design":
      return project.design !== null;
    case "prototype":
      return (
        screens.length > 0 &&
        screens.every((screen) => screen.blocks?.length) &&
        project.prototype?.finished !== false
      );
    case "issues":
      return project.status === "issues_created";
  }
}

const MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");

// "2026-12-24T10:00:00" becomes "24 Dec 2026"
export function formatDate(value: string) {
  const [year, month, day] = value.slice(0, 10).split("-");
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}`;
}
