# Sends normal requests and errors to the app for one minute
import json
import time
import urllib.error
import urllib.request

# "localhost" is slow on Windows, so use 127.0.0.1
URL = "http://127.0.0.1:5000"


def send(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    request = urllib.request.Request(URL + path, data, headers, method=method)
    try:
        status = urllib.request.urlopen(request).status
    except urllib.error.HTTPError as error:
        status = error.code
    print(method, path, status)


end = time.time() + 60
while time.time() < end:
    send("POST", "/notes", {"text": "buy milk"})
    send("GET", "/notes")
    send("GET", "/health")
    send("POST", "/notes", {})            # 400: no text
    send("DELETE", "/notes/9999")         # 404: note does not exist
    send("GET", "/demo?type=error")       # 500: server error
    send("GET", "/demo?type=slow")        # takes 1 second
    time.sleep(1)
