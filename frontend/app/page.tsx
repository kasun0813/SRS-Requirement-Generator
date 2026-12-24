import Link from "next/link";
import { listProjects } from "@/lib/api";
 
export default async function Dashboard() {
  const projects = await listProjects();
 
  return (
    <main className="mx-auto w-full max-w-4xl p-8">
      <div className="mb-8 flex items-center justify-between">
        <h1 className="text-2xl font-bold">SRS Generator</h1>
        <Link
          href="/projects/new"
          className="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700"
        >
          + New Project
        </Link>
      </div>
 
      {projects.length === 0 && <p className="text-gray-500">No projects yet.</p>}
 
      <ul className="space-y-3">
        {projects.map((project) => (
          <li key={project.id}>
            <Link
              href={`/projects/${project.id}`}
              className="flex items-center justify-between rounded-lg border border-gray-300 p-4 hover:border-blue-500"
            >
              <div>
                <p className="font-medium">{project.name}</p>
                <p className="text-sm text-gray-500">{project.created_at.slice(0, 10)}</p>
              </div>
              <div className="text-right text-sm">
                <p>{project.status}</p>
                {project.score !== null && (
                  <p className="text-gray-500">Score: {project.score}/10</p>
                )}
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
 