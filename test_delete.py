import requests
import os

BASE_URL = 'http://localhost:8000/api/v1'

def test_lifecycle():
    # 1. Upload a dummy file
    dummy_content = b'This is a test document for deletion lifecycle.'
    files = {'file': ('test_delete.txt', dummy_content, 'text/plain')}
    
    print('1. Uploading document...')
    res = requests.post(f'{BASE_URL}/documents', files=files)
    if res.status_code != 201:
        print(f'Upload failed: {res.text}')
        return
    
    doc_id = res.json()['document_id']
    print(f'   Uploaded document ID: {doc_id}')
    
    # 2. List documents to confirm it is there
    print('2. Listing documents...')
    res = requests.get(f'{BASE_URL}/documents')
    docs = res.json()['documents']
    found = any(d['document_id'] == doc_id for d in docs)
    if not found:
        print('   Document not found in list!')
        return
    print('   Document found in list.')
    
    # 3. Delete document
    print('3. Deleting document...')
    res = requests.delete(f'{BASE_URL}/documents/{doc_id}')
    if res.status_code != 204:
        print(f'   Delete failed: {res.status_code} {res.text}')
        return
    print('   Delete request successful (204).')
    
    # 4. Verify it is gone
    print('4. Verifying deletion...')
    res = requests.get(f'{BASE_URL}/documents')
    docs = res.json()['documents']
    found = any(d['document_id'] == doc_id for d in docs)
    if found:
        print('   Document STILL found in list! Delete failed.')
        return
    print('   Document successfully removed from list.')
    
    # 5. Verify file is gone from disk (optional, if we can assume we are on same machine)
    # Check via API status 404
    res = requests.get(f'{BASE_URL}/documents/{doc_id}/status')
    if res.status_code == 404:
        print('   Status check confirmed 404 (Not Found).')
    else:
        print(f'   Status check returned {res.status_code}, expected 404.')

if __name__ == '__main__':
    try:
        test_lifecycle()
    except Exception as e:
        print(f'Test failed with exception: {e}')
