"""Smoke test: exercises the entire SafeDate flow with FastAPI's TestClient."""
import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def run():
    # 1. Register
    r = client.post("/auth/register", json={
        "email": "ana@example.com", "password": "supersafe1",
        "display_name": "Ana K.", "phone": "+381601112233",
    })
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    H = {"Authorization": f"Bearer {token}"}
    print("1. Register OK")

    # 2. Add a trusted contact
    r = client.post("/contacts", json={"name": "Maja R.", "phone": "+381641234512"}, headers=H)
    assert r.status_code == 200, r.text
    contact_id = r.json()["id"]
    print("2. Add contact OK ->", r.json()["name"])

    # 3. Start a SafeDate session
    r = client.post("/sessions", json={"contact_id": contact_id, "duration_hours": 2}, headers=H)
    assert r.status_code == 200, r.text
    session = r.json()
    sid, share = session["id"], session["share_token"]
    print("3. Start session OK -> track URL:", session["track_url"])

    # 4. Phone posts a location ping
    r = client.post(f"/sessions/{sid}/ping", json={"lat": 44.7866, "lng": 20.4489}, headers=H)
    assert r.status_code == 200, r.text
    print("4. Location ping OK")

    # 5. Contact tracks (public, token-only)
    r = client.get(f"/api/track-by-token/{share}")
    assert r.status_code == 200, r.text
    assert r.json()["latest"]["lat"] == 44.7866
    print("5. Track-by-token OK -> latest:", r.json()["latest"])

    # 6. Check-in
    r = client.post(f"/sessions/{sid}/checkin", headers=H)
    assert r.status_code == 200, r.text
    print("6. Check-in OK")

    # 7. SOS
    r = client.post(f"/sessions/{sid}/sos", json={"lat": 44.7866, "lng": 20.4489}, headers=H)
    assert r.status_code == 200, r.text
    print("7. SOS OK -> emergency dial:", r.json()["emergency_dial"])

    # 8. Image verification (mock)
    fake_img = io.BytesIO(b"\xff\xd8\xff" + b"x" * 500)  # minimal jpeg-ish bytes
    r = client.post("/verify/image",
                    files={"file": ("p.jpg", fake_img, "image/jpeg")}, headers=H)
    assert r.status_code == 200, r.text
    print("8. Image verify OK ->", r.json()["result"], f'({r.json()["match_count"]} matches)')

    # 9. End session -> pings purged
    r = client.post(f"/sessions/{sid}/end", headers=H)
    assert r.status_code == 200, r.text
    r = client.get(f"/api/track-by-token/{share}")
    assert r.json()["latest"] is None, "pings should be purged after end"
    print("9. End session OK -> location data purged")

    print("\nAll 9 steps passed. The full SafeDate flow works end to end.")


if __name__ == "__main__":
    run()
