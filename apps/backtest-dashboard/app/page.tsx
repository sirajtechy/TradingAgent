import { redirect } from "next/navigation";

/** Backtest Lab is the default home — precision/recall is the first question. */
export default function Home() {
  redirect("/backtest-lab");
}
