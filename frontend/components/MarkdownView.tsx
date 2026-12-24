"use client";
 
import { isValidElement, useEffect, useId, useRef, useState, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
 
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
 
function MermaidDiagram({ chart }: { chart: string }) {
  const id = `mermaid-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const [svg, setSvg] = useState("");
  const [failed, setFailed] = useState(false);
 
  useEffect(() => {
    let active = true;
 
    async function draw() {
      try {
        const { default: mermaid } = await import("mermaid");
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          suppressErrorRendering: true,
        });
        const result = await mermaid.render(id, chart);
        if (active) {
          setSvg(result.svg);
          setFailed(false);
        }
      } catch {
        if (active) setFailed(true);
      }
    }
 
    draw();
    return () => {
      active = false;
    };
  }, [chart, id]);
 
  // The AI can write an invalid diagram, so show its text instead of breaking the page
  if (failed) return <pre>{chart}</pre>;
  if (!svg) return <p data-drawing>Drawing diagram...</p>;
  return (
    <div
      className="not-prose my-6 overflow-x-auto rounded-lg bg-white p-4"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
 
function CodeBlock({ children }: { children?: ReactNode }) {
  if (
    isValidElement<{ className?: string; children?: ReactNode }>(children) &&
    children.props.className?.includes("language-mermaid")
  ) {
    return <MermaidDiagram chart={String(children.props.children)} />;
  }
  return <pre>{children}</pre>;
}
 
const PRINT_CSS = `
  @page { size: A4; margin: 14mm; }
  html, body { background: white !important; color: black !important; font-family: Arial, sans-serif; }
  table { font-size: 11px; }
  td, th, code { overflow-wrap: anywhere; }
  pre { white-space: pre-wrap !important; border: 1px solid #ccc; }
  pre, pre code { background: white !important; color: black !important; }
  svg { max-width: 100% !important; max-height: 210mm; }
  tr, svg { break-inside: avoid; }
  h1, h2, h3, h4 { break-after: avoid; }
`;
 
function readPageCss() {
  return [...document.styleSheets]
    .map((sheet) => {
      try {
        return [...sheet.cssRules].map((rule) => rule.cssText).join("\n");
      } catch {
        return ""; // The browser does not let us read styles from other websites
      }
    })
    .join("\n");
}
 
function saveFile(content: Blob, fileName: string) {
  const url = URL.createObjectURL(content);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
}
 
// Copy the document without its screen styles, ready for paper
async function copyForPaper(article: HTMLElement) {
  // Wait until every diagram is drawn, so none is missing
  while (article.querySelector("[data-drawing]")) {
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
 
  const content = article.cloneNode(true) as HTMLElement;
  content.className = "prose max-w-none";
  return { html: content.outerHTML, css: readPageCss() + PRINT_CSS };
}
 
async function downloadPdf(article: HTMLElement, fileName: string) {
  const res = await fetch(`${API_URL}/pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(await copyForPaper(article)),
  });
  if (!res.ok) {
    const problem = await res.json().catch(() => null);
    throw new Error(problem?.detail ?? "Could not create the PDF");
  }
 
  saveFile(await res.blob(), `${fileName}.pdf`);
}
 
// Print only this document, not the whole page, by copying it into a hidden frame
async function printDocument(article: HTMLElement, fileName: string) {
  const { html, css } = await copyForPaper(article);
 
  const frame = document.createElement("iframe");
  frame.style.cssText = "position:fixed;left:-10000px;width:210mm;height:297mm;border:0";
  document.body.appendChild(frame);
  const page = frame.contentDocument;
  const view = frame.contentWindow;
  if (!page || !view) {
    frame.remove();
    throw new Error("Could not open the print window");
  }
 
  const style = page.createElement("style");
  style.textContent = css;
  page.head.appendChild(style);
  page.body.innerHTML = html;
  page.title = fileName;
 
  view.onafterprint = () => frame.remove();
  view.focus();
  view.print();
}
 
const buttonClass =
  "rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50";
const menuItemClass = "block w-full px-4 py-2 text-left hover:bg-blue-600 hover:text-white";
 
export default function MarkdownView({ text, fileName }: { text: string; fileName: string }) {
  const articleRef = useRef<HTMLElement>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
 
  async function run(
    label: string,
    action: (article: HTMLElement, fileName: string) => Promise<void>,
  ) {
    setMenuOpen(false);
    if (!articleRef.current) return;
    setBusy(label);
    setError("");
    try {
      await action(articleRef.current, fileName);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy("");
    }
  }
 
  function handleMarkdown() {
    setMenuOpen(false);
    saveFile(new Blob([text], { type: "text/markdown" }), `${fileName}.md`);
  }
 
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <div
          className="relative inline-block"
          onKeyDown={(e) => e.key === "Escape" && setMenuOpen(false)}
          onBlur={(e) => {
            // Close the menu when the user clicks or tabs outside it
            if (!e.currentTarget.contains(e.relatedTarget)) setMenuOpen(false);
          }}
        >
          <button
            onClick={() => setMenuOpen(!menuOpen)}
            disabled={busy !== ""}
            aria-expanded={menuOpen}
            className={buttonClass}
          >
            Download as ▾
          </button>
          {menuOpen && (
            <div className="absolute left-0 z-10 mt-1 w-48 overflow-hidden rounded-lg border border-gray-300 bg-white text-black shadow-lg">
              <button onClick={() => run("Creating PDF...", downloadPdf)} className={menuItemClass}>
                PDF (.pdf)
              </button>
              <button onClick={handleMarkdown} className={menuItemClass}>
                Markdown (.md)
              </button>
            </div>
          )}
        </div>
        <button
          onClick={() => run("Preparing to print...", printDocument)}
          disabled={busy !== ""}
          className={buttonClass}
        >
          Print
        </button>
      </div>
      {busy && <p>{busy}</p>}
      {error && <p className="text-red-500">{error}</p>}
      <article
        ref={articleRef}
        className="prose max-w-none rounded-lg border border-gray-300 p-6 dark:prose-invert"
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ pre: CodeBlock }}>
          {text}
        </ReactMarkdown>
      </article>
    </div>
  );
}
 