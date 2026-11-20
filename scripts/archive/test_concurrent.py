import urllib.request
import concurrent.futures
import time

def fetch_url(url):
    try:
        start = time.time()
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            status = response.status
            return f"{url}: {status} (took {time.time()-start:.2f}s)"
    except urllib.error.HTTPError as e:
        return f"{url}: HTTPError {e.code} (took {time.time()-start:.2f}s)"
    except Exception as e:
        return f"{url}: ERROR {e} (took {time.time()-start:.2f}s)"

def main():
    endpoints = [
        "http://127.0.0.1:8000/api/dashboard/summary",
        "http://127.0.0.1:8000/api/dashboard/widgets",
        "http://127.0.0.1:8000/api/sales/list",
        "http://127.0.0.1:8000/api/expenses/list",
        "http://127.0.0.1:8000/api/inventory/list",
        "http://127.0.0.1:8000/api/ai/recommendations",
        "http://127.0.0.1:8000/api/products/list",
        "http://127.0.0.1:8000/api/forecast/list",
        "http://127.0.0.1:8000/api/assistant/settings",
        "http://127.0.0.1:8000/api/assistant/insights"
    ]
    
    print("Testing 10 concurrent requests to backend...")
    start_total = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(fetch_url, endpoints))
        
    for res in results:
        print(res)
        
    print(f"Total time: {time.time() - start_total:.2f}s")

if __name__ == "__main__":
    main()
