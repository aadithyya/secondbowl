import { notFound } from "next/navigation";
import { BackBar } from "@/components/BackBar";
import { FoodActions } from "@/components/FoodActions";
import { Bowl, Check } from "@/components/Icons";
import { Page } from "@/components/Page";
import { serverGet, type Food, type Shelter } from "@/lib/api";
import { inr, METHOD_LABEL } from "@/lib/format";

export const dynamic = "force-dynamic";

export default async function FoodPage({ params }: { params: Promise<{ slug: string; id: string }> }) {
  const { slug, id } = await params;
  const [s, f] = await Promise.all([
    serverGet<Shelter>(`/shelters/${slug}/`),
    serverGet<Food>(`/shelters/${slug}/food/${id}/`),
  ]);
  if (!s || !f) notFound();

  // food_json marks demo food (suitability: "Demo food, not veterinary approved"); the badge says so plainly.
  return (
    <Page top={false}>
      <BackBar title="Food details" />
      <div className="food-photo" style={{ color: "var(--accent)" }}>
        {f.photo_url ? (
          <img
            src={f.photo_url} srcSet={f.photo_srcset ?? undefined}
            width={f.photo_width ?? 560} height={f.photo_height ?? 380}
            sizes="(max-width: 700px) 100vw, 700px"
            alt={`Photo of ${f.name} from ${f.provider}`}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <Bowl width={72} height={72} />
        )}
      </div>
      <div className="row" style={{ marginTop: 16, alignItems: "flex-start" }}>
        <h1 className="f-h2" style={{ margin: 0 }}>{f.name}</h1>
        <span className="price" style={{ fontSize: "var(--fs-h3)" }}>{inr(f.price_paise)}</span>
      </div>
      <span className="muted f-sm">{f.provider} · {f.quantity_label} · {f.available_qty} left{f.category ? ` · ${f.category}` : ""}</span>
      <div style={{ margin: "12px 0" }}>
        {f.demo
          ? <span className="badge demo">Demo food: sample data, never veterinary approved</span>
          : <span className="badge ok"><Check width={13} height={13} /> Approved for dogs</span>}
      </div>

      <div className="food-detail-grid">
        <div className="card">
          <h3 className="f-title-md" style={{ margin: 0 }}>Ingredients</h3>
          <div className="f-body">{f.ingredients}</div>
        </div>
        {(f.preparation || f.seasoning || f.shelf_life_hours) && (
          <div className="card">
            <h3 className="f-title-md" style={{ margin: 0 }}>How it was made</h3>
            <dl className="kv">
              {f.preparation && <><dt>Preparation</dt><dd>{f.preparation}</dd></>}
              {f.seasoning && <><dt>Salt and seasoning</dt><dd>{f.seasoning}</dd></>}
              {f.shelf_life_hours && <><dt>Best used within</dt><dd>{f.shelf_life_hours} hours</dd></>}
              {f.cross_contamination && <><dt>Kitchen notes</dt><dd>{f.cross_contamination}</dd></>}
            </dl>
          </div>
        )}
        {f.storage_info && (
          <div className="card">
            <h3 className="f-title-md" style={{ margin: 0 }}>Storage and handling</h3>
            <div className="f-body">{f.storage_info}</div>
          </div>
        )}
        <div className="card">
          <h3 className="f-title-md" style={{ margin: 0 }}>How it can reach {s.name}</h3>
          {f.fulfillment_methods.map((m) => <div key={m} className="f-body">{METHOD_LABEL[m] ?? m}</div>)}
        </div>
      </div>

      <FoodActions food={f} shelter={s.slug} shelterName={s.name} />
    </Page>
  );
}
