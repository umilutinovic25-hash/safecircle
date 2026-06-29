/**
 * SafeCircle — React Native client helper (Expo)
 *
 * This is the mobile side of the SafeDate flow. Drop it into an Expo app and
 * wire the functions to your screens. It shows the two hard parts:
 *   1. starting a session and looping location pings every 30s
 *   2. firing SOS
 *
 * Install in your Expo project:
 *   npx expo install expo-location
 */
import * as Location from "expo-location";

const API = "http://localhost:8000"; // your backend URL

let pingTimer = null;

async function authHeaders(token) {
  return { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
}

/** Start a SafeDate session and begin sending location every 30s. */
export async function startSafeDate(token, contactId, durationHours = 2) {
  // 1. Ask for location permission
  const { status } = await Location.requestForegroundPermissionsAsync();
  if (status !== "granted") throw new Error("Location permission required");

  // 2. Create the session — backend SMSes the contact a track link
  const res = await fetch(`${API}/sessions`, {
    method: "POST",
    headers: await authHeaders(token),
    body: JSON.stringify({ contact_id: contactId, duration_hours: durationHours }),
  });
  const session = await res.json();

  // 3. Start the ping loop
  pingTimer = setInterval(async () => {
    const loc = await Location.getCurrentPositionAsync({});
    await fetch(`${API}/sessions/${session.id}/ping`, {
      method: "POST",
      headers: await authHeaders(token),
      body: JSON.stringify({ lat: loc.coords.latitude, lng: loc.coords.longitude }),
    });
  }, 30000);

  return session; // contains share_token + track_url
}

/** Tap "I'm OK". */
export async function checkIn(token, sessionId) {
  await fetch(`${API}/sessions/${sessionId}/checkin`, {
    method: "POST",
    headers: await authHeaders(token),
  });
}

/** Fire SOS — sends current location to the contact and returns a dial link. */
export async function triggerSOS(token, sessionId) {
  let coords = {};
  try {
    const loc = await Location.getCurrentPositionAsync({});
    coords = { lat: loc.coords.latitude, lng: loc.coords.longitude };
  } catch (_) {}
  const res = await fetch(`${API}/sessions/${sessionId}/sos`, {
    method: "POST",
    headers: await authHeaders(token),
    body: JSON.stringify(coords),
  });
  return res.json(); // { ok, emergency_dial: "tel:192" }
}

/** End the session — backend purges the location trail. */
export async function endSafeDate(token, sessionId) {
  if (pingTimer) clearInterval(pingTimer);
  pingTimer = null;
  await fetch(`${API}/sessions/${sessionId}/end`, {
    method: "POST",
    headers: await authHeaders(token),
  });
}
