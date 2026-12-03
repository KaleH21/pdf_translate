import { connection } from "next/server";
import { Dashboard } from "../components/documents/dashboard";
import { checkApiHealth } from "./api-health";

export default async function HomePage() {
  await connection();
  return <Dashboard healthy={await checkApiHealth()} />;
}
