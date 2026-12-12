import { notFound } from "next/navigation";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { BackBar } from "@/components/BackBar";
import { FoodSection } from "@/components/FoodSection";
import { Check, Pin } from "@/components/Icons";
import { Page } from "@/components/Page";
import { SaveButton } from "@/components/SaveButton";
import { TINT } from "@/components/ShelterCard";
import { serverGet, type Food, type Shelter } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ShelterPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const [s, food] = await Promise.all([
    serverGet<Shelter>(`/shelters/${slug}/`),
    serverGet<Food[]>(`/shelters/${slug}/food/`),
  ]);
  if (!s) notFound();
  return (
    <Page top={false}>
      <BackBar right={<SaveButton slug={s.slug} name={s.name} />} />
      <div className="cover" style={{ background: TINT[s.name.length % 5], height: 200, borderRadius: "var(--r-lg)", overflow: "hidden", position: "relative" }}>
        {s.cover_url ? (
          <img
            src={s.cover_url} srcSet={s.cover_srcset ?? undefined}
            width={s.cover_width ?? 560} height={s.cover_height ?? 264}
            sizes="(max-width: 700px) 100vw, 700px"
            alt={`Photo shared by ${s.name}`}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <AnimalCharacter character="blue-dog" pose="front" width={84} alt="" priority />
        )}
      </div>
      <h1 className="f-h1" style={{ marginTop: 16, marginBottom: 8 }}>{s.name}</h1>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
        <span className="badge dark"><Check width={13} height={13} /> Verified shelter</span>
        {s.demo && <span className="badge demo">Demo shelter (sample data)</span>}
        <span className="muted f-sm"><Pin width={14} height={14} style={{ marginRight: 4 }} />{s.locality}, {s.district}</span>
      </div>
      {s.description && <p className="f-body" style={{ margin: "0 0 16px" }}>{s.description}</p>}

      <div className="card" style={{ marginBottom: 20 }}>
        <h3 className="f-title-md" style={{ margin: 0 }}>Current needs</h3>
        {s.current_need ? <div className="f-body">{s.current_need}</div> : <div className="muted">Nothing listed right now.</div>}
        {s.dog_count != null && <div className="muted f-sm">Dogs in care: {s.dog_count}</div>}
        {s.receiving_hours && <div className="muted f-sm">Receives food: {s.receiving_hours}</div>}
        <div className="muted f-sm">The shelter's exact address is shared only with the kitchen that accepts your order.</div>
      </div>

      <h2 className="f-h3" style={{ marginBottom: 12 }}>Food approved for dogs</h2>
      {food === null ? (
        <p className="err" role="alert">We could not load food right now.</p>
      ) : food.length ? (
        <FoodSection foods={food} shelter={s.slug} shelterName={s.name} />
      ) : (
        <div className="empty">
          <AnimalCharacter character="black-dog" pose="front" width={120} alt="A black dog waiting" />
          <p className="muted">No approved food is available for this shelter right now.</p>
        </div>
      )}
    </Page>
  );
}
