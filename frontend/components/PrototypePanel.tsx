"use client";

import { useState } from "react";
import Icon from "@/components/Icon";
import { generatePrototype, getProject, prototypeUrl } from "@/lib/api";
import type { Project } from "@/lib/types";
import {
  card,
  cardTitle,
  field,
  pageTitle,
  primaryButton,
  secondaryButton,
  secondaryLink,
} from "@/lib/ui";

type Props = {
  project: Project;
  disabled: boolean;
  run: (message: string, action: () => Promise<void>) => void;
  onUpdate: (project: Project) => void;
};

function Meter({ label, total, missing }: { label: string; total: number; missing: number }) {
  const shown = total - missing;
  return (
    <div className="space-y-1.5 text-sm">
      <p className="flex justify-between gap-3">
        {label}
        <span className="font-semibold">
          {shown} of {total}
        </span>
      </p>
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-badge">
        <div
          className="h-full rounded-full bg-brand-text"
          style={{ width: `${total ? (shown / total) * 100 : 0}%` }}
        />
      </div>
    </div>
  );
}

export default function PrototypePanel({ project, disabled, run, onUpdate }: Props) {
  const [notes, setNotes] = useState("");
  const [version, setVersion] = useState(0); // Changes to reload the preview

  const screens = project.prototype?.screens ?? [];
  const ready = screens.filter((screen) => screen.blocks?.length).length;
  const started = screens.length > 0;
  const allReady = started && ready === screens.length;
  const finished = allReady && project.prototype?.finished !== false;
  const coverage = finished ? project.prototype?.coverage : undefined;
  const notShown = coverage ? [...coverage.design_missing, ...coverage.requirement_missing] : [];
  // Prototypes made before photo search have no count, so offer the search for them too
  const missingPhotos = finished ? project.prototype?.missing_photos : 0;
  const url = prototypeUrl(project.id);

  function generate(
    startOver = false,
    message = "Designing the prototype. This can take a few minutes...",
  ) {
    run(message, async () => {
      try {
        onUpdate(await generatePrototype(project.id, notes, startOver));
        setNotes("");
      } catch (err) {
        // Some screens may be saved already, so show them before the error
        onUpdate(await getProject(project.id));
        throw err;
      } finally {
        setVersion((current) => current + 1);
      }
    });
  }

  function handleStartOver() {
    if (!window.confirm("Delete this prototype and design a new one?")) return;
    generate(true);
  }

  return (
    <section className="animate-rise space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className={pageTitle}>Prototype</h1>
        <div className="flex flex-wrap gap-2">
          {started && (
            <button onClick={handleStartOver} disabled={disabled} className={secondaryButton}>
              <Icon name="redo" />
              Start over
            </button>
          )}
          {missingPhotos !== 0 && (
            <button
              onClick={() => generate(false, "Searching for photos...")}
              disabled={disabled || notes.trim() !== ""}
              className={secondaryButton}
            >
              <Icon name="image" />
              {missingPhotos ? `Find ${missingPhotos} missing photos` : "Find photos"}
            </button>
          )}
          {ready > 0 && (
            <>
              <a href={url} target="_blank" rel="noreferrer" className={secondaryLink}>
                <Icon name="external" />
                Open full screen
              </a>
              <a href={`${url}?download=true`} className={secondaryLink}>
                <Icon name="download" />
                Download for client
              </a>
            </>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_19rem]">
        {ready > 0 ? (
          <iframe
            key={version}
            src={url}
            title={`${project.name} prototype`}
            sandbox="allow-scripts allow-popups"
            className="h-[78vh] w-full rounded-2xl border border-line bg-white shadow-card"
          />
        ) : (
          <div className={`${card} px-6 py-14 text-center`}>
            <h2 className={cardTitle}>No prototype yet</h2>
            <p className="mx-auto mt-2 max-w-md text-muted">
              The AI makes clickable screens from your design, so the client can try the app before
              you build it.
            </p>
          </div>
        )}

        <div className="space-y-4">
          {started && !finished && (
            <p className={`${card} p-5`}>
              {allReady
                ? "Every screen is ready. Checking them against the design is not finished yet."
                : `${ready} of ${screens.length} screens are ready.`}
            </p>
          )}

          {finished && project.prototype?.content === undefined && (
            <p className={`${card} p-5`}>
              This is an older prototype. Press Start over to make one with more content that fits
              the project.
            </p>
          )}

          {coverage && (
            <div className={`${card} space-y-4 p-5`}>
              <h2 className={cardTitle}>Planned from the design</h2>
              <Meter
                label="Screens and steps"
                total={coverage.design_total}
                missing={coverage.design_missing.length}
              />
              <Meter
                label="Requirements"
                total={coverage.requirement_total}
                missing={coverage.requirement_missing.length}
              />
              {notShown.length > 0 && (
                <p className="text-sm text-muted">Not on a screen: {notShown.join(", ")}.</p>
              )}
            </div>
          )}

          <div className={`${card} space-y-3 p-5`}>
            {(!started || finished) && (
              <label className={`block ${cardTitle}`}>
                {finished ? "Change the prototype" : "Preferences for the look (optional)"}
                <textarea
                  rows={4}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder={
                    finished
                      ? "Example: Use a green color and add a promo banner to Home"
                      : "Example: The brand color is orange. The customer app is for phones"
                  }
                  className={`${field} mt-3 font-sans text-sm font-normal`}
                />
              </label>
            )}
            <button
              onClick={() => generate()}
              disabled={disabled || (finished && !notes.trim())}
              className={`${primaryButton} w-full`}
            >
              {finished
                ? "Update prototype"
                : started
                  ? "Continue prototype"
                  : "Generate prototype"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
