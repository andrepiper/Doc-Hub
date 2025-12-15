import requests
import fitz  # PyMuPDF
import os
import time

BASE_URL = "http://127.0.0.1:8000/api/v1"

def create_test_pdf(filename):
    doc = fitz.open()
    
    # Page 1
    page1 = doc.new_page()
    page1.insert_text((50, 50), "Apple is a fruit from the tree. " * 5) # ~150 chars
    
    # Page 2
    page2 = doc.new_page()
    page2.insert_text((50, 50), "Banana is a yellow fruit. " * 5)
    
    doc.save(filename)
    doc.close()
    print(f"Created test PDF: {filename}")

def test_upload_and_search():
    import uuid
    filename = f"test_multi_{int(time.time())}.pdf"
    create_test_pdf(filename)
    
    try:
        # Upload
        print("Uploading document...")
        with open(filename, "rb") as f:
            files = {"file": (filename, f, "application/pdf")}
            response = requests.post(f"{BASE_URL}/documents", files=files)
            
        if response.status_code != 201:
            print(f"Upload failed: {response.text}")
            return
            
        doc_id = response.json().get("document_id")
        print(f"Upload success! Doc ID: {doc_id}")
        
        # Verify file saved
        saved_files = os.listdir("saved_files")
        found = any(f.startswith(doc_id) for f in saved_files)
        print(f"File saved to disk? {'Yes' if found else 'No'}")
        
        # Checking local file existence directly
        # time.sleep(1) # Wait for index? It's synchronous mostly.
        
        # Search for Page 2 content
        print("\nSearching for 'banana'...")
        search_res = requests.post(f"{BASE_URL}/search", json={"query": "What color is banana?"})
        
        if search_res.status_code == 200:
            data = search_res.json()
            print(f"Answer: {data.get('answer')}")
            sources = data.get("sources", [])
            print(f"Sources found: {len(sources)}")
            for s in sources:
                print(f"  - File: {s.get('filename')}, Page: {s.get('page_number')}")
                # Verify page number 2
                if "banana" in s.get('excerpt', '').lower():
                   if s.get('page_number') == 2:
                       print("  ✅ Access Page 2 correctly!")
                   else:
                       print(f"  ❌ Expected Page 2, got {s.get('page_number')}")
        else:
            print(f"Search failed: {search_res.text}")

        # Test Download
        print("\nTesting Download Endpoint...")
        dl_res = requests.get(f"{BASE_URL}/documents/{doc_id}/download")
        if dl_res.status_code == 200:
            print(f"✅ Download successful! Content-Length: {len(dl_res.content)}")
        else:
            print(f"❌ Download failed: {dl_res.status_code}")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        if os.path.exists(filename):
            os.remove(filename)

if __name__ == "__main__":
    test_upload_and_search()
