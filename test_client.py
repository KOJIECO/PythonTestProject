import json
import urllib.request
import urllib.error
import sys

BASE_URL = "http://127.0.0.1:8000/api"

def make_request(path, method="GET", data=None, token=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Token {token}"
    
    req_data = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req) as response:
            res_data = response.read().decode("utf-8")
            return response.status, json.loads(res_data) if res_data else {}
    except urllib.error.HTTPError as e:
        err_data = e.read().decode("utf-8")
        try:
            parsed_err = json.loads(err_data)
        except:
            parsed_err = err_data
        return e.code, parsed_err
    except Exception as e:
        print(f"Connection error: {e}")
        sys.exit(1)

def print_result(step_name, status, response):
    print(f"\n=== {step_name} ===")
    print(f"Status: {status}")
    print(f"Response: {json.dumps(response, indent=2, ensure_ascii=False)}")

def main():
    import os
    import django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
    django.setup()
    from seed_data import seed
    try:
        seed()
    except Exception as e:
        print(f"Failed to reset database: {e}")

    print("=== API Integration Testing ===")
    
    status, res = make_request("/business/documents/", "GET")
    print_result("1. Document request without token (401)", status, res)
    
    status, res = make_request("/auth/login/", "POST", {
        "email": "user@example.com",
        "password": "password123"
    })
    print_result("2. Login user@example.com (Get Token)", status, res)
    user_token = res.get("token")
    user_id = res.get("user", {}).get("id")
    
    if not user_token:
        print("Error: Could not retrieve token.")
        sys.exit(1)
        
    status, res = make_request("/business/documents/", "GET", token=user_token)
    print_result("3. Document request by user (Allowed)", status, res)

    status, res = make_request("/business/reports/", "GET", token=user_token)
    print_result("4. Report request by user (Denied - 403)", status, res)

    status, res = make_request("/auth/login/", "POST", {
        "email": "admin@example.com",
        "password": "password123"
    })
    print_result("5. Login admin@example.com", status, res)
    admin_token = res.get("token")

    status, res = make_request("/admin/rules/", "POST", {
        "user": user_id,
        "resource_name": "report",
        "action_name": "read",
        "is_allowed": True
    }, token=admin_token)
    print_result("6. Create rule by admin (Allow report:read for user@example.com)", status, res)

    status, res = make_request("/business/reports/", "GET", token=user_token)
    print_result("7. Repeated report request by user (Allowed due to rule)", status, res)

    status, res = make_request("/auth/profile/", "DELETE", token=user_token)
    print_result("8. Soft delete user@example.com", status, res)

    status, res = make_request("/auth/login/", "POST", {
        "email": "user@example.com",
        "password": "password123"
    })
    print_result("9. Login attempt into soft-deleted account (Blocked)", status, res)

    print("\nRestoring user state...")
    import os
    import django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
    django.setup()
    from custom_auth.models import User
    try:
        user_obj = User.objects.get(email='user@example.com')
        user_obj.is_active = True
        user_obj.save()
        print("User restored successfully.")
    except Exception as e:
        print(f"Failed to restore user: {e}")

if __name__ == "__main__":
    main()
