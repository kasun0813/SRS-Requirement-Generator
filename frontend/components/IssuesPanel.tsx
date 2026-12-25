import Icon from "@/components/Icon";
import type { Project } from "@/lib/types";
import { card, cardTitle, field, pageTitle, primaryButton, secondaryButton } from "@/lib/ui";

type Props = {
  project: Project;
  busy: boolean;
  repoInput: string | null; // null = not changed
  onRepoChange: (repo: string) => void;
  onSaveRepo: (repo: string) => void;
  onCreateIssues: () => void;
};

export default function IssuesPanel({
  project,
  busy,
  repoInput,
  onRepoChange,
  onSaveRepo,
  onCreateIssues,
}: Props) {
  const { issues, github_repo: repo, status } = project;

  return (
    <section className="mx-auto max-w-4xl animate-rise space-y-5">
      <h1 className={pageTitle}>GitHub issues</h1>

      {issues.length === 0 && status === "design_ready" && (
        <div className={`${card} space-y-3 p-5`}>
          <label className={`block ${cardTitle}`}>
            GitHub repo for this project
            <input
              value={repoInput ?? repo ?? ""}
              onChange={(e) => onRepoChange(e.target.value)}
              placeholder="owner/repo-name or the GitHub link"
              className={`${field} mt-3 font-sans text-base font-normal`}
            />
          </label>
          <button
            onClick={() => onSaveRepo(repoInput ?? "")}
            disabled={busy || !repoInput?.trim()}
            className={repo ? secondaryButton : primaryButton}
          >
            Save repo
          </button>
        </div>
      )}

      {repo && status === "design_ready" && (
        <div className={`${card} flex flex-wrap items-center justify-between gap-4 p-5`}>
          <p>
            Issues will be created in <strong className="break-all">{repo}</strong>
          </p>
          <button
            onClick={onCreateIssues}
            disabled={busy || repoInput !== null}
            className={primaryButton}
          >
            {issues.length > 0 ? "Create remaining issues" : "Create GitHub issues"}
          </button>
        </div>
      )}

      {issues.length > 0 && (
        <ul className={`${card} divide-y divide-line overflow-hidden`}>
          {issues.map((issue) => (
            <li key={issue.id}>
              <a
                href={issue.url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center justify-between gap-4 px-5 py-3.5 transition-colors hover:bg-raised"
              >
                {issue.title}
                <Icon name="external" />
              </a>
            </li>
          ))}
        </ul>
      )}

      {status === "issues_created" && issues.length === 0 && (
        <p className="text-muted">The issues were created before links were saved here.</p>
      )}
    </section>
  );
}
