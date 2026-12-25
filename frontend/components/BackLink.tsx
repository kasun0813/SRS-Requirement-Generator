import Link from "next/link";
import Icon from "@/components/Icon";

// The "All projects" button at the top of a page
export default function BackLink({ className = "" }: { className?: string }) {
  return (
    <Link
      href="/"
      className={`group flex w-fit items-center gap-2.5 rounded-xl border border-line bg-raised p-1.5 pr-4 text-sm font-semibold transition duration-200 hover:border-brand-text active:scale-[0.98] ${className}`}
    >
      <span className="grid size-7 place-items-center rounded-lg bg-brand-soft text-brand-text transition duration-200 group-hover:-translate-x-0.5 group-hover:bg-brand group-hover:text-white">
        <Icon name="arrow" />
      </span>
      All projects
    </Link>
  );
}
