"use client";

import { useState } from "react";
import { generatePrototype, getProject, prototypeUrl } from "@/lib/api";
import type { Project } from "@/lib/types";

const buttonClass =
  "rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:opacity-50";
const secondaryClass =
  "rounded-lg border border-gray-300 px-4 py-2 hover:border-blue-500 disabled:opacity-50";

type Props = {
  project: Project;
  disabled: boolean;
  run: (message: string, action: () => Promise<void>) => void;
  onUpdate: (project: Project) => void;
};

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

  function generate(startOver = false, message = "Designing the prototype. This can take a few minutes...") {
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
    <section className="space-y-4 rounded-lg border border-gray-300 p-4">
      <h2 className="text-xl font-semibold">Prototype</h2>

      {started && !finished && (
        <p>
          {allReady
            ? "Every screen is ready. Checking them against the design is not finished yet."
            : `${ready} of ${screens.length} screens are ready.`}
        </p>
      )}

      {finished && project.prototype?.content === undefined && (
        <p>This is an older prototype. Press Start over to make one with more content that fits the project.</p>
      )}

      {coverage && (
        <p>
          Planned from the design: {coverage.design_total - coverage.design_missing.length} of{" "}
          {coverage.design_total} screens and steps, and{" "}
          {coverage.requirement_total - coverage.requirement_missing.length} of{" "}
          {coverage.requirement_total} requirements.
          {notShown.length > 0 && ` Not on a screen: ${notShown.join(", ")}.`}
        </p>
      )}

      {(!started || finished) && (
        <label className="block font-medium">
          {finished ? "Change the prototype" : "Preferences for the look (optional)"}
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={
              finished
                ? "Example: Use a green color and add a promo banner to Home"
                : "Example: The brand color is orange. The customer app is for phones"
            }
            className="mt-2 w-full rounded-lg border border-gray-300 bg-transparent p-2 font-normal"
          />
        </label>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          onClick={() => generate()}
          disabled={disabled || (finished && !notes.trim())}
          className={buttonClass}
        >
          {finished ? "Update Prototype" : started ? "Continue Prototype" : "Generate Prototype"}
        </button>
        {missingPhotos !== 0 && (
          <button
            onClick={() => generate(false, "Searching for photos...")}
            disabled={disabled || notes.trim() !== ""}
            className={secondaryClass}
          >
            {missingPhotos ? `Find ${missingPhotos} missing photos` : "Find photos"}
          </button>
        )}
        {started && (
          <button onClick={handleStartOver} disabled={disabled} className={secondaryClass}>
            Start over
          </button>
        )}
        {ready > 0 && (
          <>
            <a href={url} target="_blank" rel="noreferrer" className={secondaryClass}>
              Open full screen
            </a>
            <a href={`${url}?download=true`} className={secondaryClass}>
              Download for client
            </a>
          </>
        )}
      </div>

      {ready > 0 && (
        <iframe
          key={version}
          src={url}
          title={`${project.name} prototype`}
          sandbox="allow-scripts allow-popups"
          className="h-[75vh] w-full rounded-lg border border-gray-300 bg-white"
        />
      )}
    </section>
  );
}
