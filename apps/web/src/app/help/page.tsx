import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const FAQ = [
  {
    q: "Yapay zeka muafiyet kararı verir mi?",
    a: "Hayır. Sistem yalnızca öneri üretir. Nihai karar komisyonundur.",
  },
  {
    q: "Başvuru için açık rıza gerekli mi?",
    a: "Hayır. İşleme dayanağı kanun, hukuki yükümlülük ve öğrencinin hakkıdır. Açık rıza yalnız isteğe bağlı ölçüm ve bildirim içindir.",
  },
  {
    q: "Yabancı dildeki izlencede Türkçe onay yoksa ne olur?",
    a: "Eksik evrak / elle kontrol uyarısı çıkar. Başvuru durmaz; ön inceleme komisyona gider.",
  },
  {
    q: "Lisansüstü başvuru açılır mı?",
    a: "Bu fazda hayır. Tür seçimi muafiyet, DGS ve yatay geçiş ile sınırlıdır.",
  },
];

export default function HelpPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Yardım ve SSS</h1>
      {FAQ.map((item) => (
        <Card key={item.q}>
          <CardHeader>
            <CardTitle>{item.q}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm">{item.a}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
