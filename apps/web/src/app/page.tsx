import Link from "next/link";
import { AiDisclaimer } from "@/components/ai-disclaimer";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getSession, homeForRole } from "@/lib/session";

export default async function Home() {
  const user = await getSession();
  return (
    <div className="space-y-6">
      <AiDisclaimer />
      <div className="space-y-1">
        <h1 className="page-title">İntibakAI</h1>
        <p className="page-lead">
          Ders denklik önerileri akademisyen onayına gider. Yapay zeka nihai karar vermez.
        </p>
      </div>
      <Card>
        <CardContent className="flex flex-col gap-4">
          <p className="text-sm text-muted-foreground">
            Pilot kapsam: muafiyet, DGS ve yatay geçiş. Lisansüstü başvuru bu sürümde kapalıdır.
          </p>
          <div className="flex flex-wrap gap-2">
            {user ? (
              <Button render={<Link href={homeForRole(user.role)} />}>Panoya git</Button>
            ) : (
              <Button render={<Link href="/login" />}>Giriş yap</Button>
            )}
            <Button render={<Link href="/kvkk" />} variant="outline">
              KVKK aydınlatma
            </Button>
            <Button render={<Link href="/help" />} variant="outline">
              Yardım
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
