import Link from "next/link";
import { Suspense } from "react";
import Icon from "@/components/Icon";
import { BusyNotice } from "@/components/Notice";
import { listProjects } from "@/lib/api";
import { DASHBOARD_STEPS, formatDate, getProgress } from "@/lib/steps";
import type { ProjectSummary } from "@/lib/types";
import { card, cardTitle, pageTitle, primaryLink } from "@/lib/ui";

const rowGrid =
  "md:grid md:grid-cols-[minmax(0,1.1fr)_minmax(0,2.4fr)_4.5rem] md:items-center md:gap-6";

function ProjectRow({ project, index }: { project: ProjectSummary; index: number }) {
  const { done, action, next } = getProgress(project.status);

  return (
    <li
      style={{ animationDelay: `${Math.min(index, 10) * 60}ms` }}
      className="animate-rise border-t border-line first:border-t-0"
    >
      <Link
        href={`/projects/${project.id}`}
        className={`relative block space-y-3 px-5 py-5 transition-colors duration-200 hover:bg-raised md:space-y-0 ${rowGrid}`}
      >
        <div className="pr-16 md:pr-0">
          <p className="font-semibold wrap-break-word">{project.name}</p>
          <p className="text-sm text-muted">{formatDate(project.created_at)}</p>
        </div>

        <div>
          <div aria-hidden="true" className="grid grid-cols-5 gap-1.5">
            {DASHBOARD_STEPS.map((step, column) => (
              <div
                key={step}
                className={`grid h-2 place-items-center overflow-hidden rounded-md text-sm md:h-9 ${
                  column < done
                    ? "bg-badge"
                    : column === done
                      ? "bg-brand font-semibold text-white shadow-brand"
                      : "border border-dashed border-line"
                }`}
              >
                <span className="hidden md:block">
                  {column < done && <Icon name="check" />}
                  {column === done && action}
                </span>
              </div>
            ))}
          </div>
          <p className="mt-2 text-sm md:sr-only">{next}</p>
        </div>

        <p className="absolute top-5 right-5 text-right text-sm text-muted md:static">
          {project.score !== null ? (
            <>
              <span className="sr-only">Score: </span>
              <span className="font-heading text-lg font-semibold text-ink">{project.score}</span>
              /10
            </>
          ) : (
            "No score"
          )}
        </p>
      </Link>
    </li>
  );
}

function ProjectList({ projects }: { projects: ProjectSummary[] }) {
  return (
    <div className={`${card} overflow-hidden`}>
      <div
        aria-hidden="true"
        className={`hidden border-b border-line bg-raised px-5 py-3 text-sm text-muted ${rowGrid}`}
      >
        <span>Project</span>
        <span className="grid grid-cols-5 gap-1.5 text-center">
          {DASHBOARD_STEPS.map((step) => (
            <span key={step}>{step}</span>
          ))}
        </span>
        <span className="text-right">Score</span>
      </div>
      <ul>
        {projects.map((project, index) => (
          <ProjectRow key={project.id} index={index} project={project} />
        ))}
      </ul>
    </div>
  );
}

async function Projects() {
  const projects = await listProjects();
  const active = projects.filter((project) => project.status !== "issues_created");
  const finished = projects.filter((project) => project.status === "issues_created");

  return (
    <>
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className={pageTitle}>Projects</h1>
          {active.length > 0 && (
            <p className="mt-1 text-muted">Purple shows the step that is waiting for you.</p>
          )}
        </div>
        <Link href="/projects/new" className={`${primaryLink} shrink-0`}>
          <Icon name="plus" />
          New project
        </Link>
      </div>

      {projects.length === 0 && (
        <div className={`${card} px-6 py-14 text-center`}>
          <h2 className={cardTitle}>No projects yet</h2>
          <p className="mx-auto mt-2 max-w-md text-muted">
            Add a client meeting transcript or a project idea. The AI turns it into an SRS, a
            design, a prototype and GitHub issues.
          </p>
        </div>
      )}

      {active.length > 0 && <ProjectList projects={active} />}

      {finished.length > 0 && (
        <section className="space-y-3">
          <h2 className={cardTitle}>Finished</h2>
          <ProjectList projects={finished} />
        </section>
      )}
    </>
  );
}

export default function Dashboard() {
  return (
    <main className="mx-auto w-full max-w-6xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
      <Suspense fallback={<BusyNotice message="Loading projects..." />}>
        <Projects />
      </Suspense>
    </main>
  );
}
