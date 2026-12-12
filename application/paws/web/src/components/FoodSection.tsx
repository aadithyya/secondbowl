"use client";
import { useMemo, useState } from "react";
import type { Food } from "@/lib/api";
import { FoodCard } from "./FoodCard";

export function FoodSection({ foods, shelter, shelterName }: { foods: Food[]; shelter: string; shelterName: string }) {
  const cats = useMemo(() => [...new Set(foods.map((f) => f.category).filter(Boolean))].sort(), [foods]);
  const [cat, setCat] = useState("");
  const shown = foods.filter((f) => !cat || f.category === cat);
  return (
    <>
      {cats.length > 1 && (
        <div className="chips" role="group" aria-label="Filter food by type" style={{ marginBottom: 12 }}>
          <button className={`chip${!cat ? " active" : ""}`} aria-pressed={!cat} onClick={() => setCat("")}>All food</button>
          {cats.map((c) => (
            <button key={c} className={`chip${cat === c ? " active" : ""}`} aria-pressed={cat === c} onClick={() => setCat(cat === c ? "" : c)}>{c}</button>
          ))}
        </div>
      )}
      <ul className="list">{shown.map((f) => <FoodCard key={f.id} f={f} shelter={shelter} shelterName={shelterName} />)}</ul>
    </>
  );
}
