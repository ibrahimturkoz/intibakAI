const BODY = [
  "Contact: mailto:kvkk@bartin.edu.tr",
  "Expires: 2027-12-29T00:00:00.000Z",
  "Preferred-Languages: tr, en",
  "Policy: /kvkk",
  "Canonical: /.well-known/security.txt",
  "",
].join("\n");

export function GET() {
  return new Response(BODY, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}
