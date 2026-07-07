import { redirect } from "next/navigation";

/** Research Lab is the default dashboard (legacy home archived under archive/legacy-dashboard/). */
export default function Home() {
  redirect("/research");
}
