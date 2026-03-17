from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.request
import json
from concurrent.futures import ThreadPoolExecutor

# Your Redmine Details
BASE_API = "https://redmine.prohorizon.in:3000/issues.json?status_id=*&key=16eac9e2365e5e3b2f398ee4b16dd30f815d2dd7"

def fetch_page(offset):
    url = f"{BASE_API}&limit=100&offset={offset}"
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read())
    except Exception as e:
        print(f"Error fetching offset {offset}: {e}")
        return None

class FastProxy(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/issues":
            # 1. Get the first page to find out the total count
            first_page = fetch_page(0)
            if not first_page:
                self.send_error(500)
                return

            total_count = first_page.get("total_count", 0)
            all_issues = first_page.get("issues", [])

            # 2. Prepare offsets for remaining tickets
            offsets = range(100, total_count, 100)

            # 3. Use Multi-threading to fetch all other pages simultaneously
            with ThreadPoolExecutor(max_workers=10) as executor:
                results = list(executor.map(fetch_page, offsets))

            for res in results:
                if res:
                    all_issues.extend(res.get("issues", []))

            # 4. Return combined data
            final_data = json.dumps({"issues": all_issues}).encode("utf-8")

            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(final_data)
            print(f"Successfully served {len(all_issues)} tickets.")

server = HTTPServer(("localhost", 9000), FastProxy)
print("High-Speed Proxy running at http://localhost:9000/issues")
server.serve_forever()