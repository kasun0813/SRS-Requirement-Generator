import { BusyNotice } from "@/components/Notice";

export default function Loading() {
  return (
    <main className="mx-auto w-full max-w-3xl p-6">
      <BusyNotice message="Loading..." />
    </main>
  );
}
