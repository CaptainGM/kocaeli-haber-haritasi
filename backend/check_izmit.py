from database import get_database
db = get_database()
docs = list(db.db.news.find({'location': {'$regex': 'İzmit', '$options': 'i'}}, {'title':1, 'location':1, 'latitude':1, 'longitude':1, '_id':0}))
print(f"Izmit haberleri: {len(docs)}\n")
for d in docs:
    print(f"  Konum: {d.get('location','?'):50s}  Koordinat: {d.get('latitude','?')}, {d.get('longitude','?')}")
    print(f"  Baslik: {d['title'][:80]}")
    print()
