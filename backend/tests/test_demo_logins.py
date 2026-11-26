"""A fresh database must come with working staff logins (README 'Demo logins').
Customers register themselves (covered by the onboarding tests)."""


def test_demo_employee_and_manager_can_log_in(client):
    r = client.post("/api/employee/login", json={"email": "priya@giro.com", "password": "priya@123"})
    assert r.status_code in (200, 201) and r.get_json().get("token")
    assert r.get_json().get("designation") == "Cashier / Teller"
    r = client.post("/api/manager/login", json={"email": "manager@giro.com", "password": "manager@123"})
    assert r.status_code in (200, 201) and r.get_json().get("token")
