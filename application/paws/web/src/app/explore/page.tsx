import { ExploreList } from "@/components/ExploreList";
import { Page } from "@/components/Page";
import { serverGet, type Shelter } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Explore({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q } = await searchParams;
  const shelters = await serverGet<Shelter[]>("/shelters/");
  return (
    <Page>
      <h1 className="f-h1" style={{ margin: "8px 0 4px" }}>Find a shelter</h1>
      <p className="muted f-body" style={{ margin: "0 0 16px" }}>Find a place where your support matters.</p>
      {shelters === null ? (
        <p className="err" role="alert">We could not load shelters right now.</p>
      ) : (
        <ExploreList shelters={shelters} initialQ={q ?? ""} />
      )}
    </Page>
  );
}
