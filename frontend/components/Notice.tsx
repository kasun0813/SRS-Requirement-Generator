import { card } from "@/lib/ui";

// Shows that the AI or the backend is working
export function BusyNotice({ message }: { message: string }) {
  // "Writing the SRS. This can take a few minutes..." becomes a title and a note
  const [title, ...rest] = message.split(". ");
  return (
    <div role="status" className={`${card} flex items-center gap-4 p-5`}>
      <span className="size-7 shrink-0 animate-spin rounded-full border-3 border-line border-t-brand-text motion-reduce:animate-none" />
      <div>
        <p className="font-heading text-lg font-semibold">{title}</p>
        {rest.length > 0 && <p className="text-sm text-muted">{rest.join(". ")}</p>}
      </div>
    </div>
  );
}

export function ErrorNotice({ message }: { message: string }) {
  return (
    <p
      role="alert"
      className="rounded-xl border border-danger bg-danger-soft px-5 py-4 text-danger"
    >
      {message}
    </p>
  );
}
