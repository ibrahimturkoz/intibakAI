import { VerifyReport } from "@/components/verify-report";

export default async function VerifyPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <VerifyReport reportId={id} />;
}
