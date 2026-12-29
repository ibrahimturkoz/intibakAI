import { StudentWizard } from "@/components/student-wizard";

export default async function StudentApplicationPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <StudentWizard applicationId={id} />;
}
