import { Workspace } from "../../../components/documents/workspace";

export default async function DocumentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <Workspace key={id} id={id} />;
}
