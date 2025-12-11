
from flask import Flask, redirect, url_for, session, request, render_template
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import os
import functions

app = Flask(__name__)
app.secret_key = "YOUR_SECRET_KEY"
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"  # ONLY for local testing

SCOPES = ["https://www.googleapis.com/auth/calendar"]
CLIENT_SECRETS_FILE = "credentials.json"


@app.route("/")
def index():
    #print(url_for("oauth2callback", _external=True))
    return render_template("specifications.html")

@app.route("/specifications", methods=["POST"])
def specifications():
    session["origin"]=request.form["user_origin"]
    session["days"]=request.form["user_days"]

    return redirect(url_for("login"))

@app.route("/login")
def login():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=url_for("oauth2callback", _external=True)
    )

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    session["state"] = state
    return redirect(authorization_url)


@app.route("/oauth2callback")
def oauth2callback():
    state = session["state"]

    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        state=state,
        redirect_uri=url_for("oauth2callback", _external=True)
    )

    flow.fetch_token(authorization_response=request.url)
    creds = flow.credentials

    # Store creds in session (or database in real apps)
    session["credentials"] = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": creds.scopes
    }

    return redirect(url_for("events"))


@app.route("/events", methods=["GET", "POST"])
def events():
    # if request.method == "GET":
    #     return "Wrong HTTP method", 400
    if "credentials" not in session:
        return redirect(url_for("login"))

    creds = Credentials(**session["credentials"])
    service = build("calendar", "v3", credentials=creds)

    days = int(session.get("days"))
    origin = session.get("origin")

    events_result = functions.get_events(days, service)
    calendar_id = (service.calendarList().get(calendarId="primary").execute())["id"]
    calendar_link = f"https://calendar.google.com/calendar/u/0/r?cid={calendar_id}"
    print(calendar_link)
    functions.compute_transit(events_result, origin, service)

    return render_template("end.html", calendar=calendar_link)
    # now = datetime.now(tz=timezone.utc).isoformat()
    # events_result = service.events().list(
    #     calendarId="primary",
    #     timeMin=now,
    #     maxResults=10,
    #     singleEvents=True,
    #     orderBy="startTime"
    # ).execute()
    #
    # items = events_result.get("items", [])
    #
    # if not items:
    #     return "<p>No events found</p>"
    #

    # for e in items:
    #     # start = e["start"].get("dateTime", e["start"].get("date"))
    #     # output += f"<p>{start} - {e.get('summary')} - {e.get('location')}</p>"
    #     original_start = e["start"].get("dateTime")
    #     if not original_start:
    #         continue
    #     summary = e["summary"]
    #     if "transit" in summary.lower():
    #         continue

        # original_dt = datetime.fromisoformat(original_start)
        # new_dt = original_dt - timedelta(hours=1)
        # new_start = new_dt.isoformat()
        #
        # event = {
        #     'summary': e.get('summary') + "transit",
        #     'location': '800 Howard St., San Francisco, CA 94103',
        #     'description': 'A chance to hear more about Google\'s developer products.',
        #     'start': {
        #         'dateTime': new_start,
        #         'timeZone': 'America/Los_Angeles',
        #     },
        #     'end': {
        #         'dateTime': original_start,
        #         'timeZone': 'America/Los_Angeles',
        #     },
        #     'colorId': 5,
        # }
        #
        # event = service.events().insert(calendarId='primary', body=event).execute()

    # print('Event created: %s' % (event.get('htmlLink')))

if __name__ == "__main__":
    app.run(debug=True)
