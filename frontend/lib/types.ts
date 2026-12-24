export type Question = {
  topic: string;
  question: string;
  why_it_matters: string;
  suggested_answers: string[];
};
 
export type Answer = {
  question: string;
  answer: string;
};
 
export type Issue = {
  id: string;
  title: string;
  url: string;
};
 
export type ProjectSummary = {
  id: string;
  name: string;
  status: string;
  score: number | null;
  created_at: string;
};
 
export type Project = ProjectSummary & {
  transcript: string;
  competitors: string;
  questions: Question[] | null;
  answers: Answer[] | null;
  srs: string | null;
  design: string | null;
  github_repo: string | null;
  issues: Issue[];
};
 