import type { Answer, Project, ProjectSummary } from "./types";
 
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
 
async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Request failed with status ${res.status}`);
  }
  return res.json();
}
 
export const listProjects = () => request<ProjectSummary[]>("/projects");
 
export const getProject = (id: string) => request<Project>(`/projects/${id}`);
 
export const createProject = (data: { name: string; transcript: string; competitors: string }) =>
  request<Project>("/projects", "POST", data);
 
export const analyzeProject = (id: string) =>
  request<Project>(`/projects/${id}/analyze`, "POST");
 
export const generateSrs = (id: string, answers: Answer[]) =>
  request<Project>(`/projects/${id}/generate-srs`, "POST", { answers });
 
export const saveSrs = (id: string, srs: string) =>
  request<Project>(`/projects/${id}/srs`, "PUT", { srs });
 
export const reviseSrs = (id: string, instructions: string) =>
  request<Project>(`/projects/${id}/revise`, "POST", { instructions });
 
export const approveSrs = (id: string) =>
  request<Project>(`/projects/${id}/approve`, "POST");
 
export const generateDesign = (id: string, instructions: string) =>
  request<Project>(`/projects/${id}/design`, "POST", { instructions });
 
export const createIssues = (id: string) =>
  request<{ created: number; urls: string[] }>(`/projects/${id}/create-issues`, "POST");
 