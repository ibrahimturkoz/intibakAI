import { CommissionReview } from "@/components/commission-review";
import { getSession } from "@/lib/session";

export default async function CommissionReviewPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const user = await getSession();
  return <CommissionReview applicationId={id} canFinalize={user?.role === "commission_chair"} />;
}
