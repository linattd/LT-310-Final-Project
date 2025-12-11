import requests
import keys
from datetime import datetime, timezone, timedelta




def compute_route_time (origin, destination, arrival):
    API_KEY = keys.key_1
    baseurl = "https://routes.googleapis.com/directions/v2:computeRoutes"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline"
    }
    body = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "TRANSIT",
        "arrivalTime": arrival,
        "computeAlternativeRoutes": False
    }
    route = (requests.post( baseurl, headers=headers, json=body)).json()
    route_time = int((route["routes"][0]['duration'])[:-1])
    return route_time

compute_route_time("Seattle, Wa", "Portland, OR", "2025-12-10T09:00:00-08:00")


def get_events(days, service):
    service = service
    now = datetime.now(tz=timezone.utc)
    end = now + timedelta(days=days)
    events_result = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    events = events_result.get("items")
    if not events:
        return "<p>No events found</p>"
    return events



def compute_transit(events, origin, service):
    processed_events = []

    for event in events:
        # if event["id"] in processed_events:
        #     continue
        # processed_events.append(event["id"])
        summary = event["summary"]
        if "transit" in summary.lower():
            service.events().delete(calendarId="primary", eventId=event["id"]).execute()
        original_start = event["start"].get("dateTime")
        if not original_start:
            continue
        destination = event.get("location")
        if not destination:
            continue
        duration = compute_route_time(origin, destination, original_start)

        original_dt = datetime.fromisoformat(original_start)
        new_dt = original_dt - timedelta(seconds=duration)
        new_start = new_dt.isoformat()

        event = {
            'summary': event.get('summary') + " TRANSIT",
            'description': 'duration is ' + str(duration/60)+" minutes",
            'start': {
                'dateTime': new_start,
                'timeZone': 'America/Los_Angeles',
            },
            'end': {
                'dateTime': original_start,
                'timeZone': 'America/Los_Angeles',
            },
            'colorId': 5,
        }
        transit_event = service.events().insert(calendarId='primary', body=event).execute()



