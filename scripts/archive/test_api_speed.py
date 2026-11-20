import urllib.request
import time

try:
    start = time.time()
    req = urllib.request.Request("http://127.0.0.1:8000/api/dashboard/summary")
    urllib.request.urlopen(req)
except urllib.error.HTTPError as e:
    print(f"HTTPError: {e.code} (took {time.time() - start:.2f}s)")
except Exception as e:
    print(f"Error: {e} (took {time.time() - start:.2f}s)")
