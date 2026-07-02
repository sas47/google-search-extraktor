from flask import Flask, request, jsonify, send_from_directory
import requests
import time
from urllib.parse import quote
import os
from dotenv import load_dotenv

app = Flask(__name__)

load_dotenv()

APIFY_TOKEN = os.getenv("APIFY_TOKEN")
ACTOR_ID = "apify/google-search-scraper"

@app.route("/")
def index():
    return send_from_directory('.', 'index.html')

@app.route("/static/<path:path>")
def send_static(path):
    return send_from_directory('static', path)

@app.route("/api/search")
def api_search():
    query = request.args.get("q", "")
    if not query:
        return jsonify({"error": "Chybí dotaz"}), 400

    # 1. Spuštění scraperu
    safe_actor_id = quote(ACTOR_ID, safe='')
    run_url = f"https://api.apify.com/v2/acts/{safe_actor_id}/runs?token={APIFY_TOKEN}"
    
    payload = {
        "queries": query,
        "maxPagesPerQuery": 1, 
        "resultsPerPage": 10
    }
    
    try:
        response = requests.post(run_url, json=payload)
        resp_data = response.json()
        
        if 'data' not in resp_data:
            print(f"DEBUG: Status {response.status_code}, Resp: {resp_data}")
            return jsonify({"error": "Apify chybí data", "details": resp_data}), 500
            
        run_id = resp_data['data']['id']
    except Exception as e:
        return jsonify({"error": "Chyba při spouštění", "details": str(e)}), 500

    # 2. Polling
    run_id_found = False
    for i in range(30):
        status_url = f"https://api.apify.com/v2/acts/{safe_actor_id}/runs/{run_id}?token={APIFY_TOKEN}"
        status_resp = requests.get(status_url).json()
        
        if 'data' in status_resp and 'status' in status_resp['data']:
            status = status_resp['data']['status']
            if status == 'SUCCEEDED':
                run_id_found = True
                break
            elif status in ['FAILED', 'ABORTED']:
                return jsonify({"error": f"Scraper selhal se stavem: {status}"}), 500
        else:
            print(f"DEBUG: Nečekaná odpověď od Apify: {status_resp}")
        
        time.sleep(2)
        
    if not run_id_found:
        return jsonify({"error": "Timeout"}), 504
        
    # 3. Stažení výsledků
    try:
        items_url = f"https://api.apify.com/v2/actor-runs/{run_id}/dataset/items?token={APIFY_TOKEN}"
        items = requests.get(items_url).json()
        
        return jsonify(transform_apify_results(items))
    except Exception as e:
        return jsonify({"error": "Chyba při parsování", "details": str(e)}), 500
    
def transform_apify_results(items):
    results = []
    for item in items:
        organic = item.get('organicResults', [])
        for res in organic:
            url = res.get("url", "")
            results.append({
                "title": res.get("title", ""),
                "websiteTitle": res.get("websiteTitle", ""),
                "url": url,
                "displayedUrl": res.get("displayedUrl", ""),
                "snippet": res.get("description", "").replace("Read more", ""),
                "favicon": f"https://www.google.com/s2/favicons?domain={url}&sz=64"
            })
    return results

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)