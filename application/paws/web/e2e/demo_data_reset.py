import sqlite3
def reset_db(db_path="/home/claude/paws/api/db.sqlite3"):
    """Return the demo database to its freshly seeded state (orders, favourites, photos, profile edits, test listings)."""
    db = sqlite3.connect(db_path)
    for t in ["receipts_evidencefile", "receipts_feedingreport", "receipts_shelterreceiptline", "receipts_shelterreceipt", "orders_payment", "orders_orderevent", "orders_orderitem", "orders_order", "shelters_savedshelter"]: db.execute(f"delete from {t}")
    ids = [r[0] for r in db.execute("select id from food_foodlisting where name='Test bowl'")]
    for i in ids: db.execute("delete from food_suitabilityreview where listing_id=?", (i,)); db.execute("delete from food_foodlisting where id=?", (i,))
    db.execute("update food_foodlisting set photo='', price_paise=case name when 'Dry kibble sack' then 45000 when 'Boiled egg and rice' then 9000 else 12000 end, available_qty=case name when 'Dry kibble sack' then 8 when 'Boiled egg and rice' then 15 else 20 end")
    db.execute("update shelters_shelter set cover_image='', current_need=case slug when 'demo-shelter-one' then 'Dry food and rice' else 'Boiled chicken and rice' end")
    db.commit()
