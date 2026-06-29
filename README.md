# SafeCircle — bezbednosna aplikacija za sigurno upoznavanje

MVP backend (FastAPI) za aplikaciju koja pomaže ljudima — pre svega ženama —
da budu bezbedni pri onlajn upoznavanju. Fokus je na **prevenciji i zaštiti**,
ne na prikupljanju tuđih podataka.

## Šta radi (faza 1)

- **SafeDate** — korisnik aktivira sesiju pre sastanka; poverljivi kontakt
  dobija SMS sa linkom za praćenje lokacije uživo (kontaktu ne treba nalog).
- **SOS** — jedan poziv šalje lokaciju kontaktu i vraća link za hitan poziv.
- **Check-in** — "sve je u redu" dugme.
- **Verifikacija slike** — reverse image search otkriva lažne profile.
- **Privatnost ugrađena** — trag lokacije se briše čim sesija završi.

Ono čega namerno **nema**: anonimno ocenjivanje ljudi, "objavi info o nekom",
liste ljudi, lookup tuđih podataka. To su pravno i etički neodrživi delovi —
ova verzija je dizajnirana da sme da postoji.

## Pokretanje (bez ijednog eksternog naloga)

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Zatim otvori:
- `http://localhost:8000/docs` — interaktivna API dokumentacija
- `http://localhost:8000/track/{token}` — stranica za praćenje (pogled kontakta)

SMS i verifikacija slike rade u "mock" režimu lokalno — SMS poruke se ispisuju
u konzoli, a verifikacija vraća deterministički rezultat. Da uključiš prave
servise, popuni `.env` (vidi `.env.example`).

## Test

```bash
python3 test_flow.py
```

Prolazi kroz svih 9 koraka: registracija → kontakt → sesija → ping → praćenje
→ check-in → SOS → verifikacija → kraj (sa brisanjem lokacije).

## Struktura

```
app/
  main.py            # FastAPI app, tracking stranica
  database.py        # SQLAlchemy (SQLite podrazumevano, Postgres preko DATABASE_URL)
  models.py          # 6 tabela
  schemas.py         # Pydantic šeme
  security.py        # bcrypt + JWT
  routes/
    auth.py          # register, login
    contacts.py      # poverljivi kontakti
    sessions.py      # SafeDate flow (srce aplikacije) + SOS
    verify.py        # verifikacija slike
  services/
    notify.py        # Twilio SMS (sa fallback-om)
    verify.py        # Google Vision (sa mock-om)
  static/
    track.html       # mapa uživo za kontakt (Leaflet)
client/
  safedate.js        # React Native (Expo) helper za mobilnu stranu
```

## Produkcija — sledeći koraci

- Zameni `create_all` Alembic migracijama.
- Pređi na PostgreSQL (`DATABASE_URL`).
- Dodaj cron/background job koji briše `location_pings` starije od 24h.
- WebSocket umesto pollinga za praćenje uživo (opciono).
- Verifikacija identiteta (Onfido/Veriff) za "Verified" bedž — faza 3.
