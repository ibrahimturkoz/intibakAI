import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function Home() {
  return (
    <main className="mx-auto flex min-h-svh max-w-2xl flex-col justify-center gap-6 p-6">
      <Card>
        <CardHeader>
          <CardTitle>İntibakAI</CardTitle>
          <CardDescription>
            Ders denklik önerileri akademisyen onayına gider. Bu ekran altyapı iskeletidir.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <p className="text-muted-foreground text-sm">
            Yapay zeka nihai karar vermez. Sonuçlar komisyon incelemesine sunulur.
          </p>
          <Button type="button">Sistem hazır</Button>
        </CardContent>
      </Card>
    </main>
  );
}
