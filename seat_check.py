"""
One-shot Banner 9 seat check, meant to be run on a schedule (GitHub Actions).
Sends a push notification via ntfy.sh if any watched section has an open seat.
The ntfy topic comes from the NTFY_TOPIC environment variable (a GitHub secret).
"""
import os
import sys
import requests

BASE_URL = "https://reg-prod.ec.aucegypt.edu/StudentRegistrationSsb"
TERM = "202715"
WATCH = [
    # (subject, course number, CRN)
    ("CORE", "2097", "20108"),
]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
REGISTER_URL = BASE_URL + "/ssb/registration"

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (personal seat monitor)"})


def start_term():
    r = session.post(
        f"{BASE_URL}/ssb/term/search?mode=search",
        data={"term": TERM},
        timeout=30,
    )
    r.raise_for_status()


def check(subject, number):
    params = {
        "txt_subject": subject,
        "txt_courseNumber": number,
        "txt_term": TERM,
        "pageOffset": 0,
        "pageMaxSize": 50,
        "sortColumn": "subjectDescription",
        "sortDirection": "asc",
    }
    r = session.get(f"{BASE_URL}/ssb/searchResults/searchResults", params=params, timeout=30)
    r.raise_for_status()
    return r.json().get("data") or []


def notify(msg):
    if not NTFY_TOPIC:
        print("NTFY_TOPIC is not set; cannot send notification")
        return
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=msg.encode("utf-8"),
        headers={"Title": "Seat available!", "Click": REGISTER_URL, "Priority": "high"},
        timeout=30,
    )


def main():
    start_term()
    for subject, number, crn in WATCH:
        found = False
        for sec in check(subject, number):
            if str(sec.get("courseReferenceNumber")) != crn:
                continue
            found = True
            seats = sec.get("seatsAvailable", 0)
            print(f"{subject} {number} CRN {crn}: {seats} seats open")
            if seats >= 0:
                notify(f"{subject} {number} (CRN {crn}) has {seats} seat(s) open. Register now!")
        if not found:
            print(f"CRN {crn} not found - check the subject code and term")
            sys.exit(1)


if __name__ == "__main__":
    main()
